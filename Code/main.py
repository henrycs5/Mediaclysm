
import tkinter as tk
from tkinterdnd2 import TkinterDnD

from modules.audio_extractor import AudioExtractorFrame
from modules.youtube_downloader import YouTubeDownloaderFrame
from modules.ui_helpers import COLORS, make_label, make_button, make_panel


class Mediaclysm(TkinterDnD.Tk):

    def __init__(self):
        super().__init__()

        self.title("MEDIACLYSM")
        self.geometry("900x650")
        self.minsize(700, 500)
        self.configure(bg=COLORS["background"])

        self.protocol("WM_DELETE_WINDOW", self.shutdown)
        self.bind("<Escape>", lambda event: self.shutdown())

        # Main container
        self.container = tk.Frame(
            self,
            bg=COLORS["background"]
        )
        self.container.pack(fill="both", expand=True)

        # Create module interfaces
        self.audio_frame = AudioExtractorFrame(self.container, self)
        self.youtube_frame = YouTubeDownloaderFrame(self.container, self)

        self.show_menu()

    def hide_all(self):
        """Hide all currently displayed interfaces."""

        self.audio_frame.pack_forget()
        self.youtube_frame.pack_forget()

        if hasattr(self, "menu"):
            self.menu.pack_forget()

    def show_menu(self):
        """Display the main launcher menu."""

        self.hide_all()

        self.menu = tk.Frame(
            self.container,
            bg=COLORS["background"]
        )

        self.menu.pack(fill="both", expand=True)

        # Branding
        make_label(
            self.menu,
            "MEDIACLYSM",
            size=30,
            color=COLORS["accent"],
            bold=True
        ).pack(pady=(100, 5))

        make_label(
            self.menu,
            "YOUR MEDIA. RECONSTRUCTED.",
            size=10,
            color=COLORS["muted"]
        ).pack(pady=(0, 40))

        # Navigation panel
        panel = make_panel(self.menu, border=True)
        panel.pack(padx=120, fill="x")

        make_label(
            panel,
            "Choose a tool",
            size=16,
            bold=True
        ).pack(pady=(25, 20))

        # Audio Extractor button
        make_button(
            panel,
            "Audio Extractor",
            command=lambda: self.show_module("audio"),
            bg=COLORS["accent_dark"],
            width=30
        ).pack(pady=10)

        # YouTube Downloader button
        make_button(
            panel,
            "YouTube Downloader",
            command=lambda: self.show_module("youtube"),
            bg=COLORS["accent_dark"],
            width=30
        ).pack(pady=10)

        make_label(
            self.menu,
            "MEDIACLYSM • MEDIA UTILITIES",
            size=9,
            color=COLORS["muted"]
        ).pack(side="bottom", pady=20)

    def show_module(self, module):
        """Switch to the selected module."""

        self.hide_all()

        if module == "audio":
            self.audio_frame.pack(fill="both", expand=True)

        elif module == "youtube":
            self.youtube_frame.pack(fill="both", expand=True)

    def shutdown(self):
        """Close the application."""

        self.destroy()


if __name__ == "__main__":
    app = Mediaclysm()
    app.mainloop()
