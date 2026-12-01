import time

from odoo import api, fields, models

from .sso import MAX_SKEW


class NeSsoNonce(models.Model):
    _name = "ne.sso.nonce"
    _description = "Used NullEgress sign-in assertion"
    _log_access = False

    nonce = fields.Char(required=True, index=True)
    expires = fields.Integer(required=True)

    _nonce_unique = models.Constraint("UNIQUE(nonce)", "Assertion already used.")

    @api.model
    def _consume(self, claim):
        now = int(time.time())
        self.env.cr.execute("DELETE FROM ne_sso_nonce WHERE expires < %s", [now])
        self.env.cr.execute(
            "INSERT INTO ne_sso_nonce (nonce, expires) VALUES (%s, %s) ON CONFLICT (nonce) DO NOTHING",
            [claim["nonce"], claim["ts"] + 2 * MAX_SKEW],
        )
        return self.env.cr.rowcount == 1
