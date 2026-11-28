"""Public website routes: home, products, maintenance, custom orders, used pods, branches, contact."""
from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.i18n import t
from app.models import Branch, Category, CustomRequest, MaintenanceRequest, Product
from app.utils import (
    branch_message,
    custom_order_message,
    detect_lang,
    fmt_money,
    maintenance_message,
    product_inquiry_message,
    save_upload,
    wa_contact,
    setting_or,
    slugify,
    unique_slug,
    used_pods_message,
    wa_url,
)

bp = Blueprint("public", __name__)

PAGE_SIZE = 12


@bp.app_context_processor
def inject_ctx():
    return {
        "t": t,
        "lang": detect_lang(),
        "site_name": setting_or("site_name", "Vape Clinic VIP"),
        "main_whatsapp": setting_or("main_whatsapp", "+201099613585"),
        "wa_link": wa_url,
        "wa_contact": wa_contact,
        "fmt_money": fmt_money,
        "maintenance_form_url": setting_or("maintenance_form_url"),
        "product_inquiry_message": product_inquiry_message,
        "custom_order_message": custom_order_message,
        "used_pods_message": used_pods_message,
        "branch_message": branch_message,
        "maintenance_message": maintenance_message,
        "maintenance_message": maintenance_message,
    }


def flash_error(message):
    flash(message, "error")


def get_category_or_abort(slug):
    cat = Category.query.filter_by(slug=slug, is_active=True).first()
    if not cat:
        abort(404)
    return cat


def paginate(query, page):
    try:
        page = max(1, int(page))
    except (TypeError, ValueError):
        page = 1
    items = query.order_by(Product.id).limit(PAGE_SIZE + 1).all()
    has_more = len(items) > PAGE_SIZE
    page_items = items[:PAGE_SIZE]
    return page_items, page, has_more


# ----------------------------------------------------------------- Home

@bp.get("/")
def index():
    featured = (
        Product.query.filter_by(featured=True)
        .order_by(Product.id.desc())
        .limit(8)
        .all()
    )
    new_devices = (
        Product.query.join(Category, Product.category_id == Category.id)
        .filter(Category.slug == slugify("New Devices"), Product.availability_status != "sold")
        .order_by(Product.id.desc())
        .limit(6)
        .all()
    )
    accessories = (
        Product.query.join(Category, Product.category_id == Category.id)
        .filter(Category.slug == slugify("Accessories"), Product.availability_status != "sold")
        .order_by(Product.id.desc())
        .limit(6)
        .all()
    )
    used = (
        Product.query.filter_by(condition="used").filter(Product.availability_status != "sold")
        .order_by(Product.id.desc())
        .limit(4)
        .all()
    )
    return render_template("index.html", featured=featured, new_devices=new_devices,
                           accessories=accessories, used_devices=used)


# ----------------------------------------------------------------- Products

def apply_product_filters(query, cat_slug=None, search=None, sort=None, availability=None):
    if cat_slug:
        cat = get_category_or_abort(cat_slug)
        query = query.filter_by(category_id=cat.id)
    if search:
        like = f"%{search.lower()}%"
        query = query.filter(db.func.lower(Product.name).like(like))
    if availability and availability != "any":
        query = query.filter_by(availability_status=availability)
    mapping = {
        "newest": Product.id.desc(),
        "price_asc": Product.price.asc(),
        "price_desc": Product.price.desc(),
        "featured": Product.featured.desc(),
    }
    if sort and sort in mapping:
        query = query.order_by(mapping[sort])
    else:
        query = query.order_by(Product.id.desc())
    return query


@bp.get("/products")
def products():
    cat_slug = request.args.get("cat")
    search = (request.args.get("search") or "").strip()
    sort = request.args.get("sort")
    availability = request.args.get("availability")

    query = Product.query
    query = apply_product_filters(query, cat_slug, search, sort, availability)
    items = query.all()
    categories = Category.query.filter_by(is_active=True).order_by(Category.order_index, Category.id).all()

    context = {
        "products": items,
        "has_more": False,
        "next_page": 1,
        "cat_slug": cat_slug,
        "search": search,
        "sort": sort,
        "availability": availability,
        "categories": categories,
        "has_products": len(items) > 0,
    }
    if cat_slug and not Category.query.filter_by(slug=cat_slug, is_active=True).first():
        flash_error(t("no_products", detect_lang()))
    return render_template("products.html", **context)


