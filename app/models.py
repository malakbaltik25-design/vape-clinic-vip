"""SQLAlchemy models for the vape store platform."""
from datetime import datetime, timezone

from app.extensions import db


from flask_login import UserMixin


def _now():
    return datetime.now(timezone.utc)


class SiteSettings(db.Model):
    """Key/value table for editable site settings (store name, numbers, forms, etc.)."""

    __tablename__ = "site_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<SiteSettings {self.key}>"


class Branch(db.Model):
    """Physical store branches."""

    __tablename__ = "branches"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.Text, nullable=False)
    map_link = db.Column(db.String(500), nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    whatsapp = db.Column(db.String(50), nullable=True)
    hours = db.Column(db.Text, nullable=True)
    services = db.Column(db.Text, nullable=True)  # comma-separated list
    image_url = db.Column(db.String(500), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)

    def services_list(self):
        return [s.strip() for s in (self.services or "").split(",") if s.strip()]

    def __repr__(self):
        return f"<Branch {self.id}: {self.name}>"


class Category(db.Model):
    """Product categories (New Devices, Used Devices, Accessories, Coils, ...)."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(50), nullable=True)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f"<Category {self.id}: {self.name}>"


class Product(db.Model):
    """Catalogue products: devices, accessories, coils, ... New or Used."""

    __tablename__ = "products"

    AVAILABILITY_CHOICES = ["in_stock", "out_of_stock", "pre_order", "sold"]

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(300), nullable=False)
    slug = db.Column(db.String(300), unique=True, nullable=False, index=True)
    sku = db.Column(db.String(100), nullable=True, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Numeric(precision=10, scale=2), nullable=False, default=0.0)
    brand = db.Column(db.String(100), nullable=True)
    condition = db.Column(db.String(20), nullable=False, default="new")  # new | used
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    availability_status = db.Column(db.String(30), default="in_stock", nullable=False)
    available_note = db.Column(db.Text, nullable=True)
    featured = db.Column(db.Boolean, default=False, nullable=False)
    whatsapp_message = db.Column(db.Text, nullable=True)  # optional custom inquiry message
    category = db.relationship("Category", backref="products")
    images = db.relationship("ProductImage", backref="product", lazy="dynamic", cascade="all, delete-orphan")
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)

    @property
    def price_str(self):
        from app.utils import fmt_money

        return fmt_money(self.price)

    def __repr__(self):
        return f"<Product {self.id}: {self.name}>"


class ProductImage(db.Model):
    """Product images (multi-image support)."""

    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    file_path = db.Column(db.String(500), nullable=False)
    alt_text = db.Column(db.String(300), nullable=True)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    position = db.Column(db.Integer, default=0, nullable=False)


class CustomRequest(db.Model):
    """Customer requests for products not in the catalogue."""

    __tablename__ = "custom_requests"

    STATUS_CHOICES = ["new", "read", "resolved"]

    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(300), nullable=False)
    category = db.Column(db.String(100), nullable=True)
    brand = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    whatsapp_message = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="new", nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)


class MaintenanceRequest(db.Model):
    """Customer vape-device maintenance requests."""

    __tablename__ = "maintenance_requests"

    BRANDS = ["Oxva", "Uwell", "Voopoo", "Vaporesso", "Geekvape", "Smok", "Other"]
    ISSUES = [
        "Device won't turn on.",
        "Charging problem.",
        "Battery problem.",
        "Screen or display problem.",
        "Leakage.",
        "Pod or cartridge problem.",
        "Button malfunction.",
        "Other.",
    ]
    ISSUES_AR = {
        "Device won't turn on.": "لا يعمل الجهاز.",
        "Charging problem.": "مشكلة في الشحن.",
        "Battery problem.": "مشكلة في البطارية.",
        "Screen or display problem.": "مشكلة في الشاشة.",
        "Leakage.": "تسريب.",
        "Pod or cartridge problem.": "مشكلة في الكبسولة.",
        "Button malfunction.": "خلل في الزر.",
        "Other.": "أخرى.",
    }

    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(200), nullable=False)
    whatsapp = db.Column(db.String(50), nullable=False)
    device_brand = db.Column(db.String(100), nullable=True)
    device_model = db.Column(db.String(200), nullable=True)
    maintenance_issue = db.Column(db.String(200), nullable=True)
    problem_description = db.Column(db.Text, nullable=True)
    photos = db.Column(db.Text, nullable=True)  # comma-separated POSIX paths
    status = db.Column(db.String(20), default="new", nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)

    def photos_list(self):
        return [p for p in (self.photos or "").split(",") if p]

    def issue_label(self, lang="ar"):
        if not self.maintenance_issue:
            return ""
        return self.ISSUES_AR.get(self.maintenance_issue, self.maintenance_issue) if lang == "ar" else self.maintenance_issue


class AdminUser(UserMixin, db.Model):
    """Admin accounts."""

    __tablename__ = "admin_users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="admin", nullable=False)
    failed_login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)

    def __repr__(self):
        return f"<AdminUser {self.id}: {self.username}>"
