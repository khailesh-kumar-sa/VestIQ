"""Virtual Try-On job creation, status tracking, capability inspection, and result downloads."""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import (
    GeneratedResult,
    Product,
    UploadedImage,
    User,
    VirtualTryOnJob,
)
from backend.routers.images import serialize_image
from backend.schemas import UploadedImageOut, VirtualTryOnJobOut, VirtualTryOnRequest
from backend.security import get_current_user
from backend.services.cv_analyzer import analyze_customer_image
from backend.services.vton import get_vton_capabilities, get_vton_provider
from backend.services.vton.base import TryOnInput

settings = get_settings()
router = APIRouter(prefix="/api/virtual-tryon", tags=["Virtual Try-On"])


def serialize_tryon_job(job: VirtualTryOnJob) -> VirtualTryOnJobOut:
    res = job.result
    return VirtualTryOnJobOut(
        id=job.id,
        image_id=job.image_id,
        product_id=job.product_id,
        product_name=job.product.name if job.product else None,
        product_image_url=f"/api/products/{job.product_id}/image" if job.product else None,
        selected_size=job.selected_size,
        provider_name=job.provider_name,
        is_diffusion_ai=job.is_diffusion_ai,
        status=job.status,
        progress_percent=job.progress_percent,
        status_message=job.status_message,
        error_message=job.error_message,
        disclaimer=job.disclaimer,
        metadata_json=job.metadata_json,
        result_image_url=f"/api/virtual-tryon/{job.id}/result" if res else None,
        comparison_image_url=f"/api/virtual-tryon/{job.id}/result?view=comparison" if res else None,
        inference_seconds=res.inference_seconds if res else None,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )


@router.get("/capabilities")
def vton_capabilities():
    """Return active Virtual Try-On adapter, licenses, and host hardware capabilities."""
    return get_vton_capabilities()


@router.post("", response_model=VirtualTryOnJobOut, status_code=status.HTTP_201_CREATED)
def create_virtual_tryon_job(
    payload: VirtualTryOnRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer_img = (
        db.query(UploadedImage)
        .filter(
            UploadedImage.id == payload.image_id,
            UploadedImage.user_id == current_user.id,
        )
        .first()
    )
    if not customer_img:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer photograph not found.",
        )
    if not customer_img.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent is required before running virtual try-on.",
        )

    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Catalogue product not found.")
    if not product.is_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected product is currently out of stock.",
        )

    avail_sizes = product.available_sizes or []
    if payload.selected_size not in avail_sizes and "Free Size" not in avail_sizes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Size '{payload.selected_size}' is unavailable. Choose from: {', '.join(avail_sizes)}.",
        )

    try:
        provider = get_vton_provider(payload.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    job_id = f"vton_{uuid.uuid4().hex[:14]}"
    job = VirtualTryOnJob(
        id=job_id,
        user_id=current_user.id,
        image_id=customer_img.id,
        product_id=product.id,
        selected_size=payload.selected_size,
        provider_name=provider.provider_name,
        is_diffusion_ai=provider.is_diffusion_ai,
        status="processing",
        progress_percent=10,
        status_message=f"Initialized {provider.provider_name} pipeline...",
    )
    db.add(job)
    db.commit()

    def _on_progress(pct: int, msg: str) -> None:
        job.progress_percent = pct
        job.status_message = msg
        db.commit()

    try:
        user_gen_dir = settings.generated_path / f"user_{current_user.id}"
        result = provider.generate(
            TryOnInput(
                job_id=job_id,
                person_image_path=Path(customer_img.stored_path),
                garment_image_path=Path(product.primary_image_path),
                garment_category=product.category,
                garment_type=product.garment_type,
                product_name=product.name,
                selected_size=payload.selected_size,
                output_dir=user_gen_dir,
                pose=(payload.pose or "standing"),
                scene=(payload.scene or "studio"),
                progress_callback=_on_progress,
            )
        )
        gen_row = GeneratedResult(
            id=f"res_{uuid.uuid4().hex[:14]}",
            job_id=job_id,
            output_image_path=str(result.output_image_path),
            comparison_image_path=str(result.comparison_image_path),
            width=result.width,
            height=result.height,
            inference_seconds=result.inference_seconds,
        )
        db.add(gen_row)
        job.status = "completed"
        job.progress_percent = 100
        job.status_message = "Virtual try-on completed."
        job.disclaimer = result.disclaimer
        job.metadata_json = result.metadata
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.status_message = "Virtual try-on inference failed."
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Virtual try-on failed: {exc}",
        ) from exc

    return serialize_tryon_job(job)


@router.get("/{job_id}", response_model=VirtualTryOnJobOut)
def get_tryon_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(VirtualTryOnJob).filter(VirtualTryOnJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Virtual try-on job not found.")
    is_admin = current_user.role and current_user.role.name == "admin"
    if job.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to access this try-on job.")
    return serialize_tryon_job(job)


@router.get("/{job_id}/result")
def get_tryon_result_image(
    job_id: str,
    view: str = Query("result", description="'result' or 'comparison'"),
    download: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(VirtualTryOnJob).filter(VirtualTryOnJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Virtual try-on job not found.")
    is_admin = current_user.role and current_user.role.name == "admin"
    if job.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to view this try-on result.")
    if not job.result:
        raise HTTPException(status_code=404, detail="Result image not generated yet.")

    path_str = (
        job.result.comparison_image_path
        if view == "comparison" and job.result.comparison_image_path
        else job.result.output_image_path
    )
    img_path = Path(path_str)
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Result image file missing on disk.")

    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="vestiq_{job.id}_{view}.png"'
    return FileResponse(path=str(img_path), media_type="image/png", headers=headers)


@router.post("/{job_id}/use-as-portrait", response_model=UploadedImageOut, status_code=status.HTTP_201_CREATED)
def promote_tryon_result_for_outfit_change(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Promote a completed try-on result as a new customer portrait for multi-outfit layering/changes."""
    import shutil
    from PIL import Image

    job = db.query(VirtualTryOnJob).filter(VirtualTryOnJob.id == job_id).first()
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Virtual try-on job not found.")
    if not job.result or not Path(job.result.output_image_path).exists():
        raise HTTPException(status_code=404, detail="Generated result image missing.")

    new_img_id = f"img_{uuid.uuid4().hex[:16]}"
    user_dir = settings.upload_path / f"user_{current_user.id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    dst_path = user_dir / f"{new_img_id}.png"
    shutil.copy2(job.result.output_image_path, dst_path)

    with Image.open(dst_path) as im:
        width, height = im.size

    analysis = analyze_customer_image(dst_path)
    rec = UploadedImage(
        id=new_img_id,
        user_id=current_user.id,
        original_filename=f"outfit_base_{job.product_id}.png",
        stored_path=str(dst_path),
        mime_type="image/png",
        file_size_bytes=dst_path.stat().st_size,
        width=width,
        height=height,
        consent_given=True,
        consent_timestamp=datetime.now(timezone.utc),
        analysis_status="completed",
        analysis_json=analysis,
        skin_tone_estimated=analysis.get("skin_tone_category"),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return serialize_image(rec)
