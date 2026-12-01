from odoo import http
from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.utils import ensure_db
from odoo.exceptions import AccessDenied
from odoo.http import request

from ..models.sso import accounts, asserted_identity, sso_only


def _safe(redirect):
    return redirect if redirect and redirect.startswith("/") and not redirect.startswith("//") else None


def _password_login():
    return "/web/login" if sso_only() else "/web/login?password_login=1"


def _sso_only_page(identity):
    if not request.session.uid:
        request.env["ir.http"]._auth_method_public()
    response = request.render("ne_bridge.sso_only", {"identity": identity}, status=403)
    response.headers["Cache-Control"] = "no-store"
    return response


class NeSso(Home):

    @http.route()
    def web_login(self, redirect=None, **kw):
        ensure_db()
        get = request.httprequest.method == "GET"
        if sso_only():
            if get and request.session.uid:
                return super().web_login(redirect=redirect, **kw)
            identity = asserted_identity()
            if get and accounts(request.env, identity):
                return request.redirect("/ne/login" + (f"?redirect={redirect}" if _safe(redirect) else ""), local=True)
            return _sso_only_page(identity)
        if get and not kw.get("password_login"):
            if accounts(request.env, asserted_identity()):
                return request.redirect("/ne/login" + (f"?redirect={redirect}" if _safe(redirect) else ""), local=True)
        return super().web_login(redirect=redirect, **kw)

    @http.route("/ne/login", type="http", auth="none", methods=["GET", "POST"], readonly=False, sitemap=False)
    def ne_login(self, redirect=None, uid=None, **kw):
        ensure_db()
        identity = asserted_identity()
        users = accounts(request.env, identity)
        if not users:
            return request.redirect(_password_login(), local=True)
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
                return request.redirect(_password_login(), local=True)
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
            "password_login": not sso_only(),
        })
        response.headers["Cache-Control"] = "no-store"
        return response

    @http.route("/ne/switch", type="http", auth="none", sitemap=False)
    def ne_switch(self, **kw):
        ensure_db()
        if len(accounts(request.env, asserted_identity())) < 2:
            return request.redirect("/odoo", local=True)
        return request.redirect("/ne/login?switch=1", local=True)
