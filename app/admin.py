"""Secure admin dashboard: manage products, categories, branches, custom orders, settings, admins."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.i18n import t
from app.models import AdminUser, Branch, Category, CustomRequest, MaintenanceRequest, Product, ProductImage
from app.utils import detect_lang, save_upload, setting, set_setting, slugify, unique_slug

bp = Blueprint("admin", __name__)

PAGE_SIZE = 20


def _flash_ok(msg):
    flash(msg, "ok")


def _flash_err(msg):
    flash(msg, "error")


def _page():
    try:
        return max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        return 1


def _limit(offset):
    return offset, PAGE_SIZE


# ---------------------------------------------------------------- Dashboard

@bp.get("/admin")
@login_required
def dashboard():
    from sqlalchemy import func

    products = Product.query.count()
    categories = Category.query.count()
    branches = Branch.query.count()
    orders = CustomRequest.query.count()
    recent_products = Product.query.order_by(Product.id.desc()).limit(8).all()
    recent_orders = CustomRequest.query.order_by(CustomRequest.id.desc()).limit(8).all()
    return render_template(
        "admin/dashboard.html",
        stats={
            "products": products,
            "categories": categories,
            "branches": branches,
            "orders": orders,
        },
        recent_products=recent_products,
        recent_orders=recent_orders,
    )


# ---------------------------------------------------------------- Products

def _product_form_data():
    category_id = request.form.get("category_id", "").strip()
    try:
        category_id = int(category_id)
    except (TypeError, ValueError):
        category_id = None
    price_raw = (request.form.get("price") or "").strip()
    try:
        price = Decimal(price_raw) if price_raw else Decimal("0.00")
    except InvalidOperation:
        price = Decimal("0.00")
    return {
        "name": (request.form.get("name") or "").strip(),
        "slug": (request.form.get("slug") or "").strip(),
        "sku": (request.form.get("sku") or "").strip() or None,
        "description": request.form.get("description", ""),
        "price": price,
        "brand": (request.form.get("brand") or "").strip() or None,
        "condition": request.form.get("condition", "new"),
        "category_id": category_id,
        "availability_status": request.form.get("availability_status", "in_stock"),
        "available_note": (request.form.get("available_note") or "").strip() or None,
        "featured": "featured" in request.form,
    }


def _validate_product_data(data):
    if not data["name"]:
        return t("product_name")
    if not data["category_id"]:
        return t("product_category")
    if data["price"] is None:
        return t("product_price")
    if data["availability_status"] not in Product.AVAILABILITY_CHOICES:
        data["availability_status"] = "in_stock"
    return None


@bp.get("/admin/products")
@login_required
def products_list():
    category_id = request.args.get("category_id")
    search = request.args.get("search", "").strip()
    q = Product.query
    if category_id:
        q = q.filter_by(category_id=int(category_id))
    if search:
        q = q.filter(Product.name.ilike(f"%{search}%"))
    q = q.order_by(Product.id.desc())
    page = _page()
    items = q.offset(_page() * PAGE_SIZE - PAGE_SIZE).limit(PAGE_SIZE).all()
    total = q.count()
    categories = Category.query.order_by(Category.order_index, Category.id).all()
    return render_template(
        "admin/products.html",
        products=items,
        page=page,
        total=total,
        categories=categories,
        category_id=category_id,
        search=search,
        has_more=(page * PAGE_SIZE < total),
        next_page=page + 1,
    )


@bp.get("/admin/products/new")
@login_required
def product_new():
    categories = Category.query.order_by(Category.order_index, Category.id).all()
    if not categories:
        _flash_err(t("no_categories"))
        return redirect(url_for("admin.categories_list"))
    return render_template("admin/product_form.html", product=None, categories=categories, action="new")


@bp.post("/admin/products/new")
@login_required
def product_new_submit():
    data = _product_form_data()
    err = _validate_product_data(data)
    if err:
        _flash_err(err)
        return redirect(url_for("admin.product_new"))
    product = Product(
        name=data["name"],
        slug=data["slug"] or unique_slug(Product, data["name"]),
        sku=data["sku"],
        description=data["description"],
        price=data["price"],
        brand=data["brand"],
        condition=data["condition"],
        category_id=data["category_id"],
        availability_status=data["availability_status"],
        available_note=data["available_note"],
        featured=data["featured"],
    )
    db.session.add(product)
    db.session.flush()
    for f in request.files.getlist("images"):
        path = save_upload(f, "products")
        if path:
            db.session.add(ProductImage(product_id=product.id, file_path=path))
    db.session.commit()
    _flash_ok(t("product_saved"))
    return redirect(url_for("admin.product_edit", product_id=product.id))


@bp.get("/admin/products/<int:product_id>/edit")
@login_required
def product_edit(product_id):
    product = Product.query.get(product_id)
    if not product:
        abort_404()
    images = sorted(product.images.all(), key=lambda i: (i.position or 0, i.id))
    categories = Category.query.order_by(Category.order_index, Category.id).all()
    return render_template(
        "admin/product_form.html", product=product, images=images,
        categories=categories, action="edit",
    )


def abort_404():
    from flask import abort

    abort(404)


@bp.post("/admin/products/<int:product_id>/edit")
@login_required
def product_edit_submit(product_id):
    product = Product.query.get(product_id)
    if not product:
        abort_404()
    data = _product_form_data()
    err = _validate_product_data(data)
    if err:
        _flash_err(err)
        return redirect(url_for("admin.product_edit", product_id=product_id))
    product.name = data["name"]
    product.slug = data["slug"] or product.slug
    product.sku = data["sku"]
    product.description = data["description"]
    product.price = data["price"]
    product.brand = data["brand"]
    product.condition = data["condition"]
    product.category_id = data["category_id"]
    product.availability_status = data["availability_status"]
    product.available_note = data["available_note"]
    product.featured = data["featured"]
    db.session.commit()
    for f in request.files.getlist("images"):
        path = save_upload(f, "products")
        if path:
            db.session.add(ProductImage(product_id=product.id, file_path=path))
    db.session.commit()
    _flash_ok(t("product_saved"))
    return redirect(url_for("admin.product_edit", product_id=product.id))


@bp.post("/admin/products/<int:product_id>/delete")
@login_required
def product_delete(product_id):
    product = Product.query.get(product_id)
    if not product:
        abort_404()
    db.session.delete(product)
    db.session.commit()
    _flash_ok(t("product_deleted"))
    return redirect(url_for("admin.products_list", page=_page()))


@bp.post("/admin/products/<int:product_id>/toggle")
@login_required
def product_toggle(product_id):
    product = Product.query.get(product_id)
    if not product:
        abort_404()
    product.featured = not product.featured
    db.session.commit()
    _flash_ok(t("saved_ok"))
    return redirect(url_for("admin.products_list", page=_page()))


# ---------------------------------------------------------------- Categories

@bp.get("/admin/categories")
@login_required
def categories_list():
    categories = Category.query.order_by(Category.order_index, Category.id).all()
    return render_template("admin/categories.html", categories=categories)


@bp.post("/admin/categories/new")
@login_required
def categories_new_submit():
    name = (request.form.get("name") or "").strip()
    if not name:
        _flash_err(t("category_name"))
        return redirect(url_for("admin.categories_list"))
    cat = Category(
        name=name,
        slug=unique_slug(Category, request.form.get("slug") or name),
        description=(request.form.get("description") or "").strip(),
        icon=(request.form.get("icon") or "").strip(),
    )
    db.session.add(cat)
    db.session.commit()
    _flash_ok(t("category_saved"))
    return redirect(url_for("admin.categories_list"))


@bp.post("/admin/categories/<int:category_id>/edit")
@login_required
def categories_edit_submit(category_id):
    cat = Category.query.get(category_id)
    if not cat:
        abort_404()
    cat.name = (request.form.get("name") or "").strip() or cat.name
    cat.description = (request.form.get("description") or "").strip() or None
    cat.icon = (request.form.get("icon") or "").strip() or None
    db.session.commit()
    _flash_ok(t("category_saved"))
    return redirect(url_for("admin.categories_list"))


@bp.get("/admin/categories/<int:category_id>/edit")
@login_required
def categories_edit(category_id):
    cat = Category.query.get(category_id)
    if not cat:
        abort_404()
    return render_template("admin/categories_edit.html", cat=cat)


@bp.post("/admin/categories/<int:category_id>/delete")
@login_required
def categories_delete(category_id):
    cat = Category.query.get(category_id)
    if not cat:
        abort_404()
    # Prevent deleting categories that still have products
    if Product.query.filter_by(category_id=category_id).count():
        _flash_err(t("category_has_products"))
        return redirect(url_for("admin.categories_list"))
    db.session.delete(cat)
    db.session.commit()
    _flash_ok(t("category_deleted"))
    return redirect(url_for("admin.categories_list"))


# ---------------------------------------------------------------- Branches

@bp.get("/admin/branches")
@login_required
def branches_list():
    branches = Branch.query.order_by(Branch.id).all()
    return render_template("admin/branches.html", branches=branches)


def _branch_form_data():
    return {
        "name": (request.form.get("name") or "").strip(),
        "address": (request.form.get("address") or "").strip(),
        "map_link": (request.form.get("map_link") or "").strip() or None,
        "phone": (request.form.get("phone") or "").strip() or None,
        "whatsapp": (request.form.get("whatsapp") or "").strip() or None,
        "hours": (request.form.get("hours") or "").strip() or None,
        "services": (request.form.get("services") or "").strip() or None,
        "image_url": save_upload(request.files.get("image"), "branches") or request.form.get("image_url", "").strip() or None,
        "is_active": "is_active" in request.form,
    }


def _validate_branch(data):
    if not data["name"] or not data["address"]:
        return t("branch_name_required")
    return None


@bp.get("/admin/branches/new")
@login_required
def branch_new():
    return render_template("admin/branch_form.html", branch=None, action="new")


@bp.post("/admin/branches/new")
@login_required
def branch_new_submit():
    data = _branch_form_data()
    err = _validate_branch(data)
    if err:
        _flash_err(err)
        return redirect(url_for("admin.branch_new"))
    branch = Branch(**data)
    db.session.add(branch)
    db.session.commit()
    _flash_ok(t("branch_saved"))
    return redirect(url_for("admin.branches_list"))


@bp.get("/admin/branches/<int:branch_id>/edit")
@login_required
def branch_edit(branch_id):
    branch = Branch.query.get(branch_id)
    if not branch:
        abort_404()
    return render_template("admin/branch_form.html", branch=branch, action="edit")


@bp.post("/admin/branches/<int:branch_id>/edit")
@login_required
def branch_edit_submit(branch_id):
    branch = Branch.query.get(branch_id)
    if not branch:
        abort_404()
    data = _branch_form_data()
    err = _validate_branch(data)
    if err:
        _flash_err(err)
        return redirect(url_for("admin.branch_edit", branch_id=branch_id))
    for key, value in data.items():
        setattr(branch, key, value)
    db.session.commit()
    _flash_ok(t("branch_saved"))
    return redirect(url_for("admin.branches_list"))


@bp.post("/admin/branches/<int:branch_id>/delete")
@login_required
def branch_delete(branch_id):
    branch = Branch.query.get(branch_id)
    if not branch:
        abort_404()
    db.session.delete(branch)
    db.session.commit()
    _flash_ok(t("branch_deleted"))
    return redirect(url_for("admin.branches_list"))


# ---------------------------------------------------------------- Maintenance Requests

@bp.get("/admin/maintenance")
@login_required
def maintenance_list():
    q = MaintenanceRequest.query.order_by(MaintenanceRequest.id.desc())
    items = q.all()
    return render_template("admin/maintenance.html", orders=items)


@bp.post("/admin/maintenance/<int:request_id>/status")
@login_required
def maintenance_status(request_id):
    order = MaintenanceRequest.query.get(request_id)
    if not order:
        abort_404()
    order.status = request.form.get("status", "new")
    db.session.commit()
    _flash_ok(t("status_saved"))
    return redirect(url_for("admin.maintenance_list"))


@bp.post("/admin/maintenance/<int:request_id>/delete")
@login_required
def maintenance_delete(request_id):
    order = MaintenanceRequest.query.get(request_id)
    if not order:
        abort_404()
    db.session.delete(order)
    db.session.commit()
    _flash_ok(t("deleted_ok"))
    return redirect(url_for("admin.maintenance_list"))


# ---------------------------------------------------------------- Custom Orders

@bp.get("/admin/custom-orders")
@login_required
def custom_orders_list():
    q = CustomRequest.query.order_by(CustomRequest.id.desc())
    page = _page()
    items = q.offset(_page() * PAGE_SIZE - PAGE_SIZE).limit(PAGE_SIZE).all()
    total = q.count()
    return render_template(
        "admin/custom_orders.html",
        orders=items, page=page, total=total, has_more=(page * PAGE_SIZE < total), next_page=page + 1,
    )


@bp.get("/admin/custom-orders/<int:order_id>")
@login_required
def custom_order_detail(order_id):
    order = CustomRequest.query.get(order_id)
    if not order:
        abort_404()
    return render_template("admin/custom_order_detail.html", order=order)


@bp.post("/admin/custom-orders/<int:order_id>/status")
@login_required
def custom_order_status(order_id):
    order = CustomRequest.query.get(order_id)
    if not order:
        abort_404()
    status = request.form.get("status", "new")
    if status not in CustomRequest.STATUS_CHOICES:
        status = "new"
    order.status = status
    db.session.commit()
    _flash_ok(t("status_saved"))
    return redirect(url_for("admin.custom_order_detail", order_id=order_id))


@bp.post("/admin/custom-orders/<int:order_id>/delete")
@login_required
def custom_order_delete(order_id):
    order = CustomRequest.query.get(order_id)
    if not order:
        abort_404()
    db.session.delete(order)
    db.session.commit()
    _flash_ok(t("deleted_ok"))
    return redirect(url_for("admin.custom_orders_list", page=_page()))


# ---------------------------------------------------------------- Settings

SETTINGS_KEYS = [
    "site_name",
    "main_whatsapp",
    "site_url",
    "contact_email",
    "main_phone",
    "social_twitter",
    "social_telegram",
    "social_linkedin",
    "footer_text",
    "maintenance_form_url",
    "used_pods_form_url",
]


@bp.get("/admin/settings")
@login_required
def settings_list():
    values = {key: setting(key, "") for key in SETTINGS_KEYS}
    return render_template("admin/settings.html", settings=values, keys=SETTINGS_KEYS)


@bp.post("/admin/settings")
@login_required
def settings_save():
    for key in SETTINGS_KEYS:
        value = (request.form.get(key) or "").strip()
        set_setting(key, value)
    _flash_ok(t("settings_saved"))
    return redirect(url_for("admin.settings_list"))


# ---------------------------------------------------------------- Admins

@bp.get("/admin/admins")
@login_required
def admins_list():
    admins = AdminUser.query.order_by(AdminUser.id).all()
    return render_template("admin/admins.html", admins=admins, current=current_user.username)


@bp.post("/admin/admins/new")
@login_required
def admins_new_submit():
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if not username or not password:
        _flash_err(t("admin_username_password_required"))
        return redirect(url_for("admin.admins_list"))
    existing = AdminUser.query.filter_by(username=username).first()
    if existing:
        _flash_err(t("admin_exists"))
        return redirect(url_for("admin.admins_list"))
    db.session.add(
        AdminUser(username=username, password_hash=generate_password_hash(password, method="pbkdf2:sha256"))
    )
    db.session.commit()
    _flash_ok(t("admin_saved"))
    return redirect(url_for("admin.admins_list"))


@bp.post("/admin/admins/<int:admin_id>/delete")
@login_required
def admins_delete(admin_id):
    target = AdminUser.query.get(admin_id)
    if not target:
        abort_404()
    if target.username == current_user.username:
        _flash_err(t("admin_cannot_delete_self"))
        return redirect(url_for("admin.admins_list"))
    db.session.delete(target)
    db.session.commit()
    _flash_ok(t("admin_deleted"))
    return redirect(url_for("admin.admins_list"))
