"""Public fashion catalogue browsing and product image endpoints."""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Product
from backend.schemas import ProductListResponse, ProductOut

router = APIRouter(prefix="/api/products", tags=["Fashion Catalogue"])


def serialize_product(p: Product) -> ProductOut:
    attrs = {a.key: a.value for a in (p.attributes or [])}
    return ProductOut(
        id=p.id,
        name=p.name,
        description=p.description,
        category=p.category,
        subcategory=p.subcategory,
        color=p.color,
        fabric=p.fabric,
        style=p.style,
        occasion=p.occasion,
        available_sizes=p.available_sizes or [],
        price=p.price,
        is_available=p.is_available,
        is_demo_data=p.is_demo_data,
        garment_type=p.garment_type,
        image_url=f"/api/products/{p.id}/image",
        attributes=attrs,
        created_at=p.created_at,
    )


@router.get("", response_model=ProductListResponse)
def list_products(
    q: Optional[str] = Query(None, description="Keyword search across name, description, fabric, color"),
    category: Optional[str] = Query(None),
    occasion: Optional[str] = Query(None),
    color: Optional[str] = Query(None),
    size: Optional[str] = Query(None),
    available_only: bool = Query(False),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Product)

    if available_only:
        query = query.filter(Product.is_available.is_(True))
    if category and category.lower() not in ("all", "any", ""):
        query = query.filter(Product.category.ilike(f"%{category}%"))
    if occasion and occasion.lower() not in ("all", "any", ""):
        query = query.filter(Product.occasion.ilike(f"%{occasion}%"))
    if color and color.lower() not in ("all", "any", ""):
        query = query.filter(Product.color.ilike(f"%{color}%"))
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Product.id.ilike(term),
                Product.name.ilike(term),
                Product.description.ilike(term),
                Product.category.ilike(term),
                Product.subcategory.ilike(term),
                Product.color.ilike(term),
                Product.fabric.ilike(term),
                Product.style.ilike(term),
                Product.occasion.ilike(term),
            )
        )

    rows = query.order_by(Product.created_at.desc(), Product.id.asc()).all()
    if size and size.lower() not in ("all", "any", ""):
        sz_low = size.strip().lower()
        rows = [
            r
            for r in rows
            if any(s.lower() == sz_low or s.lower() == "free size" for s in (r.available_sizes or []))
        ]

    return ProductListResponse(total=len(rows), items=[serialize_product(p) for p in rows])


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: str, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    return serialize_product(product)


@router.get("/{product_id}/image")
def get_product_image(product_id: str, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    p = Path(product.primary_image_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Product image missing on disk.")
    ext = p.suffix.lower()
    media = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/webp" if ext == ".webp" else "image/png")
    return FileResponse(path=str(p), media_type=media)
