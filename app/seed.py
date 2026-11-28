"""Default data seeding on first run (settings, branch, admin, categories)."""
from __future__ import annotations

from werkzeug.security import generate_password_hash

from app.config import Config
from app.extensions import db
from app.models import AdminUser, Branch, Category, SiteSettings
from app.utils import slugify

SEED_SETTINGS = {
    "site_name": "Vape Clinic VIP",
    "main_whatsapp": "+201099613585",
    "site_url": "localhost:5000",
    "contact_email": "",
    "main_phone": "+201099613585",
    "social_twitter": "",
    "social_telegram": "",
    "social_linkedin": "",
    "footer_text": "",
    "maintenance_form_url": "",
    "used_pods_form_url": "",
}

SEED_BRANCH = {
    "name": "Vape Clinic VIP",
    "address": "مدينة نصر، أسيوط",
    "map_link": "https://maps.app.goo.gl/7NkpX8R6s6CvvTsp9",
    "phone": "+201099613585",
    "whatsapp": "+201099613585",
    "hours": "9 صباحاً – 8 مساءً",
    "services": "صيانة الأجهزة، بيع الأجهزة الجديدة، شراء الأجهزة المستعملة",
    "is_active": True,
}

SEED_CATEGORIES = [
    ("New Devices", "box"),
    ("Used Devices", "refresh-cw"),
    ("Accessories", "plug"),
    ("Coils", "zap"),
    ("Other Products", "toolbox"),
]


def seed_if_empty():
    """Create default data only when the database is empty."""
    if not SiteSettings.query.first():
        for key, value in SEED_SETTINGS.items():
            db.session.add(SiteSettings(key=key, value=value))
    if not AdminUser.query.first():
        db.session.add(
            AdminUser(
                username=Config.ADMIN_USERNAME,
                password_hash=generate_password_hash(Config.ADMIN_PASSWORD, method="pbkdf2:sha256"),
            )
        )
    if not Branch.query.first():
        db.session.add(Branch(**SEED_BRANCH))
    if not Category.query.count():
        for name, icon in SEED_CATEGORIES:
            db.session.add(Category(name=name, slug=slugify(name), icon=icon, is_active=True))
    db.session.commit()
