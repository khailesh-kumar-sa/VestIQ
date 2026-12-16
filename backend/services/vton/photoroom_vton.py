"""
PhotoRoom Image Editing & Virtual Model Try-On API Provider (`v2/edit`).

Uses PhotoRoom's `https://image-api.photoroom.com/v2/edit` endpoint with:
  - `imageFile`: garment product image (proportionally framed for selected size)
  - `virtualModel.mode=ai.auto`
  - `virtualModel.model.custom.imageFile`: customer portrait
  - `virtualModel.pose`: configurable pose (`standing`, `walkingforward`, `crossedarms`, `handinpocket`)
  - `virtualModel.scene.preset.name`: configurable scene (`studio`, `street`, `cafe`, `beach`, `sunset`)

Supports both `photoroom` (live keys) and `photoroom_sandbox` (sandbox keys) with
automatic failover between default and VestIQ backup keys loaded from `.env`.
"""

from __future__ import annotations

import io
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import httpx
from PIL import Image, ImageDraw

from backend.config import get_settings
from backend.services.vton.base import BaseTryOnProvider, TryOnInput, TryOnResult

PHOTOROOM_V2_EDIT_URL = "https://image-api.photoroom.com/v2/edit"

ALLOWED_POSES = {"standing", "walkingforward", "crossedarms", "handinpocket"}
ALLOWED_SCENES = {"studio", "street", "cafe", "beach", "sunset"}

SIZE_FIT_SCALE: Dict[str, float] = {
    "XS": 0.90,
    "S": 0.95,
    "M": 1.00,
    "L": 1.06,
    "XL": 1.12,
    "XXL": 1.18,
    "Free Size": 1.02,
}

_SSL_INJECTED = False


def _ensure_system_ssl() -> None:
    global _SSL_INJECTED
    if not _SSL_INJECTED:
        try:
            import truststore

            truststore.inject_into_ssl()
        except Exception:
            pass
        _SSL_INJECTED = True


def _prepare_size_framed_garment(garment_path: Path, selected_size: str) -> bytes:
    """
    Use the clean cutout if available and proportionally frame the garment width
    to reflect the chosen size (XS tighter silhouette -> XXL relaxed silhouette).
    """
    cutout_path = garment_path.with_name(f"{garment_path.stem}_cutout.png")
    src = cutout_path if cutout_path.exists() else garment_path
    scale = SIZE_FIT_SCALE.get(selected_size, 1.0)

    with Image.open(src) as img:
        rgba = img.convert("RGBA")
        if abs(scale - 1.0) > 0.01:
            w, h = rgba.size
            new_w = max(64, int(w * scale))
            resized = rgba.resize((new_w, h), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (max(w, new_w), h), (246, 243, 238, 0))
            offset_x = (canvas.width - new_w) // 2
            canvas.paste(resized, (offset_x, 0), resized)
            rgba = canvas

        # Flatten onto neutral studio ivory if transparent cutout, or keep crisp PNG
        bg = Image.new("RGB", rgba.size, (246, 243, 238))
        bg.paste(rgba, mask=rgba.split()[3])
        buf = io.BytesIO()
        bg.save(buf, format="PNG")
        return buf.getvalue()


