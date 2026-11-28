# ХОЛОС: Паника ядра

Шутер на движке DOOM (1993) о Холосе и жителях Линуксляндии. Работает в браузере
(в том числе на телефонах) — движок Chocolate Doom, собранный в WebAssembly.

* `engine/` — исходники движка (Chocolate Doom, порт [doom-wasm](https://github.com/cloudflare/doom-wasm), GPL-2.0) с нашими правками.
* `tools/` — сборка WAD-файла: спрайты, карты, шрифты, тексты.
* `examples/` — исходные изображения персонажей.
* `docs/` — готовая веб-версия (можно раздавать через GitHub Pages).

Графическая основа и звуки — [Freedoom](https://freedoom.github.io/) (BSD).

## Где лежит текст сюжета

Весь текст — в одном файле **`tools/lore.py`**: предыстория стартового экрана,
названия уровней, тексты между главами, финал, имена в параде персонажей,
сообщения при выходе, титры. После правки:

```
python3 tools/translate.py   # тексты -> engine/src/doom/d_englsh.h, dstrings.c
./build-engine.sh            # тексты глав вшиты в движок
python3 tools/build.py       # надписи уровней, титры, стартовый экран, WAD
```

Остальные строки интерфейса (меню, подбор предметов, двери) — в `tools/translate.py`,
надписи-картинки меню — в `tools/build.py` (словарь `MENU`).

## GitHub Pages

Сайт игры — папка `docs/` (статические файлы, `.nojekyll`). Включить один раз:
Settings → Pages → Build and deployment → Source: «Deploy from a branch»,
ветка `main` (или рабочая), папка `/docs`. Адрес: https://timursl.github.io/holos-doom/
