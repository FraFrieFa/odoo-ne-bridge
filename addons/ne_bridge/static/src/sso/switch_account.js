import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { session } from "@web/session";

registry.category("user_menuitems").add("ne_switch_account", () => ({
    type: "item",
    id: "ne_switch_account",
    description: _t("Switch account"),
    hide: (session.ne_sso_accounts || 0) < 2,
    callback: () => window.parent.postMessage({ gw: 1, nav: "/ne/switch" }, "*"),
    sequence: 55,
}));
