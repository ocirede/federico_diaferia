from flask import Flask, render_template, request, redirect, url_for, abort, make_response
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)

# e.g. CV_TOKENS=k3J9xQ2m-acme,p8Lw4Rt1-globex
CV_TOKENS = {t.strip() for t in os.getenv("CV_TOKENS", "").split(",") if t.strip()}


@app.route('/')
def home():
    # Redirect to English portfolio by default
    return redirect(url_for('portfolio', lang='en'))


@app.route('/<any(en, de):lang>')
@app.route('/<any(en, de):lang>/<token>')
def portfolio(lang, token=None):
    if token is not None and token not in CV_TOKENS:
        abort(404)

    user_agent = request.headers.get("User-Agent", "").lower()
    is_mobile = "mobi" in user_agent or "android" in user_agent

    contact = None
    print(token)
    if token:
        contact = {
            "email": os.getenv("EMAIL", ""),
            "phone": os.getenv("PHONE", ""),
            "address": os.getenv("ADDRESS", ""),
        }

    response = make_response(render_template(
        f'index.{lang}.html', is_mobile=is_mobile, contact=contact))

    if token:
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "private, no-store"
    return response


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG") == "1")