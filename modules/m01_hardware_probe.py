#!/usr/bin/env python3
"""
AETHER-CORE :: Module 01 - Deep Hardware Telemetry & Kernel Probe
Reads raw hardware metrics directly from Linux sysfs and procfs interfaces.
"""

import os
import glob
import time
import json
import platform
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional


@dataclass
class CPUTelemetry:
    model_name: str
    logical_cores: int
    physical_cores: int
    governor: str
    epp_profile: str
    turbo_enabled: bool
    core_frequencies_mhz: List[float]
    avg_frequency_mhz: float
    package_temp_c: Optional[float]
    pl1_watts: Optional[float]
    pl2_watts: Optional[float]
    load_avg_1m: float
    load_avg_5m: float
    load_avg_15m: float


@dataclass
class MemoryTelemetry:
    total_mb: float
    available_mb: float
    used_mb: float
    cached_mb: float
    buffers_mb: float
    swap_total_mb: float
    swap_used_mb: float
    zram_compressed_mb: float
    zram_ratio: float
    hugepages_total: int
    hugepages_free: int


@dataclass
class GPUTelemetry:
    driver: str
    card_path: str
    cur_freq_mhz: Optional[int]
    min_freq_mhz: Optional[int]
    max_freq_mhz: Optional[int]
    boost_freq_mhz: Optional[int]


@dataclass
class StorageTelemetry:
    device: str
    scheduler: str
    read_ahead_kb: int
    rotational: bool


