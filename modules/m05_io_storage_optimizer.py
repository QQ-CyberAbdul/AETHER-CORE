#!/usr/bin/env python3
"""
AETHER-CORE :: Module 05 - NVMe/SSD I/O Scheduler & Deep Storage Cleaner
Tunes block device queues for zero-wait game asset streaming and reclaims disk space.
"""

import os
import glob
import shutil
import subprocess
from typing import List, Tuple


class StorageOptimizer:
    UDEV_RULE_PATH = "/etc/udev/rules.d/60-aether-ioschedulers.rules"

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    @staticmethod
    def _write_sysfs(path: str, val: str) -> bool:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(val)
            return True
        except OSError:
            return False

    def tune_block_devices(self, read_ahead_kb: int = 512) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to tune block device queues."

        tuned: List[str] = []
        for blk in sorted(glob.glob("/sys/block/nvme*")) + sorted(glob.glob("/sys/block/sd*")):
            name = os.path.basename(blk)
            sched_path = os.path.join(blk, "queue/scheduler")
            ra_path = os.path.join(blk, "queue/read_ahead_kb")
            rq_path = os.path.join(blk, "queue/rq_affinity")

            target_sched = "none" if name.startswith("nvme") else "mq-deadline"
            ok1 = self._write_sysfs(sched_path, target_sched)
            ok2 = self._write_sysfs(ra_path, str(read_ahead_kb))
            self._write_sysfs(rq_path, "2")

            if ok1 or ok2:
                tuned.append(f"{name}[{target_sched}, RA={read_ahead_kb}KB]")

        if tuned:
            return True, "Storage queues tuned: " + ", ".join(tuned)
        return False, "No tunable block devices found."

    def persist_udev_rules(self, read_ahead_kb: int = 512) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to write udev rules."

        rules = (
            f'ACTION=="add|change", KERNEL=="nvme[0-9]n[0-9]", ATTR{{queue/scheduler}}="none", '
            f'ATTR{{queue/read_ahead_kb}}="{read_ahead_kb}", ATTR{{queue/rq_affinity}}="2"\n'
            f'ACTION=="add|change", KERNEL=="sd[a-z]", ATTR{{queue/rotational}}=="0", '
            f'ATTR{{queue/scheduler}}="mq-deadline", ATTR{{queue/read_ahead_kb}}="{read_ahead_kb}"\n'
        )
        try:
            with open(self.UDEV_RULE_PATH, "w", encoding="utf-8") as f:
                f.write(rules)
            subprocess.run(["udevadm", "control", "--reload-rules"], check=False)
            return True, f"Persistent I/O udev rules saved to {self.UDEV_RULE_PATH}."
        except OSError as exc:
            return False, f"Failed to write udev rules: {exc}"

    def deep_clean_system(self) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required for system-wide deep clean."

        before_root = shutil.disk_usage("/").free
        before_home = shutil.disk_usage("/home").free if os.path.exists("/home") else before_root

        subprocess.run(["pacman", "-Sc", "--noconfirm"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["journalctl", "--vacuum-size=30M"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        for temp_dir in ("/tmp", "/var/tmp"):
            if os.path.isdir(temp_dir):
                for entry in os.listdir(temp_dir):
                    full_p = os.path.join(temp_dir, entry)
                    try:
                        if os.path.isdir(full_p) and not os.path.islink(full_p):
                            shutil.rmtree(full_p, ignore_errors=True)
                        else:
                            os.unlink(full_p)
                    except OSError:
                        pass

        after_root = shutil.disk_usage("/").free
        after_home = shutil.disk_usage("/home").free if os.path.exists("/home") else after_root

        freed_mb = max(0.0, ((after_root - before_root) + (after_home - before_home)) / (1024 * 1024))
        return True, f"Deep storage purge complete. Reclaimed ~{freed_mb:.1f} MB."


if __name__ == "__main__":
    opt = StorageOptimizer()
    if os.geteuid() != 0:
        print("[INFO] Run with sudo to tune storage queues and clean system.")
    else:
        print(opt.tune_block_devices(512))
        print(opt.persist_udev_rules(512))
        print(opt.deep_clean_system())
