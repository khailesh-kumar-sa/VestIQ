"""
Database initialization & automatic DEMO DATA seeding for VESTIQ.

Creates:
  - Roles: `customer`, `admin`
  - Demo Accounts:
      Customer: customer@vestiq.demo / VestIQDemo2026!
      Admin:    admin@vestiq.demo    / VestIQAdmin2026!
  - 36 original DEMO DATA products across all required fashion categories
    (Shirts, T-shirts, Trousers, Jeans, Dresses, Kurtis, Sarees,
    Ethnic wear, Formal wear, Party wear, Wedding wear), each with generated
    studio imagery and transparent RGBA cutouts.
  - 3 synthetic demo customer studio portraits in `sample_data/customers/`
  - A sample CSV catalogue snapshot in `sample_data/demo_catalogue.csv`
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models import (
    CustomerProfile,
    Product,
    ProductAttribute,
    ProductImage,
    Role,
    User,
)
from backend.security import hash_password
from backend.services.asset_generator import (
    generate_customer_demo_portrait,
    generate_product_image,
)

settings = get_settings()

DEMO_PRODUCTS_CATALOGUE: List[Dict[str, Any]] = [
    # --- SHIRTS (4) ---
    {
        "id": "VQ-SHRT-001",
        "name": "Atelier Crisp Poplin Dress Shirt",
        "description": "DEMO DATA: Tailored architectural-collar shirt crafted in breathable long-staple Egyptian cotton poplin for crisp office and formal silhouettes.",
        "category": "Shirts",
        "subcategory": "Formal Shirt",
        "color": "Pure White",
        "fabric": "Cotton Poplin",
        "style": "Modern Minimalist",
        "occasion": "Office, Formal",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 78.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-SHRT-002",
        "name": "Riviera Relaxed Linen Camp Shirt",
        "description": "DEMO DATA: Softly draped European flax linen shirt featuring a clean camp collar and breathable weave for daytime casual styling.",
        "category": "Shirts",
        "subcategory": "Casual Shirt",
        "color": "Ivory",
        "fabric": "European Linen",
        "style": "Resort Minimal",
        "occasion": "Casual, Party",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 84.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-SHRT-003",
        "name": "Nocturne Silk-Touch Evening Shirt",
        "description": "DEMO DATA: Fluid satin-finish button-down in deep obsidian with tonal buttons, designed for cocktail evenings and smart-formal layering.",
        "category": "Shirts",
        "subcategory": "Evening Shirt",
        "color": "Obsidian Black",
        "fabric": "Mulberry Silk Blend",
        "style": "Sleek Contemporary",
        "occasion": "Party, Formal, Office",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 115.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-SHRT-004",
        "name": "Sartorial Chambray Oxford Shirt",
        "description": "DEMO DATA: Structured button-down in sky-blue brushed oxford cotton with subtle contrast stitching for smart-casual and office days.",
        "category": "Shirts",
        "subcategory": "Oxford Shirt",
        "color": "Sky Blue",
        "fabric": "Brushed Oxford Cotton",
        "style": "Classic Tailored",
        "occasion": "Office, Casual",
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "price": 72.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    # --- T-SHIRTS (3) ---
    {
        "id": "VQ-TSHT-005",
        "name": "Monolith Heavyweight Supima Tee",
        "description": "DEMO DATA: Clean crew-neck t-shirt knitted from 240gsm Supima cotton jersey with an elevated structured drape.",
        "category": "T-shirts",
        "subcategory": "Crew Neck Tee",
        "color": "Charcoal",
        "fabric": "Supima Cotton Jersey",
        "style": "Modern Minimalist",
        "occasion": "Casual",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 42.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-TSHT-006",
        "name": "Essential Ivory Knit T-Shirt",
        "description": "DEMO DATA: Minimalist breathable organic cotton tee in warm ivory designed to pair effortlessly with tailored trousers or denim.",
        "category": "T-shirts",
        "subcategory": "Essential Tee",
        "color": "Off-White",
        "fabric": "Organic Cotton Knit",
        "style": "Minimalist Chic",
        "occasion": "Casual, Office",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 38.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-TSHT-007",
        "name": "Botanical Sage Mercerized Tee",
        "description": "DEMO DATA: Silky mercerized cotton tee in muted sage green offering refined sheen and cool comfort for relaxed weekends.",
        "category": "T-shirts",
        "subcategory": "Mercerized Tee",
        "color": "Sage Green",
        "fabric": "Mercerized Cotton",
        "style": "Quiet Luxury",
        "occasion": "Casual",
        "available_sizes": ["S", "M", "L"],
        "price": 49.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    # --- TROUSERS (3) ---
    {
        "id": "VQ-TRSR-008",
        "name": "Savile Pleated Wool-Blend Trousers",
        "description": "DEMO DATA: High-rise single-pleat tailored trousers in slate grey wool twill with crisp front crease for boardroom and formal events.",
        "category": "Trousers",
        "subcategory": "Tailored Trousers",
        "color": "Slate Grey",
        "fabric": "Merino Wool Blend",
        "style": "Classic Tailored",
        "occasion": "Office, Formal",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 128.00,
        "is_available": True,
        "garment_type": "lower_body",
    },
    {
        "id": "VQ-TRSR-009",
        "name": "Camel Architectural Wide-Leg Chinos",
        "description": "DEMO DATA: Refined wide-leg cotton-twill trousers in warm camel with clean concealed hook closure for smart-casual polish.",
        "category": "Trousers",
        "subcategory": "Wide-Leg Chinos",
        "color": "Camel",
        "fabric": "Structured Cotton Twill",
        "style": "Modern Minimalist",
        "occasion": "Office, Casual",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 96.00,
        "is_available": True,
        "garment_type": "lower_body",
    },
    {
        "id": "VQ-TRSR-010",
        "name": "Midnight Tapered Evening Trousers",
        "description": "DEMO DATA: Sleek tapered trousers in midnight blue viscose-crepe featuring crisp side-seam drape for formal dinners.",
        "category": "Trousers",
        "subcategory": "Evening Trousers",
        "color": "Midnight Blue",
        "fabric": "Viscose Crepe",
        "style": "Sleek Contemporary",
        "occasion": "Formal, Party, Office",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 118.00,
        "is_available": True,
        "garment_type": "lower_body",
    },
    # --- JEANS (3) ---
    {
        "id": "VQ-JEAN-011",
        "name": "Selvedge Straight Indigo Jeans",
        "description": "DEMO DATA: Classic mid-rise straight-leg selvedge denim in deep indigo wash with gold contrast topstitching.",
        "category": "Jeans",
        "subcategory": "Straight Denim",
        "color": "Indigo Denim",
        "fabric": "Japanese Selvedge Denim",
        "style": "Heritage Casual",
        "occasion": "Casual",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 110.00,
        "is_available": True,
        "garment_type": "lower_body",
    },
    {
        "id": "VQ-JEAN-012",
        "name": "Obsidian Sculpted Slim Denim",
        "description": "DEMO DATA: Clean tonal black stretch denim with minimal hardware for elevated casual and evening smart-casual pairings.",
        "category": "Jeans",
        "subcategory": "Slim Jeans",
        "color": "Obsidian Black",
        "fabric": "Stretch Cotton Denim",
        "style": "Sleek Contemporary",
        "occasion": "Casual, Party",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 98.00,
        "is_available": True,
        "garment_type": "lower_body",
    },
    {
        "id": "VQ-JEAN-013",
        "name": "Ecru Ivory Relaxed Tapered Jeans",
        "description": "DEMO DATA: Heavyweight unbleached cotton denim in warm ivory ecru for effortless minimalist daywear.",
        "category": "Jeans",
        "subcategory": "Tapered Denim",
        "color": "Sand Beige",
        "fabric": "Organic Bull Denim",
        "style": "Resort Minimal",
        "occasion": "Casual",
        "available_sizes": ["S", "M", "L"],
        "price": 102.00,
        "is_available": True,
        "garment_type": "lower_body",
    },
    # --- DRESSES (4) ---
    {
        "id": "VQ-DRES-014",
        "name": "Emerald Pleated Midi Dress",
        "description": "DEMO DATA: Fluid emerald satin-crepe midi dress with defined waist seam and graceful sunray pleats.",
        "category": "Dresses",
        "subcategory": "Midi Dress",
        "color": "Emerald",
        "fabric": "Satin Crepe",
        "style": "Quiet Luxury",
        "occasion": "Party, Formal, Festive",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 165.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-DRES-015",
        "name": "Blush Rose Asymmetric Slip Dress",
        "description": "DEMO DATA: Bias-cut mulberry satin slip dress in soft blush rose, tailored for evening celebrations and cocktail receptions.",
        "category": "Dresses",
        "subcategory": "Cocktail Dress",
        "color": "Blush Rose",
        "fabric": "Mulberry Silk Satin",
        "style": "Romantic Minimal",
        "occasion": "Party, Wedding",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 178.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-DRES-016",
        "name": "Terracotta Belted Linen Sundress",
        "description": "DEMO DATA: Breathable A-line linen midi dress in sunlit terracotta with structured bodice for daytime gatherings.",
        "category": "Dresses",
        "subcategory": "Day Dress",
        "color": "Terracotta",
        "fabric": "Linen Cotton",
        "style": "Resort Minimal",
        "occasion": "Casual",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 122.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-DRES-017",
        "name": "Noir Architectural Shift Dress",
        "description": "DEMO DATA: Knee-length structured shift dress in obsidian crepe, refined for executive officewear and evening transitions.",
        "category": "Dresses",
        "subcategory": "Work Dress",
        "color": "Obsidian Black",
        "fabric": "Structured Ponte Crepe",
        "style": "Modern Minimalist",
        "occasion": "Office, Formal",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 148.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    # --- KURTIS (3) ---
    {
        "id": "VQ-KURT-018",
        "name": "Ivory Chikankari Embroidered Kurti",
        "description": "DEMO DATA: Hand-inspired tonal embroidered cotton-silk kurti in warm ivory with subtle yoke motif and side slits.",
        "category": "Kurtis",
        "subcategory": "Straight Kurti",
        "color": "Ivory",
        "fabric": "Cotton Silk",
        "style": "Artisanal Heritage",
        "occasion": "Traditional, Ethnic, Office, Festive",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 68.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-KURT-019",
        "name": "Mustard Zari-Yoke Chanderi Kurti",
        "description": "DEMO DATA: Luminous mustard-gold Chanderi silk-blend kurti with delicate metallic zari neckline detailing for daytime festivities.",
        "category": "Kurtis",
        "subcategory": "Festive Kurti",
        "color": "Mustard",
        "fabric": "Chanderi Silk Blend",
        "style": "Festive Classic",
        "occasion": "Festive, Ethnic, Traditional",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 76.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-KURT-020",
        "name": "Plum Velvet-Trim Anarkali Kurti",
        "description": "DEMO DATA: Deep plum modal-silk kurti featuring refined gold thread embroidery at the yoke for evening cultural gatherings.",
        "category": "Kurtis",
        "subcategory": "Anarkali Kurti",
        "color": "Plum",
        "fabric": "Modal Silk",
        "style": "Regal Traditional",
        "occasion": "Ethnic, Festive, Party",
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "price": 92.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    # --- SAREES (3) ---
    {
        "id": "VQ-SARE-021",
        "name": "Crimson Banarasi Silk Heritage Saree",
        "description": "DEMO DATA: Classic crimson woven Banarasi silk saree adorned with antique gold zari border and intricate pallu weave.",
        "category": "Sarees",
        "subcategory": "Banarasi Saree",
        "color": "Crimson",
        "fabric": "Pure Banarasi Silk",
        "style": "Regal Traditional",
        "occasion": "Wedding, Traditional, Festive, Ethnic",
        "available_sizes": ["Free Size"],
        "price": 265.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-SARE-022",
        "name": "Champagne Gold Organza Zari Saree",
        "description": "DEMO DATA: Featherlight champagne gold tissue-organza saree with subtle metallic sheen for modern receptions and sangeet nights.",
        "category": "Sarees",
        "subcategory": "Organza Saree",
        "color": "Champagne Gold",
        "fabric": "Silk Organza",
        "style": "Contemporary Ethnic",
        "occasion": "Wedding, Party, Festive",
        "available_sizes": ["Free Size"],
        "price": 225.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-SARE-023",
        "name": "Emerald Kanjeevaram Border Saree",
        "description": "DEMO DATA: Rich emerald handloom-style silk saree finished with luminous temple-gold border for ceremonial occasions.",
        "category": "Sarees",
        "subcategory": "Kanjeevaram Saree",
        "color": "Emerald",
        "fabric": "Mulberry Silk",
        "style": "Artisanal Heritage",
        "occasion": "Traditional, Wedding, Ethnic, Festive",
        "available_sizes": ["Free Size"],
        "price": 280.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    # --- ETHNIC WEAR (4) ---
    {
        "id": "VQ-ETHN-024",
        "name": "Saffron Gold Silk Kurta Ensemble",
        "description": "DEMO DATA: Tailored mandarin-collar raw silk kurta in saffron gold with tonal placket embroidery for pujas and festivities.",
        "category": "Ethnic wear",
        "subcategory": "Silk Kurta",
        "color": "Saffron Gold",
        "fabric": "Raw Silk",
        "style": "Festive Classic",
        "occasion": "Festive, Ethnic, Traditional",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 135.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-ETHN-025",
        "name": "Burgundy Embroidered Nehru Bandhgala",
        "description": "DEMO DATA: Structured deep burgundy raw-silk bandhgala jacket featuring subtle antique brass buttons for evening ethnic elegance.",
        "category": "Ethnic wear",
        "subcategory": "Bandhgala Jacket",
        "color": "Burgundy",
        "fabric": "Raw Silk Jacquard",
        "style": "Regal Traditional",
        "occasion": "Ethnic, Wedding, Festive, Party",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 195.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-ETHN-026",
        "name": "Olive Handloom Tunic Kurta",
        "description": "DEMO DATA: Minimalist handloom cotton-linen kurta in earthy olive green designed for cultural daytime occasions.",
        "category": "Ethnic wear",
        "subcategory": "Handloom Kurta",
        "color": "Olive",
        "fabric": "Handloom Cotton Linen",
        "style": "Artisanal Heritage",
        "occasion": "Traditional, Ethnic, Casual",
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "price": 88.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-ETHN-027",
        "name": "Espresso Velvet Embroidered Sherwani Tunic",
        "description": "DEMO DATA: Limited archival ethnic tunic in rich espresso silk-velvet (currently marked unavailable to demonstrate stock filtering).",
        "category": "Ethnic wear",
        "subcategory": "Archival Tunic",
        "color": "Espresso",
        "fabric": "Silk Velvet",
        "style": "Regal Traditional",
        "occasion": "Wedding, Ethnic",
        "available_sizes": ["M", "L"],
        "price": 290.00,
        "is_available": False,
        "garment_type": "upper_body",
    },
    # --- FORMAL WEAR (3) ---
    {
        "id": "VQ-FORM-028",
        "name": "Midnight Single-Breasted Wool Blazer",
        "description": "DEMO DATA: Precision-cut midnight navy blazer in superfine Italian-style wool with structured shoulders and peak lapel.",
        "category": "Formal wear",
        "subcategory": "Tailored Blazer",
        "color": "Midnight Blue",
        "fabric": "Superfine Merino Wool",
        "style": "Classic Tailored",
        "occasion": "Formal, Office",
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "price": 245.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-FORM-029",
        "name": "Charcoal Double-Weave Executive Suit Jacket",
        "description": "DEMO DATA: Crisp charcoal tailored suit jacket engineered for executive presentations and formal ceremonies.",
        "category": "Formal wear",
        "subcategory": "Suit Jacket",
        "color": "Charcoal",
        "fabric": "Wool Gabardine",
        "style": "Modern Minimalist",
        "occasion": "Formal, Office",
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "price": 260.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-FORM-030",
        "name": "Sand Beige Linen Structured Blazer",
        "description": "DEMO DATA: Unlined tailored summer blazer in sand beige linen-wool blend for daytime formal and smart office looks.",
        "category": "Formal wear",
        "subcategory": "Linen Blazer",
        "color": "Sand Beige",
        "fabric": "Linen Wool Blend",
        "style": "Quiet Luxury",
        "occasion": "Office, Formal, Casual",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 210.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    # --- PARTY WEAR (3) ---
    {
        "id": "VQ-PRTY-031",
        "name": "Obsidian Velvet Tuxedo Jacket",
        "description": "DEMO DATA: Plush obsidian cotton-velvet evening jacket with tonal satin shawl lapel for gala nights and cocktail parties.",
        "category": "Party wear",
        "subcategory": "Evening Jacket",
        "color": "Obsidian Black",
        "fabric": "Cotton Silk Velvet",
        "style": "Sleek Contemporary",
        "occasion": "Party, Formal",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 255.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-PRTY-032",
        "name": "Burgundy Draped Satin Cocktail Gown",
        "description": "DEMO DATA: Floor-skimming burgundy satin evening gown featuring sculptural waist pleats and fluid movement.",
        "category": "Party wear",
        "subcategory": "Evening Gown",
        "color": "Burgundy",
        "fabric": "Heavy Silk Satin",
        "style": "Quiet Luxury",
        "occasion": "Party, Wedding, Formal",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 295.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-PRTY-033",
        "name": "Navy Silk-Blend Cocktail Dress",
        "description": "DEMO DATA: Sleeveless sculpted midi cocktail dress in deep navy silk-crepe for evening receptions and celebrations.",
        "category": "Party wear",
        "subcategory": "Cocktail Dress",
        "color": "Navy",
        "fabric": "Silk Crepe",
        "style": "Modern Minimalist",
        "occasion": "Party, Formal",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 185.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    # --- WEDDING WEAR (3) ---
    {
        "id": "VQ-WEDD-034",
        "name": "Ivory Gold-Embroidered Bridal Sherwani",
        "description": "DEMO DATA: Ceremonial ivory raw-silk sherwani with fine gold mandarin-collar embroidery for weddings and grand receptions.",
        "category": "Wedding wear",
        "subcategory": "Sherwani",
        "color": "Ivory",
        "fabric": "Pure Raw Silk",
        "style": "Regal Traditional",
        "occasion": "Wedding, Traditional, Ethnic",
        "available_sizes": ["S", "M", "L", "XL"],
        "price": 395.00,
        "is_available": True,
        "garment_type": "upper_body",
    },
    {
        "id": "VQ-WEDD-035",
        "name": "Crimson Zardosi Heritage Lehenga Gown",
        "description": "DEMO DATA: Opulent flared bridal lehenga gown in rich crimson silk-brocade with luminous gold borders for wedding ceremonies.",
        "category": "Wedding wear",
        "subcategory": "Bridal Lehenga",
        "color": "Crimson",
        "fabric": "Silk Brocade",
        "style": "Regal Traditional",
        "occasion": "Wedding, Festive, Ethnic",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 440.00,
        "is_available": True,
        "garment_type": "full_body",
    },
    {
        "id": "VQ-WEDD-036",
        "name": "Champagne Silk Reception Gown",
        "description": "DEMO DATA: Sculptural champagne gold silk-mikado reception gown blending contemporary tailoring with ceremonial radiance.",
        "category": "Wedding wear",
        "subcategory": "Reception Gown",
        "color": "Champagne Gold",
        "fabric": "Silk Mikado",
        "style": "Quiet Luxury",
        "occasion": "Wedding, Party, Formal",
        "available_sizes": ["XS", "S", "M", "L"],
        "price": 360.00,
        "is_available": True,
        "garment_type": "full_body",
    },
]


def _write_sample_catalogue_csv(csv_path: Path) -> None:
    """Export initial demo catalogue to sample_data/demo_catalogue.csv."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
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
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in DEMO_PRODUCTS_CATALOGUE:
            writer.writerow(
                {
                    "id": item["id"],
                    "name": item["name"],
                    "description": item["description"],
                    "category": item["category"],
                    "subcategory": item["subcategory"],
                    "color": item["color"],
                    "fabric": item["fabric"],
                    "style": item["style"],
                    "occasion": item["occasion"],
                    "available_sizes": "|".join(item["available_sizes"]),
                    "price": item["price"],
                    "is_available": item["is_available"],
                    "garment_type": item["garment_type"],
                    "is_demo_data": True,
                }
            )


