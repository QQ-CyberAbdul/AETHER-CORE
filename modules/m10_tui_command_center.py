#!/usr/bin/env python3
"""
AETHER-CORE :: Module 10 - Master TUI Command Center & CLI Orchestrator
Unifies all 9 hardware, memory, GPU, storage, network, thermal, and daemon modules.
"""

import os
import sys
import json
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from modules.m01_hardware_probe import HardwareProbe
from modules.m02_memory_engine import MemoryEngine
from modules.m03_cpu_governor import CPUGovernorEngine
from modules.m04_gpu_vulkan_tuner import GPUVulkanTuner
from modules.m05_io_storage_optimizer import StorageOptimizer
from modules.m06_network_latency import NetworkLatencyEngine
from modules.m07_process_scheduler import ProcessSchedulerEngine
from modules.m08_thermal_guardian import ThermalGuardian
from modules.m09_daemon_service import AetherDaemon

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"
RESET = "\033[0m"

class AetherCommandCenter:
    def __init__(self) -> None:
        self.probe = HardwareProbe()
        self.mem = MemoryEngine()
        self.cpu = CPUGovernorEngine()
        self.gpu = GPUVulkanTuner()
        self.storage = StorageOptimizer()
        self.net = NetworkLatencyEngine()
        self.sched = ProcessSchedulerEngine()
        self.thermal = ThermalGuardian()

    @staticmethod
    def ensure_root() -> None:
        if os.geteuid() != 0:
            os.execvp("sudo", ["sudo", sys.executable] + sys.argv)

    def clear_screen(self) -> None:
        os.system("clear")

    def render_dashboard(self) -> None:
        self.clear_screen()
        snap = self.probe.full_snapshot()
        c = snap["cpu"]
        m = snap["memory"]
        g = snap["gpu"][0] if snap["gpu"] else {}
        s = snap["storage"][0] if snap["storage"] else {}

        daemon_active = subprocess.run(
            ["systemctl", "is-active", "aether-core.service"],
            capture_output=True,
            text=True,
        ).stdout.strip()

        print(f"{RED}=============================================================================={RESET}")
        print(f"{BOLD}{CYAN}          AETHER-CORE v1.0 :: MODULAR LINUX HARDWARE COMMAND CENTER           {RESET}")
        print(f"{RED}=============================================================================={RESET}")
        print(f" Kernel : {YELLOW}{snap['kernel']}{RESET} | Arch: {snap['arch']} | Auto-Daemon: {GREEN if daemon_active == 'active' else RED}{daemon_active.upper()}{RESET}")
        print(f"{RED}------------------------------------------------------------------------------{RESET}")
        print(f"{BOLD}{MAGENTA}[CPU TELEMETRY]{RESET} {c['model_name']}")
        print(f"  Governor : {YELLOW}{c['governor'].upper()}{RESET} (EPP: {c['epp_profile']}) | Turbo: {GREEN if c['turbo_enabled'] else RED}{c['turbo_enabled']}{RESET}")
        print(f"  Clock    : {BOLD}{c['avg_frequency_mhz']} MHz{RESET} | Temp: {RED}{c['package_temp_c']} C{RESET} | Power: PL1={c['pl1_watts']}W / PL2={c['pl2_watts']}W")
        print(f"{BOLD}{MAGENTA}[MEMORY & ZRAM]{RESET}")
        print(f"  RAM Used : {GREEN}{m['used_mb']} MB{RESET} / {m['total_mb']} MB (Avail: {m['available_mb']} MB | Cached: {m['cached_mb']} MB)")
        print(f"  ZRAM     : {CYAN}{m['zram_compressed_mb']} MB{RESET} (Ratio: {m['zram_ratio']}x) | HugePages: {m['hugepages_free']}/{m['hugepages_total']}")
        print(f"{BOLD}{MAGENTA}[GPU & STORAGE]{RESET}")
        print(f"  GPU      : {g.get('driver', 'N/A')} @ {CYAN}{g.get('cur_freq_mhz', 'N/A')} MHz{RESET} (Max: {g.get('max_freq_mhz', 'N/A')} MHz)")
        print(f"  Storage  : {s.get('device', 'N/A')} | Scheduler: {YELLOW}{s.get('scheduler', 'N/A')}{RESET} | Read-Ahead: {s.get('read_ahead_kb', 'N/A')} KB")
        print(f"{RED}=============================================================================={RESET}\n")

    def engage_god_mode(self) -> list[str]:
        logs = []
        logs.append(self.mem.configure_zram(0.5, "zstd")[1])
        logs.append(self.mem.apply_vm_profile("gaming", persist=True)[1])
        logs.append(self.mem.purge_and_compact(hugepages=256)[1])
        logs.append(self.cpu.apply_cpu_profile("godmode")[1])
        logs.append(self.gpu.persist_vulkan_env()[1])
        logs.append(self.gpu.lock_gpu_clocks("max")[1])
        logs.append(self.storage.tune_block_devices(512)[1])
        logs.append(self.storage.persist_udev_rules(512)[1])
        logs.append(self.net.apply_network_tuning(persist=True)[1])
        t_cnt = self.sched.throttle_background_bloat()
        b_cnt, _ = self.sched.boost_active_games(-18)
        logs.append(f"Scheduler: Throttled {t_cnt} background tasks, boosted {b_cnt} game processes.")
        logs.append(self.thermal.evaluate_and_protect(28, 40)[2])
        return logs

    def engage_balanced_mode(self) -> list[str]:
        logs = []
        logs.append(self.mem.apply_vm_profile("balanced", persist=True)[1])
        logs.append(self.cpu.apply_cpu_profile("balanced")[1])
        logs.append(self.gpu.lock_gpu_clocks("balanced")[1])
        logs.append(self.storage.tune_block_devices(256)[1])
        return logs

    def engage_stealth_mode(self) -> list[str]:
        logs = []
        logs.append(self.mem.apply_vm_profile("stealth", persist=False)[1])
        logs.append(self.mem.purge_and_compact(hugepages=0)[1])
        logs.append(self.cpu.apply_cpu_profile("stealth")[1])
        logs.append(self.gpu.lock_gpu_clocks("balanced")[1])
        return logs

    def interactive_loop(self) -> None:
        self.ensure_root()
        while True:
            self.render_dashboard()
            print(f"{BOLD}Select Command:{RESET}")
            print(f"  {RED}[1]{RESET} Engage GOD-MODE (Full 28W CPU + Max GPU + ZRAM + BBR + RT Scheduler)")
            print(f"  {CYAN}[2]{RESET} Engage BALANCED MODE (Everyday Smoothness & Thermal Efficiency)")
            print(f"  {YELLOW}[3]{RESET} Engage STEALTH MODE (Ultra-Low Power, Cool & Silent Battery Saver)")
            print(f"  {GREEN}[4]{RESET} Nuclear Storage & RAM Purge (Clean Pacman Cache, Logs & Compact RAM)")
            print(f"  {MAGENTA}[5]{RESET} Install & Start Autonomous Background Daemon (systemd service)")
            print(f"  {CYAN}[6]{RESET} Generate Steam Gamescope + AMD FSR Launch Command")
            print(f"  {YELLOW}[7]{RESET} Export Full Hardware Telemetry Snapshot (JSON)")
            print(f"  {RED}[0]{RESET} Exit\n")

            choice = input(f"{BOLD}aether>{RESET} ").strip()
            if choice == "1":
                print(f"\n{RED}[!] Engaging GOD-MODE across all modules...{RESET}")
                for line in self.engage_god_mode():
                    print(f"  {GREEN}[OK]{RESET} {line}")
                input("\nPress Enter to continue...")
            elif choice == "2":
                print(f"\n{CYAN}[*] Switching to BALANCED MODE...{RESET}")
                for line in self.engage_balanced_mode():
                    print(f"  {GREEN}[OK]{RESET} {line}")
                input("\nPress Enter to continue...")
            elif choice == "3":
                print(f"\n{YELLOW}[*] Switching to STEALTH MODE...{RESET}")
                for line in self.engage_stealth_mode():
                    print(f"  {GREEN}[OK]{RESET} {line}")
                input("\nPress Enter to continue...")
            elif choice == "4":
                print(f"\n{GREEN}[*] Running Nuclear Clean...{RESET}")
                print(" ", self.mem.purge_and_compact(0)[1])
                print(" ", self.storage.deep_clean_system()[1])
                input("\nPress Enter to continue...")
            elif choice == "5":
                ok, msg = AetherDaemon.install_systemd_service()
                print(f"\n{GREEN if ok else RED}[DAEMON]{RESET} {msg}")
                input("\nPress Enter to continue...")
            elif choice == "6":
                print(f"\n{CYAN}Copy into Steam -> Game Properties -> Launch Options:{RESET}")
                print(f"  {BOLD}{self.gpu.build_gamescope_cmd(1920, 1080, 1280, 720, True, 0)}{RESET}")
                input("\nPress Enter to continue...")
            elif choice == "7":
                out_file = os.path.join(BASE_DIR, "logs", "hardware_snapshot.json")
                with open(out_file, "w", encoding="utf-8") as f:
                    json.dump(self.probe.full_snapshot(), f, indent=2)
                print(f"\n{GREEN}[SAVED]{RESET} Snapshot written to {out_file}")
                input("\nPress Enter to continue...")
            elif choice == "0":
                print("Exiting AETHER-CORE Command Center.")
                break

if __name__ == "__main__":
    cc = AetherCommandCenter()
    if "--god" in sys.argv:
        cc.ensure_root()
        for l in cc.engage_god_mode():
            print(l)
    elif "--balanced" in sys.argv:
        cc.ensure_root()
        for l in cc.engage_balanced_mode():
            print(l)
    elif "--clean" in sys.argv:
        cc.ensure_root()
        print(cc.mem.purge_and_compact(0)[1])
        print(cc.storage.deep_clean_system()[1])
    else:
        cc.interactive_loop()
