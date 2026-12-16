"""
Comprehensive automated API, AI pipeline, security, and end-to-end workflow tests for VESTIQ.

Tests cover:
  - Registration, Login, Logout revocation
  - Customer photo upload, consent requirement, format/size validation, private access control
  - Objective CV visual analysis & manual skin-tone correction
  - Catalogue search/filtering, Admin RBAC CRUD, CSV import & export
  - Hybrid AI Recommendation filtering, ranking, DB integrity (never inventing product IDs)
  - Virtual Try-On size/availability validation, job creation, inference, status, result & comparison download
  - Full end-to-end customer journey
"""

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.config import get_settings
from backend.database import Base, SessionLocal, engine
from backend.main import app
from backend.models import Product

settings = get_settings()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _make_png_bytes(width=512, height=768, color=(200, 165, 138)) -> bytes:
    img = Image.new("RGB", (width, height), (242, 238, 232))
    # Paint a centered person-like silhouette so CV analysis & pose-warp have realistic structure
    from PIL import ImageDraw

    d = ImageDraw.Draw(img)
    cx = width // 2
    d.ellipse([cx - 42, 70, cx + 42, 165], fill=color)
    d.rectangle([cx - 85, 190, cx + 85, 420], fill=(45, 60, 85))
    d.rectangle([cx - 70, 420, cx + 70, 700], fill=(35, 38, 46))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_seeded_demo_catalogue(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["app"] == "VESTIQ"

    prod_res = client.get("/api/products")
    assert prod_res.status_code == 200
    data = prod_res.json()
    assert data["total"] >= 36
    assert all(p["is_demo_data"] is True for p in data["items"] if p["id"].startswith("VQ-"))


def test_registration_login_and_logout_revocation(client: TestClient):
    import uuid

    email = f"pytest_{uuid.uuid4().hex[:8]}@vestiq.test"
    reg = client.post(
        "/api/auth/register",
        json={"full_name": "Test Customer", "email": email, "password": "StrongPassword123"},
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "customer"

    # Profile accessible with token
    prof = client.get("/api/users/profile", headers=_auth_header(token))
    assert prof.status_code == 200
    assert prof.json()["email"] == email

    # Logout revokes token
    out = client.post("/api/auth/logout", headers=_auth_header(token))
    assert out.status_code == 200

    prof_after = client.get("/api/users/profile", headers=_auth_header(token))
    assert prof_after.status_code == 401

    # Login issues fresh token
    login = client.post("/api/auth/login", json={"email": email, "password": "StrongPassword123"})
    assert login.status_code == 200
    assert login.json()["access_token"] != token


def test_image_upload_consent_validation_and_privacy(client: TestClient):
    # Login as seeded demo customer
    login = client.post(
        "/api/auth/login",
        json={"email": "customer@vestiq.demo", "password": "VestIQDemo2026!"},
    )
    assert login.status_code == 200
    cust_token = login.json()["access_token"]

    png_bytes = _make_png_bytes()

    # 1. Must reject without explicit consent
    no_consent = client.post(
        "/api/images/upload",
        headers=_auth_header(cust_token),
        files={"file": ("portrait.png", png_bytes, "image/png")},
        data={"consent_given": "false"},
    )
    assert no_consent.status_code == 400

    # 2. Must reject invalid extension
    bad_ext = client.post(
        "/api/images/upload",
        headers=_auth_header(cust_token),
        files={"file": ("script.txt", b"not an image", "text/plain")},
        data={"consent_given": "true"},
    )
    assert bad_ext.status_code == 400

    # 3. Must reject tiny image (<128px)
    tiny_png = _make_png_bytes(64, 64)
    tiny_res = client.post(
        "/api/images/upload",
        headers=_auth_header(cust_token),
        files={"file": ("tiny.png", tiny_png, "image/png")},
        data={"consent_given": "true"},
    )
    assert tiny_res.status_code == 400

    # 4. Valid upload succeeds and runs CV analysis
    up = client.post(
        "/api/images/upload",
        headers=_auth_header(cust_token),
        files={"file": ("portrait.png", png_bytes, "image/png")},
        data={"consent_given": "true"},
    )
    assert up.status_code == 201, up.text
    img_data = up.json()
    image_id = img_data["id"]
    assert img_data["consent_given"] is True
    assert img_data["analysis_status"] == "completed"
    assert img_data["skin_tone_estimated"] is not None

    # 5. Private image requires auth and blocks other customers
    unauth = client.get(f"/api/images/{image_id}")
    assert unauth.status_code == 401

    import uuid

    other_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Other User",
            "email": f"other_{uuid.uuid4().hex[:8]}@vestiq.test",
            "password": "Password123",
        },
    )
    other_token = other_reg.json()["access_token"]
    forbidden = client.get(f"/api/images/{image_id}", headers=_auth_header(other_token))
    assert forbidden.status_code == 403

    # 6. Manual skin-tone correction works
    patch = client.put(
        f"/api/images/{image_id}/analysis",
        headers=_auth_header(cust_token),
        json={"skin_tone_manual": "Tan / Olive"},
    )
    assert patch.status_code == 200
    assert patch.json()["skin_tone_manual"] == "Tan / Olive"

    # 7. Delete image cleans up
    dele = client.delete(f"/api/images/{image_id}", headers=_auth_header(cust_token))
    assert dele.status_code == 200
    gone = client.get(f"/api/images/{image_id}", headers=_auth_header(cust_token))
    assert gone.status_code == 404


