"""Tests for macabout.ui — the GTK settings reader."""
from __future__ import annotations

from macabout.ui import _build_copy_text, _gtk_setting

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
