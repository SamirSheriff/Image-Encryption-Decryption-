"""Colours, fonts and shared widget styles."""
import customtkinter as ctk

BG = "#0D1020"
CARD = "#161A2E"
CARD_ALT = "#1C2140"
BORDER = "#2A3050"
TEXT = "#E9ECFA"
MUTED = "#8A92B8"
SUCCESS = "#34D399"
WARNING = "#FBBF24"
DANGER = "#F87171"

CHANNEL_COLORS = ("#FF6B6B", "#4ADE80", "#60A5FA")   # R, G, B

MODES = {
    "encrypt": {
        "accent": "#7C5CFF", "hover": "#6847EC",
        "input_title": "Original image", "output_title": "Encrypted image",
        "action": "Encrypt image",
        "hint": "Open any image, enter a key, then press Encrypt.",
    },
    "decrypt": {
        "accent": "#14B8A6", "hover": "#0E9F90",
        "input_title": "Encrypted image", "output_title": "Decrypted image",
        "action": "Decrypt image",
        "hint": "Open the encrypted PNG, enter the same key, then press Decrypt.",
    },
}

FONT_FAMILY = "Segoe UI"
MONO_FAMILY = "Consolas"


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def mono(size: int = 12) -> ctk.CTkFont:
    return ctk.CTkFont(family=MONO_FAMILY, size=size)


def secondary_button() -> dict:
    return dict(fg_color=CARD_ALT, hover_color=BORDER, text_color=TEXT,
                text_color_disabled=MUTED, corner_radius=10, height=36,
                font=font(13, "bold"))
