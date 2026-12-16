"""Factory and capability inspector for Virtual Try-On providers."""

from __future__ import annotations

from typing import Any, Dict, List

from backend.config import get_settings
from backend.services.vton.base import BaseTryOnProvider
from backend.services.vton.cpu_pose_warp import CpuPoseWarpTryOnProvider
from backend.services.vton.fashn_vton import FashnVtonProvider
from backend.services.vton.photoroom_vton import PhotoRoomTryOnProvider

settings = get_settings()

PROVIDERS: Dict[str, BaseTryOnProvider] = {
    "photoroom": PhotoRoomTryOnProvider(sandbox=False),
    "photoroom_sandbox": PhotoRoomTryOnProvider(sandbox=True),
    "cpu_pose_warp": CpuPoseWarpTryOnProvider(),
    "fashn_vton": FashnVtonProvider(),
}


def _probe_cuda() -> tuple[bool, str | None]:
    try:
        import torch

        if torch.cuda.is_available():
            return True, torch.cuda.get_device_name(0)
    except (ImportError, OSError):
        pass
    return False, None


def get_vton_provider(preferred: str | None = None) -> BaseTryOnProvider:
    """
    Resolve an active VTON provider.
    In `auto` mode:
      1. PhotoRoom Live (if configured & default mode is live) or PhotoRoom Sandbox
      2. FASHN VTON v1.5 (if CUDA >= 8GB + package are present)
      3. Local CPU Pose-Guided Garment Warping
    """
    cfg = get_settings()
    mode = (preferred or cfg.VTON_PROVIDER or "auto").strip().lower()
    if mode == "auto":
        pr_key = "photoroom_sandbox" if cfg.PHOTOROOM_DEFAULT_MODE == "sandbox" else "photoroom"
        pr_provider = PROVIDERS[pr_key]
        pr_ready, _ = pr_provider.is_available()
        if pr_ready:
            return pr_provider

        fashn = PROVIDERS["fashn_vton"]
        f_ready, _ = fashn.is_available()
        return fashn if f_ready else PROVIDERS["cpu_pose_warp"]

    if mode not in PROVIDERS:
        raise ValueError(f"Unknown VTON provider '{mode}'. Available: {list(PROVIDERS.keys())}")

    provider = PROVIDERS[mode]
    ready, reason = provider.is_available()
    if not ready:
        raise RuntimeError(reason)
    return provider


def get_vton_capabilities() -> Dict[str, Any]:
    """Return hardware summary and status of all registered VTON adapters."""
    cuda_available, gpu_name = _probe_cuda()
    active = get_vton_provider("auto")
    providers_info: List[Dict[str, Any]] = [p.describe_capabilities() for p in PROVIDERS.values()]
    return {
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "configured_mode": get_settings().VTON_PROVIDER,
        "active_provider": active.provider_name,
        "active_is_diffusion_ai": active.is_diffusion_ai,
        "providers": providers_info,
    }
