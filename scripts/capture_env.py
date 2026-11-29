"""Capture host hardware and runtime environment specifications for benchmark provenance."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def _run_cmd(cmd: list[str]) -> str:
    try:
        exe = shutil.which(cmd[0]) or cmd[0]
        res = subprocess.run(
            [exe, *cmd[1:]],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        out = (res.stdout or res.stderr).strip()
        return out.splitlines()[0] if out else "unknown"
    except Exception:
        return "unknown"


def _get_ram_gb() -> float:
    system = platform.system().lower()
    if system == "windows":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / (1024**3), 2)
        except Exception:
            pass
    elif system == "linux":
        try:
            with Path("/proc/meminfo").open(encoding="utf-8") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        return round(kb / (1024**2), 2)
        except Exception:
            pass
    elif system == "darwin":
        out = _run_cmd(["sysctl", "-n", "hw.memsize"])
        try:
            return round(int(out) / (1024**3), 2)
        except ValueError:
            pass
    return 0.0


def _get_cpu_model() -> str:
    if platform.system().lower() == "windows":
        out = _run_cmd(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name)",
            ]
        )
        if out and out != "unknown":
            return out
    return platform.processor() or platform.machine() or "unknown"


def main() -> None:
    out_path = Path("artifacts") / "benchmarks" / "host_env.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_model": _get_cpu_model(),
        "cpu_count": os.cpu_count() or 1,
        "ram_gb": _get_ram_gb(),
        "python_version": sys.version.split()[0],
        "uv_version": _run_cmd(["uv", "--version"]),
        "node_version": _run_cmd(["node", "--version"]),
        "npm_version": _run_cmd(["npm", "--version"]),
        "docker_version": _run_cmd(["docker", "--version"]),
        "docker_compose_version": _run_cmd(["docker", "compose", "version"]),
        "git_version": _run_cmd(["git", "--version"]),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote host environment specs to {out_path}")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
