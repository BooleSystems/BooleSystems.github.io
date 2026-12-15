// SPDX-License-Identifier: MIT
// The "Try it" page: boots the latest release (or its demo) in v86 (assets/v86/). Nothing
// is downloaded until Start is pressed. Before booting, a short speed check
// warns on a slow device and lets the visitor go ahead anyway.
(function () {
  var root = document.getElementById('try');
  var cfgEl = document.getElementById('try-config');
  if (!root || !cfgEl) return;
  var cfg = JSON.parse(cfgEl.textContent);
  var S = cfg.text;
  function $(sel) { return root.querySelector(sel); }
  var msg = $('.try-msg'), start = $('.try-start'), slow = $('.try-slow'), bar = $('.try-bar');
  var screenWrap = $('.try-screen'), vm = $('.try-vm'), controls = $('.try-controls');
  var emulator = null, busy = false, serial = '', ready = cfg.ready ? new RegExp(cfg.ready) : null;

  // Rounds of a small integer loop per second. A cloud machine that scores
  // about 150000 boots BooleOS 0.28.0 to Raster in about 7 s, so below SLOW
  // (8 times slower) the same boot takes about a minute or more.
  var SLOW = 20000;

  // Set-1 scancodes: press, release.
  var KEYS = {
    esc: [0x01, 0x81], enter: [0x1c, 0x9c],
    up: [0xe0, 0x48, 0xe0, 0xc8], down: [0xe0, 0x50, 0xe0, 0xd0],
    left: [0xe0, 0x4b, 0xe0, 0xcb], right: [0xe0, 0x4d, 0xe0, 0xcd]
  };

  function say(text) { msg.textContent = text; }
  function show(el, on) { el.hidden = !on; }
  function mb(n) { return (n / 1e6).toFixed(1) + ' MB'; }

  function supported() {
    return typeof WebAssembly === 'object' && typeof DecompressionStream === 'function' &&
      typeof fetch === 'function' && typeof Blob === 'function' && !!Blob.prototype.stream;
  }

  function speed() {
    var buf = new Uint32Array(4096), x = 1, best = 0;
    for (var run = 0; run < 3; run++) {
      var rounds = 0, t0 = performance.now(), end = t0 + 120;
      while (performance.now() < end) {
        for (var i = 0; i < 4096; i++) { x = (Math.imul(x ^ (x >>> 15), 0x2c1b3c6d) + i) | 0; buf[i] ^= x; }
        rounds++;
      }
      best = Math.max(best, rounds / ((performance.now() - t0) / 1000));
    }
    return best;
  }

  function looksSlow() {
    var score = speed();
    root.setAttribute('data-speed', Math.round(score));
    if (score < SLOW) return true;
    if (navigator.deviceMemory && navigator.deviceMemory < 2) return true;
    return false;
  }

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      if (window.V86) return resolve();
      var s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = function () { reject(new Error(src.split('?')[0])); };
      document.head.appendChild(s);
    });
  }

  // A plain release boots its blank disk, downloaded whole. A demo's disk is
  // cut in parts that v86 fetches only when the system reads them.
  function disk(buffer) {
    if (!cfg.parts) return { buffer: buffer };
    return { url: cfg.parts.url, size: cfg.parts.size, async: true,
             use_parts: true, fixed_chunk_size: cfg.parts.chunk };
  }

  // Download a gzipped file with progress, then unpack it. If something on
  // the way already unpacked it (a server adding Content-Encoding), use it as is.
  function fetchGz(url, onBytes) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error(url.split('?')[0] + ': HTTP ' + r.status);
      var reader = r.body.getReader(), chunks = [];
      function pump() {
        return reader.read().then(function (res) {
          if (res.done) return new Blob(chunks);
          chunks.push(res.value);
          onBytes(res.value.byteLength);
          return pump();
        });
      }
      return pump();
    }).then(function (blob) {
      return blob.slice(0, 2).arrayBuffer().then(function (head) {
        var h = new Uint8Array(head);
        if (h[0] === 0x1f && h[1] === 0x8b) {
          return new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
        }
        return blob.arrayBuffer();
      });
    });
  }

  function fail(e) {
    busy = false;
    show(bar, false);
    say(S.error.replace('{msg}', (e && e.message) || String(e)));
  }

  function boot() {
    busy = true;
    show(start, false);
    show(slow, false);
    show(bar, true);
    var got = 0, total = cfg.bytes, fill = bar.firstElementChild;
    function progress(n) {
      got += n;
      fill.style.width = Math.min(100, 100 * got / total).toFixed(1) + '%';
      say(S.loading.replace('{done}', mb(Math.min(got, total))).replace('{total}', mb(total)));
    }
    progress(0);
    Promise.all([loadScript(cfg.lib), fetchGz(cfg.iso, progress), cfg.disk ? fetchGz(cfg.disk, progress) : null])
      .then(function (r) {
        say(S.booting);
        show(bar, false);
        show(screenWrap, true);
        serial = '';
        emulator = new window.V86({
          wasm_path: cfg.wasm,
          bios: { url: cfg.bios },
          vga_bios: { url: cfg.vgabios },
          cdrom: { buffer: r[1] },
          hda: disk(r[2]),
          boot_order: 0x123,
          memory_size: cfg.memory || 128 * 1024 * 1024,
          vga_memory_size: 16 * 1024 * 1024,
          screen: { container: vm, use_graphical_text: true },
          autostart: true
        });
        emulator.add_listener('emulator-started', function () {
          show(controls, true);
          mouseState();
          if (!watch) unstick();
          if (!ready) say(S.running);
        });
        emulator.add_listener('serial0-output-byte', function (b) {
          serial = (serial + String.fromCharCode(b)).slice(-256);
          if (ready && ready.test(serial)) {
            ready = null;
            root.setAttribute('data-state', 'running');
            say(S.running);
          }
        });
        busy = false;
      })
      .catch(fail);
  }

  // A key that reaches the guest while its kernel sets up the interrupt
  // controller can leave the PS/2 byte unread with its interrupt lost; the
  // emulated controller then raises no interrupt for later keys, so every key
  // is dead until reboot. If the same byte is still unread at two checks in a
  // row (the queue has not moved), raise its interrupt again so the guest
  // reads it and input comes back. Queued keys are dropped first, so keys
  // typed during boot do not replay; mouse bytes are kept, because dropping
  // part of a 3-byte packet would put the guest's mouse driver out of step.
  // v86 also loses an IRQ 12 now and then while the mouse streams, so the
  // check runs often enough that the cursor does not visibly stall.
  var watch = null;
  function unstick() {
    var cpu = emulator && emulator.v86 && emulator.v86.cpu;
    var ps2 = cpu && cpu.devices && cpu.devices.ps2;
    if (!ps2 || !cpu.device_raise_irq || !ps2.kbd_buffer || !ps2.mouse_buffer) return;
    var last = null;
    watch = setInterval(function () {
      if (!emulator) return;
      if (!ps2.next_byte_is_ready) { last = null; return; }
      var now = (ps2.next_byte_is_aux ? 'm' : 'k') + ps2.kbd_buffer.start + ':' + ps2.mouse_buffer.start;
      if (now !== last) { last = now; return; }
      var irq = ps2.next_byte_is_aux ? 12 : 1;
      if (irq === 1 && ps2.kbd_buffer.clear) ps2.kbd_buffer.clear();
      cpu.device_lower_irq(irq);
      cpu.device_raise_irq(irq);
      last = null;
    }, 150);
  }

  // The guest has a PS/2 mouse, which only reports movement, so its cursor
  // drifts away from the page's pointer. With a mouse, the guest only gets
  // it while the pointer is locked to the page: a click on the screen locks
  // it (that click does not reach the guest) and Esc frees it. A touch screen
  // has no lock, so there the emulator keeps the mouse as before.
  var finePointer = !(window.matchMedia && window.matchMedia('(pointer: coarse)').matches) &&
    !!document.body.requestPointerLock;
  var hint = $('.try-mouse');
  function mouseState() {
    if (!emulator || !finePointer) { show(hint, false); return; }
    var held = !!document.pointerLockElement;
    emulator.mouse_set_enabled(held);
    hint.textContent = held ? S.mouse_held : S.mouse_free;
    show(hint, true);
  }
  document.addEventListener('pointerlockchange', mouseState);
  vm.addEventListener('mousedown', function (ev) {
    if (!emulator || !finePointer || document.pointerLockElement) return;
    ev.stopPropagation();
    ev.preventDefault();
    emulator.lock_mouse();
  });

  function stop() {
    if (!emulator) return;
    if (document.pointerLockElement && document.exitPointerLock) document.exitPointerLock();
    var e = emulator;
    if (watch) clearInterval(watch);
    watch = null;
    emulator = null;
    show(controls, false);
    show(screenWrap, false);
    show(hint, false);
    Promise.resolve(e.destroy ? e.destroy() : e.stop()).catch(function () {});
    ready = cfg.ready ? new RegExp(cfg.ready) : null;
    root.removeAttribute('data-state');
    show(start, true);
    say(S.off);
  }

  root.addEventListener('click', function (ev) {
    var b = ev.target.closest('button');
    if (!b) return;
    var act = b.getAttribute('data-act'), key = b.getAttribute('data-key');
    if (key && emulator) {
      emulator.keyboard_send_scancodes(KEYS[key]);
    } else if (act === 'start' && !busy && !emulator) {
      if (!supported()) { say(S.nosupport); return; }
      say(S.checking);
      show(start, false);
      // Let the message paint before the check holds the page for ~0.4 s.
      setTimeout(function () {
        if (looksSlow()) { say(S.slow); show(slow, true); } else { boot(); }
      }, 50);
    } else if (act === 'anyway' && !busy) {
      boot();
    } else if (act === 'cancel') {
      show(slow, false);
      show(start, true);
      say('');
    } else if (act === 'stop') {
      stop();
    } else if (act === 'full') {
      var el = screenWrap;
      (el.requestFullscreen || el.webkitRequestFullscreen || function () {}).call(el);
    }
    // Hand the keyboard back to the emulator after a button press.
    if (b.blur) b.blur();
  });

  var form = $('.try-type');
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var input = form.querySelector('input');
    if (!emulator) return;
    if (input.value) emulator.keyboard_send_text(input.value);
    emulator.keyboard_send_scancodes(KEYS.enter);
    input.value = '';
  });
})();
