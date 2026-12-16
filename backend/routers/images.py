"""Customer image upload, private retrieval, CV analysis, and deletion endpoints."""

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import UploadedImage, User
from backend.schemas import ImageAnalysisUpdate, UploadedImageOut
from backend.security import get_current_user, validate_and_save_image
from backend.services.cv_analyzer import SKIN_TONE_CATEGORIES, analyze_customer_image

settings = get_settings()
router = APIRouter(prefix="/api/images", tags=["Customer Images & Analysis"])


def serialize_image(img: UploadedImage) -> UploadedImageOut:
    return UploadedImageOut(
        id=img.id,
        original_filename=img.original_filename,
        mime_type=img.mime_type,
        file_size_bytes=img.file_size_bytes,
        width=img.width,
        height=img.height,
        consent_given=img.consent_given,
        consent_timestamp=img.consent_timestamp,
        analysis_status=img.analysis_status,
        analysis_json=img.analysis_json,
        skin_tone_estimated=img.skin_tone_estimated,
        skin_tone_manual=img.skin_tone_manual,
        image_url=f"/api/images/{img.id}",
        created_at=img.created_at,
    )


@router.get("", response_model=List[UploadedImageOut])
def list_my_images(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    imgs = (
        db.query(UploadedImage)
        .filter(UploadedImage.user_id == current_user.id)
        .order_by(UploadedImage.created_at.desc())
        .all()
    )
    return [serialize_image(i) for i in imgs]


@router.post("/upload", response_model=UploadedImageOut, status_code=status.HTTP_201_CREATED)
def upload_customer_image(
    file: UploadFile = File(...),
    consent_given: bool = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit customer consent is required before uploading and processing a photograph.",
        )

    image_id = f"img_{uuid.uuid4().hex[:16]}"
    user_dir = settings.upload_path / f"user_{current_user.id}"
    saved_path, mime_type, size_bytes, width, height = validate_and_save_image(
        file, user_dir, image_id
    )

    try:
        analysis = analyze_customer_image(saved_path)
        analysis_status = "completed"
        skin_tone_est = analysis.get("skin_tone_category")
    except Exception as exc:
        analysis = {"error": str(exc), "tryon_readiness": "Manual attributes recommended"}
        analysis_status = "partial"
        skin_tone_est = None

    rec = UploadedImage(
        id=image_id,
        user_id=current_user.id,
        original_filename=Path(file.filename or "upload.png").name,
        stored_path=str(saved_path),
        mime_type=mime_type,
        file_size_bytes=size_bytes,
        width=width,
        height=height,
        consent_given=True,
        consent_timestamp=datetime.now(timezone.utc),
        analysis_status=analysis_status,
        analysis_json=analysis,
        skin_tone_estimated=skin_tone_est,
    )
    db.add(rec)

    if skin_tone_est and current_user.profile and not current_user.profile.skin_tone_category:
        current_user.profile.skin_tone_category = skin_tone_est

    db.commit()
    db.refresh(rec)
    return serialize_image(rec)


@router.post("/demo-portrait", response_model=UploadedImageOut, status_code=status.HTTP_201_CREATED)
def load_demo_portrait(
    variant: str = Form("medium"),
    consent_given: bool = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Clone one of VESTIQ's original synthetic demo portraits into the user's private workspace."""
    if not consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent is required before processing a portrait.",
        )
    variant_map = {
        "medium": "demo_customer_medium.png",
        "light": "demo_customer_light.png",
        "rich": "demo_customer_rich.png",
    }
    fname = variant_map.get(variant.lower(), "demo_customer_medium.png")
    src_path = settings.sample_data_path / "customers" / fname
    if not src_path.exists():
        raise HTTPException(status_code=404, detail="Demo portrait asset missing.")

    image_id = f"img_{uuid.uuid4().hex[:16]}"
    user_dir = settings.upload_path / f"user_{current_user.id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    dst_path = user_dir / f"{image_id}.png"
    shutil.copy2(src_path, dst_path)

    with Image.open(dst_path) as im:
        width, height = im.size

    analysis = analyze_customer_image(dst_path)
    rec = UploadedImage(
        id=image_id,
        user_id=current_user.id,
        original_filename=fname,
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


@router.get("/{image_id}/metadata", response_model=UploadedImageOut)
def get_image_metadata(
    image_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Image not found.")
    is_admin = current_user.role and current_user.role.name == "admin"
    if rec.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to access this private image.")
    return serialize_image(rec)


@router.get("/{image_id}")
def get_private_image(
    image_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Image not found.")
    is_admin = current_user.role and current_user.role.name == "admin"
    if rec.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to view this private image.")

    p = Path(rec.stored_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Image file missing on disk.")
    return FileResponse(path=str(p), media_type=rec.mime_type)


@router.put("/{image_id}/analysis", response_model=UploadedImageOut)
def update_manual_skin_tone(
    image_id: str,
    payload: ImageAnalysisUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Image not found.")

    if payload.skin_tone_manual not in SKIN_TONE_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid skin tone category. Choose one of: {', '.join(SKIN_TONE_CATEGORIES)}.",
        )

    rec.skin_tone_manual = payload.skin_tone_manual
    if current_user.profile:
        current_user.profile.skin_tone_category = payload.skin_tone_manual
    db.commit()
    db.refresh(rec)
    return serialize_image(rec)


@router.delete("/{image_id}")
def delete_customer_image(
    image_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Image not found.")
    is_admin = current_user.role and current_user.role.name == "admin"
    if rec.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to delete this image.")

    Path(rec.stored_path).unlink(missing_ok=True)
    db.delete(rec)
    db.commit()
    return {"message": f"Image {image_id} deleted permanently."}
