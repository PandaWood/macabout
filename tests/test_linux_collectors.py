"""Tests for macabout.linux_collectors — parser functions only, no subprocess calls."""
from __future__ import annotations

import textwrap

from macabout.linux_collectors import (
    _apple_model,
    _parse_apple_chip,
    _parse_lscpu_model,
    _parse_lspci_vga,
    _parse_meminfo_total_mb,
    _parse_os_release,
    _parse_udev_memory,
)


# ---------------------------------------------------------------------------
# _parse_os_release
# ---------------------------------------------------------------------------

class TestParseOsRelease:
    def test_basic_ubuntu(self):
        content = textwrap.dedent("""\
            NAME="Ubuntu"
            VERSION="22.04.3 LTS (Jammy Jellyfish)"
            ID=ubuntu
            VERSION_ID="22.04"
            LOGO=ubuntu-logo
        """)
        result = _parse_os_release(content)
        assert result["NAME"] == "Ubuntu"
        assert result["ID"] == "ubuntu"
        assert result["LOGO"] == "ubuntu-logo"

    def test_comments_and_blank_lines_ignored(self):
        content = "# This is a comment\n\nNAME=Debian\nID=debian\n"
        result = _parse_os_release(content)
        assert result["NAME"] == "Debian"
        assert "#" not in result

    def test_unquoted_value(self):
        result = _parse_os_release("ID=fedora\n")
        assert result["ID"] == "fedora"

    def test_quoted_value_strips_quotes(self):
        result = _parse_os_release('NAME="Zorin OS"\n')
        assert result["NAME"] == "Zorin OS"

    def test_empty_content(self):
        assert _parse_os_release("") == {}

    def test_zorin_full(self):
        content = textwrap.dedent("""\
            NAME="Zorin OS"
            VERSION="17.1"
            ID=zorin
            ID_LIKE=ubuntu
            LOGO=zorin-os-logo
            VERSION_ID="17"
        """)
        result = _parse_os_release(content)
        assert result["NAME"] == "Zorin OS"
        assert result["VERSION"] == "17.1"
        assert result["LOGO"] == "zorin-os-logo"


# ---------------------------------------------------------------------------
# _parse_meminfo_total_mb
# ---------------------------------------------------------------------------

class TestParseMeminfTotalMb:
    def test_8gb(self):
        content = "MemTotal:       8126464 kB\nMemFree:        1234567 kB\n"
        assert _parse_meminfo_total_mb(content) == 7936  # integer division

    def test_16gb(self):
        content = "MemTotal:      16384000 kB\n"
        assert _parse_meminfo_total_mb(content) == 16000

    def test_missing_memtotal(self):
        assert _parse_meminfo_total_mb("MemFree: 123456 kB\n") is None

    def test_empty(self):
        assert _parse_meminfo_total_mb("") is None


# ---------------------------------------------------------------------------
# _parse_udev_memory
# ---------------------------------------------------------------------------

_UDEV_SAMPLE = """\
MEMORY_ARRAY_LOCATION=System Board Or Motherboard
MEMORY_DEVICE_0_PRESENT=0
MEMORY_DEVICE_0_LOCATOR=DIMM_A0
MEMORY_DEVICE_1_SIZE=8589934592
MEMORY_DEVICE_1_TYPE=DDR4
MEMORY_DEVICE_1_SPEED_MTS=2666
MEMORY_DEVICE_1_CONFIGURED_SPEED_MTS=2400
MEMORY_DEVICE_2_SIZE=8589934592
MEMORY_DEVICE_2_TYPE=DDR3
"""


class TestParseUdevMemory:
    def test_first_populated_slot(self):
        result = _parse_udev_memory(_UDEV_SAMPLE)
        assert result["type"] == "DDR4"
        assert result["speed_mhz"] == 2666

    def test_slots_in_numeric_order(self):
        output = (
            "MEMORY_DEVICE_10_SIZE=4294967296\nMEMORY_DEVICE_10_TYPE=DDR5\n"
            "MEMORY_DEVICE_2_SIZE=4294967296\nMEMORY_DEVICE_2_TYPE=LPDDR4\n"
        )
        assert _parse_udev_memory(output)["type"] == "LPDDR4"

    def test_unknown_type_becomes_none(self):
        output = "MEMORY_DEVICE_0_SIZE=4294967296\nMEMORY_DEVICE_0_TYPE=Unknown\n"
        assert _parse_udev_memory(output) == {"type": None, "speed_mhz": None}

    def test_no_memory_table(self):
        # Older systemd, a VM, or an ARM board
        assert _parse_udev_memory("ID_FOR_SEAT=dmi\n") == {"type": None, "speed_mhz": None}
        assert _parse_udev_memory("") == {"type": None, "speed_mhz": None}


# ---------------------------------------------------------------------------
# _parse_lspci_vga
# ---------------------------------------------------------------------------

_LSPCI_NVIDIA = (
    "01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GA106 [GeForce RTX 3060] "
    "[10de:2503] (rev a1)\n"
)

_LSPCI_AMD = (
    "03:00.0 Display controller [0380]: Advanced Micro Devices, Inc. [AMD/ATI] "
    "Navi 10 [Radeon RX 5700 XT] [1002:731f] (rev c1)\n"
)