class PhotoRoomTryOnProvider(BaseTryOnProvider):
    is_diffusion_ai = True
    license_name = "PhotoRoom API (Commercial / Sandbox Key)"

    def __init__(self, sandbox: bool = False) -> None:
        self.sandbox = sandbox
        self.provider_name = "photoroom_sandbox" if sandbox else "photoroom"

    def _get_keys(self) -> List[Tuple[str, str]]:
        settings = get_settings()
        if self.sandbox:
            candidates = [
                ("default_sandbox", settings.PHOTOROOM_SANDBOX_KEY),
                ("vestiq_sandbox", settings.PHOTOROOM_VESTIQ_SANDBOX_KEY),
            ]
        else:
            candidates = [
                ("default_live", settings.PHOTOROOM_LIVE_KEY),
                ("vestiq_live", settings.PHOTOROOM_VESTIQ_LIVE_KEY),
            ]
        return [(label, key.strip()) for label, key in candidates if key and key.strip()]

    def is_available(self) -> tuple[bool, str]:
        keys = self._get_keys()
        if not keys:
            mode_label = "sandbox" if self.sandbox else "live"
            return (
                False,
                f"No PhotoRoom {mode_label} API key configured in .env.",
            )
        return (
            True,
            f"PhotoRoom v2/edit ({'Sandbox' if self.sandbox else 'Live'}) ready with {len(keys)} key(s).",
        )

    def describe_capabilities(self) -> Dict[str, Any]:
        ready, reason = self.is_available()
        return {
            "provider_name": self.provider_name,
            "display_name": (
                "PhotoRoom Virtual Model API (Sandbox)"
                if self.sandbox
                else "PhotoRoom Virtual Model API (Live)"
            ),
            "model_id": "photoroom/v2-edit-virtual-model",
            "license": self.license_name,
            "is_diffusion_ai": True,
            "weight_size_gb": 0.0,
            "hardware_requirements": "Cloud API via HTTPS (x-api-key)",
            "supported_categories": ["upper_body", "lower_body", "full_body"],
            "supported_poses": sorted(ALLOWED_POSES),
            "supported_scenes": sorted(ALLOWED_SCENES),
            "available_on_this_host": ready,
            "status_detail": reason,
        }

    def generate(self, request: TryOnInput) -> TryOnResult:
        keys = self._get_keys()
        if not keys:
            raise RuntimeError("PhotoRoom API key not configured.")

        _ensure_system_ssl()
        start = time.perf_counter()

        if request.progress_callback:
            request.progress_callback(20, "Preparing size-calibrated garment & customer portrait...")

        garment_bytes = _prepare_size_framed_garment(request.garment_image_path, request.selected_size)
        with open(request.person_image_path, "rb") as pf:
            person_bytes = pf.read()

        pose = request.pose if request.pose in ALLOWED_POSES else "standing"
        scene = request.scene if request.scene in ALLOWED_SCENES else "studio"

        if request.progress_callback:
            request.progress_callback(
                50,
                f"Generating outfit try-on via PhotoRoom ({'Sandbox' if self.sandbox else 'Live'})...",
            )

        last_error = "Unknown PhotoRoom API error"
        used_key_label = ""
        response_bytes: bytes | None = None

        for label, api_key in keys:
            try:
                resp = httpx.post(
                    PHOTOROOM_V2_EDIT_URL,
                    headers={"x-api-key": api_key},
                    files={
                        "imageFile": ("garment.png", garment_bytes, "image/png"),
                        "virtualModel.model.custom.imageFile": (
                            request.person_image_path.name,
                            person_bytes,
                            "image/png",
                        ),
                    },
                    data={
                        "virtualModel.mode": "ai.auto",
                        "virtualModel.pose": pose,
                        "virtualModel.scene.preset.name": scene,
                        "removeBackground": "false",
                        "referenceBox": "originalImage",
                    },
                    timeout=90.0,
                )
                if resp.status_code == 200 and resp.content:
                    response_bytes = resp.content
                    used_key_label = label
                    break
                last_error = f"PhotoRoom HTTP {resp.status_code} ({label}): {resp.text[:250]}"
            except Exception as exc:
                last_error = f"PhotoRoom connection error ({label}): {exc}"

        if response_bytes is None:
            raise RuntimeError(last_error)

        if request.progress_callback:
            request.progress_callback(85, "Saving high-resolution try-on & side-by-side comparison...")

        out_pil = Image.open(io.BytesIO(response_bytes)).convert("RGB")
        request.output_dir.mkdir(parents=True, exist_ok=True)
        out_path = request.output_dir / f"{request.job_id}_result.png"
        comp_path = request.output_dir / f"{request.job_id}_comparison.png"
        out_pil.save(out_path, format="PNG")

        # Build side-by-side Original vs PhotoRoom Try-On comparison
        with Image.open(request.person_image_path) as p_orig:
            orig_rgb = p_orig.convert("RGB").resize(out_pil.size, Image.Resampling.LANCZOS)

        comp = Image.new("RGB", (out_pil.width * 2, out_pil.height), (246, 243, 238))
        comp.paste(orig_rgb, (0, 0))
        comp.paste(out_pil, (out_pil.width, 0))

        cdraw = ImageDraw.Draw(comp)
        cdraw.rectangle([16, out_pil.height - 44, 210, out_pil.height - 14], fill=(20, 20, 22))
        cdraw.text((26, out_pil.height - 36), "ORIGINAL PHOTO", fill=(244, 240, 232))
        cdraw.rectangle(
            [out_pil.width + 16, out_pil.height - 44, out_pil.width + 360, out_pil.height - 14],
            fill=(20, 20, 22),
        )
        cdraw.text(
            (out_pil.width + 26, out_pil.height - 36),
            f"PHOTOROOM TRY-ON | SIZE {request.selected_size}",
            fill=(244, 240, 232),
        )
        comp.save(comp_path, format="PNG")

        elapsed = round(time.perf_counter() - start, 2)
        if request.progress_callback:
            request.progress_callback(100, "PhotoRoom virtual try-on completed.")

        return TryOnResult(
            output_image_path=out_path,
            comparison_image_path=comp_path,
            provider_name=self.provider_name,
            is_diffusion_ai=True,
            inference_seconds=elapsed,
            width=out_pil.width,
            height=out_pil.height,
            disclaimer=(
                f"Generated via PhotoRoom v2/edit Virtual Model API ({'Sandbox Watermarked' if self.sandbox else 'Live'}) "
                f"with Size {request.selected_size} proportion framing, pose='{pose}', scene='{scene}'. "
                "Try-on previews are visual approximations and do not guarantee exact physical garment fit."
            ),
            metadata={
                "key_used": used_key_label,
                "sandbox": self.sandbox,
                "pose": pose,
                "scene": scene,
                "size_fit_scale": SIZE_FIT_SCALE.get(request.selected_size, 1.0),
            },
        )
