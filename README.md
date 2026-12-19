# ⚡ AETHER-CORE v1.0
**Modular Linux Kernel, Hardware Telemetry & Extreme Gaming Optimizer for Arch Linux**

`AETHER-CORE` is a lightweight, zero-dependency, 10-module Python & Linux `sysfs/procfs` orchestration suite engineered to unlock maximum bare-metal performance on Intel-based Arch Linux systems.

## 🚀 Key Capabilities
* **Deep Hardware Telemetry (`m01_hardware_probe.py`):** Direct polling via `/sys` and `/proc` (CPU clocks, Intel RAPL PL1/PL2 watts, thermal zones, ZRAM ratio, Intel GPU clocks, and NVMe queues).
* **Virtual Memory & ZRAM Engine (`m02_memory_engine.py`):** Configures `ZSTD`-compressed ZRAM swap, kernel VM parameters, memory compaction, and `HugePages`.
* **CPU Governor & Intel RAPL Unlocker (`m03_cpu_governor.py`):** Controls CPU governors, EPP bias, Turbo Boost, and unlocks power limits (`PL1=28W / PL2=40W`).
* **Intel Graphics, Vulkan & FSR Tuner (`m04_gpu_vulkan_tuner.py`):** Locks Intel UHD Graphics frequencies to peak MHz, configures `Mesa/ANV/DXVK` shader caches (`8GB`), and builds `Gamescope + AMD FSR` commands.
* **NVMe/SSD I/O & Deep Cleaner (`m05_io_storage_optimizer.py`):** Tunes `none` / `mq-deadline` I/O schedulers, read-ahead buffers, and reclaims disk space.
* **Low-Latency Gaming Network (`m06_network_latency.py`):** Enables `TCP BBR` with `Fair Queue (fq)` and optimizes socket buffers to eliminate bufferbloat.
* **Real-Time Process Scheduler (`m07_process_scheduler.py`):** Elevates active games/emulators (`Wine`, `Proton`, `PCSX2`, `Gamescope`) to Real-Time priority while throttling background indexers.
* **Dynamic Thermal Guardian (`m08_thermal_guardian.py`):** Active thermal protection loop preventing thermal throttling under sustained loads.
* **Autonomous Background Daemon (`m09_daemon_service.py`):** `systemd` service that detects active games automatically, engages `GOD-MODE`, monitors thermals, and restores balanced cooling upon exit.
* **Interactive Command Center (`m10_tui_command_center.py`):** Unified terminal dashboard (`aether`) for one-click profile switching and telemetry export.

## 🛠️ Quick Installation
```bash
git clone https://github.com
cd AETHER-CORE
./install.sh
```

## 🎮 Usage
```bash
aether              # Launch Interactive Command Center
aether --god        # Unlock 28W TDP, Max GPU Clock, ZRAM, TCP BBR & RT Scheduler
aether --balanced   # Restore everyday thermal efficiency
aether --clean      # Deep clean cache, logs & compact RAM
```

## 👤 Author
**Abdu-rahmane Naciri (QQ-CyberAbdul)**
