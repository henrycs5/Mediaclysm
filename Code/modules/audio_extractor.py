import os
import shutil
import subprocess
import threading
import queue
import tkinter as tk

from pathlib import Path
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES

from .ui_helpers import COLORS, make_label, make_button, make_panel


BACKUP_FOLDER_NAME = "Original Media"

SUPPORTED_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm",
    ".mpeg", ".mpg", ".m4v", ".flv", ".wmv",
    ".3gp", ".ts", ".mts", ".m2ts", ".vob",
    ".ogv", ".mxf", ".asf"
}


# ============================================================
# FILE HANDLING
# ============================================================

def unique_path(path: Path) -> Path:

    if not path.exists():
        return path

    counter = 1

    while True:

        new_path = path.with_name(
            f"{path.stem} ({counter}){path.suffix}"
        )

        if not new_path.exists():
            return new_path

        counter += 1


def find_video_files(paths):

    videos = []
    seen = set()

    for raw_path in paths:

        path = Path(raw_path)

        if not path.exists():
            continue

        if path.is_file():

            if path.suffix.lower() in SUPPORTED_EXTENSIONS:

                resolved = str(path.resolve())

                if resolved not in seen:
                    videos.append(path)
                    seen.add(resolved)

        elif path.is_dir():

            for root, dirs, files in os.walk(path):

                dirs[:] = [
                    directory
                    for directory in dirs
                    if directory != BACKUP_FOLDER_NAME
                ]

                for filename in files:

                    file_path = Path(root) / filename

                    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                        continue

                    resolved = str(file_path.resolve())

                    if resolved not in seen:
                        videos.append(file_path)
                        seen.add(resolved)

    return videos


def verify_audio_file(path: Path) -> bool:

    command = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "a",
        "-show_entries", "stream=codec_type",
        "-of", "csv=p=0",
        str(path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    return (
        result.returncode == 0
        and "audio" in result.stdout.lower()
    )


def extract_audio(video_path: Path) -> Path:

    output_path = unique_path(
        video_path.with_suffix(".mp3")
    )

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-n",
        "-i", str(video_path),
        "-map", "0:a:0",
        "-vn",
        "-codec:a", "libmp3lame",
        "-q:a", "0",
        str(output_path)
    ]

    try:

        result = subprocess.run(
            command,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip() or "FFmpeg failed."
            )

        if not output_path.exists() or output_path.stat().st_size == 0:
            raise RuntimeError("Generated MP3 is empty or missing.")

        if not verify_audio_file(output_path):
            raise RuntimeError("MP3 verification failed.")

        return output_path

    except Exception:

        if output_path.exists():
            output_path.unlink()

        raise


def move_original(video_path: Path) -> Path:

    backup_folder = (
        video_path.parent / BACKUP_FOLDER_NAME
    )

    backup_folder.mkdir(exist_ok=True)

    destination = unique_path(
        backup_folder / video_path.name
    )

    shutil.move(
        str(video_path),
        str(destination)
    )

    return destination


# ============================================================
# WORKER
# ============================================================

def process_files(videos, event_queue):

    total = len(videos)

    for index, video in enumerate(videos, start=1):

        event_queue.put((
            "progress",
            index - 1,
            total
        ))

        event_queue.put((
            "log",
            f"EXTRACTING // {video.name}",
            "normal"
        ))

        try:

            output_path = extract_audio(video)

        except Exception as error:

            event_queue.put((
                "log",
                f"FAILED // {video.name}: {error}",
                "error"
            ))

            event_queue.put((
                "progress",
                index,
                total
            ))

            continue

        try:

            backup_path = move_original(video)

            event_queue.put((
                "log",
                f"COMPLETE // {output_path.name}",
                "success"
            ))

            event_queue.put((
                "log",
                f"ORIGINAL STORED // {backup_path}",
                "normal"
            ))

        except Exception as error:

            event_queue.put((
                "log",
                f"EXTRACTED, BACKUP MOVE FAILED // "
                f"{video.name}: {error}",
                "warning"
            ))

        event_queue.put((
            "progress",
            index,
            total
        ))

    event_queue.put(("finished",))


