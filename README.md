# ХОЛОС: Паника ядра

Шутер на движке DOOM (1993) о Холосе и жителях Линуксляндии. Работает в браузере
(в том числе на телефонах) — движок Chocolate Doom, собранный в WebAssembly.

* `engine/` — исходники движка (Chocolate Doom, порт [doom-wasm](https://github.com/cloudflare/doom-wasm), GPL-2.0) с нашими правками.
* `tools/` — сборка WAD-файла: спрайты, карты, шрифты, тексты.
* `examples/` — исходные изображения персонажей.
* `docs/` — готовая веб-версия (можно раздавать через GitHub Pages).

Графическая основа и звуки — [Freedoom](https://freedoom.github.io/) (BSD).
