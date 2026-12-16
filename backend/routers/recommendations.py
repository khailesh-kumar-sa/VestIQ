"""AI fashion recommendation session endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    RecommendationSession,
    RecommendedProduct,
    UploadedImage,
    User,
)
from backend.routers.products import serialize_product
from backend.schemas import (
    RecommendationRequest,
    RecommendationSessionOut,
    RecommendedProductOut,
)
from backend.security import get_current_user
from backend.services.recommender import recommend_products

router = APIRouter(prefix="/api/recommendations", tags=["AI Recommendations"])


def _serialize_session(session: RecommendationSession) -> RecommendationSessionOut:
    recs = []
    for rp in session.recommended_products:
        if rp.product:
            recs.append(
                RecommendedProductOut(
                    rank_position=rp.rank_position,
                    compatibility_score=rp.compatibility_score,
                    score_breakdown=rp.score_breakdown or {},
                    explanation=rp.explanation,
                    product=serialize_product(rp.product),
                )
            )
    return RecommendationSessionOut(
        id=session.id,
        image_id=session.image_id,
        occasion=session.occasion,
        theme=session.theme,
        preferred_category=session.preferred_category,
        preferred_colors=session.preferred_colors or [],
        preferred_style=session.preferred_style,
        preferred_size=session.preferred_size,
        budget_min=session.budget_min,
        budget_max=session.budget_max,
        skin_tone_used=session.skin_tone_used,
        engine_metadata=session.engine_metadata,
        created_at=session.created_at,
        recommendations=recs,
    )


@router.post("", response_model=RecommendationSessionOut, status_code=status.HTTP_201_CREATED)
def create_recommendations(
    payload: RecommendationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    customer_img = None
    skin_tone = payload.skin_tone_override

    if payload.image_id:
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
                detail="Referenced customer photograph not found.",
            )
        if not customer_img.consent_given:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Customer consent is required before processing uploaded images.",
            )
        if not skin_tone:
            skin_tone = customer_img.skin_tone_manual or customer_img.skin_tone_estimated

    if not skin_tone and current_user.profile:
        skin_tone = current_user.profile.skin_tone_category

    ranked, engine_meta = recommend_products(
        db,
        occasion=payload.occasion,
        theme=payload.theme,
        preferred_category=payload.preferred_category,
        preferred_colors=payload.preferred_colors,
        preferred_style=payload.preferred_style,
        preferred_size=payload.preferred_size,
        budget_min=payload.budget_min,
        budget_max=payload.budget_max,
        skin_tone=skin_tone,
        customer_image=customer_img,
        top_k=payload.top_k,
    )

    session_id = f"rec_{uuid.uuid4().hex[:14]}"
    session_row = RecommendationSession(
        id=session_id,
        user_id=current_user.id,
        image_id=customer_img.id if customer_img else None,
        occasion=payload.occasion,
        theme=payload.theme,
        preferred_category=payload.preferred_category,
        preferred_colors=payload.preferred_colors,
        preferred_style=payload.preferred_style,
        preferred_size=payload.preferred_size,
        budget_min=payload.budget_min,
        budget_max=payload.budget_max,
        skin_tone_used=skin_tone,
        engine_metadata=engine_meta,
    )
    db.add(session_row)
    db.flush()

    for item in ranked:
        db.add(
            RecommendedProduct(
                session_id=session_id,
                product_id=item["product"].id,
                rank_position=item["rank_position"],
                compatibility_score=item["compatibility_score"],
                score_breakdown=item["score_breakdown"],
                explanation=item["explanation"],
            )
        )

    db.commit()
    db.refresh(session_row)
    return _serialize_session(session_row)


@router.get("/{session_id}", response_model=RecommendationSessionOut)
def get_recommendation_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session_row = (
        db.query(RecommendationSession)
        .filter(RecommendationSession.id == session_id)
        .first()
    )
    if not session_row:
        raise HTTPException(status_code=404, detail="Recommendation session not found.")
    is_admin = current_user.role and current_user.role.name == "admin"
    if session_row.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to view this session.")
    return _serialize_session(session_row)