# ============================================================
# AUDIO EXTRACTOR GUI
# ============================================================

class AudioExtractorFrame(tk.Frame):

    def __init__(self, parent, app):

        super().__init__(
            parent,
            bg=COLORS["background"]
        )

        self.app = app

        self.files = []
        self.processing = False

        self.events = queue.Queue()
        self.progress_value = 0

        self.build_ui()
        self.check_events()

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
            "MEDIA TRANSFORMATION SYSTEM // MODULE 01",
            9,
            COLORS["accent"],
            True
        ).pack(anchor="w", pady=(14, 0))

        make_button(
            header,
            "← MAIN MENU",
            self.app.show_menu
        ).pack(anchor="e")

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
            pady=(20, 12)
        )

        make_label(
            heading,
            "AUDIO EXTRACTION",
            16,
            COLORS["text"],
            True
        ).pack(anchor="w")

        make_label(
            heading,
            "VIDEO  →  MP3",
            10,
            COLORS["accent"],
            True
        ).pack(anchor="w", pady=(3, 0))

        # Drop area

        self.drop_area = tk.Frame(
            main,
            bg=COLORS["panel_light"],
            highlightbackground=COLORS["accent_dark"],
            highlightthickness=2,
            height=115
        )

        self.drop_area.pack(
            fill="x",
            padx=22,
            pady=10
        )

        self.drop_area.pack_propagate(False)

        make_label(
            self.drop_area,
            "DROP MEDIA HERE",
            14,
            COLORS["text"],
            True
        ).pack(pady=(22, 5))

        make_label(
            self.drop_area,
            "VIDEO FILES OR FOLDERS SUPPORTED",
            9,
            COLORS["muted"]
        ).pack()

        self.drop_area.drop_target_register(DND_FILES)

        self.drop_area.dnd_bind(
            "<<Drop>>",
            self.on_drop
        )

        # Buttons

        buttons = tk.Frame(
            main,
            bg=COLORS["panel"]
        )

        buttons.pack(
            fill="x",
            padx=22,
            pady=12
        )

        make_button(
            buttons,
            "IMPORT MEDIA",
            self.select_files
        ).pack(side="left")

        self.transform_button = make_button(
            buttons,
            "TRANSFORM",
            self.start_processing,
            primary=True
        )

        self.transform_button.pack(side="right")

        # Queue

        queue_header = tk.Frame(
            main,
            bg=COLORS["panel"]
        )

        queue_header.pack(
            fill="x",
            padx=22,
            pady=(15, 5)
        )

        make_label(
            queue_header,
            "PROCESSING QUEUE",
            10,
            COLORS["text"],
            True
        ).pack(side="left")

        self.queue_count = make_label(
            queue_header,
            "0 FILES",
            9,
            COLORS["accent"],
            True
        )

        self.queue_count.pack(side="right")

        queue_frame = tk.Frame(
            main,
            bg=COLORS["panel_light"]
        )

        queue_frame.pack(
            fill="both",
            expand=True,
            padx=22,
            pady=5
        )

        self.queue_list = tk.Listbox(
            queue_frame,
            bg=COLORS["panel_light"],
            fg=COLORS["text"],
            selectbackground=COLORS["accent_dark"],
            selectforeground="#FFFFFF",
            font=("Consolas", 9),
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            activestyle="none"
        )

        self.queue_list.pack(
            fill="both",
            expand=True,
            padx=8,
            pady=8
        )

        # Progress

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
            pady=(15, 5)
        )

        self.progress = tk.Canvas(
            main,
            height=9,
            bg=COLORS["panel_light"],
            highlightthickness=0
        )

        self.progress.pack(
            fill="x",
            padx=22,
            pady=(0, 12)
        )

        self.progress.bind(
            "<Configure>",
            lambda event: self.update_progress_display()
        )

        # Log

        make_label(
            main,
            "SYSTEM LOG",
            9,
            COLORS["text"],
            True
        ).pack(anchor="w", padx=22, pady=(5, 5))

        self.log_box = tk.Text(
            main,
            height=5,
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
            fill="x",
            padx=22,
            pady=(0, 18)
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
            "AUDIO EXTRACTION MODULE INITIALIZED.",
            "success"
        )

    # --------------------------------------------------------
    # IMPORT
    # --------------------------------------------------------

    def add_paths(self, paths):

        if self.processing:

            self.log(
                "Cannot modify queue during processing.",
                "warning"
            )

            return

        videos = find_video_files(paths)

        existing = {
            str(Path(file).resolve())
            for file in self.files
        }

        added = 0

        for video in videos:

            resolved = str(video.resolve())

            if resolved in existing:
                continue

            self.files.append(video)
            existing.add(resolved)

            self.queue_list.insert(
                "end",
                video.name
            )

            added += 1

        self.update_queue_count()

        self.log(
            f"IMPORTED {added} VIDEO FILE(S).",
            "success" if added else "warning"
        )

    def on_drop(self, event):

        self.add_paths(
            self.tk.splitlist(event.data)
        )

    def select_files(self):

        paths = filedialog.askopenfilenames(
            parent=self,
            title="Import Media",
            filetypes=[
                (
                    "Supported Video Files",
                    " ".join(
                        f"*{extension}"
                        for extension in SUPPORTED_EXTENSIONS
                    )
                ),
                ("All Files", "*.*")
            ]
        )

        if paths:
            self.add_paths(paths)

    def update_queue_count(self):

        self.queue_count.config(
            text=f"{len(self.files)} FILES"
        )

    # --------------------------------------------------------
    # PROCESSING
    # --------------------------------------------------------

    def start_processing(self):

        if self.processing:
            return

        if not self.files:

            self.log(
                "NO MEDIA IN QUEUE.",
                "warning"
            )

            return

        if (
            shutil.which("ffmpeg") is None
            or shutil.which("ffprobe") is None
        ):

            messagebox.showerror(
                "MEDIACLYSM",
                "FFmpeg or FFprobe could not be found.\n"
                "Check your FFmpeg installation and PATH.",
                parent=self
            )

            return

        videos = self.files.copy()

        self.files.clear()
        self.queue_list.delete(0, "end")

        self.update_queue_count()

        self.processing = True

        self.transform_button.config(
            state="disabled",
            text="PROCESSING..."
        )

        self.progress_value = 0
        self.update_progress_display()

        self.progress_label.config(
            text=f"PROCESSING 0 / {len(videos)}"
        )

        threading.Thread(
            target=process_files,
            args=(videos, self.events),
            daemon=True
        ).start()

        self.log(
            f"PROCESS STARTED // {len(videos)} FILE(S).",
            "success"
        )

    # --------------------------------------------------------
    # EVENTS
    # --------------------------------------------------------

    def check_events(self):

        try:

            while True:

                event = self.events.get_nowait()
                event_type = event[0]

                if event_type == "log":

                    _, message, level = event
                    self.log(message, level)

                elif event_type == "progress":

                    _, current, total = event

                    self.progress_value = (
                        current / total * 100
                        if total else 0
                    )

                    self.progress_label.config(
                        text=f"PROCESSING {current} / {total}"
                    )

                    self.update_progress_display()

                elif event_type == "finished":

                    self.processing = False

                    self.transform_button.config(
                        state="normal",
                        text="TRANSFORM"
                    )

                    self.progress_label.config(
                        text="PROCESSING COMPLETE"
                    )

                    self.log(
                        "PROCESSING SESSION FINISHED.",
                        "success"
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