def test_admin_authorization_catalogue_crud_and_csv_import_export(client: TestClient):
    cust_login = client.post(
        "/api/auth/login",
        json={"email": "customer@vestiq.demo", "password": "VestIQDemo2026!"},
    )
    cust_token = cust_login.json()["access_token"]

    # Customer cannot access admin routes
    r_forbid = client.get("/api/admin/overview", headers=_auth_header(cust_token))
    assert r_forbid.status_code == 403

    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@vestiq.demo", "password": "VestIQAdmin2026!"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    # Overview
    ov = client.get("/api/admin/overview", headers=_auth_header(admin_token))
    assert ov.status_code == 200
    assert ov.json()["metrics"]["total_products"] >= 36

    # Create product
    new_prod = client.post(
        "/api/admin/products",
        headers=_auth_header(admin_token),
        json={
            "id": "VQ-TEST-901",
            "name": "Pytest Cashmere Overcoat",
            "description": "Test cashmere overcoat for automated verification.",
            "category": "Formal wear",
            "subcategory": "Overcoat",
            "color": "Camel",
            "fabric": "Pure Cashmere",
            "style": "Quiet Luxury",
            "occasion": "Formal, Office",
            "available_sizes": ["S", "M", "L"],
            "price": 320.0,
            "is_available": True,
            "garment_type": "upper_body",
            "is_demo_data": False,
        },
    )
    assert new_prod.status_code == 201, new_prod.text
    assert new_prod.json()["id"] == "VQ-TEST-901"

    # Update product
    upd = client.put(
        "/api/admin/products/VQ-TEST-901",
        headers=_auth_header(admin_token),
        json={"price": 335.0, "is_available": False},
    )
    assert upd.status_code == 200
    assert upd.json()["price"] == 335.0
    assert upd.json()["is_available"] is False

    # CSV Export
    exp = client.get("/api/admin/products/export", headers=_auth_header(admin_token))
    assert exp.status_code == 200
    assert "VQ-TEST-901" in exp.text

    # CSV Import
    csv_payload = (
        "id,name,description,category,subcategory,color,fabric,style,occasion,available_sizes,price,is_available,garment_type,is_demo_data\n"
        "VQ-CSV-902,Pytest Linen Kurta,CSV imported linen kurta,Ethnic wear,Kurta,Ivory,Linen,Minimal,Festive,M|L,89.0,true,upper_body,false\n"
    ).encode("utf-8")
    imp = client.post(
        "/api/admin/products/import",
        headers=_auth_header(admin_token),
        files={"file": ("import.csv", csv_payload, "text/csv")},
    )
    assert imp.status_code == 200, imp.text
    assert imp.json()["created"] + imp.json()["updated"] >= 1

    # Cleanup test products
    assert client.delete("/api/admin/products/VQ-TEST-901", headers=_auth_header(admin_token)).status_code == 200
    assert client.delete("/api/admin/products/VQ-CSV-902", headers=_auth_header(admin_token)).status_code == 200


