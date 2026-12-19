#!/usr/bin/env python3
"""
AETHER-CORE :: Module 08 - Dynamic Thermal Guardian & Anti-Throttle Controller
Prevents sudden thermal shutdowns and stabilizes frame pacing under sustained load.
"""

import os
import glob
from typing import Optional, Tuple

class ThermalGuardian:
    WARN_TEMP_C = 78.0
    CRITICAL_TEMP_C = 87.0
    SAFE_RESUME_C = 74.0

    RAPL_PL1 = "/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"
    RAPL_PL2 = "/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw"
    NO_TURBO = "/sys/devices/system/cpu/intel_pstate/no_turbo"

    def __init__(self) -> None:
        self.state = "NORMAL"

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    @staticmethod
    def _read_int(path: str) -> Optional[int]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return int(f.read().strip())
        except (OSError, ValueError):
            return None

    @staticmethod
    def _write_str(path: str, val: str) -> bool:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(val)
            return True
        except OSError:
            return False

    def read_package_temp(self) -> Optional[float]:
        best_temp: Optional[float] = None
        for tz in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
            type_path = os.path.join(tz, "type")
            temp_path = os.path.join(tz, "temp")
            try:
                with open(type_path, "r", encoding="utf-8") as f:
                    tz_type = f.read().strip()
            except OSError:
                continue

            raw = self._read_int(temp_path)
            if raw is None:
                continue
            temp_c = round(raw / 1000.0, 1)

            if "x86_pkg_temp" in tz_type:
                return temp_c
            if any(k in tz_type.lower() for k in ("acpitz", "cpu", "soc")):
                best_temp = temp_c

        return best_temp

    def evaluate_and_protect(self, target_pl1_w: int = 28, target_pl2_w: int = 40) -> Tuple[str, Optional[float], str]:
        temp = self.read_package_temp()
        if temp is None:
            return "UNKNOWN", None, "Thermal sensor unavailable."

        if not self._is_root():
            return "READONLY", temp, f"Current Temp: {temp}C (Root required for active thermal control)."

        if temp >= self.CRITICAL_TEMP_C:
            self.state = "CRITICAL"
            self._write_str(self.RAPL_PL1, str(15 * 1_000_000))
            self._write_str(self.RAPL_PL2, str(20 * 1_000_000))
            self._write_str(self.NO_TURBO, "1")
            return "CRITICAL", temp, f"CRITICAL {temp}C! Clamped PL1=15W & paused Turbo to cool down."

        if temp >= self.WARN_TEMP_C:
            self.state = "WARM"
            self._write_str(self.RAPL_PL1, str(20 * 1_000_000))
            self._write_str(self.RAPL_PL2, str(28 * 1_000_000))
            self._write_str(self.NO_TURBO, "0")
            return "WARM", temp, f"WARM {temp}C! Soft-capped PL1=20W to prevent thermal spike."

        if self.state != "NORMAL" and temp > self.SAFE_RESUME_C:
            return self.state, temp, f"Cooling down ({temp}C -> target < {self.SAFE_RESUME_C}C)..."

        self.state = "NORMAL"
        self._write_str(self.RAPL_PL1, str(target_pl1_w * 1_000_000))
        self._write_str(self.RAPL_PL2, str(target_pl2_w * 1_000_000))
        self._write_str(self.NO_TURBO, "0")
        return "NORMAL", temp, f"OPTIMAL {temp}C! Full power unlocked (PL1={target_pl1_w}W)."

if __name__ == "__main__":
    guardian = ThermalGuardian()
    status, current_temp, msg = guardian.evaluate_and_protect()
    print(f"[{status}] {msg}")
