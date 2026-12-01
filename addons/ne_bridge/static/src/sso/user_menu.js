import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { session } from "@web/session";

const items = registry.category("user_menuitems");
const toGateway = (message) => window.parent.postMessage({ gw: 1, ...message }, "*");

items.add("ne_switch_account", () => ({
    type: "item",
    id: "ne_switch_account",
    description: _t("Switch account"),
    hide: (session.ne_sso_accounts || 0) < 2,
    callback: () => toGateway({ nav: "/ne/switch" }),
    sequence: 55,
}));

items.add("log_out", () => ({
    type: "item",
    id: "logout",
    description: _t("Log out"),
    callback: () => toGateway({ logout: true }),
    sequence: 70,
}), { force: true });