def test_full_end_to_end_customer_workflow_recommendations_and_virtual_tryon(client: TestClient):
    # 1. Login as demo customer
    login = client.post(
        "/api/auth/login",
        json={"email": "customer@vestiq.demo", "password": "VestIQDemo2026!"},
    )
    token = login.json()["access_token"]

    # 2. Load synthetic demo portrait (or upload photo) with consent
    demo_up = client.post(
        "/api/images/demo-portrait",
        headers=_auth_header(token),
        data={"variant": "medium", "consent_given": "true"},
    )
    assert demo_up.status_code == 201, demo_up.text
    image_id = demo_up.json()["id"]

    # 3. Generate AI Recommendations for Formal / Office occasion
    rec_res = client.post(
        "/api/recommendations",
        headers=_auth_header(token),
        json={
            "image_id": image_id,
            "occasion": "Formal",
            "theme": "Executive Evening",
            "preferred_colors": ["Midnight Blue", "Charcoal", "Pure White"],
            "preferred_style": "Classic Tailored",
            "preferred_size": "M",
            "budget_min": 50.0,
            "budget_max": 300.0,
            "top_k": 6,
        },
    )
    assert rec_res.status_code == 201, rec_res.text
    sess = rec_res.json()
    session_id = sess["id"]
    recs = sess["recommendations"]
    assert len(recs) >= 1

    # Verify strict DB integrity: every recommended product exists in DB and is available
    db = SessionLocal()
    try:
        db_ids = {p.id for p in db.query(Product).all()}
        unavail_ids = {p.id for p in db.query(Product).filter(Product.is_available.is_(False)).all()}
    finally:
        db.close()

    for item in recs:
        pid = item["product"]["id"]
        assert pid in db_ids, f"Recommended non-existent product {pid}"
        assert pid not in unavail_ids, f"Recommended unavailable product {pid}"
        assert item["explanation"]

    # Verify session retrieval
    get_sess = client.get(f"/api/recommendations/{session_id}", headers=_auth_header(token))
    assert get_sess.status_code == 200
    assert get_sess.json()["id"] == session_id

    # 4. Verify unavailable product & invalid size are rejected by Virtual Try-On
    bad_unavail = client.post(
        "/api/virtual-tryon",
        headers=_auth_header(token),
        json={"image_id": image_id, "product_id": "VQ-ETHN-027", "selected_size": "M"},
    )
    assert bad_unavail.status_code == 400

    chosen = recs[0]["product"]
    chosen_size = "M" if "M" in chosen["available_sizes"] else chosen["available_sizes"][0]

    bad_size = client.post(
        "/api/virtual-tryon",
        headers=_auth_header(token),
        json={"image_id": image_id, "product_id": chosen["id"], "selected_size": "XXXXL"},
    )
    assert bad_size.status_code == 400

    # 5. Run real Virtual Try-On job (local CPU Pose-Warp)
    tryon_res = client.post(
        "/api/virtual-tryon",
        headers=_auth_header(token),
        json={
            "image_id": image_id,
            "product_id": chosen["id"],
            "selected_size": chosen_size,
            "provider": "cpu_pose_warp",
        },
    )
    assert tryon_res.status_code == 201, tryon_res.text
    job = tryon_res.json()
    job_id = job["id"]
    assert job["status"] == "completed"
    assert job["progress_percent"] == 100
    assert job["disclaimer"]

    # 5b. Verify PhotoRoom Virtual Model API (Sandbox) + Pose + Scene + Outfit Change chaining
    pr_res = client.post(
        "/api/virtual-tryon",
        headers=_auth_header(token),
        json={
            "image_id": image_id,
            "product_id": chosen["id"],
            "selected_size": chosen_size,
            "provider": "photoroom_sandbox",
            "pose": "standing",
            "scene": "studio",
        },
    )
    assert pr_res.status_code == 201, pr_res.text
    pr_job = pr_res.json()
    assert pr_job["status"] == "completed"
    assert pr_job["provider_name"] == "photoroom_sandbox"

    promote = client.post(
        f"/api/virtual-tryon/{pr_job['id']}/use-as-portrait",
        headers=_auth_header(token),
    )
    assert promote.status_code == 201, promote.text
    assert promote.json()["consent_given"] is True

    # 6. Check job status & download generated result + comparison images
    job_status = client.get(f"/api/virtual-tryon/{job_id}", headers=_auth_header(token))
    assert job_status.status_code == 200
    assert job_status.json()["status"] == "completed"

    dl_res = client.get(
        f"/api/virtual-tryon/{job_id}/result?download=true",
        headers=_auth_header(token),
    )
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"].startswith("image/png")
    assert "attachment" in dl_res.headers.get("content-disposition", "")
    assert len(dl_res.content) > 5000

    comp_res = client.get(
        f"/api/virtual-tryon/{job_id}/result?view=comparison",
        headers=_auth_header(token),
    )
    assert comp_res.status_code == 200
    assert len(comp_res.content) > 5000

    # 7. Save outfit and verify customer dashboard history
    save_res = client.post(
        "/api/users/saved-outfits",
        headers=_auth_header(token),
        json={"product_id": chosen["id"], "tryon_job_id": job_id, "selected_size": chosen_size},
    )
    assert save_res.status_code == 201

    hist = client.get("/api/users/sessions", headers=_auth_header(token))
    assert hist.status_code == 200
    assert any(s["id"] == session_id for s in hist.json()["recommendation_sessions"])
    assert any(j["id"] == job_id for j in hist.json()["tryon_jobs"])

    saved = client.get("/api/users/saved-outfits", headers=_auth_header(token))
    assert saved.status_code == 200
    assert any(o["tryon_job_id"] == job_id for o in saved.json())
