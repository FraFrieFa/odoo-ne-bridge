# odoo-ne-bridge

`ne_bridge` is an additive Odoo 19 addon (no core patch) that lets stock Odoo
run behind [NullEgress](https://github.com/FraFrieFa/nullegress) by routing
its network access through `window.NE`.

- `addons/ne_bridge` — the addon
- `package.nix` — Odoo 19 Community packaged from source (`packages.x86_64-linux.odoo`)
- `module.nix` — NixOS module `services.odoo-test` running Odoo + Postgres with the addon (`nixosModules.default`)
- `addons` flake output — the addons directory, for `--addons-path`

Tests live in [nullegress-tests](https://github.com/FraFrieFa/nullegress-tests).