class HardwareProbe:
    def __init__(self) -> None:
        self.kernel_release = platform.release()
        self.architecture = platform.machine()

    @staticmethod
    def _read_sysfs_str(path: str) -> Optional[str]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read().strip()
        except (OSError, IOError):
            return None

    @staticmethod
    def _read_sysfs_int(path: str) -> Optional[int]:
        val = HardwareProbe._read_sysfs_str(path)
        if val is not None:
            try:
                return int(val)
            except ValueError:
                return None
        return None

    def probe_cpu(self) -> CPUTelemetry:
        model_name = "Unknown CPU"
        physical_ids = set()
        core_ids = set()
        logical_cores = 0

        cpuinfo = self._read_sysfs_str("/proc/cpuinfo")
        if cpuinfo:
            curr_phys = "0"
            for line in cpuinfo.splitlines():
                if line.startswith("model name") and model_name == "Unknown CPU":
                    model_name = line.split(":", 1)[1].strip()
                elif line.startswith("processor"):
                    logical_cores += 1
                elif line.startswith("physical id"):
                    curr_phys = line.split(":", 1)[1].strip()
                    physical_ids.add(curr_phys)
                elif line.startswith("core id"):
                    cid = line.split(":", 1)[1].strip()
                    core_ids.add((curr_phys, cid))

        physical_cores = len(core_ids) if core_ids else max(1, logical_cores // 2)

        governor = self._read_sysfs_str("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor") or "unknown"
        epp = self._read_sysfs_str("/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference") or "unknown"

        no_turbo = self._read_sysfs_int("/sys/devices/system/cpu/intel_pstate/no_turbo")
        turbo_enabled = (no_turbo == 0) if no_turbo is not None else True

        freqs: List[float] = []
        for freq_path in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")):
            khz = self._read_sysfs_int(freq_path)
            if khz is not None:
                freqs.append(round(khz / 1000.0, 2))

        avg_freq = round(sum(freqs) / len(freqs), 2) if freqs else 0.0

        temp_c: Optional[float] = None
        for tz_path in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
            tz_type = self._read_sysfs_str(os.path.join(tz_path, "type"))
            if tz_type and ("x86_pkg_temp" in tz_type or "acpitz" in tz_type or "TCPU" in tz_type):
                raw_temp = self._read_sysfs_int(os.path.join(tz_path, "temp"))
                if raw_temp is not None:
                    temp_c = round(raw_temp / 1000.0, 1)
                    if "x86_pkg_temp" in tz_type:
                        break

        pl1_uw = self._read_sysfs_int("/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw")
        pl2_uw = self._read_sysfs_int("/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw")
        pl1_w = round(pl1_uw / 1_000_000.0, 2) if pl1_uw is not None else None
        pl2_w = round(pl2_uw / 1_000_000.0, 2) if pl2_uw is not None else None

        load1, load5, load15 = os.getloadavg()

        return CPUTelemetry(
            model_name=model_name,
            logical_cores=logical_cores,
            physical_cores=physical_cores,
            governor=governor,
            epp_profile=epp,
            turbo_enabled=turbo_enabled,
            core_frequencies_mhz=freqs,
            avg_frequency_mhz=avg_freq,
            package_temp_c=temp_c,
            pl1_watts=pl1_w,
            pl2_watts=pl2_w,
            load_avg_1m=round(load1, 2),
            load_avg_5m=round(load5, 2),
            load_avg_15m=round(load15, 2),
        )

    def probe_memory(self) -> MemoryTelemetry:
        meminfo_raw = self._read_sysfs_str("/proc/meminfo") or ""
        mem_map: Dict[str, int] = {}
        for line in meminfo_raw.splitlines():
            parts = line.split(":")
            if len(parts) == 2:
                key = parts[0].strip()
                val_str = parts[1].strip().split()[0]
                try:
                    mem_map[key] = int(val_str)
                except ValueError:
                    pass

        total_kb = mem_map.get("MemTotal", 0)
        avail_kb = mem_map.get("MemAvailable", 0)
        cached_kb = mem_map.get("Cached", 0)
        buffers_kb = mem_map.get("Buffers", 0)
        swap_tot_kb = mem_map.get("SwapTotal", 0)
        swap_free_kb = mem_map.get("SwapFree", 0)
        hp_total = mem_map.get("HugePages_Total", 0)
        hp_free = mem_map.get("HugePages_Free", 0)

        used_kb = max(0, total_kb - avail_kb)
        swap_used_kb = max(0, swap_tot_kb - swap_free_kb)

        zram_comp_mb = 0.0
        zram_ratio = 0.0
        mm_stat = self._read_sysfs_str("/sys/block/zram0/mm_stat")
        if mm_stat:
            stats = mm_stat.split()
            if len(stats) >= 2:
                orig_bytes = int(stats[0])
                comp_bytes = int(stats[1])
                zram_comp_mb = round(comp_bytes / (1024 * 1024), 2)
                if comp_bytes > 0:
                    zram_ratio = round(orig_bytes / comp_bytes, 2)

        return MemoryTelemetry(
            total_mb=round(total_kb / 1024.0, 1),
            available_mb=round(avail_kb / 1024.0, 1),
            used_mb=round(used_kb / 1024.0, 1),
            cached_mb=round(cached_kb / 1024.0, 1),
            buffers_mb=round(buffers_kb / 1024.0, 1),
            swap_total_mb=round(swap_tot_kb / 1024.0, 1),
            swap_used_mb=round(swap_used_kb / 1024.0, 1),
            zram_compressed_mb=zram_comp_mb,
            zram_ratio=zram_ratio,
            hugepages_total=hp_total,
            hugepages_free=hp_free,
        )

    def probe_gpu(self) -> List[GPUTelemetry]:
        gpus: List[GPUTelemetry] = []
        for card_dir in sorted(glob.glob("/sys/class/drm/card[0-9]")):
            max_f = self._read_sysfs_int(os.path.join(card_dir, "gt_max_freq_mhz"))
            if max_f is not None:
                cur_f = self._read_sysfs_int(os.path.join(card_dir, "gt_cur_freq_mhz"))
                min_f = self._read_sysfs_int(os.path.join(card_dir, "gt_min_freq_mhz"))
                boost_f = self._read_sysfs_int(os.path.join(card_dir, "gt_boost_freq_mhz"))
                gpus.append(
                    GPUTelemetry(
                        driver="i915 / Intel Graphics",
                        card_path=card_dir,
                        cur_freq_mhz=cur_f,
                        min_freq_mhz=min_f,
                        max_freq_mhz=max_f,
                        boost_freq_mhz=boost_f,
                    )
                )
        return gpus

    def probe_storage(self) -> List[StorageTelemetry]:
        devices: List[StorageTelemetry] = []
        for blk_dir in sorted(glob.glob("/sys/block/nvme*")) + sorted(glob.glob("/sys/block/sd*")):
            dev_name = os.path.basename(blk_dir)
            sched_raw = self._read_sysfs_str(os.path.join(blk_dir, "queue/scheduler")) or "none"
            active_sched = sched_raw
            if "[" in sched_raw and "]" in sched_raw:
                active_sched = sched_raw.split("[", 1)[1].split("]", 1)[0]
            ra_kb = self._read_sysfs_int(os.path.join(blk_dir, "queue/read_ahead_kb")) or 0
            rot = (self._read_sysfs_int(os.path.join(blk_dir, "queue/rotational")) or 0) == 1
            devices.append(
                StorageTelemetry(
                    device=dev_name,
                    scheduler=active_sched,
                    read_ahead_kb=ra_kb,
                    rotational=rot,
                )
            )
        return devices

    def full_snapshot(self) -> Dict:
        return {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "kernel": self.kernel_release,
            "arch": self.architecture,
            "cpu": asdict(self.probe_cpu()),
            "memory": asdict(self.probe_memory()),
            "gpu": [asdict(g) for g in self.probe_gpu()],
            "storage": [asdict(s) for s in self.probe_storage()],
        }


if __name__ == "__main__":
    probe = HardwareProbe()
    print(json.dumps(probe.full_snapshot(), indent=2))
