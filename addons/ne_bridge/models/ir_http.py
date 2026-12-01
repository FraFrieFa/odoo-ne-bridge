import logging

from odoo import api, models
from odoo.http import request

from .sso import accounts, assertion, asserted_identity

_logger = logging.getLogger(__name__)


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _authenticate_explicit(cls, auth):
        session = request.session
        if session.uid is not None and session.get("ne_session"):
            claim = assertion()
            valid = (
                claim
                and claim["session"] == session["ne_session"]
                and claim["user"] == session.get("ne_identity")
                and session.uid in accounts(request.env, claim["user"]).ids
            )
            if not valid:
                _logger.info("NullEgress binding broken for uid %s; ending the Odoo session", session.uid)
                session.logout(keep_db=True)
                request.env = api.Environment(request.env.cr, None, session.context)
        return super()._authenticate_explicit(auth)

    def session_info(self):
        info = super().session_info()
        info["ne_sso_accounts"] = len(accounts(self.env, asserted_identity())) if request else 0
        return info