@bp.get("/products/new")
def products_new():
    return products_category(slugify("New Devices"))


@bp.get("/products/used")
def products_used():
    return products_category(slugify("Used Devices"))


def products_category(cat_slug):
    # Reuse the filtered page view for a specific category
    query = Product.query
    query = apply_product_filters(query, cat_slug, None, None, None)
    items = query.all()
    cat = Category.query.filter_by(slug=cat_slug, is_active=True).first()
    return render_template(
        "products.html",
        products=items,
        has_products=len(items) > 0,
        cat_slug=cat_slug,
        categories=Category.query.filter_by(is_active=True).order_by(Category.order_index, Category.id).all(),
    )


@bp.get("/products/<slug>")
def product_detail(slug):
    product = Product.query.filter_by(slug=slug).first()
    if not product:
        abort(404)
    related = (
        Product.query.filter(
            Product.id != product.id,
            Product.availability_status != "sold",
        )
        .order_by(Product.id.desc())
        .limit(4)
        .all()
    )
    images = sorted(product.images.all(), key=lambda i: (i.position or 0, i.id))
    return render_template("product.html", product=product, images=images, related=related)


# ----------------------------------------------------------------- Maintenance

MAINTENANCE_BRANDS = ["Oxva", "Uwell", "Voopoo", "Vaporesso", "Geekvape", "Smok", "Other"]
MAINTENANCE_ISSUES = [
    "Device won't turn on.",
    "Charging problem.",
    "Battery problem.",
    "Screen or display problem.",
    "Leakage.",
    "Pod or cartridge problem.",
    "Button malfunction.",
    "Other.",
]
MAINTENANCE_ISSUES_AR = {
    "Device won't turn on.": "لا يعمل الجهاز.",
    "Charging problem.": "مشكلة في الشحن.",
    "Battery problem.": "مشكلة في البطارية.",
    "Screen or display problem.": "مشكلة في الشاشة.",
    "Leakage.": "تسريب.",
    "Pod or cartridge problem.": "مشكلة في الكبسولة.",
    "Button malfunction.": "خلل في الزر.",
    "Other.": "أخرى.",
}


@bp.get("/maintenance")
def maintenance():
    branches = Branch.query.filter_by(is_active=True).order_by(Branch.id).all()
    return render_template(
        "maintenance.html",
        branches=branches,
        maintenance_brands=MAINTENANCE_BRANDS,
        maintenance_issues=MAINTENANCE_ISSUES,
        maintenance_issues_ar=MAINTENANCE_ISSUES_AR,
        form_errors=None,
        form_values=None,
    )


@bp.post("/maintenance")
def maintenance_submit():
    """Store a maintenance request + uploaded photos in the database."""
    name = (request.form.get("customer_name") or "").strip()
    whatsapp = (request.form.get("whatsapp") or "").strip()
    errors = []
    if not name:
        errors.append("الاسم مطلوب.")
    if not whatsapp:
        errors.append("رقم الواتساب مطلوب.")

    branches = Branch.query.filter_by(is_active=True).order_by(Branch.id).all()
    form_values = {
        "customer_name": name,
        "whatsapp": whatsapp,
        "device_brand": (request.form.get("device_brand") or "").strip(),
        "device_model": (request.form.get("device_model") or "").strip(),
        "maintenance_issue": (request.form.get("maintenance_issue") or "").strip(),
        "problem_description": (request.form.get("problem_description") or "").strip(),
    }

    if errors:
        return render_template(
            "maintenance.html",
            branches=branches,
            maintenance_brands=MAINTENANCE_BRANDS,
            maintenance_issues=MAINTENANCE_ISSUES,
            maintenance_issues_ar=MAINTENANCE_ISSUES_AR,
            form_errors=errors,
            form_values=form_values,
            scroll_to_form=True,
        )

    # save photos (multi)
    saved_photos = []
    for f in request.files.getlist("photos"):
        p = save_upload(f, "maintenance")
        if p:
            saved_photos.append(p)

    req = MaintenanceRequest(
        customer_name=name,
        whatsapp=whatsapp,
        device_brand=form_values["device_brand"] or None,
        device_model=form_values["device_model"] or None,
        maintenance_issue=form_values["maintenance_issue"] or None,
        problem_description=form_values["problem_description"] or None,
        photos=",".join(saved_photos) or None,
    )
    db.session.add(req)
    db.session.commit()

    branches = Branch.query.filter_by(is_active=True).order_by(Branch.id).all()
    return render_template(
        "maintenance.html",
        branches=branches,
        maintenance_brands=MAINTENANCE_BRANDS,
        maintenance_issues=MAINTENANCE_ISSUES,
        maintenance_issues_ar=MAINTENANCE_ISSUES_AR,
        form_errors=None,
        form_values=None,
        success=True,
        submitted=req,
        photos_count=len(saved_photos),
    )


