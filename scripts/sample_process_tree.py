"""Windows verification-only process-tree RSS sampler; Linux uses cgroup v2."""
import ctypes
from ctypes import wintypes as W
import time
import json


def sample_windows_tree(root_pid, stop, phase_file=None):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)

    class Entry(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("usage", W.DWORD), ("pid", W.DWORD), ("heap", ctypes.c_size_t),
                    ("module", W.DWORD), ("threads", W.DWORD), ("parent", W.DWORD), ("priority", W.LONG), ("flags", W.DWORD), ("exe", W.WCHAR * 260)]

    class Memory(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("faults", W.DWORD), ("peak", ctypes.c_size_t), ("rss", ctypes.c_size_t),
                    ("qp", ctypes.c_size_t), ("q", ctypes.c_size_t), ("np", ctypes.c_size_t), ("n", ctypes.c_size_t),
                    ("page", ctypes.c_size_t), ("peakpage", ctypes.c_size_t), ("private", ctypes.c_size_t)]

    kernel.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = W.HANDLE
    kernel.Process32FirstW.argtypes = [W.HANDLE, ctypes.POINTER(Entry)]
    kernel.Process32NextW.argtypes = kernel.Process32FirstW.argtypes
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = W.HANDLE
    kernel.CloseHandle.argtypes = [W.HANDLE]
    kernel.GetProcessTimes.argtypes = [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4
    psapi.GetProcessMemoryInfo.argtypes = [W.HANDLE, ctypes.POINTER(Memory), W.DWORD]

    def memory(pid):
        handle = kernel.OpenProcess(0x410, False, pid)
        if not handle:
            return None
        try:
            counters = Memory()
            counters.size = ctypes.sizeof(counters)
            times = [W.FILETIME() for _ in range(4)]
            if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.size):
                return None
            if not kernel.GetProcessTimes(handle, *[ctypes.byref(value) for value in times]):
                return None
            return counters, (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            kernel.CloseHandle(handle)

    root = memory(root_pid)
    assert root is not None, "Owned service process must still exist"
    born = root[1]
    report = {"platform": "Windows; not Linux cgroup memory", "peak_tree_rss_bytes": 0, "peak_private_bytes": 0, "samples": 0, "phase_peaks": {}}
    while not stop.is_set():
        handle = kernel.CreateToolhelp32Snapshot(2, 0)
        entry = Entry()
        entry.size = ctypes.sizeof(entry)
        processes = {}
        try:
            more = kernel.Process32FirstW(handle, ctypes.byref(entry))
            while more:
                processes[entry.pid] = (entry.parent, entry.exe)
                more = kernel.Process32NextW(handle, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(handle)
        family = {root_pid}
        for _ in range(10):
            children = {pid for pid, (parent, _) in processes.items() if parent in family}
            if children <= family:
                break
            family |= children
        rows = []
        for pid in family:
            value = memory(pid)
            if value and value[1] >= born:  # Exclude stale descendants after PID reuse.
                counters, _ = value
                rows.append({"pid": pid, "name": processes.get(pid, (0, "unknown"))[1], "rss": counters.rss, "private": counters.private})
        rss, private = sum(row["rss"] for row in rows), sum(row["private"] for row in rows)
        phase = "startup"
        if phase_file is not None:
            try:
                phase = json.loads(phase_file.read_text())["phase"]
            except (OSError, ValueError, KeyError):
                pass
        report["phase_peaks"][phase] = max(report["phase_peaks"].get(phase, 0), rss)
        if rss > report["peak_tree_rss_bytes"]:
            report.update(peak_tree_rss_bytes=rss, peak_processes=rows, peak_phase=phase)
        report["peak_private_bytes"] = max(report["peak_private_bytes"], private)
        report["samples"] += 1
        stop.wait(.02)
    return report
