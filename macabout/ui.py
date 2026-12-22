from __future__ import annotations

import platform
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from typing import NamedTuple

from . import __version__


class _Palette(NamedTuple):
    bg: str
    fg: str
    subtle: str
    ver: str


_LIGHT = _Palette(bg="#ECECEC", fg="#1A1A1A", subtle="#4D4D4D", ver="#AAAAAA")
_DARK  = _Palette(bg="#242424", fg="#F2F2F2", subtle="#AAAAAA", ver="#666666")


def _gtk_setting(text: str, key: str) -> str | None:
    """A key's value in the [Settings] group of a GTK settings.ini, a GLib key file: '#'
    comments, key=value lines, group and key names case-sensitive, the last of a repeated key
    winning. Unlike configparser, never raises on a file GTK itself accepts."""
    in_settings = False
    value = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            in_settings = line == "[Settings]"
        elif in_settings and "=" in line:
            k, v = line.split("=", 1)
            if k.rstrip() == key:
                value = v.lstrip()
    return value


def detect_dark_mode() -> bool:
    import subprocess, os
    if platform.system() == "Linux":
        home = Path.home()

        def _run(cmd: list[str]) -> str:
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
                return r.stdout if r.returncode == 0 else ""
            except Exception:
                return ""

        # 1. gsettings (GNOME)
        if "dark" in _run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"]).lower():
            return True
        if "dark" in _run(["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"]).lower():
            return True

        # 2. GTK_THEME env var (KDE, Xfce, etc.)
        if "dark" in os.environ.get("GTK_THEME", "").lower():
            return True

        # 3. GTK settings files
        for settings_path in (
            home / ".config" / "gtk-4.0" / "settings.ini",
            home / ".config" / "gtk-3.0" / "settings.ini",
        ):
            try:
                text = settings_path.read_text(errors="replace")
            except OSError:
                continue
            if _gtk_setting(text, "gtk-application-prefer-dark-theme") in ("1", "true"):
                return True

        # 4. dconf direct read (via CLI)
        if "dark" in _run(["dconf", "read", "/org/gnome/desktop/interface/color-scheme"]).lower():
            return True

        # 5. dconf binary database, for when the dconf CLI is missing
        dconf_db = home / ".config" / "dconf" / "user"
        if dconf_db.exists():
            try:
                if b"prefer-dark" in dconf_db.read_bytes():
                    return True
            except Exception:
                pass

        # 6. xdg-desktop-portal (DE-agnostic, Wayland + X11)
        out = _run(["gdbus", "call", "--session",
                    "--dest", "org.freedesktop.portal.Desktop",
                    "--object-path", "/org/freedesktop/portal/desktop",
                    "--method", "org.freedesktop.portal.Settings.ReadOne",
                    "org.freedesktop.appearance", "color-scheme"])
        # Returns "(<uint32 1>,)" for dark, "(<uint32 0>,)" for light/no-pref
        if "<uint32 1>" in out:
            return True

    elif platform.system() == "Darwin":
        try:
            r = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True, text=True, timeout=2,
            )
            if r.returncode == 0 and "dark" in r.stdout.lower():
                return True
        except Exception:
            pass
    return False

ICON_SIZE = 180
LEFT_W = 240

FONT_CANDIDATES = (
    "SF Pro Text",
    "SF Pro Display",
    ".AppleSystemUIFont",
    "Helvetica Neue",
    "Inter",
    "Segoe UI",
    "Ubuntu",
    "DejaVu Sans",
)

# Brand colors for the canvas fallback icon
_BRAND_COLORS: dict[str, str] = {
    "zorin":      "#15A6F0",
    "ubuntu":     "#E95420",
    "debian":     "#A80030",
    "fedora":     "#294172",
    "linuxmint":  "#87C04D",
    "pop":        "#48B9C7",
    "elementary": "#64BAFF",
    "arch":       "#1793D1",
    "manjaro":    "#35BF5C",
    "opensuse":   "#73BA25",
    "kali":       "#268BEE",
    "raspbian":   "#C51A4A",
    "centos":     "#932279",
    "rhel":       "#EE0000",
    "macos":      "#9966CC",
    "linux":      "#F6C519",
}


# macabout's own icon, for the title bar and taskbar. PNGs rendered from
# macabout.svg beside them, because Tk 8.6 can't read SVG:
#   rsvg-convert -w 48 -h 48 macabout.svg -o macabout-48.png
_APP_ICON_DIR = Path(__file__).parent / "data" / "app-icon"
_APP_ICON_SIZES = (128, 48, 32, 16)


