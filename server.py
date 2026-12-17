from flask import Flask, render_template, request, redirect, url_for, abort, make_response, session
from dotenv import load_dotenv
import os
import secrets

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("FLASK_DEBUG") != "1",
)

CV_TOKENS = {t.strip() for t in os.getenv("CV_TOKENS", "").split(",") if t.strip()}
USED_TOKENS = set()


def consume_token(candidate: str | None) -> bool:
    if not candidate:
        return False
    for valid in CV_TOKENS:
        if secrets.compare_digest(candidate, valid):
            if valid in USED_TOKENS:
                return False
            USED_TOKENS.add(valid)
            return True
    return False


@app.route('/')
def home():
    return redirect(url_for('portfolio', lang='en'))


@app.route('/<any(en, de):lang>')
@app.route('/<any(en, de):lang>/<token>')
def portfolio(lang, token=None):
    if token is not None:
        if not consume_token(token):
            abort(404)

        session["cv_unlocked"] = True
        return redirect(url_for('portfolio', lang=lang))

    has_access = bool(session.get("cv_unlocked"))

    user_agent = request.headers.get("User-Agent", "").lower()
    is_mobile = "mobi" in user_agent or "android" in user_agent

    contact = None
    if has_access:
        contact = {
            "email": os.getenv("EMAIL", ""),
            "phone": os.getenv("PHONE", ""),
            "address": os.getenv("ADDRESS", ""),
        }

    response = make_response(
        render_template(f'index.{lang}.html', is_mobile=is_mobile, contact=contact)
    )

    if has_access:
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "private, no-store"

    return response


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG") == "1")