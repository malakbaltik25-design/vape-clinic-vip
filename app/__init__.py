"""Application factory for the vape store platform."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def create_app():
    from flask import Flask, render_template

    app = Flask(__name__)
    app.config.from_object("app.config.Config")
    from app.utils import detect_lang

    # Never run without a secret key. If VAVE_SECRET_KEY isn't set, use a
    # random ephemeral key (safe for local dev; sessions reset on restart).
    if not app.config.get("SECRET_KEY"):
        import secrets

        app.config["SECRET_KEY"] = secrets.token_hex(32)
        app.logger.warning("VAVE_SECRET_KEY not set; using ephemeral random key. Set it in production!")

    from app.extensions import csrf, db, login_manager

    # Import models so SQLAlchemy registers the tables on the db object.
    from app import models as _models  # noqa: F401

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Create schema and seed defaults (idempotent)
    with app.app_context():
        db.create_all()
        from app.seed import seed_if_empty

        seed_if_empty()
        # Migrate any previously-saved uploads into app/static/uploads + fix paths
        try:
            from app.utils import migrate_uploads

            migrate_uploads(app.static_folder)
        except Exception:
            app.logger.exception("migrate_uploads failed")

    # Register blueprints
    from app import admin as admin_bp
    from app import auth as auth_bp
    from app import public as public_bp
    from app import routes_api

    app.register_blueprint(public_bp.bp)
    app.register_blueprint(admin_bp.bp)
    app.register_blueprint(auth_bp.bp)
    app.register_blueprint(routes_api.bp)

    # Register shared template globals (available even inside imported macros).
    from app.i18n import t as _t, DEFAULT_LANG
    from app.utils import (
        branch_message,
        custom_order_message,
        fmt_money,
        img_url,
        maintenance_message,
        product_inquiry_message,
        setting_or,
        used_pods_message,
        wa_url,
        wa_contact,
    )

    app.jinja_env.globals["t"] = lambda key, lang=None: _t(key, lang or DEFAULT_LANG)
    app.jinja_env.globals["lang"] = detect_lang
    app.jinja_env.globals["site_name"] = lambda: setting_or("site_name", "Vape Clinic VIP")
    app.jinja_env.globals["main_whatsapp"] = lambda: setting_or("main_whatsapp", "+201099613585")
    app.jinja_env.globals["wa_link"] = wa_url
    app.jinja_env.globals["wa_contact"] = wa_contact
    app.jinja_env.globals["fmt_money"] = fmt_money
    app.jinja_env.globals["img_url"] = img_url
    app.jinja_env.globals["product_inquiry_message"] = product_inquiry_message
    app.jinja_env.globals["custom_order_message"] = custom_order_message
    app.jinja_env.globals["used_pods_message"] = used_pods_message
    app.jinja_env.globals["branch_message"] = branch_message
    app.jinja_env.globals["maintenance_message"] = maintenance_message

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return render_template("error404.html"), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("error403.html"), 403

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Internal error")
        return render_template("error500.html"), 500

    return app
