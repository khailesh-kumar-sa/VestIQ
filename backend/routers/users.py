"""Customer profile, sessions history, and saved outfits endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    CustomerProfile,
    Product,
    RecommendationSession,
    SavedOutfit,
    User,
    VirtualTryOnJob,
)
from backend.routers.auth import serialize_user
from backend.routers.products import serialize_product
from backend.schemas import (
    CustomerProfileUpdate,
    RecommendationSessionOut,
    RecommendedProductOut,
    SaveOutfitRequest,
    SavedOutfitOut,
    UserOut,
    VirtualTryOnJobOut,
)
from backend.security import get_current_user

router = APIRouter(prefix="/api/users", tags=["Customer Profile & History"])


@router.get("/profile", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: CustomerProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    prof = current_user.profile
    if not prof:
        prof = CustomerProfile(user_id=current_user.id)
        db.add(prof)
        db.flush()

    if payload.preferred_size is not None:
        prof.preferred_size = payload.preferred_size
    if payload.preferred_style is not None:
        prof.preferred_style = payload.preferred_style
    if payload.preferred_colors is not None:
        prof.preferred_colors = payload.preferred_colors
    if payload.skin_tone_category is not None:
        prof.skin_tone_category = payload.skin_tone_category
    if payload.budget_min is not None:
        prof.budget_min = payload.budget_min
    if payload.budget_max is not None:
        prof.budget_max = payload.budget_max

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@router.get("/sessions")
def get_user_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec_sessions = (
        db.query(RecommendationSession)
        .filter(RecommendationSession.user_id == current_user.id)
        .order_by(RecommendationSession.created_at.desc())
        .all()
    )
    tryon_jobs = (
        db.query(VirtualTryOnJob)
        .filter(VirtualTryOnJob.user_id == current_user.id)
        .order_by(VirtualTryOnJob.created_at.desc())
        .all()
    )

    serialized_recs = []
    for s in rec_sessions:
        rec_items = []
        for rp in s.recommended_products:
            if rp.product:
                rec_items.append(
                    RecommendedProductOut(
                        rank_position=rp.rank_position,
                        compatibility_score=rp.compatibility_score,
                        score_breakdown=rp.score_breakdown or {},
                        explanation=rp.explanation,
                        product=serialize_product(rp.product),
                    )
                )
        serialized_recs.append(
            RecommendationSessionOut(
                id=s.id,
                image_id=s.image_id,
                occasion=s.occasion,
                theme=s.theme,
                preferred_category=s.preferred_category,
                preferred_colors=s.preferred_colors or [],
                preferred_style=s.preferred_style,
                preferred_size=s.preferred_size,
                budget_min=s.budget_min,
                budget_max=s.budget_max,
                skin_tone_used=s.skin_tone_used,
                engine_metadata=s.engine_metadata,
                created_at=s.created_at,
                recommendations=rec_items,
            )
        )

    serialized_jobs = []
    for job in tryon_jobs:
        res = job.result
        serialized_jobs.append(
            VirtualTryOnJobOut(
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
        )

    return {
        "recommendation_sessions": serialized_recs,
        "tryon_jobs": serialized_jobs,
    }


@router.get("/saved-outfits", response_model=List[SavedOutfitOut])
def get_saved_outfits(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SavedOutfit)
        .filter(SavedOutfit.user_id == current_user.id)
        .order_by(SavedOutfit.created_at.desc())
        .all()
    )
    out: List[SavedOutfitOut] = []
    for row in rows:
        if not row.product:
            continue
        tryon_url = (
            f"/api/virtual-tryon/{row.tryon_job_id}/result"
            if row.tryon_job_id and row.tryon_job and row.tryon_job.result
            else None
        )
        out.append(
            SavedOutfitOut(
                id=row.id,
                product=serialize_product(row.product),
                tryon_job_id=row.tryon_job_id,
                tryon_result_url=tryon_url,
                selected_size=row.selected_size,
                notes=row.notes,
                created_at=row.created_at,
            )
        )
    return out


@router.post("/saved-outfits", response_model=SavedOutfitOut, status_code=status.HTTP_201_CREATED)
def save_outfit(
    payload: SaveOutfitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    if payload.tryon_job_id:
        job = (
            db.query(VirtualTryOnJob)
            .filter(
                VirtualTryOnJob.id == payload.tryon_job_id,
                VirtualTryOnJob.user_id == current_user.id,
            )
            .first()
        )
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Try-on job not found.")

    existing = (
        db.query(SavedOutfit)
        .filter(
            SavedOutfit.user_id == current_user.id,
            SavedOutfit.product_id == payload.product_id,
            SavedOutfit.tryon_job_id == payload.tryon_job_id,
        )
        .first()
    )
    if existing:
        row = existing
    else:
        row = SavedOutfit(
            user_id=current_user.id,
            product_id=payload.product_id,
            tryon_job_id=payload.tryon_job_id,
            selected_size=payload.selected_size,
            notes=payload.notes,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

    tryon_url = (
        f"/api/virtual-tryon/{row.tryon_job_id}/result"
        if row.tryon_job_id and row.tryon_job and row.tryon_job.result
        else None
    )
    return SavedOutfitOut(
        id=row.id,
        product=serialize_product(product),
        tryon_job_id=row.tryon_job_id,
        tryon_result_url=tryon_url,
        selected_size=row.selected_size,
        notes=row.notes,
        created_at=row.created_at,
    )


@router.delete("/saved-outfits/{saved_id}")
def remove_saved_outfit(
    saved_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(SavedOutfit)
        .filter(SavedOutfit.id == saved_id, SavedOutfit.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved outfit not found.")
    db.delete(row)
    db.commit()
    return {"message": "Saved outfit removed."}
