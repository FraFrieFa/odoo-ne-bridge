from odoo import http
from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.utils import ensure_db
from odoo.exceptions import AccessDenied
from odoo.http import request

from ..models.sso import accounts, asserted_identity


def _safe(redirect):
    return redirect if redirect and redirect.startswith("/") and not redirect.startswith("//") else None


class NeSso(Home):

    @http.route()
    def web_login(self, redirect=None, **kw):
        if request.httprequest.method == "GET" and not kw.get("password_login"):
            ensure_db()
            if accounts(request.env, asserted_identity()):
                return request.redirect("/ne/login" + (f"?redirect={redirect}" if _safe(redirect) else ""), local=True)
        return super().web_login(redirect=redirect, **kw)

    @http.route("/ne/login", type="http", auth="none", methods=["GET", "POST"], readonly=False, sitemap=False)
    def ne_login(self, redirect=None, uid=None, **kw):
        ensure_db()
        identity = asserted_identity()
        users = accounts(request.env, identity)
        if not users:
            return request.redirect("/web/login?password_login=1", local=True)
        post = request.httprequest.method == "POST"
        chosen = users.filtered(lambda u: str(u.id) == uid) if post else users if len(users) == 1 else None
        if post and not chosen:
            return request.redirect("/ne/login", local=True)
        if chosen:
            if request.session.uid:
                request.session.logout(keep_db=True)
            try:
                auth = request.session.authenticate(request.env, {"type": "ne_sso", "login": chosen.login})
            except AccessDenied:
                return request.redirect("/web/login?password_login=1", local=True)
            return request.redirect(self._login_redirect(auth["uid"], redirect=_safe(redirect)), local=True)
        if request.session.uid:
            request.update_env(user=request.session.uid)
        else:
            request.env["ir.http"]._auth_method_public()
        response = request.render("ne_bridge.sso_picker", {
            "identity": identity,
            "users": users,
            "current": request.session.uid,
            "redirect": _safe(redirect) or "",
        })
        response.headers["Cache-Control"] = "no-store"
        return response

    @http.route("/ne/switch", type="http", auth="none", sitemap=False)
    def ne_switch(self, **kw):
        ensure_db()
        if len(accounts(request.env, asserted_identity())) < 2:
            return request.redirect("/odoo", local=True)
        return request.redirect("/ne/login?switch=1", local=True)
