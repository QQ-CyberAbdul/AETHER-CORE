#!/usr/bin/env python3
"""
AETHER-CORE :: Module 09 - Autonomous Background Optimizer Daemon
Automatically detects active games/emulators, engages hardware boost,
monitors thermals, and restores balanced power upon exit.
"""

import os
import sys
import time
import signal
import subprocess
from typing import Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from modules.m02_memory_engine import MemoryEngine
from modules.m03_cpu_governor import CPUGovernorEngine
from modules.m04_gpu_vulkan_tuner import GPUVulkanTuner
from modules.m05_io_storage_optimizer import StorageOptimizer
from modules.m06_network_latency import NetworkLatencyEngine
from modules.m07_process_scheduler import ProcessSchedulerEngine
from modules.m08_thermal_guardian import ThermalGuardian

class AetherDaemon:
    GAME_SIGNATURES = (
        "bloodstrike",
        "re8.exe",
        "residentevil8",
        "gtaiv.exe",
        "gta_sa.exe",
        "pes2013.exe",
        "pcsx2",
        "gamescope",
        "wine64-preloader",
        "wine-preloader",
    )

    def __init__(self, log_path: Optional[str] = None) -> None:
        self.running = True
        self.active_mode = "IDLE"
        self.log_path = log_path or os.path.join(BASE_DIR, "logs", "daemon.log")
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

        self.mem = MemoryEngine()
        self.cpu = CPUGovernorEngine()
        self.gpu = GPUVulkanTuner()
        self.storage = StorageOptimizer()
        self.net = NetworkLatencyEngine()
        self.sched = ProcessSchedulerEngine()
        self.thermal = ThermalGuardian()

    def log(self, msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
        print(line, flush=True)
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass

    def detect_game_running(self) -> Optional[str]:
        procs = self.sched.scan_processes()
        for _, cmd in procs.items():
            cmd_lower = cmd.lower()
            for sig in self.GAME_SIGNATURES:
                if sig in cmd_lower:
                    return sig
        return None

    def engage_gaming_state(self, trigger_name: str) -> None:
        self.log(f"[ENGAGE] Game detected ({trigger_name}) -> Activating GOD-MODE Boost!")
        self.mem.apply_vm_profile("gaming", persist=False)
        self.mem.purge_and_compact(hugepages=256)
        self.cpu.apply_cpu_profile("godmode")
        self.gpu.lock_gpu_clocks("max")
        self.storage.tune_block_devices(512)
        self.net.apply_network_tuning(persist=False)
        self.sched.throttle_background_bloat()
        self.sched.boost_active_games(-18)
        self.active_mode = "GAMING"

    def engage_balanced_state(self) -> None:
        self.log("[RESTORE] No active game -> Switching to Cool & Balanced Mode.")
        self.mem.apply_vm_profile("balanced", persist=False)
        self.cpu.apply_cpu_profile("balanced")
        self.gpu.lock_gpu_clocks("balanced")
        self.active_mode = "BALANCED"

    def handle_signal(self, signum, _frame) -> None:
        self.log(f"[STOP] Received signal {signum}. Restoring balanced profile and exiting...")
        self.running = False

    def run_loop(self, interval_sec: float = 3.0) -> None:
        if os.geteuid() != 0:
            print("[ERROR] AetherDaemon must be run with sudo/root privileges.")
            sys.exit(1)

        signal.signal(signal.SIGINT, self.handle_signal)
        signal.signal(signal.SIGTERM, self.handle_signal)

        self.log("[START] AETHER-CORE Autonomous Daemon initialized.")
        self.engage_balanced_state()

        while self.running:
            detected = self.detect_game_running()
            if detected:
                if self.active_mode != "GAMING":
                    self.engage_gaming_state(detected)
                else:
                    self.sched.boost_active_games(-18)
                t_state, temp_c, t_msg = self.thermal.evaluate_and_protect(28, 40)
                if t_state in ("WARM", "CRITICAL"):
                    self.log(f"[THERMAL] {t_msg}")
            else:
                if self.active_mode != "BALANCED":
                    self.engage_balanced_state()

            time.sleep(interval_sec)

        self.engage_balanced_state()
        self.log("[EXIT] AETHER-CORE Daemon stopped cleanly.")

    @staticmethod
    def install_systemd_service() -> tuple[bool, str]:
        if os.geteuid() != 0:
            return False, "Root privileges required to install systemd service."
        script_path = os.path.abspath(__file__)
        unit_content = (
            "[Unit]\n"
            "Description=AETHER-CORE Autonomous Hardware & Gaming Optimizer Daemon\n"
            "After=multi-user.target\n\n"
            "[Service]\n"
            "Type=simple\n"
            f"ExecStart=/usr/bin/python3 {script_path} --daemon\n"
            "Restart=on-failure\n"
            "RestartSec=5\n\n"
            "[Install]\n"
            "WantedBy=multi-user.target\n"
        )
        service_path = "/etc/systemd/system/aether-core.service"
        try:
            with open(service_path, "w", encoding="utf-8") as f:
                f.write(unit_content)
            subprocess.run(["systemctl", "daemon-reload"], check=False)
            subprocess.run(["systemctl", "enable", "--now", "aether-core.service"], check=False)
            return True, f"Systemd service installed & started ({service_path})."
        except OSError as exc:
            return False, f"Failed to install systemd service: {exc}"

if __name__ == "__main__":
    daemon = AetherDaemon()
    if "--install-service" in sys.argv:
        print(daemon.install_systemd_service())
    elif "--daemon" in sys.argv:
        daemon.run_loop(3.0)
    else:
        print("AETHER-CORE Daemon Module Ready. Options: --daemon | --install-service")
