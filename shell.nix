# Окружение для сборки: nix-shell
{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = [
    (pkgs.python3.withPackages (ps: [ ps.pillow ps.numpy ps.opencv4 ]))
    pkgs.zdbsp
    pkgs.emscripten
    pkgs.freedoom
  ];
  shellHook = ''
    export FREEDOOM2="${pkgs.freedoom}/share/games/doom/freedoom2.wad"
  '';
}
