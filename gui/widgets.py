"""Reusable widgets."""
import customtkinter as ctk
import numpy as np
from PIL import Image
from . import theme

PREVIEW_W, PREVIEW_H = 440, 190
THUMB_W, THUMB_H = 110, 46
RESAMPLE = Image.Resampling

_blank = None


def blank_image() -> ctk.CTkImage:
    """Transparent placeholder (CTkLabel misbehaves when its image is None)."""
    global _blank
    if _blank is None:
        px = Image.new("RGBA", (2, 2), (0, 0, 0, 0))
        _blank = ctk.CTkImage(light_image=px, dark_image=px, size=(2, 2))
    return _blank


def fit(size: tuple[int, int], box: tuple[int, int]) -> tuple[int, int]:
    w, h = size
    scale = min(box[0] / w, box[1] / h)
    return max(1, int(w * scale)), max(1, int(h * scale))


def tint_channel(gray: np.ndarray, index: int) -> Image.Image:
    """Grayscale channel -> RGB image showing only that colour."""
    rgb = np.zeros(gray.shape + (3,), dtype=np.uint8)
    rgb[:, :, index] = gray
    return Image.fromarray(rgb)


class ImagePanel(ctk.CTkFrame):
    """Card with a big preview, R/G/B channel thumbnails and a button footer."""

    def __init__(self, master, title: str):
        super().__init__(master, fg_color=theme.CARD, corner_radius=16,
                         border_width=1, border_color=theme.BORDER)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)   # preview takes all spare height
        self._refs: list = []
        self._rgb: Image.Image | None = None
        self._cipher = False
        self._resize_job = None

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 6))
        self.title_label = ctk.CTkLabel(head, text=title, anchor="w",
                                        font=theme.font(15, "bold"),
                                        text_color=theme.TEXT)
        self.title_label.pack(side="left")
        self.caption = ctk.CTkLabel(head, text="", font=theme.font(12),
                                    text_color=theme.MUTED)
        self.caption.pack(side="right")

        box = ctk.CTkFrame(self, fg_color=theme.CARD_ALT, corner_radius=12,
                           width=PREVIEW_W, height=PREVIEW_H)
        box.grid(row=1, column=0, padx=18, sticky="nsew")
        box.bind("<Configure>", self._on_box_resize)
        self.box = box
        self.preview = ctk.CTkLabel(box, text="No image", image=blank_image(),
                                    font=theme.font(13), text_color=theme.MUTED)
        self.preview.place(relx=0.5, rely=0.5, anchor="center")

        strip = ctk.CTkFrame(self, fg_color="transparent")
        strip.grid(row=2, column=0, pady=(10, 0))
        self.thumbs: list[ctk.CTkLabel] = []
        for i, name in enumerate(("R", "G", "B")):
            cell = ctk.CTkFrame(strip, fg_color="transparent")
            cell.grid(row=0, column=i, padx=6)
            tbox = ctk.CTkFrame(cell, fg_color=theme.CARD_ALT, corner_radius=8,
                                width=THUMB_W, height=THUMB_H)
            tbox.pack()
            lbl = ctk.CTkLabel(tbox, text="", image=blank_image())
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            ctk.CTkLabel(cell, text=f"{name} channel", font=theme.font(11),
                         text_color=theme.CHANNEL_COLORS[i]).pack(pady=(3, 0))
            self.thumbs.append(lbl)

        self.footer = ctk.CTkFrame(self, fg_color="transparent")
        self.footer.grid(row=3, column=0, sticky="w", padx=18, pady=(10, 14))

    def set_title(self, text: str) -> None:
        self.title_label.configure(text=text)

    def _box_size(self) -> tuple[int, int]:
        """Current preview box size in CTk (logical) pixels."""
        try:
            scale = ctk.ScalingTracker.get_widget_scaling(self.box)
        except Exception:
            scale = 1.0
        w = max(PREVIEW_W // 2, int(self.box.winfo_width() / scale))
        h = max(PREVIEW_H // 2, int(self.box.winfo_height() / scale))
        return w, h

    def _on_box_resize(self, _event=None) -> None:
        if self._rgb is None:
            return
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(60, self._render_preview)

    def _render_preview(self) -> None:
        self._resize_job = None
        if self._rgb is None:
            return
        method = RESAMPLE.NEAREST if self._cipher else RESAMPLE.LANCZOS
        bw, bh = self._box_size()
        size = fit(self._rgb.size, (bw - 16, bh - 16))
        main = ctk.CTkImage(light_image=self._rgb.resize(size, method),
                            dark_image=self._rgb.resize(size, method), size=size)
        self.preview.configure(image=main, text="")
        self._main_ref = main

    def set_image(self, img: Image.Image, cipher: bool = False) -> None:
        """`cipher=True` uses nearest-neighbour so noise stays noisy when scaled."""
        method = RESAMPLE.NEAREST if cipher else RESAMPLE.LANCZOS
        rgb = img.convert("RGB")
        self._rgb, self._cipher = rgb, cipher
        self._render_preview()

        tsize = fit(rgb.size, (THUMB_W - 8, THUMB_H - 8))
        small = np.asarray(rgb.resize(tsize, method))
        self._refs = []
        for i, lbl in enumerate(self.thumbs):
            t = tint_channel(small[:, :, i], i)
            timg = ctk.CTkImage(light_image=t, dark_image=t, size=tsize)
            lbl.configure(image=timg)
            self._refs.append(timg)

        self.caption.configure(text=f"{rgb.width} × {rgb.height} px")

    def clear(self) -> None:
        self.preview.configure(image=blank_image(), text="No image")
        for lbl in self.thumbs:
            lbl.configure(image=blank_image())
        self.caption.configure(text="")
        self._rgb = None
        self._refs = []
