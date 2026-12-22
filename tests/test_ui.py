"""Tests for macabout.ui — the GTK settings reader, copy text and bottom spacing."""
from __future__ import annotations

from macabout.ui import _APP_ICON_DIR, _APP_ICON_SIZES, _COPY_BTN_LIFT, _VERSION_MARGIN, _bottom_band, _build_copy_text, _gtk_setting

KEY = "gtk-application-prefer-dark-theme"


class TestGtkSetting:
    def test_reads_the_settings_group(self):
        ini = f"[Settings]\ngtk-theme-name=Breeze\n{KEY} = 1\n"
        assert _gtk_setting(ini, KEY) == "1"

    def test_other_group_or_no_group(self):
        assert _gtk_setting(f"[Other]\n{KEY}=1\n", KEY) is None
        assert _gtk_setting(f"{KEY}=1\n[Settings]\n", KEY) is None

    def test_repeated_key_last_wins(self):
        assert _gtk_setting(f"[Settings]\n{KEY}=0\n{KEY}=true\n", KEY) == "true"

    def test_names_are_case_sensitive(self):
        assert _gtk_setting(f"[settings]\n{KEY}=1\n", KEY) is None
        assert _gtk_setting("[Settings]\nGtk-Application-Prefer-Dark-Theme=1\n", KEY) is None

    def test_comments_skipped(self):
        assert _gtk_setting(f"[Settings]\n# {KEY}=1\n", KEY) is None


class TestCopyText:
    BASE = {
        "os_name": "Fedora Linux Asahi Remix",
        "os_version": "45",
        "memory": "16 GB",
    }

    def test_intel_layout(self):
        display = {**self.BASE, "model": "MacBookPro9,2", "apple_silicon": False,
                   "processor": "2.5 GHz Dual-Core Intel Core i5", "graphics": "Intel HD Graphics 4000"}
        assert _build_copy_text(display).splitlines()[-3:] == [
            "Processor  2.5 GHz Dual-Core Intel Core i5",
            "   Memory  16 GB",
            " Graphics  Intel HD Graphics 4000",
        ]

    def test_apple_silicon_layout(self):
        # As macOS shows it: "Chip", and no Graphics row.
        display = {**self.BASE, "model": "MacBook Pro (13-inch, M1, 2020)", "apple_silicon": True,
                   "processor": "Apple M1", "graphics": "Apple GPU"}
        assert _build_copy_text(display) == "\n".join([
            "Fedora Linux Asahi Remix",
            "Version 45",
            "MacBook Pro (13-inch, M1, 2020)",
            "",
            "  Chip  Apple M1",
            "Memory  16 GB",
        ])


class TestBottomBand:
    def test_normal_dpi(self):
        assert _bottom_band(row_count=3, version_h=15) == 82
        assert _bottom_band(row_count=2, version_h=15) == 60

    def test_copy_button_clears_the_version_label_on_hidpi(self):
        # 30 px is the label on a 13-inch MacBook Pro's screen (168 dpi).
        for rows in (2, 3):
            for version_h in (30, 45):
                button_bottom = _bottom_band(rows, version_h) - _COPY_BTN_LIFT
                assert button_bottom >= version_h + _VERSION_MARGIN


def test_app_icon_files_ship_with_the_package():
    # The packages install macabout.svg for the menu entry; the window loads the PNGs.
    assert (_APP_ICON_DIR / "macabout.svg").is_file()
    for size in _APP_ICON_SIZES:
        png = (_APP_ICON_DIR / f"macabout-{size}.png").read_bytes()
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        assert int.from_bytes(png[16:20], "big") == size
