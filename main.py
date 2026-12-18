import sys
import customtkinter as ctk
import numpy
import PIL
from gui.app import App


def main() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    App().mainloop()


if __name__ == "__main__":
    main()
