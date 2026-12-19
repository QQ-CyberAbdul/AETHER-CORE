#!/usr/bin/env python3
"""
AETHER-CORE :: Module 04 - Intel UHD Graphics G4, Vulkan, DXVK & FSR Tuner
Locks GPU clock frequencies, manages global Mesa/DXVK environment variables,
and generates Gamescope FSR launch commands.
"""

import os
import glob
from typing import Dict, List, Tuple


class GPUVulkanTuner:
    ENV_PROFILE_PATH = "/etc/profile.d/aether-gpu-vulkan.sh"

    GLOBAL_GPU_ENV: Dict[str, str] = {
        "LIBVA_DRIVER_NAME": "iHD",
        "MESA_SHADER_CACHE_MAX_SIZE": "8G",
        "MESA_GLSL_CACHE_MAX_SIZE": "8G",
        "ANV_ENABLE_PIPELINE_CACHE": "1",
        "DXVK_ASYNC": "1",
        "DXVK_STATE_CACHE": "1",
        "MESA_NO_ERROR": "1",
        "vblank_mode": "0",
        "__GL_THREADED_OPTIMIZATIONS": "1",
    }

    @staticmethod
    def _is_root() -> bool:
        return os.geteuid() == 0

    @staticmethod
    def _read_int(path: str) -> int:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return int(f.read().strip())
        except (OSError, ValueError):
            return 0

    @staticmethod
    def _write_str(path: str, val: str) -> bool:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(val)
            return True
        except OSError:
            return False

    def lock_gpu_clocks(self, mode: str = "max") -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to lock Intel GPU clocks."

        cards = sorted(glob.glob("/sys/class/drm/card[0-9]"))
        updated: List[str] = []

        for card in cards:
            max_path = os.path.join(card, "gt_max_freq_mhz")
            min_path = os.path.join(card, "gt_min_freq_mhz")
            boost_path = os.path.join(card, "gt_boost_freq_mhz")

            max_freq = self._read_int(max_path)
            if max_freq <= 0:
                continue

            if mode == "max":
                ok1 = self._write_str(min_path, str(max_freq))
                ok2 = self._write_str(boost_path, str(max_freq))
                if ok1 or ok2:
                    updated.append(f"{os.path.basename(card)} locked @ {max_freq} MHz")
            else:
                ok1 = self._write_str(min_path, "300")
                ok2 = self._write_str(boost_path, str(max_freq))
                if ok1 or ok2:
                    updated.append(f"{os.path.basename(card)} balanced (300-{max_freq} MHz)")

        if updated:
            return True, " | ".join(updated)
        return False, "No tunable Intel DRM frequency nodes found."

    def persist_vulkan_env(self) -> Tuple[bool, str]:
        if not self._is_root():
            return False, "Root privileges required to write /etc/profile.d."

        lines = ["#!/usr/bin/env sh", "# AETHER-CORE Global Intel Vulkan & DXVK Optimizations"]
        for k, v in self.GLOBAL_GPU_ENV.items():
            lines.append(f"export {k}={v}")

        try:
            with open(self.ENV_PROFILE_PATH, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            os.chmod(self.ENV_PROFILE_PATH, 0o755)
            return True, f"Global Vulkan/DXVK environment persisted to {self.ENV_PROFILE_PATH}."
        except OSError as exc:
            return False, f"Failed to persist GPU env: {exc}"

    @staticmethod
    def build_gamescope_cmd(
        out_w: int = 1920,
        out_h: int = 1080,
        render_w: int = 1280,
        render_h: int = 720,
        use_fsr: bool = True,
        fps_limit: int = 0,
    ) -> str:
        parts = ["gamescope", f"-W {out_w}", f"-H {out_h}", f"-w {render_w}", f"-h {render_h}"]
        if use_fsr:
            parts.append("-U")
        if fps_limit > 0:
            parts.append(f"-r {fps_limit}")
        parts.append("-- gamemoderun %command%")
        return " ".join(parts)


if __name__ == "__main__":
    tuner = GPUVulkanTuner()
    if os.geteuid() != 0:
        print("[INFO] Run with sudo to lock GPU clocks.")
    else:
        print(tuner.persist_vulkan_env())
        print(tuner.lock_gpu_clocks("max"))
    print("Steam FSR Launch Option:", tuner.build_gamescope_cmd())
