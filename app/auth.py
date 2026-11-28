"""Authentication routes for the admin area (secure login, session management)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user
from werkzeug.security import check_password_hash

from app.extensions import db, login_manager
from app.i18n import t
from app.models import AdminUser

bp = Blueprint("auth", __name__)

LOCK_AFTER_FAILURES = 5
LOCK_MINUTES = 15


@login_manager.user_loader
def load_user(user_id):
    try:
        return AdminUser.query.get(int(user_id))
    except (TypeError, ValueError):
        return None


def _fail_locked(user):
    locked_until = user.locked_until
    if locked_until and locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    return locked_until is not None and locked_until > datetime.now(timezone.utc)


@bp.get("/admin/login")
def login():
    return render_template("admin/login.html")


@bp.post("/admin/login")
def login_post():
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if not username:
        flash(t("login_username_required"), "error")
        return redirect(url_for("auth.login"))

    user = AdminUser.query.filter_by(username=username).first()
    if user is None:
        flash(t("login_invalid"), "error")
        return redirect(url_for("auth.login"))
    if _fail_locked(user):
        flash(t("login_locked"), "error")
        return redirect(url_for("auth.login"))

    ok = check_password_hash(user.password_hash, password)
    if not ok:
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= LOCK_AFTER_FAILURES:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=LOCK_MINUTES)
        db.session.commit()
        flash(t("login_invalid"), "error")
        return redirect(url_for("auth.login"))

    user.failed_login_attempts = 0
    user.locked_until = None
    db.session.commit()
    login_user(user, remember=True)
    flash(t("login_ok"), "ok")
    return redirect("/admin")


@bp.get("/admin/logout")
def logout():
    logout_user()
    flash(t("logged_out"), "ok")
    return redirect(url_for("auth.login"))
