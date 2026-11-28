// ХОЛОС: запуск движка, музыка и сенсорное управление.
(function () {
  "use strict";

  var WAD = "holos.wad";
  // версия сборки (tools/stamp.py): к адресам файлов, чтобы браузер не смешивал
  // старый движок с новым WAD из кэша
  var VERSION = "922833498f";
  var statusEl = document.getElementById("status");
  var canvas = document.getElementById("canvas");
  var started = false;

  // ---------- музыка: движок вызывает эти функции (см. engine/src/doom/s_sound.c)
  var TRACKS = ["dm2ttl", "dm2int", "read_m", "evil", "runnin", "stalks", "countd", "betwee",
    "doom", "the_da", "shawn", "ddtblu", "in_cit", "dead", "stlks2", "theda2", "doom2"];
  var audio = new Audio();
  audio.preload = "auto";
  var musicVolume = 0.6, current = "";
  window.holosMusic = function (name, loop) {
    name = (name || "").toLowerCase();
    if (name === current) return;
    current = name;
    audio.pause();
    if (!name || TRACKS.indexOf(name) < 0) return;
    audio.src = "music/" + name + ".mp3";
    audio.loop = !!loop;
    audio.volume = musicVolume;
    audio.play().catch(function () {});
  };
  window.holosMusicVolume = function (v) { // 0..127
    musicVolume = Math.max(0, Math.min(1, v / 127));
    audio.volume = musicVolume;
  };
  window.holosMusicPause = function (p) {
    if (p) audio.pause(); else if (current) audio.play().catch(function () {});
  };

  // ---------- синтетические нажатия клавиш для SDL
  var KEYS = {
    up: ["ArrowUp", "ArrowUp", 38], down: ["ArrowDown", "ArrowDown", 40],
    left: ["ArrowLeft", "ArrowLeft", 37], right: ["ArrowRight", "ArrowRight", 39],
    fire: ["Control", "ControlLeft", 17], use: [" ", "Space", 32], run: ["Shift", "ShiftLeft", 16],
    esc: ["Escape", "Escape", 27], enter: ["Enter", "Enter", 13], tab: ["Tab", "Tab", 9],
    y: ["y", "KeyY", 89], sl: ["a", "KeyA", 65], sr: ["d", "KeyD", 68],
    next: ["]", "BracketRight", 221], prev: ["[", "BracketLeft", 219]
  };
  for (var d = 1; d <= 7; d++) KEYS["w" + d] = [String(d), "Digit" + d, 48 + d];
  var down = {};
  function key(name, isDown) {
    if (!!down[name] === isDown) return;
    down[name] = isDown;
    var k = KEYS[name];
    var ev = new KeyboardEvent(isDown ? "keydown" : "keyup", { key: k[0], code: k[1], bubbles: true, cancelable: true });
    Object.defineProperty(ev, "keyCode", { get: function () { return k[2]; } });
    Object.defineProperty(ev, "which", { get: function () { return k[2]; } });
    window.dispatchEvent(ev);
  }
  function tap(name) { key(name, true); setTimeout(function () { key(name, false); }, 90); }

  // ---------- сенсорное управление
  // Левая половина экрана — джойстик там, где коснулся палец: вверх/вниз —
  // ходьба, влево/вправо — шаг в сторону. Правая половина — свайп поворачивает,
  // короткий тап открывает двери. ОГОНЬ: держать — стрелять, вести пальцем —
  // целиться. Бег включён по умолчанию.
  // Режим: сенсорный, только если главный указатель — палец (телефон, планшет).
  // Хромбук и ноутбук с сенсорным экраном — режим ПК. Режим меняется на ходу:
  // коснулись экрана — сенсорный, нажали клавишу или двинули мышь — ПК.
  var isTouch = !!(window.matchMedia && matchMedia("(hover: none) and (pointer: coarse)").matches);
  function setTouch(on) {
    if (isTouch === on) return;
    isTouch = on;
    document.body.classList.toggle("touch", on);
    if (on && document.pointerLockElement) document.exitPointerLock();
    updateMouseHint();
  }
  document.body.classList.toggle("touch", isTouch);
  window.addEventListener("touchstart", function () { setTouch(true); }, { capture: true, passive: true });
  window.addEventListener("keydown", function (e) { if (e.isTrusted) setTouch(false); }, true);
  window.addEventListener("pointermove", function (e) { if (e.isTrusted && e.pointerType === "mouse") setTouch(false); }, true);

  var LOOK_SENS = 1.0;          // полный экран по ширине = пол-оборота
  function look(dxPixels) {
    if (!Module._holos_look) return;
    var units = Math.round(dxPixels * LOOK_SENS * 32768 / Math.max(320, window.innerWidth));
    if (units) Module._holos_look(units);
  }
  function vibrate(ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) {} }

  function press(id, fn, release) {
    var el = document.getElementById(id);
    el.addEventListener("touchstart", function (e) { e.preventDefault(); e.stopPropagation(); el.classList.add("on"); fn(e); }, { passive: false });
    var up = function (e) { e.preventDefault(); e.stopPropagation(); el.classList.remove("on"); if (release) release(e); };
    el.addEventListener("touchend", up, { passive: false });
    el.addEventListener("touchcancel", up, { passive: false });
    return el;
  }

  // огонь + прицеливание тем же пальцем
  var fireEl = press("b-fire", function (e) {
    key("fire", true); vibrate(10);
    fireEl.lastX = e.changedTouches[0].clientX;
  }, function () { key("fire", false); });
  fireEl.addEventListener("touchmove", function (e) {
    e.preventDefault(); e.stopPropagation();
    var t = e.changedTouches[0];
    look(t.clientX - fireEl.lastX);
    fireEl.lastX = t.clientX;
  }, { passive: false });

  press("b-weap", function () { tap("next"); vibrate(10); });
  press("b-use", function () { key("use", true); vibrate(10); }, function () { key("use", false); });
  press("b-menu", function () { tap("esc"); });
  press("b-enter", function () { tap("enter"); });
  press("b-yes", function () { tap("y"); });
  press("b-map", function () { tap("tab"); });

  // джойстик и свайп
  var stick = document.getElementById("stick"), knob = document.getElementById("knob");
  var moveId = null, moveX = 0, moveY = 0;
  var lookId = null, lookX = 0, lookStartX = 0, lookStartY = 0, lookStartT = 0, lookMoved = 0;
  function stickRadius() { return Math.min(window.innerWidth, window.innerHeight) * 0.14; }
  function setMove(dx, dy) {
    var r = stickRadius(), len = Math.hypot(dx, dy);
    if (len > r) { dx = dx / len * r; dy = dy / len * r; }
    knob.style.transform = "translate(" + dx + "px," + dy + "px)";
    var nx = dx / r, ny = dy / r, dz = 0.3;
    key("up", ny < -dz); key("down", ny > dz);
    key("sl", nx < -dz); key("sr", nx > dz);
  }
  function moveEnd() {
    moveId = null; stick.style.display = "none";
    key("up", false); key("down", false); key("sl", false); key("sr", false);
  }
  var zone = document.getElementById("zone");
  zone.addEventListener("touchstart", function (e) {
    e.preventDefault();
    for (var i = 0; i < e.changedTouches.length; i++) {
      var t = e.changedTouches[i];
      if (t.clientX < window.innerWidth / 2 && moveId === null) {
        moveId = t.identifier; moveX = t.clientX; moveY = t.clientY;
        stick.style.left = moveX + "px"; stick.style.top = moveY + "px";
        stick.style.display = "block"; setMove(0, 0);
      } else if (t.clientX >= window.innerWidth / 2 && lookId === null) {
        lookId = t.identifier; lookX = lookStartX = t.clientX; lookStartY = t.clientY;
        lookStartT = Date.now(); lookMoved = 0;
      }
    }
  }, { passive: false });
  zone.addEventListener("touchmove", function (e) {
    e.preventDefault();
    for (var i = 0; i < e.changedTouches.length; i++) {
      var t = e.changedTouches[i];
      if (t.identifier === moveId) setMove(t.clientX - moveX, t.clientY - moveY);
      else if (t.identifier === lookId) {
        look(t.clientX - lookX);
        lookX = t.clientX;
        lookMoved = Math.max(lookMoved, Math.hypot(t.clientX - lookStartX, t.clientY - lookStartY));
      }
    }
  }, { passive: false });
  var zoneEnd = function (e) {
    e.preventDefault();
    for (var i = 0; i < e.changedTouches.length; i++) {
      var t = e.changedTouches[i];
      if (t.identifier === moveId) moveEnd();
      else if (t.identifier === lookId) {
        lookId = null;
        if (lookMoved < 12 && Date.now() - lookStartT < 300) { tap("use"); vibrate(10); }  // тап — открыть
      }
    }
  };
  zone.addEventListener("touchend", zoneEnd, { passive: false });
  zone.addEventListener("touchcancel", zoneEnd, { passive: false });

  // ---------- ПК: WASD, мышь (захват указателя), ЛКМ — огонь, E — открыть
  var MOUSE_SENS = 16;          // единиц поворота на пиксель мыши (65536 — оборот)
  var mouseHint = document.getElementById("mouse-hint");
  function updateMouseHint() {
    if (!mouseHint) return;
    mouseHint.style.display = (started && !isTouch && !crashed && !document.pointerLockElement) ? "block" : "none";
  }
  canvas.addEventListener("click", function () {
    if (started && !isTouch && canvas.requestPointerLock) canvas.requestPointerLock();
  });
  mouseHint.addEventListener("click", function () {
    if (started && !isTouch && canvas.requestPointerLock) canvas.requestPointerLock();
  });
  document.addEventListener("pointerlockchange", function () {
    if (!document.pointerLockElement) key("fire", false);
    updateMouseHint();
  });
  document.addEventListener("mousemove", function (e) {
    if (document.pointerLockElement === canvas && Module._holos_look && e.movementX)
      Module._holos_look(Math.round(e.movementX * MOUSE_SENS));
  });
  document.addEventListener("mousedown", function (e) {
    if (document.pointerLockElement !== canvas) return;
    e.preventDefault();
    if (e.button === 0) key("fire", true);
    else if (e.button === 2) tap("use");
    else if (e.button === 1) tap("next");
  });
  document.addEventListener("mouseup", function (e) {
    if (e.button === 0) key("fire", false);
  });
  document.addEventListener("wheel", function (e) {
    if (document.pointerLockElement !== canvas) return;
    e.preventDefault();
    tap(e.deltaY > 0 ? "next" : "prev");
  }, { passive: false });
  document.addEventListener("contextmenu", function (e) { if (started) e.preventDefault(); });
  // подсказка при первом запуске на телефоне
  function showHint() {
    var h = document.getElementById("hint-touch");
    if (!h) return;
    h.style.display = "block";
    setTimeout(function () { h.style.opacity = "0"; }, 5000);
    setTimeout(function () { h.style.display = "none"; }, 6000);
  }

  // ---------- если движок упал: показать причину вместо чёрного экрана
  var lastLines = [];
  function remember(t) {
    lastLines.push(String(t));
    if (lastLines.length > 12) lastLines.shift();
  }
  var crashed = false;
  function crash(reason) {
    if (crashed || !started) return;
    crashed = true;
    try { audio.pause(); } catch (e) {}
    try { if (document.pointerLockElement) document.exitPointerLock(); updateMouseHint(); } catch (e) {}
    var box = document.createElement("div");
    box.id = "crash";
    box.innerHTML = "<h2>Игра упала</h2><p>Пришлите, пожалуйста, этот текст разработчикам:</p><pre></pre>" +
      "<button>Перезапустить</button>";
    box.querySelector("pre").textContent = reason + "\n\n" + lastLines.join("\n") +
      "\n\nверсия " + VERSION + "\n" + navigator.userAgent;
    box.querySelector("button").onclick = function () { location.reload(); };
    document.body.appendChild(box);
  }
  window.addEventListener("error", function (e) {
    // ошибки расширений браузера и посторонних скриптов не считаем
    if (e.filename && e.filename.indexOf(location.origin) !== 0) return;
    if (/ResizeObserver/.test(String(e.message))) return;
    crash(String(e.message || e.error || e));
  });
  window.addEventListener("unhandledrejection", function (e) { crash("promise: " + String(e.reason)); });

  // ---------- движок
  var ready = false;
  window.Module = {
    noInitialRun: true,
    canvas: canvas,
    print: function (t) { console.log(t); remember(t); },
    printErr: function (t) {
      console.warn(t); remember(t);
      // I_Error движка: сообщение, затем повторные вызовы — игра остановилась
      if (/recursive call to I_Error|^Error:/.test(String(t))) crash("ошибка движка");
    },
    locateFile: function (path) { return path + "?v=" + VERSION; },
    onAbort: function (what) { crash("abort: " + what); },
    onExit: function (code) { if (code !== 0) crash("код выхода " + code); },
    preRun: [function () {
      Module.FS.createPreloadedFile("/", WAD, WAD + "?v=" + VERSION, true, false);
      Module.FS.writeFile("/default.cfg",
        "snd_musicdevice 0\nscreenblocks 10\nshow_messages 1\nusegamma 1\n" +
        // WASD (сканкоды DOS; стрелки работают всегда), мышь — через holos_look, бег всегда
        "key_up 17\nkey_down 31\nkey_strafeleft 30\nkey_straferight 32\n" +
        "use_mouse 0\njoyb_speed 29\nsnd_samplerate 22050\n");
      Module.FS.writeFile("/extra.cfg", "key_nextweapon 27\nkey_prevweapon 26\nnovert 1\n");
    }],
    setStatus: function (t) { if (t) statusEl.textContent = t.replace("Downloading data...", "Загрузка данных…"); },
    onRuntimeInitialized: function () {
      // сохранения: каталог движка /libsdl живёт в IndexedDB браузера
      var FS = Module.FS;
      var done = function () {
        ready = true;
        statusEl.textContent = "Готово. Нажмите «ИГРАТЬ».";
      };
      try {
        try { FS.mkdir("/libsdl"); } catch (e) {}
        FS.mount(FS.filesystems.IDBFS, {}, "/libsdl");
        FS.syncfs(true, function (err) {
          if (err) console.warn("сохранения не загружены", err);
          done();
        });
      } catch (e) {
        console.warn("IndexedDB недоступна, сохранения не переживут перезагрузку", e);
        done();
      }
    }
  };

  var syncing = false;
  function persist() {
    if (!started || syncing || !Module.FS) return;
    syncing = true;
    try {
      Module.FS.syncfs(false, function () { syncing = false; });
    } catch (e) { syncing = false; }
  }
  setInterval(persist, 5000);
  window.addEventListener("pagehide", persist);
  document.addEventListener("visibilitychange", function () { if (document.hidden) persist(); });

  document.getElementById("play").addEventListener("click", function () {
    if (!ready || started) return;
    started = true;
    // разблокировка звука на мобильных: первый play() — внутри жеста
    audio.src = "music/dm2ttl.mp3"; audio.play().catch(function () {}); audio.pause();
    document.getElementById("start").style.display = "none";
    // размер картинки — в настоящих пикселях экрана (на ПК — на весь экран)
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var bw = window.innerWidth, bh = window.innerHeight;
    if (!isTouch && document.documentElement.requestFullscreen) {
      document.documentElement.requestFullscreen().catch(function () {});
      bw = Math.max(bw, screen.width); bh = Math.max(bh, screen.height);
    }
    var ch = Math.min(bh, bw * 3 / 4), cw = ch * 4 / 3;
    var W = Math.max(640, Math.round(cw * dpr / 2) * 2), H = Math.max(480, Math.round(ch * dpr / 2) * 2);
    var args = ["-iwad", WAD, "-window", "-nogui", "-nomusic", "-config", "/default.cfg", "-extraconfig", "/extra.cfg",
      "-width", String(W), "-height", String(H)];
    // для отладки: ?warp=5&skill=4
    var q = new URLSearchParams(location.search);
    if (/^\d+$/.test(q.get("warp") || "")) args.push("-warp", q.get("warp"));
    if (/^[1-5]$/.test(q.get("skill") || "")) args.push("-skill", q.get("skill"));
    if (isTouch) showHint();
    Module.callMain(args);
    // SDL ставит холсту размер в CSS-пикселях; размер на странице задаёт CSS
    canvas.style.width = ""; canvas.style.height = "";
    canvas.focus();
    updateMouseHint();
  });

  var s = document.createElement("script");
  s.src = "holos-doom.js?v=" + VERSION;
  document.body.appendChild(s);
})();
