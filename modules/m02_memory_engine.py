#!/usr/bin/env python3
"""
AETHER-CORE :: Module 02 - Virtual Memory, ZRAM & HugePages Engine
Manages kernel VM parameters, ZRAM compression, cache purging, and memory compaction.
"""

import os
import subprocess
from typing import Dict, Tuple


class MemoryEngine:
    SYSCTL_PATH = "/etc/sysctl.d/99-aether-memory.conf"
    ZRAM_CONF_PATH = "/etc/systemd/zram-generator.conf"

    PROFILES: Dict[str, Dict[str, int]] = {
        "gaming": {
            "vm.swappiness": 5,
            "vm.vfs_cache_pressure": 30,
            "vm.dirty_ratio": 6,
            "vm.dirty_background_ratio": 3,
            "vm.dirty_writeback_centisecs": 1500,
            "vm.compaction_proactiveness": 0,
            "vm.page-cluster": 0,
            "vm.zone_reclaim_mode": 0,
            "vm.max_map_count": 2147483642,
        },
        "balanced": {
            "vm.swappiness": 15,
            "vm.vfs_cache_pressure": 60,
            "vm.dirty_ratio": 10,
            "vm.dirty_background_ratio": 5,
            "vm.dirty_writeback_centisecs": 500,
            "vm.compaction_proactiveness": 20,
            "vm.page-cluster": 0,
            "vm.zone_reclaim_mode": 0,
            "vm.max_map_count": 2147483642,
        },
        "stealth": {
            "vm.swappiness": 30,
            "vm.vfs_cache_pressure": 100,
            "vm.dirty_ratio": 15,
            "vm.dirty_background_ratio": 5,
            "vm.dirty_writeback_centisecs": 500,
            "vm.compaction_proactiveness": 20,
            "vm.page-cluster": 0,
            "vm.zone_reclaim_mode": 0,
            "vm.max_map_count": 1048576,
        },
    }

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    def configure_zram(self, ratio: float = 0.5, algo: str = "zstd") -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to configure ZRAM."

        ram_kb = 0
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    ram_kb = int(line.split()[1])
                    break

        zram_mb = max(1024, int((ram_kb / 1024.0) * ratio))
        config_content = (
            "[zram0]\n"
            f"zram-size = {zram_mb}\n"
            f"compression-algorithm = {algo}\n"
            "swap-priority = 100\n"
            "fs-type = swap\n"
        )
        try:
            with open(self.ZRAM_CONF_PATH, "w", encoding="utf-8") as f:
                f.write(config_content)
            subprocess.run(["systemctl", "daemon-reload"], check=False)
            subprocess.run(["systemctl", "restart", "systemd-zram-setup@zram0.service"], check=False)
            return True, f"ZRAM configured ({zram_mb} MB with {algo})."
        except OSError as exc:
            return False, f"Failed to write ZRAM config: {exc}"

    def apply_vm_profile(self, profile_name: str = "gaming", persist: bool = True) -> Tuple[bool, str]:
        if profile_name not in self.PROFILES:
            return False, f"Unknown memory profile: {profile_name}"
        if not self._is_root():
            return False, "Root privileges required to tune kernel VM."

        params = self.PROFILES[profile_name]
        lines = [f"# AETHER-CORE Memory Profile: {profile_name}"]

        for key, val in params.items():
            lines.append(f"{key} = {val}")
            proc_path = "/proc/sys/" + key.replace(".", "/")
            try:
                with open(proc_path, "w", encoding="utf-8") as f:
                    f.write(str(val))
            except OSError:
                pass

        if persist:
            try:
                with open(self.SYSCTL_PATH, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
            except OSError as exc:
                return False, f"Applied live, but failed to persist: {exc}"

        return True, f"Memory VM profile '{profile_name}' applied successfully."

    def purge_and_compact(self, hugepages: int = 0) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to purge caches and compact RAM."

        try:
            os.sync()
            with open("/proc/sys/vm/drop_caches", "w", encoding="utf-8") as f:
                f.write("3")
            if os.path.exists("/proc/sys/vm/compact_memory"):
                with open("/proc/sys/vm/compact_memory", "w", encoding="utf-8") as f:
                    f.write("1")
            if os.path.exists("/proc/sys/vm/nr_hugepages"):
                with open("/proc/sys/vm/nr_hugepages", "w", encoding="utf-8") as f:
                    f.write(str(max(0, hugepages)))
            return True, f"Caches dropped, RAM compacted, HugePages={hugepages}."
        except OSError as exc:
            return False, f"Memory purge failed: {exc}"


if __name__ == "__main__":
    engine = MemoryEngine()
    if os.geteuid() != 0:
        print("[INFO] Run with sudo to apply changes. Available profiles:", list(engine.PROFILES.keys()))
    else:
        print(engine.apply_vm_profile("gaming", persist=True))
        print(engine.purge_and_compact(hugepages=256))
