from odoo import fields, models


class NeIdentity(models.Model):
    _name = "ne.identity"
    _description = "NullEgress identity"
    _order = "name"

    name = fields.Char("NullEgress user", required=True, index=True)
    user_ids = fields.Many2many(
        "res.users", "ne_identity_res_users_rel", "identity_id", "user_id",
        string="Odoo accounts", domain=[("share", "=", False)],
        help="Odoo users this NullEgress user may sign in as without a password.",
    )

    _name_unique = models.Constraint("UNIQUE(name)", "A NullEgress identity can only be listed once.")
