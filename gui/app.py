"""Main application window."""
import queue
import secrets
import threading
import time
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image

from ..core import decrypt_image, encrypt_image
from ..core.binary_utils import pixel_bits
from ..core.image_cipher import CHANNEL_NAMES, split_channels

from . import theme
from .widgets import ImagePanel

STATUS_COLORS = {"info": theme.MUTED, "success": theme.SUCCESS,
                 "warn": theme.WARNING, "error": theme.DANGER}


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("AES-ECB Image Cipher")
        self.geometry("1100x790")
        self.minsize(1060, 780)
        self.configure(fg_color=theme.BG)

        self.mode = "encrypt"
        self.input_img: Image.Image | None = None
        self.output_img: Image.Image | None = None
        self._busy = False
        self._queue: queue.Queue = queue.Queue()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_workspace()
        self._build_controls()
        self._build_binary_view()
        self._build_status()
        self._apply_mode()

    # ------------------------------------------------------------ layout
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(12, 4))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header, text="AES-ECB Image Cipher", anchor="w",
                     font=theme.font(26, "bold"), text_color=theme.TEXT
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(header, anchor="w", font=theme.font(13), text_color=theme.MUTED,
                     text="Split into R · G · B  →  binary strings  →  AES-256  →  rebuild image"
                     ).grid(row=1, column=0, sticky="w")

        self.mode_switch = ctk.CTkSegmentedButton(
            header, values=["Encrypt", "Decrypt"], command=self._on_mode_change,
            font=theme.font(14, "bold"), height=40, corner_radius=10,
            fg_color=theme.CARD, unselected_color=theme.CARD,
            unselected_hover_color=theme.CARD_ALT, text_color=theme.TEXT)
        self.mode_switch.grid(row=0, column=1, rowspan=2, sticky="e")
        self.mode_switch.set("Encrypt")

    def _build_workspace(self) -> None:
        ws = ctk.CTkFrame(self, fg_color="transparent")
        ws.grid(row=1, column=0, sticky="nsew", padx=24, pady=4)
        ws.grid_columnconfigure((0, 2), weight=1, uniform="panel")

        self.input_panel = ImagePanel(ws, "Original image")
        self.input_panel.grid(row=0, column=0, sticky="nsew")

        self.arrow = ctk.CTkLabel(ws, text="→", font=theme.font(30, "bold"))
        self.arrow.grid(row=0, column=1, padx=14)

        self.output_panel = ImagePanel(ws, "Encrypted image")
        self.output_panel.grid(row=0, column=2, sticky="nsew")

        self.open_btn = ctk.CTkButton(self.input_panel.footer, text="Open image…",
                                      command=self._open_image, **theme.secondary_button())
        self.open_btn.pack(side="left")

        self.save_btn = ctk.CTkButton(self.output_panel.footer, text="Save image…",
                                      command=self._save_image, **theme.secondary_button())
        self.save_btn.pack(side="left", padx=(0, 8))
        self.reuse_btn = ctk.CTkButton(self.output_panel.footer, text="Use as input  ⇄",
                                       command=self._use_as_input, **theme.secondary_button())
        self.reuse_btn.pack(side="left")

    def _build_controls(self) -> None:
        card = ctk.CTkFrame(self, fg_color=theme.CARD, corner_radius=16,
                            border_width=1, border_color=theme.BORDER)
        card.grid(row=2, column=0, sticky="ew", padx=24, pady=8)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="Secret key", font=theme.font(14, "bold"),
                     text_color=theme.TEXT).grid(row=0, column=0, padx=(18, 10),
                                                 pady=(14, 0), sticky="w")
        self.key_entry = ctk.CTkEntry(
            card, show="•", height=40, corner_radius=10, font=theme.font(14),
            fg_color=theme.CARD_ALT, border_color=theme.BORDER, text_color=theme.TEXT,
            placeholder_text="Type your key  -  it is hashed with SHA-256 into a 256-bit AES key")
        self.key_entry.grid(row=0, column=1, sticky="ew", pady=(14, 0))

        self.show_switch = ctk.CTkSwitch(card, text="Show", width=70,
                                         command=self._toggle_key, font=theme.font(13),
                                         text_color=theme.MUTED)
        self.show_switch.grid(row=0, column=2, padx=12, pady=(14, 0))

        self.random_btn = ctk.CTkButton(card, text="Random key", width=110,
                                        command=self._random_key, **theme.secondary_button())
        self.random_btn.grid(row=0, column=3, padx=(0, 12), pady=(14, 0))

        self.action_btn = ctk.CTkButton(card, text="Encrypt image", width=180, height=40,
                                        corner_radius=10, font=theme.font(14, "bold"),
                                        command=self._start)
        self.action_btn.grid(row=0, column=4, padx=(0, 18), pady=(14, 0))

        self.progress = ctk.CTkProgressBar(card, height=6, corner_radius=3,
                                           fg_color=theme.CARD_ALT)
        self.progress.grid(row=1, column=0, columnspan=5, sticky="ew",
                           padx=18, pady=(10, 14))
        self.progress.set(0)

    def _build_binary_view(self) -> None:
        card = ctk.CTkFrame(self, fg_color=theme.CARD, corner_radius=16,
                            border_width=1, border_color=theme.BORDER)
        card.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card, text="Binary strings  ·  first 4 pixels of each channel",
                     anchor="w", font=theme.font(12, "bold"), text_color=theme.MUTED
                     ).grid(row=0, column=0, sticky="w", padx=18, pady=(10, 4))
        self.binary_box = ctk.CTkTextbox(card, height=80, wrap="none", corner_radius=10,
                                         font=theme.mono(12), fg_color=theme.CARD_ALT,
                                         text_color=theme.TEXT)
        self.binary_box.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 14))
        self.binary_box.configure(state="disabled")

    def _build_status(self) -> None:
        self.status = ctk.CTkLabel(self, text="", anchor="w", font=theme.font(13))
        self.status.grid(row=4, column=0, sticky="ew", padx=28, pady=(0, 14))

    # ------------------------------------------------------------- state
    def _apply_mode(self) -> None:
        m = theme.MODES[self.mode]
        self.input_panel.set_title(m["input_title"])
        self.output_panel.set_title(m["output_title"])
        self.action_btn.configure(text=m["action"], fg_color=m["accent"],
                                  hover_color=m["hover"])
        self.mode_switch.configure(selected_color=m["accent"],
                                   selected_hover_color=m["hover"])
        self.progress.configure(progress_color=m["accent"])
        self.progress.set(0)
        self.arrow.configure(text_color=m["accent"])

        self.output_img = None
        self.output_panel.clear()
        self._write_binary("")
        self._refresh_buttons()

        if self.input_img is not None:
            self.input_panel.set_image(self.input_img, cipher=(self.mode == "decrypt"))
        else:
            self.input_panel.clear()
        self._set_status(m["hint"])

    def _refresh_buttons(self) -> None:
        idle = "disabled" if self._busy else "normal"
        has_out = "normal" if (self.output_img is not None and not self._busy) else "disabled"
        for btn in (self.action_btn, self.open_btn, self.random_btn):
            btn.configure(state=idle)
        self.mode_switch.configure(state=idle)
        self.save_btn.configure(state=has_out)
        self.reuse_btn.configure(state=has_out)

    def _set_status(self, text: str, kind: str = "info") -> None:
        self.status.configure(text=text, text_color=STATUS_COLORS[kind])

    def _write_binary(self, text: str) -> None:
        self.binary_box.configure(state="normal")
        self.binary_box.delete("1.0", "end")
        self.binary_box.insert("1.0", text)
        self.binary_box.configure(state="disabled")

    def _show_binary(self, before: Image.Image, after: Image.Image) -> None:
        a, b = split_channels(before), split_channels(after)
        lines = ["    " + "input".ljust(35) + "       output"]
        for name, ca, cb in zip(CHANNEL_NAMES, a, b):
            lines.append(f"{name}   {' '.join(pixel_bits(ca))}   →   {' '.join(pixel_bits(cb))}")
        self._write_binary("\n".join(lines))

    # ----------------------------------------------------------- actions
    def _on_mode_change(self, value: str) -> None:
        self.mode = value.lower()
        self._apply_mode()

    def _toggle_key(self) -> None:
        self.key_entry.configure(show="" if self.show_switch.get() else "•")

    def _random_key(self) -> None:
        self.key_entry.delete(0, "end")
        self.key_entry.insert(0, secrets.token_urlsafe(12))
        self.show_switch.select()
        self._toggle_key()
        self._set_status("Random key generated - save it somewhere, you need it to decrypt.",
                         "warn")

    def _open_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp"),
                       ("All files", "*.*")])
        if not path:
            return
        try:
            img = Image.open(path)
            img.load()
            img = img.convert("RGB")
        except Exception as exc:
            self._set_status(f"Could not open image: {exc}", "error")
            return

        self.input_img = img
        self._apply_mode()
        name = Path(path).name
        if self.mode == "decrypt" and path.lower().endswith((".jpg", ".jpeg")):
            self._set_status(f"{name} is a JPEG (lossy) - only the PNG saved by this app "
                             "can be decrypted correctly.", "warn")
        else:
            self._set_status(f"Loaded {name}  ({img.width} × {img.height})")

    def _save_image(self) -> None:
        if self.output_img is None:
            return
        default = "encrypted.png" if self.mode == "encrypt" else "decrypted.png"
        path = filedialog.asksaveasfilename(
            title="Save image", defaultextension=".png", initialfile=default,
            filetypes=[("PNG (lossless)", "*.png")])
        if path:
            self.output_img.save(path)
            self._set_status(f"Saved {Path(path).name}", "success")

    def _use_as_input(self) -> None:
        if self.output_img is None:
            return
        self.input_img = self.output_img
        self.mode = "decrypt" if self.mode == "encrypt" else "encrypt"
        self.mode_switch.set(self.mode.capitalize())
        self._apply_mode()
        self._set_status("Result moved to the input - enter the key and continue.")

    # ----------------------------------------------------------- worker
    def _start(self) -> None:
        if self._busy:
            return
        if self.input_img is None:
            self._set_status("Open an image first.", "error")
            return
        key = self.key_entry.get()
        if not key:
            self._set_status("Enter a secret key first.", "error")
            return

        self._busy = True
        self._refresh_buttons()
        self.progress.set(0)
        mode, img = self.mode, self.input_img
        run = encrypt_image if mode == "encrypt" else decrypt_image

        def work() -> None:
            t0 = time.perf_counter()
            try:
                result = run(img, key, progress=lambda f, msg: self._queue.put(("progress", f, msg)))
                self._queue.put(("done", result, time.perf_counter() - t0, mode))
            except Exception as exc:  # shown in the status bar
                self._queue.put(("error", str(exc)))

        threading.Thread(target=work, daemon=True).start()
        self.after(40, self._poll)

    def _poll(self) -> None:
        finished = False
        try:
            while True:
                item = self._queue.get_nowait()
                if item[0] == "progress":
                    self.progress.set(item[1])
                    self._set_status(item[2])
                elif item[0] == "done":
                    _, result, elapsed, mode = item
                    self.output_img = result
                    self.output_panel.set_image(result, cipher=(mode == "encrypt"))
                    self._show_binary(self.input_img, result)
                    self.progress.set(1)
                    verb = "Encrypted" if mode == "encrypt" else "Decrypted"
                    self._set_status(f"{verb} {result.width} × {result.height} image "
                                     f"in {elapsed:.2f} s", "success")
                    finished = True
                elif item[0] == "error":
                    self.progress.set(0)
                    self._set_status(f"Failed: {item[1]}", "error")
                    finished = True
        except queue.Empty:
            pass

        if finished:
            self._busy = False
            self._refresh_buttons()
        else:
            self.after(40, self._poll)
