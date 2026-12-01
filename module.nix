# NixOS module running Odoo 19 as a service with a local Postgres, for the
# NullEgress integration test (and as a reference for deploying the isolated
# Odoo host). Odoo is the untrusted backend; it must have NO internet egress in
# production (enforced at the host firewall on the Odoo machine).
{ config, lib, pkgs, ... }:
let
  cfg = config.services.odoo-test;
  tunnel = cfg.tunnel;
  odoo = import ./package.nix { inherit pkgs; };
  neAddons = ./addons;
  addonsPath = "${neAddons},${odoo}/libexec/odoo/addons,${odoo}/libexec/odoo/odoo/addons";
  common = "--addons-path=${addonsPath} --data-dir=/var/lib/odoo --db_host=/run/postgresql --db_user=odoo --no-database-list --db_maxconn=200";
  tunnelIp = lib.head (lib.splitString "/" tunnel.address);
  listenAddress = if tunnel.enable then tunnelIp else "0.0.0.0";
  start = pkgs.writeShellScript "odoo-start" ''
    set -eu
    conf=/run/odoo/odoo.conf
    umask 077
    printf '[options]\n' > "$conf"
    ${lib.optionalString (cfg.ssoSecretFile != null) ''
      printf 'ne_sso_secret = %s\nne_sso_service = %s\nne_password_login = %s\n' "$(cat "$CREDENTIALS_DIRECTORY/sso-secret")" ${lib.escapeShellArg cfg.ssoService} ${if cfg.passwordLogin then "True" else "False"} >> "$conf"
    ''}
    exec ${odoo}/bin/odoo -c "$conf" ${common} -d ${cfg.database} --http-port=${toString cfg.httpPort} --http-interface=${listenAddress}
  '';
in
{
  options.services.odoo-test = {
    enable = lib.mkEnableOption "the Odoo test backend";
    httpPort = lib.mkOption { type = lib.types.port; default = 8069; };
    database = lib.mkOption { type = lib.types.str; default = "odoo"; };

    ssoSecretFile = lib.mkOption {
      type = lib.types.nullOr lib.types.path;
      default = null;
      description = "File with the secret shared with NullEgress (the gateway's ssoSecretFile for this service). Enables single sign-on from NullEgress.";
    };
    passwordLogin = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = "With single sign-on enabled, also allow Odoo's own password, passkey and API-key login. Off by default: NullEgress is then the only way in.";
    };
    ssoService = lib.mkOption {
      type = lib.types.str;
      default = "odoo";
      description = "Name of this service in the gateway's services set.";
    };

    tunnel = {
      enable = lib.mkEnableOption "a WireGuard tunnel to the NullEgress gateway; Odoo then listens only inside it";
      interface = lib.mkOption { type = lib.types.str; default = "ne0"; };
      address = lib.mkOption { type = lib.types.str; example = "10.100.0.2/24"; description = "This host's address inside the tunnel."; };
      listenPort = lib.mkOption { type = lib.types.port; default = 51820; };
      privateKeyFile = lib.mkOption { type = lib.types.path; description = "WireGuard private key of this host (not in the Nix store)."; };
      gateway = {
        publicKey = lib.mkOption { type = lib.types.str; description = "WireGuard public key of the NullEgress gateway."; };
        address = lib.mkOption { type = lib.types.str; example = "10.100.0.1"; description = "The gateway's address inside the tunnel."; };
      };
    };
  };

  config = lib.mkIf cfg.enable {
    services.postgresql = {
      enable = true;
      ensureUsers = [{ name = "odoo"; ensureClauses = { createdb = true; login = true; }; }];
    };

    users.users.odoo = { isSystemUser = true; group = "odoo"; home = "/var/lib/odoo"; createHome = true; };
    users.groups.odoo = { };

    systemd.services.odoo-init = {
      description = "Odoo database initialisation";
      after = [ "postgresql.service" ];
      requires = [ "postgresql.service" ];
      wantedBy = [ "multi-user.target" ];
      serviceConfig = {
        Type = "oneshot";
        RemainAfterExit = true;
        User = "odoo";
        StateDirectory = "odoo";
      };
      script = ''
        if ! ${pkgs.postgresql}/bin/psql -lqt | cut -d'|' -f1 | grep -qw ${cfg.database}; then
          ${odoo}/bin/odoo ${common} -d ${cfg.database} --init base,ne_bridge --stop-after-init --with-demo
        else
          ${odoo}/bin/odoo ${common} -d ${cfg.database} --update ne_bridge --stop-after-init
        fi
      '';
    };

    systemd.services.odoo = {
      description = "Odoo 19 (untrusted backend)";
      after = [ "odoo-init.service" ] ++ lib.optional tunnel.enable "wireguard-${tunnel.interface}.service";
      requires = [ "odoo-init.service" ] ++ lib.optional tunnel.enable "wireguard-${tunnel.interface}.service";
      wantedBy = [ "multi-user.target" ];
      serviceConfig = {
        ExecStart = start;
        User = "odoo";
        StateDirectory = "odoo";
        RuntimeDirectory = "odoo";
        LoadCredential = lib.optional (cfg.ssoSecretFile != null) "sso-secret:${toString cfg.ssoSecretFile}";
        Restart = "on-failure";
      };
    };

    networking.wireguard.interfaces = lib.mkIf tunnel.enable {
      ${tunnel.interface} = {
        ips = [ tunnel.address ];
        inherit (tunnel) listenPort;
        privateKeyFile = toString tunnel.privateKeyFile;
        peers = [{ inherit (tunnel.gateway) publicKey; allowedIPs = [ "${tunnel.gateway.address}/32" ]; }];
      };
    };

    networking.firewall = if tunnel.enable then {
      allowedUDPPorts = [ tunnel.listenPort ];
      interfaces.${tunnel.interface}.allowedTCPPorts = [ cfg.httpPort ];
    } else {
      allowedTCPPorts = [ cfg.httpPort ];
    };
  };
}
