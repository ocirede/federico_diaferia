from flask import Flask, render_template, request, redirect, url_for, abort, make_response, session
from dotenv import load_dotenv
import os
import secrets

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
ADMIN_KEY = os.environ["ADMIN_KEY"]

PREVIEW_BOTS = (
    "whatsapp",
    "facebookexternalhit",
    "twitterbot",
    "telegrambot",
    "linkedinbot",
    "slackbot",
    "discordbot",
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("FLASK_DEBUG") != "1",
)

def is_preview_bot():
    ua = request.headers.get("User-Agent", "").lower()
    return any(bot in ua for bot in PREVIEW_BOTS)



ACTIVE_TOKENS = set()
USED_TOKENS = set()


def consume_token(candidate: str | None) -> bool:
    if not candidate:
        return False
    for valid in list(ACTIVE_TOKENS):
        if secrets.compare_digest(candidate, valid):
            ACTIVE_TOKENS.remove(valid)
            USED_TOKENS.add(valid)
            return True
    return False


@app.route('/admin/new-token')
def new_token():
    key = request.headers.get("X-Admin-Key")
    print("ADMIN_KEY set:", bool(ADMIN_KEY), "len:", len(ADMIN_KEY or ""), "recv len:", len(key or ""), flush=True)
    print("headers:", list(request.headers.keys()), flush=True)
    if not ADMIN_KEY or not key or not secrets.compare_digest(key.encode(), ADMIN_KEY.encode()):
        abort(404)

    token = secrets.token_urlsafe(16)
    ACTIVE_TOKENS.add(token)
    link_en = url_for("portfolio", lang="en", token=token, _external=True)
    link_de = url_for("portfolio", lang="de", token=token, _external=True)
    return (
        f"<p>Token monouso generato: <code>{token}</code></p>"
        f"<p>EN: <a href='{link_en}'>{link_en}</a></p>"
        f"<p>DE: <a href='{link_de}'>{link_de}</a></p>",
        200,
    )


@app.route('/')
def home():
    return redirect(url_for('portfolio', lang='en'))


@app.route('/<any(en, de):lang>')
@app.route('/<any(en, de):lang>/<token>')
def portfolio(lang, token=None):
    has_access = False

    if token is not None:
        if request.method == "HEAD" or is_preview_bot():
            return render_template(f'index.{lang}.html', is_mobile=False, contact=None)

        if not consume_token(token):
            abort(404)
        has_access = True

    session.pop("cv_unlocked", None)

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