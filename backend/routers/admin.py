"""Administrator RBAC endpoints: overview, catalogue CRUD, CSV import/export, monitoring."""

import csv
import io
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import (
    Product,
    ProductAttribute,
    ProductImage,
    RecommendationSession,
    User,
    VirtualTryOnJob,
)
from backend.routers.products import serialize_product
from backend.schemas import ProductCreate, ProductOut, ProductUpdate
from backend.security import require_admin, validate_and_save_image
from backend.services.asset_generator import generate_product_image
from backend.services.vton import get_vton_capabilities

settings = get_settings()
router = APIRouter(prefix="/api/admin", tags=["Admin Dashboard"])


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).count()
    total_products = db.query(Product).count()
    available_products = db.query(Product).filter(Product.is_available.is_(True)).count()
    demo_products = db.query(Product).filter(Product.is_demo_data.is_(True)).count()
    total_rec_sessions = db.query(RecommendationSession).count()
    total_tryon_jobs = db.query(VirtualTryOnJob).count()
    completed_tryons = (
        db.query(VirtualTryOnJob).filter(VirtualTryOnJob.status == "completed").count()
    )

    # Category breakdown
    cats = {}
    for p in db.query(Product).all():
        cats[p.category] = cats.get(p.category, 0) + 1

    return {
        "metrics": {
            "total_users": total_users,
            "total_products": total_products,
            "available_products": available_products,
            "unavailable_products": total_products - available_products,
            "demo_products": demo_products,
            "total_recommendation_sessions": total_rec_sessions,
            "total_tryon_jobs": total_tryon_jobs,
            "completed_tryon_jobs": completed_tryons,
        },
        "category_counts": cats,
        "vton_capabilities": get_vton_capabilities(),
    }


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    pid = (payload.id or f"VQ-CUST-{uuid.uuid4().hex[:6].upper()}").strip()
    if db.query(Product).filter(Product.id == pid).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Product ID '{pid}' already exists.",
        )

    img_dir = settings.sample_data_path / "products"
    img_path = img_dir / f"{pid}.png"
    generate_product_image(
        out_path=img_path,
        product_id=pid,
        name=payload.name,
        category=payload.category,
        subcategory=payload.subcategory,
        color_name=payload.color,
        fabric=payload.fabric,
        seed=abs(hash(pid)) % 10000,
    )

    product = Product(
        id=pid,
        name=payload.name.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        subcategory=payload.subcategory.strip(),
        color=payload.color.strip(),
        fabric=payload.fabric.strip(),
        style=payload.style.strip(),
        occasion=payload.occasion.strip(),
        available_sizes=payload.available_sizes,
        price=payload.price,
        is_available=payload.is_available,
        is_demo_data=payload.is_demo_data,
        garment_type=payload.garment_type,
        primary_image_path=str(img_path),
    )
    db.add(product)
    db.flush()
    db.add(ProductImage(product_id=pid, image_path=str(img_path), is_primary=True))
    db.add(
        ProductAttribute(
            product_id=pid,
            key="data_origin",
            value="DEMO DATA" if payload.is_demo_data else "ADMIN CREATED",
        )
    )
    db.commit()
    db.refresh(product)
    return serialize_product(product)


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    # Invalidate cached visual embedding if visual attributes changed
    if any(k in update_data for k in ("color", "category", "subcategory", "fabric")):
        product.embedding_json = None

    db.commit()
    db.refresh(product)
    return serialize_product(product)


