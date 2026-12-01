# odoo-ne-bridge

`ne_bridge` is an additive Odoo 19 addon (no core patch) that lets stock Odoo
run behind [NullEgress](https://github.com/FraFrieFa/nullegress) by routing
its network access through `window.NE`.

- `addons/ne_bridge` — the addon
- `package.nix` — Odoo 19 Community packaged from source (`packages.x86_64-linux.odoo`)
- `module.nix` — NixOS module `services.odoo-test` running Odoo + Postgres with the addon (`nixosModules.default`)
- `addons` flake output — the addons directory, for `--addons-path`

Tests live in [nullegress-tests](https://github.com/FraFrieFa/nullegress-tests).

## Changelog

### 19.0.2.1.0

Versioned above `19.0.2.0.0`, which production databases already have
installed, so Odoo treats this as an upgrade.

- Rejections caused by the blocked IndexedDB are marked and suppressed, so they
  no longer show as console errors; other unhandled rejections still surface.
- `navigator.storage.estimate()` resolves `{ usage: 0, quota: 0 }` instead of
  rejecting in the opaque sandbox (probed by Odoo 19's RPC cache).
- `<style>` inlining waits for `DOMContentLoaded` and never overwrites CSS that
  Odoo changed while inlining was pending.
