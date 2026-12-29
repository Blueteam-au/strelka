"""Strelka UI adapter. Only oauth2-proxy shares this loopback interface."""

import os
from datetime import datetime
from pathlib import Path

from flask import abort, request, session
from sqlalchemy.dialects.postgresql import insert
from waitress import serve
from werkzeug.security import safe_join

from strelka_ui.__main__ import create_app
from strelka_ui.models import User, db

app = create_app()
app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE="Lax")
hostname = os.environ["STRELKA_HOSTNAME"]
origin = "https://" + hostname
# The upstream React router reads this flag before mounting its private routes.
# It has no authority over the server-side session.
index = (Path(app.static_folder) / "index.html").read_text().replace(
    "<head>", """<head><script>localStorage.setItem('isAuthenticated','true')</script>""", 1
)


@app.before_request
def sign_in():
    subject = request.headers.get("X-Forwarded-User")
    email = request.headers.get("X-Forwarded-Email")
    if not subject or not email or request.host != hostname:
        abort(403)
    if request.headers.get("Origin", origin) != origin:
        abort(403)
    if request.method not in ("GET", "HEAD") and request.headers.get("Origin") != origin:
        abort(403)
    if request.endpoint in ("auth.login", "auth.get_api_key"):
        abort(403)
    if request.endpoint == "auth.logout":
        session.clear()
        response = app.json.response(message="Signed out")
        response.delete_cookie("__Host-strelka", secure=True, httponly=True, samesite="Lax")
        return response
    if session.get("user_cn") != subject:
        session.clear()
        now = datetime.utcnow()
        statement = insert(User).values(
            user_cn=subject, first_name=email, last_name="", last_login=now,
            login_count=1, files_submitted=0,
        ).on_conflict_do_update(
            index_elements=[User.user_cn],
            set_={"first_name": email, "last_login": now, "login_count": User.login_count + 1},
        ).returning(User.id)
        user_id = db.session.execute(statement).scalar_one()
        db.session.commit()
        session.update(user_cn=subject, user_id=user_id, first_name=email, last_name="", logged_in=True)
    if request.endpoint == "ui.serve":
        path = request.view_args["path"]
        asset = safe_join(app.static_folder, path)
        if asset is None:
            abort(404)
        if path == "index.html" or not Path(asset).is_file():
            return index, {"Cache-Control": "no-store"}


if __name__ == "__main__":
    serve(app, host="127.0.0.1", port=8080)
