import base64
import hashlib
import hmac
import time

from odoo.http import request
from odoo.tools import config

MAX_SKEW = 60


def _mac(secret, data):
    digest = hmac.new(secret, data.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def assertion():
    secret = config.get("ne_sso_secret")
    if not secret or not request:
        return None
    httprequest = request.httprequest
    user, raw = httprequest.headers.get("X-Gateway-User"), httprequest.headers.get("X-Gateway-Assertion")
    if not user or not raw:
        return None
    try:
        version, ts, nonce, session, sig = raw.split(".")
        ts = int(ts)
    except ValueError:
        return None
    if version != "v2" or abs(time.time() - ts) > MAX_SKEW:
        return None
    service = config.get("ne_sso_service") or "odoo"
    target = httprequest.environ.get("REQUEST_URI") or httprequest.full_path.rstrip("?")
    data = f"v2\n{service}\n{user}\n{ts}\n{nonce}\n{session}\n{httprequest.method}\n{target}"
    if not hmac.compare_digest(_mac(secret.strip().encode(), data), sig):
        return None
    return {"user": user, "nonce": nonce, "session": session, "ts": ts}


def sso_only():
    if not config.get("ne_sso_secret"):
        return False
    return str(config.get("ne_password_login") or "").strip().lower() not in ("1", "true", "yes", "on")


def asserted_identity():
    claim = assertion()
    return claim and claim["user"]


def accounts(env, identity):
    if not identity:
        return env["res.users"]
    users = env["ne.identity"].sudo().search([("name", "=", identity)]).user_ids
    return users.filtered(lambda u: u.active and not u.share).sorted("name")
