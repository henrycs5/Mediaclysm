import asyncio
import re
import threading
import queue
import tkinter as tk
import yt_dlp

from pathlib import Path
from tkinter import filedialog

from .ui_helpers import COLORS, make_label, make_button, make_panel


# ============================================================
# CONFIGURATION
# ============================================================

FFMPEG_LOCATION = r"C:\ffmpeg\bin"


# ============================================================
# FILE HELPERS
# ============================================================

def safe_filename(name):

    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = name.strip(" .")

    return name or "youtube_download"


def unique_path(path: Path) -> Path:

    if not path.exists():
        return path

    counter = 1

    while True:

        candidate = path.with_name(
            f"{path.stem} ({counter}){path.suffix}"
        )

        if not candidate.exists():
            return candidate

        counter += 1


def find_output_file(save_path: Path, file_type: str) -> Path:

    expected_path = save_path.with_suffix(f".{file_type}")

    if expected_path.exists():
        return expected_path

    if file_type == "webm":

        alternatives = [
            save_path.with_suffix(".m4a"),
            save_path.with_suffix(".ogg"),
        ]

        for path in alternatives:
            if path.exists():
                return path

    raise RuntimeError(
        "Download finished, but the expected output file "
        "was not found."
    )


# ============================================================
# YOUTUBE BACKEND
# ============================================================

def get_youtube_info(url):

    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "js_runtimes": {
            "node": {}
        },
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)


def build_download_options(file_type, output_template, progress_hook=None):

    options = {
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": FFMPEG_LOCATION,
        "js_runtimes": {
            "node": {}
        },
        "overwrites": True,
    }

    if progress_hook:
        options["progress_hooks"] = [progress_hook]

    if file_type == "mp4":

        options.update({
            "format": "bv*+ba/b",
            "merge_output_format": "mp4",
        })

    elif file_type == "webm":

        options.update({
            "format": "ba[acodec=opus]/ba",
        })

    elif file_type == "mp3":

        options.update({
            "format": "ba/b",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "0",
            }],
        })

    else:
        raise ValueError("Choose mp3, mp4, or webm.")

    return options


def download_youtube_sync(url, file_type):

    file_type = file_type.lower()

    if file_type not in ("mp3", "mp4", "webm"):
        raise ValueError("Choose mp3, mp4, or webm.")

    info = get_youtube_info(url)
    title = info.get("title", "youtube_download")

    print(f"\nVideo: {title}")
    print(f"Format: {file_type.upper()}")

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    save_path = filedialog.asksaveasfilename(
        title=f"Save YouTube {file_type.upper()}",
        defaultextension=f".{file_type}",
        filetypes=[
            (f"{file_type.upper()} Files", f"*.{file_type}"),
            ("All Files", "*.*")
        ],
        initialfile=f"{safe_filename(title)}.{file_type}"
    )

    root.destroy()

    if not save_path:
        print("Download cancelled.")
        return None

    save_path = Path(save_path)

    overwrite = input(
        "Overwrite existing file? (y/n): "
    ).strip().lower() == "y"

    if not overwrite:
        save_path = unique_path(save_path)

    output_template = (
        str(save_path.with_suffix(""))
        + ".%(ext)s"
    )

    options = build_download_options(
        file_type,
        output_template
    )

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    expected_path = find_output_file(save_path, file_type)

    print(f"\nDownload complete: {expected_path}")

    return str(expected_path)


async def download_youtube(url, file_type):

    return await asyncio.to_thread(
        download_youtube_sync,
        url,
        file_type
    )


# ============================================================
# YOUTUBE GUI
# ============================================================

