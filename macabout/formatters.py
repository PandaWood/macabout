from __future__ import annotations

import json
import re
from pathlib import Path

from .hwinfo import SystemInfo

_LOOKUP_PATH = Path(__file__).parent / "data" / "gpu_lookup.json"


def _load_gpu_lookup() -> dict:
    try:
        return json.loads(_LOOKUP_PATH.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


_GPU_LOOKUP = _load_gpu_lookup()


def format_processor(raw: str, cores: int | None = None) -> str:
    if not raw:
        return "N/A"
    s = raw.replace("(R)", "").replace("(TM)", "").replace("(tm)", "")

    if re.match(r"Apple\s+M\d", s):
        return s.strip()

    ghz_m = re.search(r"@\s*(\d+(?:\.\d+)?)\s*GHz", s, re.IGNORECASE)
    ghz = f"{round(float(ghz_m.group(1)), 1):g}" if ghz_m else None

    _core_names = {2: "Dual", 4: "Quad"}
    if cores:
        core_str = f"{_core_names.get(cores, str(cores))}-Core "
    else:
        core_str = ""

    core_m = re.search(r"Core\s+(i[3579])", s)
    if core_m:
        family = f"Intel Core {core_m.group(1)}"
    elif "Xeon" in s:
        xeon_m = re.search(r"Xeon\s+([\w-]+)", s)
        suffix = f" {xeon_m.group(1)}" if xeon_m and not xeon_m.group(1).startswith("CPU") else ""
        family = f"Intel Xeon{suffix}"
    elif "Pentium" in s:
        family = "Intel Pentium"
    elif "Celeron" in s:
        family = "Intel Celeron"
    elif "Atom" in s:
        family = "Intel Atom"
    elif "Ryzen" in s:
        rm = re.search(r"Ryzen\s+(\d+)", s)
        family = f"AMD Ryzen {rm.group(1)}" if rm else "AMD Ryzen"
    elif "EPYC" in s:
        family = "AMD EPYC"
    else:
        family = re.sub(r"\s+CPU\s*@.*$", "", s).strip()
        family = re.sub(r"\s+\d+(\.\d+)?\s*GHz$", "", family).strip()

    if ghz:
        return f"{ghz} GHz {core_str}{family}".strip()
    return f"{core_str}{family}".strip()


_STANDARD_GB = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512]


def _snap_gb(total_mb: int) -> int:
    gb = total_mb / 1024
    nearest = min(_STANDARD_GB, key=lambda s: abs(s - gb))
    # Only snap if within 5% of a standard size, otherwise round normally
    return nearest if abs(nearest - gb) / nearest <= 0.05 else round(gb)


def format_memory(total_mb: int, speed_mhz: int | None, type_: str | None) -> str:
    if not total_mb:
        return "N/A"
    gb = _snap_gb(total_mb)
    parts = [f"{gb} GB"]
    if speed_mhz:
        parts.append(f"{speed_mhz} MHz")
    if type_:
        parts.append(type_)
    return " ".join(parts)


def _format_vram(vram_mb: int) -> str:
    # The AMD sysfs fallback reports *usable* VRAM, which sits just under the
    # marketing figure because firmware reserves a slice — an 8 GB card reads
    # as 8176 MB. Snap to the nearest GB when we're within 3% of it, so those
    # land on the round number macOS would show. Genuinely fractional sizes
    # (a 1.5 GB card at 1536 MB) stay in MB.
    gb = round(vram_mb / 1024)
    if gb and abs(vram_mb - gb * 1024) <= 0.03 * gb * 1024:
        return f"{gb} GB"
    return f"{vram_mb} MB"


def format_graphics(gpu_raw: str, pci_id: str | None, vram_mb: int | None = None) -> str:
    if pci_id:
        entry = _GPU_LOOKUP.get(pci_id.lower())
        if entry:
            name = entry["name"]
            vram_mb = entry.get("vram_mb")
            if vram_mb:
                return f"{name} {_format_vram(vram_mb)}"
            return name
    if not gpu_raw:
        return "N/A"
    # lspci names end with a marketing name in [brackets] — prefer that
    bracket_m = re.search(r'\[([^\[\]]+)\]$', gpu_raw.strip())
    if bracket_m:
        name = bracket_m.group(1)
        # Re-add Intel prefix for integrated GPUs (e.g. "UHD Graphics")
        if "Intel" in gpu_raw and not name.startswith("Intel"):
            name = f"Intel {name}"
    else:
        name = re.sub(r"^Mesa\s+", "", gpu_raw)
        # Strip vendor prefixes left by lspci (e.g. "Advanced Micro Devices, Inc. [AMD/ATI] ")
        name = re.sub(r"^[\w\s,\.]+(?:,\s*Inc\.?)?\s*(?:\[[^\]]+\]\s*)?", "", name).strip() or name
        name = re.sub(r"\s*\([^)]*\)\s*", " ", name)
        name = re.sub(r"\s+", " ", name).strip()
    if vram_mb:
        return f"{name} {_format_vram(vram_mb)}"
    return name


def is_apple_silicon(processor: str) -> bool:
    """Whether the formatted processor is an Apple M-series chip ("Apple M1", "Apple M2 Max")."""
    return bool(re.match(r"Apple\s+M\d", processor))


def format_all(info: SystemInfo) -> dict:
    processor = format_processor(info.cpu_raw, info.cpu_cores)
    return {
        "os_name": info.os_name or "Linux",
        "os_version": info.os_version or "",
        "distro_id": info.distro_id,
        "logo_id": info.logo_id,
        "model": info.machine_model or "",
        "processor": processor,
        "memory": format_memory(info.mem_total_mb, info.mem_speed_mhz, info.mem_type),
        "graphics": format_graphics(info.gpu_raw, info.gpu_pci_id, info.gpu_vram_mb),
        "apple_silicon": is_apple_silicon(processor),
    }
