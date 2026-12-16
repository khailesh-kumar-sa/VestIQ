"""
Interchangeable GPU Diffusion Virtual Try-On Adapter for FASHN VTON v1.5.

Model: `fashn-ai/fashn-vton-1.5`
License: Apache-2.0 (Permissive, Commercial Use Allowed)
Architecture: ~972M parameter MMDiT pixel-space diffusion transformer + DWPose ONNX
Hardware Requirement: CUDA GPU with >= 8 GB VRAM (~2 GB weights download)

This adapter enforces strict honesty: if CUDA / VRAM / package requirements are
not satisfied on the host machine, it refuses to fabricate diffusion output and
reports the exact hardware gap clearly.
"""

from __future__ import annotations

import time
from typing import Any, Dict

from backend.services.vton.base import BaseTryOnProvider, TryOnInput, TryOnResult


class FashnVtonProvider(BaseTryOnProvider):
    provider_name = "fashn_vton"
    is_diffusion_ai = True
    license_name = "Apache-2.0"

    def is_available(self) -> tuple[bool, str]:
        try:
            import torch
        except (ImportError, OSError) as exc:
            return (
                False,
                f"FASHN VTON v1.5 (Apache-2.0, ~2 GB MMDiT) requires PyTorch + NVIDIA CUDA GPU "
                f"(>= 8 GB VRAM). PyTorch unavailable on this host ({type(exc).__name__}).",
            )

        if not torch.cuda.is_available():
            return (
                False,
                "FASHN VTON v1.5 (Apache-2.0, ~2 GB MMDiT) requires an NVIDIA CUDA GPU "
                "with >= 8 GB VRAM. Current system is CPU-only.",
            )
        try:
            vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            if vram_gb < 7.5:
                return (
                    False,
                    f"Detected GPU has {vram_gb:.1f} GB VRAM; FASHN VTON v1.5 requires >= 8 GB VRAM.",
                )
        except Exception as exc:
            return False, f"Unable to verify CUDA VRAM: {exc}"

        try:
            import fashn_vton  # type: ignore  # noqa: F401
        except ImportError:
            return (
                False,
                "CUDA GPU detected, but optional `fashn-vton` inference package is not installed.",
            )
        return True, "CUDA GPU and fashn-vton ready."

    def describe_capabilities(self) -> Dict[str, Any]:
        ready, reason = self.is_available()
        return {
            "provider_name": self.provider_name,
            "display_name": "FASHN VTON v1.5 (Generative Diffusion)",
            "model_id": "fashn-ai/fashn-vton-1.5",
            "license": self.license_name,
            "is_diffusion_ai": True,
            "weight_size_gb": 2.0,
            "hardware_requirements": "NVIDIA CUDA GPU >= 8 GB VRAM, 16 GB RAM",
            "supported_categories": ["tops", "bottoms", "one-pieces"],
            "available_on_this_host": ready,
            "status_detail": reason,
        }

    def generate(self, request: TryOnInput) -> TryOnResult:
        ready, reason = self.is_available()
        if not ready:
            raise RuntimeError(reason)

        start = time.perf_counter()
        if request.progress_callback:
            request.progress_callback(15, "Loading FASHN VTON v1.5 diffusion pipeline on CUDA...")

        from PIL import Image
        from fashn_vton import TryOnPipeline  # type: ignore

        pipeline = TryOnPipeline(weights_dir="./models/fashn-vton")
        cat_map = {
            "upper_body": "tops",
            "lower_body": "bottoms",
            "full_body": "one-pieces",
        }
        fashn_cat = cat_map.get(request.garment_type, "tops")

        person_img = Image.open(request.person_image_path).convert("RGB")
        garment_img = Image.open(request.garment_image_path).convert("RGB")

        if request.progress_callback:
            request.progress_callback(55, "Running diffusion virtual try-on inference...")

        res = pipeline(
            person_image=person_img,
            garment_image=garment_img,
            category=fashn_cat,
            num_timesteps=25,
        )
        out_img = res.images[0].convert("RGB")

        request.output_dir.mkdir(parents=True, exist_ok=True)
        out_path = request.output_dir / f"{request.job_id}_result.png"
        comp_path = request.output_dir / f"{request.job_id}_comparison.png"
        out_img.save(out_path, format="PNG")

        # Build side-by-side comparison
        p_resized = person_img.resize(out_img.size, Image.Resampling.LANCZOS)
        comp = Image.new("RGB", (out_img.width * 2, out_img.height))
        comp.paste(p_resized, (0, 0))
        comp.paste(out_img, (out_img.width, 0))
        comp.save(comp_path, format="PNG")

        elapsed = round(time.perf_counter() - start, 2)
        return TryOnResult(
            output_image_path=out_path,
            comparison_image_path=comp_path,
            provider_name=self.provider_name,
            is_diffusion_ai=True,
            inference_seconds=elapsed,
            width=out_img.width,
            height=out_img.height,
            disclaimer=(
                "Generated locally using FASHN VTON v1.5 (Apache-2.0). "
                "Virtual try-on previews are visual approximations and do not guarantee exact physical garment fit or sizing."
            ),
            metadata={"model_id": "fashn-ai/fashn-vton-1.5", "category": fashn_cat},
        )