class YouTubeDownloaderFrame(tk.Frame):

    def __init__(self, parent, app):

        super().__init__(
            parent,
            bg=COLORS["background"]
        )

        self.app = app

        self.events = queue.Queue()
        self.downloading = False
        self.progress_value = 0

        self.build_ui()
        self.check_events()

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    def build_header(self):

        header = tk.Frame(
            self,
            bg=COLORS["background"]
        )

        header.pack(
            fill="x",
            padx=30,
            pady=(20, 15)
        )

        make_label(
            header,
            "MEDIACLYSM",
            23,
            COLORS["accent"],
            True
        ).pack(anchor="w")

        make_label(
            header,
            "YOUR MEDIA. RECONSTRUCTED.",
            9,
            COLORS["muted"],
            True
        ).pack(anchor="w")

        make_label(
            header,
            "MEDIA TRANSFORMATION SYSTEM // MODULE 02",
            9,
            COLORS["accent"],
            True
        ).pack(anchor="w", pady=(14, 0))

        make_button(
            header,
            "← MAIN MENU",
            self.app.show_menu
        ).pack(anchor="e")

    # --------------------------------------------------------
    # UI
    # --------------------------------------------------------

    def build_ui(self):

        self.build_header()

        main = make_panel(self)

        main.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=(0, 25)
        )

        heading = tk.Frame(
            main,
            bg=COLORS["panel"]
        )

        heading.pack(
            fill="x",
            padx=22,
            pady=(22, 18)
        )

        make_label(
            heading,
            "YOUTUBE DOWNLOADER",
            16,
            COLORS["text"],
            True
        ).pack(anchor="w")

        make_label(
            heading,
            "YOUTUBE  →  MP3 / MP4 / WEBM",
            10,
            COLORS["accent"],
            True
        ).pack(anchor="w", pady=(3, 0))

        # URL

        make_label(
            main,
            "VIDEO URL",
            10,
            COLORS["text"],
            True
        ).pack(anchor="w", padx=22, pady=(12, 6))

        self.url_entry = tk.Entry(
            main,
            bg=COLORS["panel_light"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat",
            font=("Segoe UI", 11)
        )

        self.url_entry.pack(
            fill="x",
            padx=22,
            ipady=11
        )

        self.url_entry.bind(
            "<Return>",
            lambda event: self.start_download()
        )

        # FORMAT

        make_label(
            main,
            "OUTPUT FORMAT",
            10,
            COLORS["text"],
            True
        ).pack(anchor="w", padx=22, pady=(22, 8))

        format_frame = tk.Frame(
            main,
            bg=COLORS["panel"]
        )

        format_frame.pack(
            fill="x",
            padx=22
        )

        self.file_type = tk.StringVar(value="mp4")

        for file_type in ("mp4", "mp3", "webm"):

            tk.Radiobutton(
                format_frame,
                text=file_type.upper(),
                variable=self.file_type,
                value=file_type,
                bg=COLORS["panel"],
                fg=COLORS["text"],
                selectcolor=COLORS["panel_light"],
                activebackground=COLORS["panel"],
                activeforeground=COLORS["accent"],
                font=("Segoe UI", 10, "bold")
            ).pack(side="left", padx=(0, 20))

        # OVERWRITE OPTION

        self.overwrite_var = tk.BooleanVar(value=False)

        self.overwrite_checkbox = tk.Checkbutton(
            main,
            text="OVERWRITE EXISTING FILES",
            variable=self.overwrite_var,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            selectcolor=COLORS["panel_light"],
            activebackground=COLORS["panel"],
            activeforeground=COLORS["accent"],
            font=("Segoe UI", 9, "bold")
        )

        self.overwrite_checkbox.pack(
            anchor="w",
            padx=22,
            pady=(18, 0)
        )

        # DOWNLOAD BUTTON

        self.download_button = make_button(
            main,
            "FETCH VIDEO INFORMATION",
            self.start_download,
            primary=True
        )

        self.download_button.pack(
            fill="x",
            padx=22,
            pady=(25, 15)
        )

        # INFORMATION

        self.info_label = make_label(
            main,
            "AWAITING VIDEO INFORMATION",
            9,
            COLORS["muted"]
        )

        self.info_label.pack(
            anchor="w",
            padx=22,
            pady=(5, 15)
        )

        # PROGRESS

        self.progress_label = make_label(
            main,
            "AWAITING INPUT",
            9,
            COLORS["muted"],
            True
        )

        self.progress_label.pack(
            anchor="w",
            padx=22,
            pady=(5, 6)
        )

        self.progress = tk.Canvas(
            main,
            height=9,
            bg=COLORS["panel_light"],
            highlightthickness=0
        )

        self.progress.pack(
            fill="x",
            padx=22
        )

        self.progress.bind(
            "<Configure>",
            lambda event: self.update_progress_display()
        )

        # LOG

        make_label(
            main,
            "SYSTEM LOG",
            9,
            COLORS["text"],
            True
        ).pack(anchor="w", padx=22, pady=(25, 5))

        self.log_box = tk.Text(
            main,
            height=8,
            bg="#111117",
            fg=COLORS["muted"],
            insertbackground=COLORS["text"],
            relief="flat",
            borderwidth=0,
            font=("Consolas", 9),
            state="disabled",
            wrap="word"
        )

        self.log_box.pack(
            fill="both",
            expand=True,
            padx=22,
            pady=(0, 20)
        )

        self.log_box.tag_config(
            "success",
            foreground=COLORS["success"]
        )

        self.log_box.tag_config(
            "error",
            foreground=COLORS["error"]
        )

        self.log_box.tag_config(
            "warning",
            foreground=COLORS["warning"]
        )

        self.log_box.tag_config(
            "normal",
            foreground=COLORS["muted"]
        )

        self.log(
            "YOUTUBE MODULE INITIALIZED.",
            "success"
        )

    # --------------------------------------------------------
    # DOWNLOAD FLOW
    # --------------------------------------------------------

    def start_download(self):

        if self.downloading:
            return

        url = self.url_entry.get().strip()

        if not url:

            self.log(
                "PLEASE ENTER A YOUTUBE URL.",
                "warning"
            )

            return

        self.downloading = True

        self.progress_value = 0
        self.update_progress_display()

        self.info_label.config(
            text="RETRIEVING VIDEO INFORMATION..."
        )

        self.progress_label.config(
            text="FETCHING METADATA..."
        )

        self.download_button.config(
            state="disabled",
            text="FETCHING..."
        )

        file_type = self.file_type.get()

        threading.Thread(
            target=self.fetch_info_worker,
            args=(url, file_type),
            daemon=True
        ).start()

        self.log(
            "REQUESTING YOUTUBE METADATA.",
            "normal"
        )

    def fetch_info_worker(self, url, file_type):

        try:

            info = get_youtube_info(url)

            title = info.get(
                "title",
                "youtube_download"
            )

            self.events.put((
                "metadata",
                url,
                file_type,
                title
            ))

        except Exception as error:

            self.events.put((
                "error",
                str(error)
            ))

    # --------------------------------------------------------
    # DOWNLOAD WORKER
    # --------------------------------------------------------

    def download_worker(
        self,
        url,
        file_type,
        save_path,
        overwrite
    ):

        try:

            # Resolve duplicate filenames immediately before download.
            if not overwrite:
                save_path = unique_path(save_path)

            output_template = (
                str(save_path.with_suffix(""))
                + ".%(ext)s"
            )

            def progress_hook(data):

                if data.get("status") == "downloading":

                    downloaded = data.get(
                        "downloaded_bytes",
                        0
                    )

                    total = (
                        data.get("total_bytes")
                        or data.get("total_bytes_estimate")
                    )

                    percentage = (
                        downloaded / total * 100
                        if total else 0
                    )

                    self.events.put((
                        "progress",
                        percentage,
                        "DOWNLOADING"
                    ))

                elif data.get("status") == "finished":

                    self.events.put((
                        "progress",
                        100,
                        "PROCESSING FILE..."
                    ))

            options = build_download_options(
                file_type,
                output_template,
                progress_hook
            )

            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])

            expected_path = find_output_file(
                save_path,
                file_type
            )

            self.events.put((
                "complete",
                str(expected_path)
            ))

        except Exception as error:

            self.events.put((
                "error",
                str(error)
            ))

    # --------------------------------------------------------
    # EVENTS
    # --------------------------------------------------------

    def check_events(self):

        try:

            while True:

                event = self.events.get_nowait()
                event_type = event[0]

                if event_type == "metadata":

                    _, url, file_type, title = event

                    self.info_label.config(
                        text=f"VIDEO: {title}"
                    )

                    self.log(
                        f"VIDEO FOUND // {title}",
                        "success"
                    )

                    save_path = filedialog.asksaveasfilename(
                        parent=self,
                        title=f"Save YouTube {file_type.upper()}",
                        defaultextension=f".{file_type}",
                        filetypes=[
                            (
                                f"{file_type.upper()} Files",
                                f"*.{file_type}"
                            ),
                            ("All Files", "*.*")
                        ],
                        initialfile=(
                            f"{safe_filename(title)}.{file_type}"
                        )
                    )

                    if not save_path:

                        self.downloading = False

                        self.download_button.config(
                            state="normal",
                            text="FETCH VIDEO INFORMATION"
                        )

                        self.progress_label.config(
                            text="DOWNLOAD CANCELLED"
                        )

                        self.log(
                            "SAVE DIALOG CANCELLED.",
                            "warning"
                        )

                        continue

                    save_path = Path(save_path)
                    overwrite = self.overwrite_var.get()

                    if not overwrite:
                        save_path = unique_path(save_path)

                    self.progress_label.config(
                        text="STARTING DOWNLOAD..."
                    )

                    self.download_button.config(
                        text="DOWNLOADING..."
                    )

                    self.log(
                        f"DOWNLOAD STARTED // {file_type.upper()}",
                        "normal"
                    )

                    if overwrite:

                        self.log(
                            "OVERWRITE MODE ENABLED.",
                            "warning"
                        )

                    else:

                        self.log(
                            f"SAVE PATH // {save_path.name}",
                            "normal"
                        )

                    threading.Thread(
                        target=self.download_worker,
                        args=(
                            url,
                            file_type,
                            save_path,
                            overwrite
                        ),
                        daemon=True
                    ).start()

                elif event_type == "progress":

                    _, percentage, status = event

                    self.progress_value = percentage

                    self.progress_label.config(
                        text=f"{status} // {percentage:.1f}%"
                    )

                    self.update_progress_display()

                elif event_type == "complete":

                    _, output_path = event

                    self.downloading = False

                    self.progress_value = 100
                    self.update_progress_display()

                    self.progress_label.config(
                        text="DOWNLOAD COMPLETE"
                    )

                    self.download_button.config(
                        state="normal",
                        text="FETCH VIDEO INFORMATION"
                    )

                    self.log(
                        f"DOWNLOAD COMPLETE // {output_path}",
                        "success"
                    )

                    self.info_label.config(
                        text="DOWNLOAD SUCCESSFUL."
                    )

                elif event_type == "error":

                    _, error = event

                    self.downloading = False

                    self.download_button.config(
                        state="normal",
                        text="FETCH VIDEO INFORMATION"
                    )

                    self.progress_label.config(
                        text="DOWNLOAD FAILED"
                    )

                    self.log(
                        f"ERROR // {error}",
                        "error"
                    )

                    self.info_label.config(
                        text="AN ERROR OCCURRED."
                    )

        except queue.Empty:
            pass

        if self.winfo_exists():
            self.after(100, self.check_events)

    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------

    def update_progress_display(self):

        self.progress.delete("all")

        width = self.progress.winfo_width()
        height = self.progress.winfo_height()

        if width <= 1:
            return

        fill_width = (
            width * self.progress_value / 100
        )

        self.progress.create_rectangle(
            0,
            0,
            fill_width,
            height,
            fill=COLORS["accent"],
            outline=""
        )

    def log(self, message, level="normal"):

        self.log_box.config(state="normal")

        self.log_box.insert(
            "end",
            f"> {message}\n",
            level
        )

        self.log_box.see("end")

        self.log_box.config(state="disabled")