_LSPCI_INTEL = (
    "00:02.0 VGA compatible controller [0300]: Intel Corporation "
    "UHD Graphics 620 [8086:3ea0] (rev 07)\n"
)

_LSPCI_NO_GPU = (
    "00:1f.2 SATA controller [0106]: Intel Corporation 8 Series SATA Controller 1 [AHCI mode] [8086:9c03]\n"
)


class TestParseLspciVga:
    def test_nvidia_rtx(self):
        result = _parse_lspci_vga(_LSPCI_NVIDIA)
        assert result is not None
        assert result["pci_id"] == "10de:2503"
        assert "GeForce RTX 3060" in result["raw"]  # marketing name kept in raw; format_graphics strips it later

    def test_amd_display_controller(self):
        result = _parse_lspci_vga(_LSPCI_AMD)
        assert result is not None
        assert result["pci_id"] == "1002:731f"

    def test_intel_vga(self):
        result = _parse_lspci_vga(_LSPCI_INTEL)
        assert result is not None
        assert result["pci_id"] == "8086:3ea0"

    def test_non_gpu_line_ignored(self):
        assert _parse_lspci_vga(_LSPCI_NO_GPU) is None

    def test_empty(self):
        assert _parse_lspci_vga("") is None

    def test_3d_controller_matches(self):
        line = (
            "01:00.0 3D controller [0302]: NVIDIA Corporation TU117M [GeForce GTX 1650 Mobile] "
            "[10de:1f9d] (rev a1)\n"
        )
        result = _parse_lspci_vga(line)
        assert result is not None
        assert result["pci_id"] == "10de:1f9d"

    def test_slot(self):
        assert _parse_lspci_vga(_LSPCI_NVIDIA)["slot"] == "01:00.0"
        domain = "0001:00:00.0 VGA compatible controller [0300]: Intel Corporation Device [8086:46a6]\n"
        assert _parse_lspci_vga(domain)["slot"] == "0001:00:00.0"


# ---------------------------------------------------------------------------
# _parse_lscpu_model (ARM, where /proc/cpuinfo has no model name)
# ---------------------------------------------------------------------------

class TestParseLscpuModel:
    def test_raspberry_pi_4(self):
        output = textwrap.dedent("""\
            Architecture:            aarch64
            CPU(s):                  4
            Vendor ID:               ARM
            Model name:              Cortex-A72
            Model:                   3
        """)
        assert _parse_lscpu_model(output) == "ARM Cortex-A72"

    def test_big_little(self):
        output = textwrap.dedent("""\
            Vendor ID:               ARM
              Model name:            Cortex-A55
                Model:               0
              Model name:            Cortex-A76
        """)
        assert _parse_lscpu_model(output) == "ARM Cortex-A55 + Cortex-A76"

    def test_unknown_part(self):
        assert _parse_lscpu_model("Vendor ID: ARM\nModel name: -\n") is None

    def test_empty(self):
        assert _parse_lscpu_model("") is None


# ---------------------------------------------------------------------------
# Apple Silicon (Asahi Linux): chip and model from the device tree
# ---------------------------------------------------------------------------

class TestParseAppleChip:
    def test_m1_macbook_pro(self):
        compatible = ["apple,j293", "apple,t8103", "apple,arm-platform"]
        assert _parse_apple_chip(compatible, "Apple MacBook Pro (13-inch, M1, 2020)") == "Apple M1"

    def test_soc_table_wins_over_model(self):
        # The SoC id is authoritative; the model is only a fallback.
        assert _parse_apple_chip(["apple,j314s", "apple,t6000", "apple,arm-platform"], "") == "Apple M1 Pro"
        assert _parse_apple_chip(["apple,j375d", "apple,t6002", "apple,arm-platform"], None) == "Apple M1 Ultra"
        assert _parse_apple_chip(["apple,j413", "apple,t8112", "apple,arm-platform"], None) == "Apple M2"

    def test_unknown_soc_falls_back_to_model(self):
        compatible = ["apple,j773g", "apple,t8132", "apple,arm-platform"]
        assert _parse_apple_chip(compatible, "Apple Mac mini (M4, 2024)") == "Apple M4"
        assert _parse_apple_chip(compatible, "Apple MacBook Pro (14-inch, M4 Max, 2024)") == "Apple M4 Max"

    def test_unknown_soc_and_no_chip_in_model(self):
        assert _parse_apple_chip(["apple,j999", "apple,t9999"], "Apple Mac Pro (2023)") is None

    def test_not_apple(self):
        compatible = ["raspberrypi,4-model-b", "brcm,bcm2711"]
        assert _parse_apple_chip(compatible, "Raspberry Pi 4 Model B Rev 1.4 (M1)") is None
        assert _parse_apple_chip([], None) is None


class TestAppleModel:
    def test_strips_apple_prefix(self):
        assert _apple_model("Apple MacBook Pro (13-inch, M1, 2020)") == "MacBook Pro (13-inch, M1, 2020)"
        assert _apple_model("Apple Mac Studio (M1 Max, 2022)") == "Mac Studio (M1 Max, 2022)"

    def test_other_boards_untouched(self):
        assert _apple_model("Raspberry Pi 4 Model B Rev 1.4") is None
        assert _apple_model(None) is None
        assert _apple_model("Apple ") is None
