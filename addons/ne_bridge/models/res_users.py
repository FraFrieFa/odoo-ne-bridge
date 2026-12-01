from odoo import fields, models
from odoo.exceptions import AccessDenied
from odoo.http import request

from .sso import assertion


class ResUsers(models.Model):
    _inherit = "res.users"

    ne_identity_ids = fields.Many2many(
        "ne.identity", "ne_identity_res_users_rel", "user_id", "identity_id",
        string="NullEgress identities", groups="base.group_system", copy=False,
    )

    def _check_credentials(self, credential, env):
        if credential.get("type") != "ne_sso":
            return super()._check_credentials(credential, env)
        claim = assertion()
        if not claim or claim["user"] not in self.env.user.sudo().ne_identity_ids.mapped("name"):
            raise AccessDenied()
        if not self.env["ne.sso.nonce"].sudo()._consume(claim):
            raise AccessDenied()
        request.session["ne_identity"] = claim["user"]
        request.session["ne_session"] = claim["session"]
        return {"uid": self.env.user.id, "auth_method": "ne_sso", "mfa": "skip"}
