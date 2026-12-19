#!/usr/bin/env python3
"""
AETHER-CORE :: Module 07 - Real-Time Process & I/O Priority Scheduler
Dynamically elevates gaming/emulator processes and throttles background bloat.
"""

import os
import glob
import subprocess
from typing import Dict, List, Tuple

class ProcessSchedulerEngine:
    HIGH_PRIORITY_TARGETS: List[str] = [
        "wine64-preloader",
        "wine-preloader",
        "wineserver",
        "pcsx2-qt",
        "pcsx2",
        "gamescope",
        "bloodstrike",
        "re8.exe",
        "residentevil8",
        "gtaiv.exe",
        "gta_sa.exe",
        "pes2013.exe",
        "sunshine",
    ]

    BACKGROUND_THROTTLE_TARGETS: List[str] = [
        "baloo_file",
        "baloorunner",
        "tracker-miner",
        "packagekitd",
        "updatedb",
    ]

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    @staticmethod
    def scan_processes() -> Dict[int, str]:
        procs: Dict[int, str] = {}
        for pid_dir in glob.glob("/proc/[0-9]*"):
            try:
                pid = int(os.path.basename(pid_dir))
                with open(os.path.join(pid_dir, "cmdline"), "rb") as f:
                    raw = f.read().replace(b"\x00", b" ").decode("utf-8", errors="ignore").strip()
                if not raw:
                    with open(os.path.join(pid_dir, "comm"), "r", encoding="utf-8", errors="ignore") as f:
                        raw = f.read().strip()
                if raw:
                    procs[pid] = raw
            except (OSError, ValueError):
                continue
        return procs

    def boost_active_games(self, nice_level: int = -18) -> Tuple[int, List[str]]:
        if not self._is_root():
            return 0, []

        procs = self.scan_processes()
        boosted: List[str] = []

        for pid, cmd in procs.items():
            cmd_lower = cmd.lower()
            if any(target in cmd_lower for target in self.HIGH_PRIORITY_TARGETS):
                try:
                    os.setpriority(os.PRIO_PROCESS, pid, nice_level)
                    subprocess.run(
                        ["ionice", "-c", "1", "-n", "0", "-p", str(pid)],
                        check=False,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    short_name = os.path.basename(cmd.split()[0])[:28]
                    boosted.append(f"{short_name}(PID:{pid})")
                except OSError:
                    pass

        return len(boosted), boosted

    def throttle_background_bloat(self) -> int:
        if not self._is_root():
            return 0

        procs = self.scan_processes()
        throttled_count = 0

        for pid, cmd in procs.items():
            cmd_lower = cmd.lower()
            if any(target in cmd_lower for target in self.BACKGROUND_THROTTLE_TARGETS):
                try:
                    os.setpriority(os.PRIO_PROCESS, pid, 15)
                    subprocess.run(
                        ["ionice", "-c", "3", "-p", str(pid)],
                        check=False,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    throttled_count += 1
                except OSError:
                    pass

        return throttled_count

if __name__ == "__main__":
    sched = ProcessSchedulerEngine()
    if os.geteuid() != 0:
        print("[INFO] Run with sudo to boost process priorities.")
    else:
        t_cnt = sched.throttle_background_bloat()
        b_cnt, b_list = sched.boost_active_games(-18)
        print(f"Throttled background processes: {t_cnt}")
        print(f"Boosted active game/stream processes ({b_cnt}): {', '.join(b_list) if b_list else 'None running right now'}")
