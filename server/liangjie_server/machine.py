"""What this PC can run: memory and graphics card, to choose a local AI model that stays quick."""

import ctypes
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Machine:
    ram_gb: float
    gpu: str | None
    vram_gb: float  # 0 when there is no graphics card the AI can use


@dataclass(frozen=True)
class LocalModel:
    tag: str
    label: str
    download: str
    needs: str


# Qwen (from Alibaba) is strong at Chinese. Sizes are Ollama's 4-bit downloads, approximate.
CHOICES = [
    LocalModel("qwen3.5:2b", "Small (quick on any PC)", "about 2 GB", "8 GB memory"),
    LocalModel("qwen3.5:4b", "Medium (better Chinese; best with a 4 GB graphics card)", "about 3.5 GB", "16 GB memory or a 4 GB graphics card"),
    LocalModel("qwen3.5:9b", "Large (needs a graphics card with 10 GB)", "about 6.6 GB", "10 GB graphics memory"),
    LocalModel("qwen3.8:27b", "Largest (needs a graphics card with 24 GB)", "about 18 GB", "24 GB graphics memory"),
]


def recommend(machine: Machine) -> str:
    """The biggest model that still answers in a few seconds.

    Without a graphics card the processor does the work, and a 2B model is the one that keeps
    a conversation flowing on an older 4-core PC; bigger ones take tens of seconds a reply.
    A 4 GB card (such as a GTX 960 4 GB) holds most of a 4B model, so that one is quick enough.
    """
    if machine.vram_gb >= 22:
        return "qwen3.8:27b"
    if machine.vram_gb >= 10:
        return "qwen3.5:9b"
    if machine.vram_gb >= 3.5 and machine.ram_gb >= 12:
        return "qwen3.5:4b"
    return "qwen3.5:2b"


def _run(args: list[str]) -> str:
    flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW: no console flashes
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=8, creationflags=flags).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _ram_gb() -> float:
    if sys.platform == "win32":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
            return status.ullTotalPhys / 1024**3
        return 0.0
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3
    except (ValueError, OSError, AttributeError):
        return 0.0


def _gpu() -> tuple[str | None, float]:
    """NVIDIA cards report their memory through nvidia-smi; Ollama also uses AMD cards, found through Windows."""
    if shutil.which("nvidia-smi"):
        out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]).strip()
        if out:
            name, _, mib = out.splitlines()[0].rpartition(",")
            try:
                return name.strip(), float(mib) / 1024
            except ValueError:
                pass
    if sys.platform == "win32":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_VideoController | Select-Object -First 1 -ExpandProperty Name"]).strip()
        if out:
            # Built-in Intel graphics share main memory and don't speed Ollama up.
            fast = any(brand in out for brand in ("Radeon RX", "Radeon Pro"))
            return out, (8.0 if fast else 0.0)
    return None, 0.0


@lru_cache(maxsize=1)
def detect() -> Machine:
    gpu, vram = _gpu()
    return Machine(ram_gb=round(_ram_gb(), 1), gpu=gpu, vram_gb=round(vram, 1))
