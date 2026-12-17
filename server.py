from flask import Flask, render_template, request, redirect, url_for, abort, make_response
from dotenv import load_dotenv
import os
import secrets

load_dotenv()

app = Flask(__name__)

CV_TOKENS = {t.strip() for t in os.getenv("CV_TOKENS", "").split(",") if t.strip()}


def is_valid_token(candidate: str | None) -> bool:
    if not candidate:
        return False
    return any(secrets.compare_digest(candidate, valid) for valid in CV_TOKENS)


@app.route('/')
def home():
    return redirect(url_for('portfolio', lang='en'))


@app.route('/<any(en, de):lang>')
@app.route('/<any(en, de):lang>/<token>')
def portfolio(lang, token=None):
    has_valid_token = is_valid_token(token)

    # Se c'è un segmento <token> nell'URL ma non è valido, rispondi con 404
    if token is not None and not has_valid_token:
        abort(404)

    user_agent = request.headers.get("User-Agent", "").lower()
    is_mobile = "mobi" in user_agent or "android" in user_agent

    contact = None
    if has_valid_token:
        contact = {
            "email": os.getenv("EMAIL", ""),
            "phone": os.getenv("PHONE", ""),
            "address": os.getenv("ADDRESS", ""),
        }

    response = make_response(
        render_template(f'index.{lang}.html', is_mobile=is_mobile, contact=contact)
    )

    # Applica gli header di privacy solo quando il token è valido
    if has_valid_token:
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "private, no-store"

    return response


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG") == "1")