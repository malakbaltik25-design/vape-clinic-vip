"""Shared helpers: settings, WhatsApp links, messages, slugs, formatting, uploads."""
from __future__ import annotations

import os
import re
import shutil
import uuid
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from flask import request

from app.extensions import db
from app.i18n import DEFAULT_LANG
from app.models import SiteSettings

ALLOWED_LANGS = ("ar",)
UPLOAD_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}


def setting(key, default=None):
    row = SiteSettings.query.filter_by(key=key).first()
    if row is None or row.value is None:
        return default
    return row.value


def setting_or(key, default=""):
    return setting(key, default)


def set_setting(key, value):
    row = SiteSettings.query.filter_by(key=key).first()
    if row is None:
        db.session.add(SiteSettings(key=key, value=value))
    else:
        row.value = value
    db.session.commit()


def fmt_money(value) -> str:
    """Format a price without inventing data: uses the stored value as-is."""
    if value is None:
        return ""
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)
    if d == d.to_integral():
        return f"{d:,.0f}"
    return f"{d:,.2f}"


def norm_phone(phone):
    """Normalize a phone number to digits (keeping a leading '+')."""
    if phone is None:
        return ""
    s = str(phone).strip()
    m = re.match(r"^\+?\d[\d\s\-()]*$", s)
    if m:
        s = s.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    return s


def wa_url(phone, message):
    """Build a pre-filled https://wa.me link. Properly URL-encoded."""
    if not phone:
        return "#"
    d = norm_phone(phone)
    if d and d[0] != "+":
        d = "+" + d
    text = quote(str(message or ""), safe="")
    return f"https://wa.me/{d}?text={text}"


def wa_contact(message):
    """Pre-filled link using the main WhatsApp number from settings."""
    return wa_url(setting_or("main_whatsapp", ""), message)


def slugify(text):
    """URL-friendly slug for product/category names."""
    import unicodedata

    t = unicodedata.normalize("NFKC", str(text or "")).strip().lower()
    t = re.sub(r"[^\w\s\-_]", "", t)
    t = re.sub(r"[\s\-_]+", "-", t).strip("-")
    return t or "item"


def unique_slug(model_class, base, column="slug"):
    """Return a slug that does not collide with existing rows."""
    candidate = slugify(base)
    existing = model_class.query.filter(getattr(model_class, column) == candidate).count()
    i = 1
    while existing > 0:
        candidate = f"{slugify(base)}-{i}"
        existing = model_class.query.filter(getattr(model_class, column) == candidate).count()
        i += 1
    return candidate


def detect_lang():
    """Pick the site language from query param, cookie or Accept-Language."""
    q = request.args.get("lang")
    if q in ALLOWED_LANGS:
        return q
    cookie = request.cookies.get("vape_store_lang")
    if cookie in ALLOWED_LANGS:
        return cookie
    accept = request.headers.get("Accept-Language", "")
    if "ar" in accept:
        return "ar"
    return DEFAULT_LANG


def site_url(path="/", lang=None):
    base = setting_or("site_url", "localhost:5000")
    return f"https://{base}{path}" if not base.startswith("http") else f"{base}{path}"


def product_page_url(product):
    base = setting_or("site_url", "localhost:5000")
    return f"https://{base}/products/{product.slug}"


# ---------------- WhatsApp message builders ----------------

def product_inquiry_message(product, page_url=None):
    cat = product.category.name if product.category else ""
    ref = product.sku or f"#{product.id}"
    url = page_url or product_page_url(product)
    return (
        f"Hello, I'm interested in {product.name}. "
        f"Is this product currently available? (Category: {cat}; Product ID: {ref})\n{url}"
    )


def maintenance_message():
    return "Hello, I'd like to request maintenance for my vape device. Please let me know the process and the store location."


def custom_order_message(name, category="", brand="", description="", page_url=None):
    base = setting_or("site_url", "localhost:5000")
    url = page_url or f"https://{base}/custom-orders"
    return (
        "Hello, I need a custom order. "
        f"Product: {name}"
        + (f" | Category: {category}" if category else "")
        + (f" | Brand: {brand}" if brand else "")
        + f" | Details: {description}\n{url}"
    )


def used_pods_message():
    base = setting_or("site_url", "localhost:5000")
    return (
        "Hello, I want to sell/trade a used vape device or pod. "
        f"Please tell me the process. ({base}/used-pods)"
    )


def branch_message(branch_name):
    base = setting_or("site_url", "localhost:5000")
    return f"Hello, I'm interested in the branch {branch_name}. ({base}/branches)"


# ---------------- Uploads ----------------

def _static_root():
    from app.config import UPLOADS_DIR

    return os.path.dirname(UPLOADS_DIR)


def save_upload(file, subdir):
    """Save an uploaded file under app/static/uploads/<subdir>.

    Returns a POSIX-style URL path (e.g. 'uploads/products/<uuid>.png')
    that is served by Flask as '/static/uploads/...'. Returns None if
    there is no usable upload. Never returns backslashes.
    """
    if not file or not getattr(file, "filename", ""):
        return None
    from app.config import UPLOADS_DIR

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in UPLOAD_EXTS:
        return None
    name = f"{uuid.uuid4().hex}{ext}"
    folder = os.path.join(UPLOADS_DIR, subdir)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    file.save(path)
    rel = os.path.relpath(path, _static_root())
    return rel.replace(os.sep, "/")


def img_url(file_path):
    """Normalize a stored image path to a served '/static/...' URL."""
    if not file_path:
        return None
    p = str(file_path).replace("\\", "/").strip()
    if p.startswith(("http://", "https://")):
        return p
    if p.startswith("/static/"):
        p = p[len("/static/"):]
    p = p.lstrip("/")
    return "/static/" + p


def migrate_uploads(app_static_folder):
    """Move any uploads saved in <root>/static/uploads into <app/static>/uploads.

    Fixes previously-saved files saved outside the served folder.
    Copies (does not delete originals) and normalizes DB file_path values.
    """
    project_root = os.path.dirname(os.path.dirname(app_static_folder))
    src = os.path.join(project_root, "static", "uploads")
    dst = os.path.join(app_static_folder, "uploads")
    if os.path.isdir(src):
        for dirpath, _, filenames in os.walk(src):
            for f in filenames:
                s = os.path.join(dirpath, f)
                rel = os.path.relpath(s, src)
                t = os.path.join(dst, rel)
                os.makedirs(os.path.dirname(t), exist_ok=True)
                if not os.path.exists(t):
                    shutil.copy2(s, t)

    # normalize existing DB paths (backslash -> forward slash, strip /static prefix)
    try:
        from app.models import ProductImage

        for img in ProductImage.query.all():
            if not img.file_path:
                continue
            p = img.file_path.replace("\\", "/").strip()
            if p.startswith("/static/"):
                p = p[len("/static/"):]
            p = p.lstrip("/")
            if p != img.file_path:
                img.file_path = p
        db.session.commit()
    except Exception:
        db.session.rollback()