def _set_window_icon(root: tk.Tk) -> None:
    try:
        root._icons = [  # kept on root to prevent GC
            tk.PhotoImage(master=root, file=str(_APP_ICON_DIR / f"macabout-{size}.png"))
            for size in _APP_ICON_SIZES
        ]
        root.iconphoto(True, *root._icons)
    except tk.TclError:
        pass  # the window manager's default icon will do


def _pick_font(root: tk.Tk) -> str:
    available = set(tkfont.families(root))
    for name in FONT_CANDIDATES:
        if name in available:
            return name
    return tkfont.nametofont("TkDefaultFont").actual("family")


def _brand_color(distro_id: str) -> str:
    return _BRAND_COLORS.get(distro_id.lower(), "#607080")


def _find_system_icon(distro_id: str, logo_id: str = "") -> str | None:
    if platform.system() != "Linux":
        return None
    # logo_id from LOGO= in /etc/os-release is the most authoritative name
    candidates = [c for c in [
        logo_id,
        "distributor-logo",
        f"distributor-logo-{distro_id}",
        f"{distro_id}-logo",
        distro_id,
    ] if c]
    dirs = [
        "/usr/share/icons/hicolor/256x256/apps",
        "/usr/share/icons/hicolor/128x128/apps",
        "/usr/share/icons/hicolor/96x96/apps",
        "/usr/share/icons/hicolor/64x64/apps",
        "/usr/share/icons/hicolor/48x48/apps",
        "/usr/share/icons/hicolor/scalable/apps",
        "/usr/share/pixmaps",
        # Some distros drop their logo loose in the icon root rather than in a
        # theme directory — CachyOS ships /usr/share/icons/cachyos.svg. Last so
        # that properly themed icons still win.
        "/usr/share/icons",
    ]
    for name in candidates:
        for d in dirs:
            for ext in ("png", "svg", "xpm"):
                p = Path(f"{d}/{name}.{ext}")
                if p.exists():
                    return str(p)
    return None


def _find_bundled_icon(distro_id: str) -> str | None:
    icons_dir = Path(__file__).parent / "data" / "icons"
    p = icons_dir / f"{distro_id}.png"
    return str(p) if p.exists() else None


def _svg_to_photoimage(path: str, size: int) -> tk.PhotoImage | None:
    import shutil, tempfile
    try:
        from PIL import Image, ImageTk
    except ImportError:
        Image = ImageTk = None
    # With Pillow we render at 2x and downsample for a crisper result. Without
    # it, render at the exact size instead — Tk 8.6 reads PNG natively, so an
    # SVG logo still works on a system with no Pillow installed.
    render_size = size * 2 if Image else size
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp.close()
    try:
        for cmd in (
            ["rsvg-convert", "-w", str(render_size), "-h", str(render_size), path, "-o", tmp.name],
            ["convert", "-background", "none", "-resize", f"{render_size}x{render_size}", path, tmp.name],
            ["inkscape", "--export-type=png", f"--export-filename={tmp.name}",
             f"--export-width={render_size}", f"--export-height={render_size}", path],
        ):
            if not shutil.which(cmd[0]):
                continue
            import subprocess
            r = subprocess.run(cmd, capture_output=True, timeout=5)
            if r.returncode != 0:
                continue
            if Image:
                img = Image.open(tmp.name).convert("RGBA").resize((size, size), Image.LANCZOS)
                return ImageTk.PhotoImage(img)
            # PhotoImage reads the file eagerly, so the temp file can go away.
            return tk.PhotoImage(file=tmp.name)
    except Exception:
        pass
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return None