def seed_database(db: Session) -> None:
    """Idempotently seed roles, demo accounts, demo assets, and 36 demo products."""
    # 1. Roles
    role_map: Dict[str, Role] = {}
    for rname, desc in [
        ("customer", "Standard VESTIQ customer account"),
        ("admin", "Catalogue & platform administrator"),
    ]:
        role = db.query(Role).filter(Role.name == rname).first()
        if not role:
            role = Role(name=rname, description=desc)
            db.add(role)
            db.flush()
        role_map[rname] = role

    # 2. Demo Users (Customer & Admin)
    demo_accounts = [
        (
            "customer@vestiq.demo",
            "Aria Mehta (Demo Customer)",
            "VestIQDemo2026!",
            "customer",
            {
                "preferred_size": "M",
                "preferred_style": "Modern Minimalist",
                "preferred_colors": ["Emerald", "Ivory", "Navy"],
                "skin_tone_category": "Intermediate / Medium",
                "budget_min": 50.0,
                "budget_max": 280.0,
            },
        ),
        (
            "admin@vestiq.demo",
            "VESTIQ Studio Admin",
            "VestIQAdmin2026!",
            "admin",
            None,
        ),
    ]

    for email, full_name, raw_pw, rname, prof_data in demo_accounts:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                full_name=full_name,
                hashed_password=hash_password(raw_pw),
                role_id=role_map[rname].id,
                is_active=True,
            )
            db.add(user)
            db.flush()
            if prof_data:
                profile = CustomerProfile(user_id=user.id, **prof_data)
                db.add(profile)
            else:
                db.add(CustomerProfile(user_id=user.id))

    # 3. Demo Customer Sample Portraits
    cust_dir = settings.sample_data_path / "customers"
    demo_portraits = [
        ("demo_customer_medium.png", (196, 152, 122), (34, 28, 26), (235, 232, 226), (42, 48, 60), "MEDIUM TONE"),
        ("demo_customer_light.png", (232, 198, 178), (92, 64, 44), (48, 52, 58), (32, 36, 44), "LIGHT TONE"),
        ("demo_customer_rich.png", (128, 86, 62), (24, 20, 20), (240, 238, 232), (38, 44, 54), "RICH TONE"),
    ]
    for fname, skin_rgb, hair_rgb, top_rgb, bot_rgb, lbl in demo_portraits:
        p = cust_dir / fname
        if not p.exists():
            generate_customer_demo_portrait(p, skin_rgb, hair_rgb, top_rgb, bot_rgb, lbl)

    # 4. Demo Products + Studio Images
    prod_dir = settings.sample_data_path / "products"
    for idx, item in enumerate(DEMO_PRODUCTS_CATALOGUE):
        img_path = prod_dir / f"{item['id']}.png"
        cutout_path = prod_dir / f"{item['id']}_cutout.png"
        if not img_path.exists() or not cutout_path.exists():
            generate_product_image(
                out_path=img_path,
                product_id=item["id"],
                name=item["name"],
                category=item["category"],
                subcategory=item["subcategory"],
                color_name=item["color"],
                fabric=item["fabric"],
                seed=100 + idx,
            )

        existing = db.query(Product).filter(Product.id == item["id"]).first()
        if not existing:
            product = Product(
                id=item["id"],
                name=item["name"],
                description=item["description"],
                category=item["category"],
                subcategory=item["subcategory"],
                color=item["color"],
                fabric=item["fabric"],
                style=item["style"],
                occasion=item["occasion"],
                available_sizes=item["available_sizes"],
                price=item["price"],
                is_available=item["is_available"],
                is_demo_data=True,
                garment_type=item["garment_type"],
                primary_image_path=str(img_path),
            )
            db.add(product)
            db.flush()

            db.add(
                ProductImage(
                    product_id=product.id,
                    image_path=str(img_path),
                    is_primary=True,
                )
            )
            for k, v in [
                ("data_origin", "DEMO DATA"),
                ("fabric_care", "Dry clean or gentle cold wash"),
                ("garment_region", item["garment_type"]),
            ]:
                db.add(ProductAttribute(product_id=product.id, key=k, value=v))

    _write_sample_catalogue_csv(settings.sample_data_path / "demo_catalogue.csv")
    db.commit()