@router.delete("/products/{product_id}")
def delete_product(
    product_id: str,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(product)
    db.commit()
    return {"message": f"Product '{product_id}' deleted."}


@router.post("/products/{product_id}/image", response_model=ProductOut)
def upload_product_image(
    product_id: str,
    file: UploadFile = File(...),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    prod_dir = settings.sample_data_path / "products"
    saved_path, _, _, _, _ = validate_and_save_image(
        file, prod_dir, f"{product_id}_{uuid.uuid4().hex[:6]}"
    )
    product.primary_image_path = str(saved_path)
    product.embedding_json = None
    db.add(ProductImage(product_id=product_id, image_path=str(saved_path), is_primary=True))
    db.commit()
    db.refresh(product)
    return serialize_product(product)


@router.post("/products/import")
def import_products_csv(
    file: UploadFile = File(...),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    raw = file.file.read(5 * 1024 * 1024)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(text))
    required_cols = {"name", "category", "color", "fabric", "occasion", "price"}
    if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
        raise HTTPException(
            status_code=400,
            detail=f"CSV missing required columns: {', '.join(sorted(required_cols))}",
        )

    created_count = 0
    updated_count = 0
    errors: List[str] = []

    for row_idx, row in enumerate(reader, start=2):
        try:
            pid = (row.get("id") or f"VQ-CSV-{uuid.uuid4().hex[:6].upper()}").strip()
            sizes_raw = row.get("available_sizes") or "S|M|L|XL"
            sep = "|" if "|" in sizes_raw else ","
            sizes = [s.strip() for s in sizes_raw.split(sep) if s.strip()]
            if not sizes:
                sizes = ["M"]
            price = float(row["price"])
            is_avail = str(row.get("is_available", "true")).strip().lower() in ("true", "1", "yes")
            is_demo = str(row.get("is_demo_data", "false")).strip().lower() in ("true", "1", "yes")
            garment_type = (row.get("garment_type") or "upper_body").strip()
            subcat = (row.get("subcategory") or row["category"]).strip()
            style = (row.get("style") or "Modern Minimalist").strip()
            desc = (row.get("description") or f"{row['name']} crafted in {row['fabric']}.").strip()

            existing = db.query(Product).filter(Product.id == pid).first()
            if existing:
                existing.name = row["name"].strip()
                existing.description = desc
                existing.category = row["category"].strip()
                existing.subcategory = subcat
                existing.color = row["color"].strip()
                existing.fabric = row["fabric"].strip()
                existing.style = style
                existing.occasion = row["occasion"].strip()
                existing.available_sizes = sizes
                existing.price = price
                existing.is_available = is_avail
                existing.garment_type = garment_type
                existing.embedding_json = None
                updated_count += 1
            else:
                img_path = settings.sample_data_path / "products" / f"{pid}.png"
                if not img_path.exists():
                    generate_product_image(
                        out_path=img_path,
                        product_id=pid,
                        name=row["name"].strip(),
                        category=row["category"].strip(),
                        subcategory=subcat,
                        color_name=row["color"].strip(),
                        fabric=row["fabric"].strip(),
                        seed=row_idx * 31,
                    )
                prod = Product(
                    id=pid,
                    name=row["name"].strip(),
                    description=desc,
                    category=row["category"].strip(),
                    subcategory=subcat,
                    color=row["color"].strip(),
                    fabric=row["fabric"].strip(),
                    style=style,
                    occasion=row["occasion"].strip(),
                    available_sizes=sizes,
                    price=price,
                    is_available=is_avail,
                    is_demo_data=is_demo,
                    garment_type=garment_type,
                    primary_image_path=str(img_path),
                )
                db.add(prod)
                created_count += 1
        except Exception as exc:
            errors.append(f"Row {row_idx}: {exc}")

    db.commit()
    return {
        "created": created_count,
        "updated": updated_count,
        "errors": errors,
    }


@router.get("/products/export")
def export_products_csv(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    products = db.query(Product).order_by(Product.id.asc()).all()
    buf = io.StringIO()
    fieldnames = [
        "id",
        "name",
        "description",
        "category",
        "subcategory",
        "color",
        "fabric",
        "style",
        "occasion",
        "available_sizes",
        "price",
        "is_available",
        "garment_type",
        "is_demo_data",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for p in products:
        writer.writerow(
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "category": p.category,
                "subcategory": p.subcategory,
                "color": p.color,
                "fabric": p.fabric,
                "style": p.style,
                "occasion": p.occasion,
                "available_sizes": "|".join(p.available_sizes or []),
                "price": p.price,
                "is_available": p.is_available,
                "garment_type": p.garment_type,
                "is_demo_data": p.is_demo_data,
            }
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="vestiq_catalogue_export.csv"'},
    )


@router.get("/sessions")
def admin_list_recommendation_sessions(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(RecommendationSession)
        .order_by(RecommendationSession.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": s.id,
            "user_email": s.user.email if s.user else None,
            "user_name": s.user.full_name if s.user else None,
            "occasion": s.occasion,
            "theme": s.theme,
            "preferred_category": s.preferred_category,
            "preferred_size": s.preferred_size,
            "skin_tone_used": s.skin_tone_used,
            "results_count": len(s.recommended_products or []),
            "created_at": s.created_at,
        }
        for s in sessions
    ]


@router.get("/tryon-jobs")
def admin_list_tryon_jobs(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(VirtualTryOnJob)
        .order_by(VirtualTryOnJob.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": j.id,
            "user_email": j.user.email if j.user else None,
            "product_id": j.product_id,
            "product_name": j.product.name if j.product else None,
            "selected_size": j.selected_size,
            "provider_name": j.provider_name,
            "is_diffusion_ai": j.is_diffusion_ai,
            "status": j.status,
            "progress_percent": j.progress_percent,
            "inference_seconds": j.result.inference_seconds if j.result else None,
            "error_message": j.error_message,
            "created_at": j.created_at,
            "completed_at": j.completed_at,
        }
        for j in jobs
    ]