def _make_icon_widget(
    parent: tk.Widget,
    distro_id: str,
    distro_name: str,
    logo_id: str = "",
    bg_color: str = _LIGHT.bg,
) -> tk.Widget:
    size = ICON_SIZE
    path = _find_bundled_icon(distro_id) or _find_system_icon(distro_id, logo_id)

    if path and path.endswith(".svg"):
        photo = _svg_to_photoimage(path, size)
        if photo:
            lbl = tk.Label(parent, image=photo, bg=bg_color, bd=0)
            lbl._photo = photo
            return lbl
        path = None  # SVG conversion failed — fall through to canvas

    if path:
        # Try PIL first — clean resize at any ratio
        try:
            from PIL import Image, ImageTk
            img = Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            lbl = tk.Label(parent, image=photo, bg=bg_color, bd=0)
            lbl._photo = photo  # prevent GC
            return lbl
        except Exception:
            pass
        # PIL unavailable — native PhotoImage (PNG only, integer subsample)
        if path.endswith(".png"):
            try:
                photo = tk.PhotoImage(file=path)
                w, h = photo.width(), photo.height()
                if max(w, h) > size:
                    factor = max(w, h) // size + 1
                    photo = photo.subsample(factor, factor)
                lbl = tk.Label(parent, image=photo, bg=bg_color, bd=0)
                lbl._photo = photo
                return lbl
            except Exception:
                pass

    # Canvas fallback: brand-colored circle with distro initial
    color = _brand_color(distro_id)
    c = tk.Canvas(parent, width=size, height=size, bg=bg_color, bd=0, highlightthickness=0)
    pad = size // 18
    c.create_oval(pad, pad, size - pad, size - pad, fill=color, outline="")
    if distro_name:
        c.create_text(
            size // 2, size // 2,
            text=distro_name[0].upper(),
            font=("Helvetica", size // 3, "bold"),
            fill="white",
        )
    return c


# Single definition of the spec rows — used by both the grid and the copy text.
# Each entry is (display_label, display_dict_key).
_SPEC_ROWS: tuple[tuple[str, str], ...] = (
    ("Processor",     "processor"),
    ("Memory",        "memory"),
    ("Graphics",      "graphics"),
)

# On Apple Silicon macOS names the chip, which is the processor and the
# graphics both, so it shows "Chip" and no "Graphics" row.
_APPLE_SILICON_ROWS: tuple[tuple[str, str], ...] = (
    ("Chip",          "processor"),
    ("Memory",        "memory"),
)


# Space below the spec rows, for the copy button and the version label. The
# two-row Apple Silicon layout would otherwise look bottom-heavy, so it gets
# less; the copy button moves down with it, staying clear of the version label.
_BOTTOM_BAND = 82
_BOTTOM_BAND_SHORT = 60
# The copy button's bottom edge sits this far below the rows (it's 26 px tall,
# so its top is 12 px below them), whatever the band's height.
_COPY_BTN_LIFT = 38
# The version label's bottom edge, above the window's.
_VERSION_MARGIN = 6


def _bottom_band(row_count: int, version_h: int) -> int:
    """version_h is the version label's height: text grows with the display's DPI and these
    pixel sizes don't, so on a HiDPI screen the band grows to keep the button off the label."""
    band = _BOTTOM_BAND if row_count > 2 else _BOTTOM_BAND_SHORT
    return max(band, _COPY_BTN_LIFT + version_h + _VERSION_MARGIN)


def _spec_rows(display: dict) -> list[tuple[str, str]]:
    """(label, value) for each spec row, laid out as macOS would for this machine."""
    spec = _APPLE_SILICON_ROWS if display.get("apple_silicon") else _SPEC_ROWS
    return [(label, display[key]) for label, key in spec]


def _version_text(display: dict) -> str:
    return f"Version {display['os_version']}" if display["os_version"] else ""


def _build_copy_text(display: dict) -> str:
    header = [display["os_name"]]
    if display["os_version"]:
        header.append(_version_text(display))
    if display.get("model"):
        header.append(display["model"])
    rows = _spec_rows(display)
    label_w = max(len(lbl) for lbl, _ in rows)
    body = [f"{lbl.rjust(label_w)}  {val}" for lbl, val in rows]
    return "\n".join(header + [""] + body)


def show_dialog(display: dict, dark: bool) -> None:
    palette = _DARK if dark else _LIGHT
    BG_COLOR = palette.bg
    FG_COLOR = palette.fg
    SUBTLE_FG = palette.subtle
    ver_color = palette.ver

    # The class name matches StartupWMClass in macabout.desktop, which is how the
    # desktop ties the window to its menu entry.
    root = tk.Tk(className="Macabout")
    root.title("About This Computer")
    _set_window_icon(root)
    root.configure(bg=BG_COLOR)
    root.resizable(False, False)

    family = _pick_font(root)

    rows = _spec_rows(display)

    version_lbl = tk.Label(
        root,
        text=f"macabout v{__version__}",
        font=(family, 8),
        bg=BG_COLOR,
        fg=ver_color,
    )
    version_lbl.place(relx=1.0, rely=1.0, anchor="se", x=-8, y=-_VERSION_MARGIN)
    band = _bottom_band(len(rows), version_lbl.winfo_reqheight())

    main = tk.Frame(root, bg=BG_COLOR)
    main.pack(fill="both", expand=True, padx=16, pady=(16, band))

    # Left column — fixed width, icon centered
    left = tk.Frame(main, bg=BG_COLOR, width=LEFT_W)
    left.pack(side="left", fill="y")
    left.pack_propagate(False)

    icon_w = _make_icon_widget(left, display["distro_id"], display["os_name"], display.get("logo_id", ""), BG_COLOR)
    icon_w.place(relx=0.5, rely=0.5, anchor="center")

    # Right column — title, version, spec rows
    right = tk.Frame(main, bg=BG_COLOR)
    right.pack(side="left", fill="both", expand=True, padx=(0, 72))

    tk.Label(
        right,
        text=display["os_name"],
        font=(family, 24, "bold"),
        bg=BG_COLOR,
        fg=FG_COLOR,
        anchor="w",
        justify="left",
    ).pack(anchor="w", pady=(20, 4))

    tk.Label(
        right,
        text=_version_text(display),
        font=(family, 12),
        bg=BG_COLOR,
        fg=SUBTLE_FG,
        anchor="w",
    ).pack(anchor="w", pady=(0, 2))

    if display.get("model"):
        tk.Label(
            right,
            text=display["model"],
            font=(family, 12),
            bg=BG_COLOR,
            fg=FG_COLOR,
            anchor="w",
        ).pack(anchor="w", pady=(0, 14))

    grid = tk.Frame(right, bg=BG_COLOR)
    grid.pack(anchor="w", pady=(8, 0))

    for i, (label, value) in enumerate(rows):
        tk.Label(
            grid,
            text=label,
            font=(family, 11),
            bg=BG_COLOR,
            fg=SUBTLE_FG,
            anchor="e",
        ).grid(row=i, column=0, sticky="e", padx=(0, 12), pady=4)
        tk.Label(
            grid,
            text=value,
            font=(family, 11),
            bg=BG_COLOR,
            fg=FG_COLOR,
            anchor="w",
            wraplength=520,
            justify="left",
        ).grid(row=i, column=1, sticky="w", pady=4)

    copy_text = _build_copy_text(display)
    btn_size = 26
    copy_btn = tk.Canvas(
        root, width=btn_size, height=btn_size,
        bg=BG_COLOR, bd=0, highlightthickness=0, cursor="hand2",
    )
    back = copy_btn.create_rectangle(8, 4, 21, 17, outline=SUBTLE_FG, width=2)
    front = copy_btn.create_rectangle(4, 8, 17, 21, outline=SUBTLE_FG, fill=BG_COLOR, width=2)

    tooltip = {"win": None, "label": None, "copied_job": None}

    def _position_tooltip():
        tw = tooltip["win"]
        tw.update_idletasks()
        w = tooltip["label"].winfo_reqwidth()
        h = tooltip["label"].winfo_reqheight()
        x = copy_btn.winfo_rootx() + (btn_size - w) // 2
        y = copy_btn.winfo_rooty() - h - 4
        tw.wm_geometry(f"{w}x{h}+{x}+{y}")

    def _set_tooltip(text):
        if tooltip["win"] is None:
            tw = tk.Toplevel(root)
            tw.wm_overrideredirect(True)
            lbl = tk.Label(
                tw, text=text,
                font=(family, 9), bg=FG_COLOR, fg=BG_COLOR,
                padx=6, pady=2, bd=0,
            )
            lbl.pack()
            tooltip["win"] = tw
            tooltip["label"] = lbl
        else:
            tooltip["label"].config(text=text)
        _position_tooltip()

    def _hide_tooltip():
        if tooltip["win"]:
            tooltip["win"].destroy()
            tooltip["win"] = None
            tooltip["label"] = None

    def _end_copied():
        tooltip["copied_job"] = None
        px, py = root.winfo_pointerxy()
        bx, by = copy_btn.winfo_rootx(), copy_btn.winfo_rooty()
        if bx <= px <= bx + btn_size and by <= py <= by + btn_size:
            _set_tooltip("Copy to clipboard")
        else:
            _hide_tooltip()

    def _do_copy(_e=None):
        root.clipboard_clear()
        root.clipboard_append(copy_text)
        root.update()
        _set_tooltip("Copied!")
        if tooltip["copied_job"] is not None:
            root.after_cancel(tooltip["copied_job"])
        tooltip["copied_job"] = root.after(1500, _end_copied)

    def _on_enter(_e=None):
        copy_btn.itemconfig(back, outline=FG_COLOR)
        copy_btn.itemconfig(front, outline=FG_COLOR)
        if tooltip["copied_job"] is not None:
            return
        _set_tooltip("Copy to clipboard")

    def _on_leave(_e=None):
        copy_btn.itemconfig(back, outline=SUBTLE_FG)
        copy_btn.itemconfig(front, outline=SUBTLE_FG)
        if tooltip["copied_job"] is not None:
            return
        _hide_tooltip()

    copy_btn.bind("<Button-1>", _do_copy)
    copy_btn.bind("<Enter>", _on_enter)
    copy_btn.bind("<Leave>", _on_leave)
    copy_btn.place(relx=1.0, rely=1.0, anchor="se", x=-12, y=-(band - _COPY_BTN_LIFT))

    root.update_idletasks()
    w = root.winfo_reqwidth()
    h = root.winfo_reqheight()
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"+{x}+{y}")

    root.mainloop()
