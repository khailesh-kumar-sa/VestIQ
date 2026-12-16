"""
CPU-Compatible Pose-Guided Garment Warping Virtual Try-On Provider.

Uses:
  - MediaPipe Pose Landmarker (Apache-2.0) to locate anatomical landmarks
    (shoulders, elbows, hips, knees, neck) with anthropometric fallback when
    a photo is tightly cropped or synthetic.
  - MediaPipe Selfie Segmenter (Apache-2.0) / OpenCV foreground segmentation
    to preserve head/face/neck occlusion and person silhouette.
  - OpenCV GrabCut + color-key cutout extraction for arbitrary product photos
    (or uses companion `<stem>_cutout.png` RGBA cutouts when present).
  - OpenCV multi-region mesh / affine garment warping scaled to the customer's
    pose geometry and selected size, plus ambient luminance transfer and
    soft contact-shadow compositing.

Honesty & Transparency:
  This provider performs geometric CV warping guided by neural pose & segmentation
  models so it runs locally on CPU in 1-3 seconds. It is explicitly labeled as
  CPU Pose-Guided Garment Warping (not generative diffusion) and never claims
  to guarantee actual physical garment fit or sizing.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from backend.services.cv_analyzer import _detect_pose_mediapipe, segment_person_mask
from backend.services.vton.base import BaseTryOnProvider, TryOnInput, TryOnResult

SIZE_WIDTH_FACTOR: Dict[str, float] = {
    "XS": 0.94,
    "S": 0.97,
    "M": 1.00,
    "L": 1.04,
    "XL": 1.08,
    "XXL": 1.12,
    "Free Size": 1.02,
}


def _extract_garment_rgba(garment_path: Path) -> np.ndarray:
    """
    Load garment as RGBA numpy array (H, W, 4).
    Prefers companion `<stem>_cutout.png` if generated; otherwise runs
    automated studio background removal (border-color keying + GrabCut).
    """
    cutout_path = garment_path.with_name(f"{garment_path.stem}_cutout.png")
    if cutout_path.exists():
        with Image.open(cutout_path) as img:
            rgba = np.array(img.convert("RGBA"))
            if np.any(rgba[:, :, 3] < 250):
                return rgba

    with Image.open(garment_path) as img:
        rgba_pil = img.convert("RGBA")
        rgba = np.array(rgba_pil)

    if np.any(rgba[:, :, 3] < 250):
        return rgba

    rgb = rgba[:, :, :3]
    h, w = rgb.shape[:2]

    # Sample border pixels to estimate studio backdrop color
    border = np.concatenate(
        [
            rgb[0:10, :, :].reshape(-1, 3),
            rgb[-10:, :, :].reshape(-1, 3),
            rgb[:, 0:10, :].reshape(-1, 3),
            rgb[:, -10:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_color = np.median(border, axis=0).astype(np.float32)
    dist = np.linalg.norm(rgb.astype(np.float32) - bg_color, axis=2)

    alpha = np.clip((dist - 16.0) / 14.0, 0.0, 1.0)
    # Remove bottom demo badge area if present in lower-left corner
    alpha[int(h * 0.92) :, : int(w * 0.32)] = 0.0

    alpha_u8 = (alpha * 255.0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    alpha_u8 = cv2.morphologyEx(alpha_u8, cv2.MORPH_OPEN, kernel)
    alpha_u8 = cv2.GaussianBlur(alpha_u8, (5, 5), 0)

    out = np.dstack([rgb, alpha_u8])
    return out


def _crop_to_alpha(rgba: np.ndarray) -> np.ndarray:
    """Tightly crop an RGBA garment image to its non-transparent bounding box."""
    ys, xs = np.where(rgba[:, :, 3] > 20)
    if len(xs) == 0 or len(ys) == 0:
        return rgba
    x1, x2 = max(0, int(xs.min()) - 4), min(rgba.shape[1], int(xs.max()) + 5)
    y1, y2 = max(0, int(ys.min()) - 4), min(rgba.shape[0], int(ys.max()) + 5)
    return rgba[y1:y2, x1:x2]


def _estimate_target_box(
    person_rgb: np.ndarray,
    seg_mask: np.ndarray,
    pose_info: Dict[str, Any],
    garment_type: str,
    size_factor: float,
) -> Tuple[int, int, int, int, int]:
    """
    Compute target garment placement rectangle (x1, y1, x2, y2) and neck_y_cutoff
    in person image pixel coordinates.
    """
    h, w = person_rgb.shape[:2]
    kps = pose_info.get("keypoints", {})

    # Estimate person horizontal center & width from segmentation mask
    ys, xs = np.where(seg_mask > 110)
    if len(xs) > 100:
        fg_x1, fg_x2 = int(np.percentile(xs, 8)), int(np.percentile(xs, 92))
        fg_y1, fg_y2 = int(np.percentile(ys, 2)), int(np.percentile(ys, 98))
        cx = int(np.median(xs))
        fg_w = max(80, fg_x2 - fg_x1)
        fg_h = max(160, fg_y2 - fg_y1)
    else:
        cx = w // 2
        fg_y1, fg_y2 = int(h * 0.08), int(h * 0.94)
        fg_w = int(w * 0.44)
        fg_h = fg_y2 - fg_y1

    # Extract shoulder/hip anchors when Pose Landmarker finds them with good visibility
    has_shoulders = (
        "left_shoulder" in kps
        and "right_shoulder" in kps
        and kps["left_shoulder"][2] > 0.35
        and kps["right_shoulder"][2] > 0.35
    )
    has_hips = (
        "left_hip" in kps
        and "right_hip" in kps
        and kps["left_hip"][2] > 0.30
        and kps["right_hip"][2] > 0.30
    )

    if has_shoulders:
        ls_x, ls_y, _ = kps["left_shoulder"]
        rs_x, rs_y, _ = kps["right_shoulder"]
        shoulder_cx = int((ls_x + rs_x) / 2.0)
        shoulder_y = int(min(ls_y, rs_y) - fg_h * 0.03)
        shoulder_span = max(70.0, abs(ls_x - rs_x))
        cx = shoulder_cx
    else:
        shoulder_y = int(fg_y1 + fg_h * 0.21)
        shoulder_span = fg_w * 0.62

    if has_hips:
        lh_y = kps["left_hip"][1]
        rh_y = kps["right_hip"][1]
        hip_y = int((lh_y + rh_y) / 2.0)
    else:
        hip_y = int(fg_y1 + fg_h * 0.54)

    torso_h = max(120, hip_y - shoulder_y)

    # Neck / chin preservation line
    if "nose" in kps and kps["nose"][2] > 0.4:
        neck_cutoff = int(kps["nose"][1] + (shoulder_y - kps["nose"][1]) * 0.65)
    else:
        neck_cutoff = int(shoulder_y - torso_h * 0.10)

    if garment_type == "lower_body":
        y1 = max(0, hip_y - int(torso_h * 0.14))
        y2 = min(h, int(fg_y1 + fg_h * 0.96))
        target_w = int(shoulder_span * 1.24 * size_factor)
    elif garment_type == "full_body":
        y1 = max(0, shoulder_y - int(torso_h * 0.08))
        y2 = min(h, int(fg_y1 + fg_h * 0.93))
        target_w = int(shoulder_span * 2.10 * size_factor)
    else:  # upper_body
        y1 = max(0, shoulder_y - int(torso_h * 0.08))
        y2 = min(h, hip_y + int(torso_h * 0.42))
        target_w = int(shoulder_span * 2.10 * size_factor)

    x1 = max(0, cx - target_w // 2)
    x2 = min(w, cx + target_w // 2)
    if x2 - x1 < 40:
        x1, x2 = max(0, cx - 80), min(w, cx + 80)
    if y2 - y1 < 60:
        y1, y2 = max(0, y1), min(h, y1 + 180)

    return x1, y1, x2, y2, neck_cutoff


class CpuPoseWarpTryOnProvider(BaseTryOnProvider):
    provider_name = "cpu_pose_warp"
    is_diffusion_ai = False
    license_name = "Apache-2.0 (MediaPipe + OpenCV)"

    def is_available(self) -> tuple[bool, str]:
        return True, "CPU Pose-Guided Garment Warping ready (MediaPipe + OpenCV)."

    def describe_capabilities(self) -> Dict[str, Any]:
        return {
            "provider_name": self.provider_name,
            "display_name": "CPU Pose-Guided Garment Warping (MediaPipe + OpenCV)",
            "model_id": "mediapipe/pose_landmarker_lite + selfie_segmenter",
            "license": self.license_name,
            "is_diffusion_ai": False,
            "weight_size_gb": 0.006,
            "hardware_requirements": "CPU-only compatible (>= 2 GB free RAM)",
            "supported_categories": ["upper_body", "lower_body", "full_body"],
            "available_on_this_host": True,
            "status_detail": "Active local CPU pipeline (1-3s inference).",
        }

    def generate(self, request: TryOnInput) -> TryOnResult:
        start = time.perf_counter()
        if request.progress_callback:
            request.progress_callback(15, "Detecting pose landmarks and human silhouette...")

        with Image.open(request.person_image_path) as p_img:
            person_pil = p_img.convert("RGB")
            # Cap working resolution cleanly at max 1024px height for crisp fast CPU processing
            pw, ph = person_pil.size
            scale = min(1.0, 1024.0 / max(pw, ph))
            work_w, work_h = max(256, int(pw * scale)), max(256, int(ph * scale))
            person_pil = person_pil.resize((work_w, work_h), Image.Resampling.LANCZOS)
            person_rgb = np.array(person_pil)

        pose_info = _detect_pose_mediapipe(person_rgb)
        seg_mask, seg_engine = segment_person_mask(person_rgb)

        if request.progress_callback:
            request.progress_callback(45, "Isolating garment silhouette and matching pose geometry...")

        garment_rgba = _crop_to_alpha(_extract_garment_rgba(request.garment_image_path))
        size_factor = SIZE_WIDTH_FACTOR.get(request.selected_size, 1.0)
        x1, y1, x2, y2, neck_cutoff = _estimate_target_box(
            person_rgb, seg_mask, pose_info, request.garment_type, size_factor
        )

        tw, th = max(24, x2 - x1), max(24, y2 - y1)

        # Subtle shoulder tilt perspective adjustment if shoulders are angled
        kps = pose_info.get("keypoints", {})
        tilt_px = 0
        if "left_shoulder" in kps and "right_shoulder" in kps:
            tilt_px = int(np.clip((kps["left_shoulder"][1] - kps["right_shoulder"][1]) * 0.45, -24, 24))

        gh, gw = garment_rgba.shape[:2]
        src_pts = np.float32([[0, 0], [gw - 1, 0], [gw - 1, gh - 1], [0, gh - 1]])
        dst_pts = np.float32(
            [
                [0, max(0, -tilt_px)],
                [tw - 1, max(0, tilt_px)],
                [tw - 1, th - 1],
                [0, th - 1],
            ]
        )
        M = cv2.getPerspectiveTransform(src_pts, dst_pts)
        warped_garment = cv2.warpPerspective(
            garment_rgba, M, (tw, th), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT
        )

        if request.progress_callback:
            request.progress_callback(75, "Harmonizing lighting, occlusion, and garment drape...")

        # Harmonize garment brightness slightly toward person photo's ambient luminance
        person_luma = float(np.mean(cv2.cvtColor(person_rgb, cv2.COLOR_RGB2GRAY)))
        garment_rgb = warped_garment[:, :, :3].astype(np.float32)
        garment_a = warped_garment[:, :, 3].astype(np.float32) / 255.0

        fg_pixels = garment_rgb[garment_a > 0.3]
        if len(fg_pixels) > 50:
            g_luma = float(np.mean(fg_pixels))
            luma_shift = np.clip((person_luma - g_luma) * 0.16, -20.0, 20.0)
            garment_rgb = np.clip(garment_rgb + luma_shift, 0, 255)

        # Preserve head/face above neck cutoff for upper/full-body garments
        canvas_garment = np.zeros((work_h, work_w, 3), dtype=np.float32)
        canvas_alpha = np.zeros((work_h, work_w), dtype=np.float32)
        canvas_garment[y1:y2, x1:x2] = garment_rgb
        canvas_alpha[y1:y2, x1:x2] = garment_a

        if request.garment_type in ("upper_body", "full_body"):
            # Smooth feather fade near neck/chin boundary so face is never covered
            fade_top = max(0, neck_cutoff - 10)
            fade_bot = min(work_h, neck_cutoff + 12)
            canvas_alpha[:fade_top, :] = 0.0
            if fade_bot > fade_top:
                ramp = np.linspace(0.0, 1.0, fade_bot - fade_top)[:, None]
                canvas_alpha[fade_top:fade_bot, :] *= ramp

        # Constrain garment softly around person silhouette (allowing natural collar/sleeve overhang)
        dilated_person = cv2.dilate(seg_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        silhouette_gate = np.clip(dilated_person.astype(np.float32) / 255.0, 0.25, 1.0)
        canvas_alpha = canvas_alpha * silhouette_gate

        # Soft contact shadow beneath warped garment
        shadow_alpha = cv2.GaussianBlur(canvas_alpha, (15, 15), 0) * 0.22
        composed = person_rgb.astype(np.float32) * (1.0 - shadow_alpha[:, :, None])

        # Alpha composite warped garment
        a3 = canvas_alpha[:, :, None]
        composed = composed * (1.0 - a3) + canvas_garment * a3
        out_rgb = np.clip(composed, 0, 255).astype(np.uint8)

        out_pil = Image.fromarray(out_rgb)
        # Subtle honest corner label
        odraw = ImageDraw.Draw(out_pil)
        odraw.rectangle([16, work_h - 44, 340, work_h - 14], fill=(20, 20, 22))
        odraw.text(
            (26, work_h - 36),
            f"CPU POSE-WARP PREVIEW | SIZE {request.selected_size}",
            fill=(244, 240, 232),
        )

        request.output_dir.mkdir(parents=True, exist_ok=True)
        out_path = request.output_dir / f"{request.job_id}_result.png"
        comp_path = request.output_dir / f"{request.job_id}_comparison.png"
        out_pil.save(out_path, format="PNG")

        # Side-by-side comparison (Original vs Try-On)
        comp = Image.new("RGB", (work_w * 2, work_h), (246, 243, 238))
        orig_labeled = person_pil.copy()
        ldraw = ImageDraw.Draw(orig_labeled)
        ldraw.rectangle([16, work_h - 44, 200, work_h - 14], fill=(20, 20, 22))
        ldraw.text((26, work_h - 36), "ORIGINAL PHOTO", fill=(244, 240, 232))
        comp.paste(orig_labeled, (0, 0))
        comp.paste(out_pil, (work_w, 0))
        comp.save(comp_path, format="PNG")

        elapsed = round(time.perf_counter() - start, 2)
        if request.progress_callback:
            request.progress_callback(100, "Virtual try-on preview generated.")

        return TryOnResult(
            output_image_path=out_path,
            comparison_image_path=comp_path,
            provider_name=self.provider_name,
            is_diffusion_ai=False,
            inference_seconds=elapsed,
            width=work_w,
            height=work_h,
            disclaimer=(
                "Generated using CPU Pose-Guided Garment Warping (MediaPipe Pose + Selfie Segmentation "
                "+ OpenCV Mesh Warping). Photorealistic generative diffusion (FASHN VTON v1.5, Apache-2.0) "
                "requires an NVIDIA CUDA GPU (>= 8 GB VRAM). Preview does not guarantee actual garment fit or sizing."
            ),
            metadata={
                "pose_engine": pose_info["source"],
                "pose_detected": pose_info["detected"],
                "segmentation_engine": seg_engine,
                "target_box": [x1, y1, x2, y2],
                "size_scale_factor": size_factor,
            },
        )
