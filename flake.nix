{
  description = "ne_bridge: an Odoo addon that runs stock Odoo behind NullEgress";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
    in
    {
      packages.${system} = {
        odoo = import ./package.nix { inherit pkgs; };
        default = self.packages.${system}.odoo;
      };
      addons = ./addons;
      nixosModules.default = ./module.nix;
    };
}
