#!/usr/bin/env python3
"""
AETHER-CORE :: Module 03 - CPU Governor, Turbo Boost & Intel RAPL Power Engine
Directly manages CPU frequency scaling, EPP bias, and PL1/PL2 power limits.
"""

import os
import glob
import subprocess
from typing import Dict, Tuple


class CPUGovernorEngine:
    RAPL_PL1_LIMIT = "/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"
    RAPL_PL1_WINDOW = "/sys/class/powercap/intel-rapl:0/constraint_0_time_window_us"
    RAPL_PL2_LIMIT = "/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw"
    NO_TURBO_PATH = "/sys/devices/system/cpu/intel_pstate/no_turbo"
    HWP_BOOST_PATH = "/sys/devices/system/cpu/intel_pstate/hwp_dynamic_boost"

    PROFILES: Dict[str, Dict] = {
        "godmode": {
            "governor": "performance",
            "epp": "performance",
            "turbo": True,
            "pl1_watts": 28,
            "pl2_watts": 40,
            "split_lock_mitigate": 0,
            "nmi_watchdog": 0,
        },
        "gaming": {
            "governor": "performance",
            "epp": "balance_performance",
            "turbo": True,
            "pl1_watts": 25,
            "pl2_watts": 35,
            "split_lock_mitigate": 0,
            "nmi_watchdog": 0,
        },
        "balanced": {
            "governor": "powersave",
            "epp": "balance_performance",
            "turbo": True,
            "pl1_watts": 15,
            "pl2_watts": 28,
            "split_lock_mitigate": 1,
            "nmi_watchdog": 0,
        },
        "stealth": {
            "governor": "powersave",
            "epp": "power",
            "turbo": False,
            "pl1_watts": 10,
            "pl2_watts": 15,
            "split_lock_mitigate": 1,
            "nmi_watchdog": 0,
        },
    }

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    @staticmethod
    def _write_sysfs(path: str, value: str) -> bool:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(value)
            return True
        except OSError:
            return False

    def load_kernel_modules(self) -> None:
        for mod in ("msr", "intel_rapl_common", "intel_rapl_msr"):
            subprocess.run(["modprobe", mod], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def unlock_rapl_limits(self, pl1_watts: int, pl2_watts: int) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to modify RAPL power limits."

        self.load_kernel_modules()
        pl1_uw = str(pl1_watts * 1_000_000)
        pl2_uw = str(pl2_watts * 1_000_000)

        ok1 = self._write_sysfs(self.RAPL_PL1_LIMIT, pl1_uw)
        self._write_sysfs(self.RAPL_PL1_WINDOW, "28000000")
        ok2 = self._write_sysfs(self.RAPL_PL2_LIMIT, pl2_uw)

        if ok1 or ok2:
            return True, f"RAPL Power Limits set: PL1={pl1_watts}W, PL2={pl2_watts}W."
        return False, "RAPL sysfs interface locked by BIOS or unavailable."

    def apply_cpu_profile(self, profile_name: str = "godmode") -> Tuple[bool, str]:
        if profile_name not in self.PROFILES:
            return False, f"Unknown CPU profile: {profile_name}"
        if not self._is_root():
            return False, "Root privileges required to tune CPU governor."

        cfg = self.PROFILES[profile_name]

        for gov_path in glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor"):
            self._write_sysfs(gov_path, cfg["governor"])

        for epp_path in glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference"):
            self._write_sysfs(epp_path, cfg["epp"])

        no_turbo_val = "0" if cfg["turbo"] else "1"
        self._write_sysfs(self.NO_TURBO_PATH, no_turbo_val)
        self._write_sysfs(self.HWP_BOOST_PATH, "1" if cfg["turbo"] else "0")

        self._write_sysfs("/proc/sys/kernel/split_lock_mitigate", str(cfg["split_lock_mitigate"]))
        self._write_sysfs("/proc/sys/kernel/nmi_watchdog", str(cfg["nmi_watchdog"]))

        _, rapl_msg = self.unlock_rapl_limits(cfg["pl1_watts"], cfg["pl2_watts"])
        return True, f"CPU Profile '{profile_name}' active ({cfg['governor']}, Turbo={cfg['turbo']}) | {rapl_msg}"


if __name__ == "__main__":
    cpu_engine = CPUGovernorEngine()
    if os.geteuid() != 0:
        print("[INFO] Run with sudo to apply CPU profile. Available:", list(cpu_engine.PROFILES.keys()))
    else:
        print(cpu_engine.apply_cpu_profile("godmode"))