# ----------------------------------------------------------------- Custom Orders

@bp.get("/custom-orders")
def custom_orders():
    return render_template("custom_orders.html")


@bp.post("/custom-orders")
def custom_orders_submit():
    name = (request.form.get("product_name") or "").strip()
    if not name:
        flash_error(t("custom_field_product_name", detect_lang()))
        return redirect(url_for("public.custom_orders"))
    category = (request.form.get("category") or "").strip()
    brand = (request.form.get("brand") or "").strip()
    description = (request.form.get("description") or "").strip()
    if not description:
        description = name  # minimal sanity: store whatever was provided
    image_url = save_upload(request.files.get("image"), "custom")
    message = custom_order_message(name, category, brand, description)
    if image_url:
        message += f"\n{image_url}"

    req = CustomRequest(
        product_name=name,
        category=category or None,
        brand=brand or None,
        description=description,
        image_url=image_url or None,
        whatsapp_message=message,
    )
    db.session.add(req)
    db.session.commit()
    flash(t("submitted_ok", detect_lang()), "ok")
    return redirect(url_for("public.custom_orders"))


# ----------------------------------------------------------------- Used Pods

@bp.get("/used-pods")
def used_pods():
    form_url = setting_or("used_pods_form_url")
    return render_template("used_pods.html", form_url=form_url)


@bp.post("/used-pods")
def used_pods_submit():
    from app.models import CustomRequest

    device = (request.form.get("device") or "").strip()
    if not device:
        flash_error(t("custom_field_product_name", detect_lang()))
        return redirect(url_for("public.used_pods"))
    description = (request.form.get("description") or "").strip() or f"Request: {device}"
    message = used_pods_message() + f"\n{device}" + (f"\n{description}" if description else "")
    req = CustomRequest(product_name=device, description=description, whatsapp_message=message)
    db.session.add(req)
    db.session.commit()
    flash(t("submitted_ok", detect_lang()), "ok")
    return redirect(url_for("public.used_pods"))


# ----------------------------------------------------------------- Branches / Contact

@bp.get("/branches")
def branches_page():
    branches = Branch.query.filter_by(is_active=True).order_by(Branch.id).all()
    return render_template("branches.html", branches=branches)


@bp.get("/contact")
def contact_page():
    branches = Branch.query.filter_by(is_active=True).order_by(Branch.id).all()
    return render_template("contact.html", branches=branches)


# ----------------------------------------------------------------- Misc

@bp.get("/lang/<lang>")
def set_language(lang):
    # Arabic-only platform; English removed. No-op redirect.
    resp = redirect(request.args.get("next") or request.referrer or url_for("public.index"))
    resp.set_cookie("vape_store_lang", "ar", max_age=30 * 24 * 3600, httponly=False)
    return resp


@bp.get("/health")
def health():
    from flask import jsonify

    return jsonify(status="ok")


@bp.get("/robots.txt")
def robots():
    from flask import Response

    return Response("User-agent: *\nAllow: /\n", mimetype="text/plain")
