"""AES-ECB Image Cipher - entry point.

Run:  python main.py
"""
import sys

try:
    import customtkinter as ctk
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    from gui.app import App
except ImportError as exc:  # friendly message instead of a long traceback
    print(f"Missing dependency: {exc}\n")
    print("Install everything with:\n    python -m pip install -r requirements.txt")
    sys.exit(1)


def main() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    App().mainloop()


if __name__ == "__main__":
    main()
