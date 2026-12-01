# odoo-ne-bridge

`ne_bridge` is an additive Odoo 19 addon (no core patch) that lets stock Odoo
run behind [NullEgress](https://github.com/FraFrieFa/nullegress) by routing
its network access through `window.NE`.

- `addons/ne_bridge` — the addon
- `package.nix` — Odoo 19 Community packaged from source (`packages.x86_64-linux.odoo`)
- `module.nix` — NixOS module `services.odoo-test` running Odoo + Postgres with the addon (`nixosModules.default`)
- `addons` flake output — the addons directory, for `--addons-path`

Tests live in [nullegress-tests](https://github.com/FraFrieFa/nullegress-tests).

## Single sign-on

With `services.odoo-test.ssoSecretFile` set to the secret the gateway uses for
this service, users signed in to NullEgress reach Odoo without a password.
Settings → Users → NullEgress Sign-in maps each NullEgress user to the Odoo
accounts they may use. With one account they land in Odoo directly; with
several they get an account picker and a "Switch account" entry in the user
menu.

With single sign-on configured, NullEgress is the only way in: Odoo's
password, passkey and API-key login, signup and password reset are off, and
unmapped users see a "not linked" page. `ne_password_login = True` in the Odoo
configuration (`services.odoo-test.passwordLogin`) brings the password login
back for unmapped users. Without `ne_sso_secret` Odoo's login is unchanged.

An Odoo session started this way is bound to the NullEgress session: every
request must carry a fresh assertion from the same gateway session, or Odoo
logs the session out. Signing out of NullEgress, a removed mapping or a copied
session cookie therefore ends access on the next request. Sign-in assertions
are single-use.

`services.odoo-test.tunnel` puts Odoo behind a WireGuard tunnel to the gateway
and binds it to the tunnel address only.

## Changelog

### 19.0.2.3.0

- With single sign-on configured, NullEgress is the only way into Odoo by
  default: password, passkey and API-key login, signup and password reset are
  disabled. `ne_password_login = True` restores the password login.

### 19.0.2.2.0

- Single sign-on from NullEgress, with account picker and account switching.
- Odoo sessions started through single sign-on are bound to the NullEgress session.
- "Log out" in the user menu signs out of NullEgress; the Odoo session ends with it.
- The NixOS module takes `ssoSecretFile` and `tunnel`, and upgrades `ne_bridge`
  on start.

### 19.0.2.1.0

Versioned above `19.0.2.0.0`, which production databases already have
installed, so Odoo treats this as an upgrade.

- Rejections caused by the blocked IndexedDB are marked and suppressed, so they
  no longer show as console errors; other unhandled rejections still surface.
- `navigator.storage.estimate()` resolves `{ usage: 0, quota: 0 }` instead of
  rejecting in the opaque sandbox (probed by Odoo 19's RPC cache).
- `<style>` inlining waits for `DOMContentLoaded` and never overwrites CSS that
  Odoo changed while inlining was pending.
