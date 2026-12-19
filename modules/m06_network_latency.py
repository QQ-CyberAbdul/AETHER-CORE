#!/usr/bin/env python3
"""
AETHER-CORE :: Module 06 - Low-Latency Network Stack (TCP BBR) & Ping Telemetry
Tunes kernel TCP/UDP buffers to minimize gaming ping and bufferbloat.
"""

import os
import re
import subprocess
from typing import Dict, Optional, Tuple

class NetworkLatencyEngine:
    SYSCTL_NET_PATH = "/etc/sysctl.d/99-aether-network.conf"

    NET_PARAMS: Dict[str, str] = {
        "net.core.default_qdisc": "fq",
        "net.ipv4.tcp_congestion_control": "bbr",
        "net.ipv4.tcp_fastopen": "3",
        "net.ipv4.tcp_slow_start_after_idle": "0",
        "net.ipv4.tcp_notsent_lowat": "16384",
        "net.ipv4.tcp_mtu_probing": "1",
        "net.core.netdev_max_backlog": "16384",
        "net.core.rmem_max": "16777216",
        "net.core.wmem_max": "16777216",
        "net.ipv4.tcp_rmem": "4096 87380 16777216",
        "net.ipv4.tcp_wmem": "4096 65536 16777216",
    }

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    def apply_network_tuning(self, persist: bool = True) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to tune kernel network stack."

        subprocess.run(["modprobe", "tcp_bbr"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        lines = ["# AETHER-CORE Low-Latency Gaming Network Stack"]
        applied_count = 0

        for key, val in self.NET_PARAMS.items():
            lines.append(f"{key} = {val}")
            proc_path = "/proc/sys/" + key.replace(".", "/")
            try:
                with open(proc_path, "w", encoding="utf-8") as f:
                    f.write(val)
                applied_count += 1
            except OSError:
                pass

        if persist:
            try:
                with open(self.SYSCTL_NET_PATH, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
            except OSError as exc:
                return False, f"Applied {applied_count} params live, but persist failed: {exc}"

        return True, f"Network stack tuned ({applied_count}/{len(self.NET_PARAMS)} params, TCP BBR active)."

    @staticmethod
    def measure_ping(host: str = "1.1.1.1", count: int = 3) -> Optional[float]:
        try:
            out = subprocess.check_output(
                ["ping", "-c", str(count), "-W", "2", host],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            match = re.search(r"rtt min/avg/max/mdev = [\d.]+/([\d.]+)/", out)
            if match:
                return round(float(match.group(1)), 2)
        except (subprocess.SubprocessError, ValueError):
            pass
        return None

    @staticmethod
    def get_default_gateway() -> Optional[str]:
        try:
            out = subprocess.check_output(["ip", "route", "show", "default"], text=True)
            parts = out.split()
            if "via" in parts:
                return parts[parts.index("via") + 1]
        except subprocess.SubprocessError:
            pass
        return None

if __name__ == "__main__":
    net = NetworkLatencyEngine()
    if os.geteuid() == 0:
        print(net.apply_network_tuning(persist=True))
    else:
        print("[INFO] Run with sudo to apply TCP BBR tuning.")
    gw = net.get_default_gateway()
    if gw:
        print(f"Router Gateway ({gw}) Ping: {net.measure_ping(gw, 2)} ms")
    print(f"External DNS (1.1.1.1) Ping: {net.measure_ping('1.1.1.1', 2)} ms")
