"""Local ComfyUI HTTP image provider with 6 GB low_vram awareness."""
import json
import urllib.error
import urllib.request
from pathlib import Path

from providers.image.base import BaseImageProvider, ProviderUnavailableError


class ComfyUIImageProvider(BaseImageProvider):
    name = "comfyui"

    def __init__(self, base_url: str = "http://127.0.0.1:8188", low_vram: bool = True):
        self.base_url = base_url.rstrip("/")
        self.low_vram = low_vram

    def is_available(self) -> bool:
        try:
            req = urllib.request.Request(f"{self.base_url}/system_stats", method="GET")
            with urllib.request.urlopen(req, timeout=0.8) as resp:
                return resp.status == 200
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return False

    def effective_generation_size(self, target_width: int, target_height: int) -> tuple[int, int, bool]:
        """Clamp base diffusion resolution on <=6GB VRAM cards and mark upscaling needed."""
        if not self.low_vram:
            return target_width, target_height, False
        max_dim = 1024
        scale = min(1.0, max_dim / max(1, max(target_width, target_height)))
        w = max(512, (round(target_width * scale) // 8) * 8)
        h = max(512, (round(target_height * scale) // 8) * 8)
        return w, h, (w < target_width or h < target_height)

    def generate_image(
        self,
        prompt: str,
        out_path: Path,
        width: int = 1024,
        height: int = 1024,
        seed: int | None = None,
        reference_image: Path | None = None,
    ) -> dict:
        if not self.is_available():
            raise ProviderUnavailableError(
                f"ComfyUI is not reachable at {self.base_url}. Start ComfyUI locally or use the built-in vector/SVG studio pipeline."
            )
        gen_w, gen_h, needs_upscale = self.effective_generation_size(width, height)
        raise ProviderUnavailableError(
            f"ComfyUI reachable at {self.base_url} (planned {gen_w}x{gen_h}, upscale={needs_upscale}), "
            "but no workflow checkpoint template is configured yet in config.yaml."
        )
