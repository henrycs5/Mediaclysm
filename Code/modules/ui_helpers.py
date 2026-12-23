import tkinter as tk


COLORS = {
    "background": "#0B0B10",
    "panel": "#20202A",
    "panel_light": "#2B2B38",
    "border": "#454553",
    "accent": "#C49AFF",
    "accent_hover": "#D8BCFF",
    "accent_dark": "#8055B8",
    "text": "#FFFFFF",
    "muted": "#B8B5C2",
    "success": "#8FE0AA",
    "error": "#FF858F",
    "warning": "#FFD080",
    "button": "#343441",
    "button_hover": "#454553",
}


def make_label(
    parent,
    text,
    size=10,
    color=None,
    bold=False,
    **kwargs
):
    """Create a consistently styled label."""

    return tk.Label(
        parent,
        text=text,
        bg=parent.cget("bg"),
        fg=color or COLORS["text"],
        font=("Segoe UI", size, "bold" if bold else "normal"),
        **kwargs
    )


def make_button(
    parent,
    text,
    command=None,
    width=None,
    bg=None,
    fg=None,
    primary=False,
    **kwargs
):
    """Create a consistently styled button."""

    button = tk.Button(
        parent,
        text=text,
        command=command,
        width=width,
        bg=bg or (
            COLORS["accent_dark"] if primary
            else COLORS["button"]
        ),
        fg=fg or COLORS["text"],
        activebackground=(
            COLORS["accent_hover"] if primary
            else COLORS["button_hover"]
        ),
        activeforeground=COLORS["text"],
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        bd=0,
        cursor="hand2",
        padx=12,
        pady=8,
        **kwargs
    )

    return button


def make_panel(
    parent,
    bg=None,
    border=True,
    **kwargs
):
    """Create a consistently styled panel."""

    panel = tk.Frame(
        parent,
        bg=bg or COLORS["panel"],
        highlightthickness=1 if border else 0,
        highlightbackground=COLORS["border"],
        highlightcolor=COLORS["accent"],
        **kwargs
    )

    return panel
