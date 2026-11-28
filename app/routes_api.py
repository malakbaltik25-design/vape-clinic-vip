"""Public JSON API: health check + products (dynamic loading for pages)."""
from __future__ import annotations

from flask import Blueprint, abort, jsonify, request

from app.models import Category, Product
from app.utils import product_page_url

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    return jsonify(status="ok")


def _product_json(product):
    return {
        "id": product.id,
        "name": product.name,
        "slug": product.slug,
        "sku": product.sku,
        "description": product.description,
        "price": float(product.price or 0),
        "brand": product.brand,
        "condition": product.condition,
        "availability_status": product.availability_status,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else "",
        "featured": bool(product.featured),
        "page_url": product_page_url(product),
    }


@bp.get("/products")
def products_json():
    q = Product.query
    cat_slug = request.args.get("cat")
    search = request.args.get("search", "").strip().lower()
    if cat_slug:
        cat = Category.query.filter_by(slug=cat_slug, is_active=True).first()
        if cat:
            q = q.filter_by(category_id=cat.id)
    if search:
        q = q.filter(Product.name.ilike(f"%{search}%"))
    items = q.order_by(Product.id.desc()).limit(100).all()
    return jsonify([_product_json(p) for p in items])


@bp.get("/products/<slug>")
def product_detail_json(slug):
    product = Product.query.filter_by(slug=slug).first()
    if not product:
        abort(404)
    return jsonify(_product_json(product))
