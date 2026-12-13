"""Provider interfaces for image generation and upscaling."""
from pathlib import Path


class ProviderUnavailableError(RuntimeError):
    """Raised when a configured external/local AI provider is not reachable or missing."""


class BaseImageProvider:
    name = "base"

    def is_available(self) -> bool:
        return False

    def generate_image(
        self,
        prompt: str,
        out_path: Path,
        width: int = 1024,
        height: int = 1024,
        seed: int | None = None,
        reference_image: Path | None = None,
    ) -> dict:
        raise ProviderUnavailableError(f"Image provider '{self.name}' is not configured.")
