"""Abstract interface for interchangeable Virtual Try-On providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Optional


@dataclass
class TryOnInput:
    job_id: str
    person_image_path: Path
    garment_image_path: Path
    garment_category: str
    garment_type: str
    product_name: str
    selected_size: str
    output_dir: Path
    pose: str = "standing"
    scene: str = "studio"
    progress_callback: Optional[Callable[[int, str], None]] = None


@dataclass
class TryOnResult:
    output_image_path: Path
    comparison_image_path: Path
    provider_name: str
    is_diffusion_ai: bool
    inference_seconds: float
    width: int
    height: int
    disclaimer: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseTryOnProvider(ABC):
    """Base adapter contract allowing VESTIQ to swap VTON backends cleanly."""

    provider_name: str = "base"
    is_diffusion_ai: bool = False
    license_name: str = "Unknown"

    @abstractmethod
    def is_available(self) -> tuple[bool, str]:
        """Return (is_ready, reason_or_status)."""

    @abstractmethod
    def describe_capabilities(self) -> Dict[str, Any]:
        """Return model metadata, license, and hardware requirements."""

    @abstractmethod
    def generate(self, request: TryOnInput) -> TryOnResult:
        """Execute virtual try-on inference and save output + comparison images."""
