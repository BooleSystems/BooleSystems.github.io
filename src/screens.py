#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Boot a BooleOS release ISO in QEMU (headless) and save screenshots.

Usage: screens.py ISO DISK OUTDIR

Every wait polls a condition (serial log, VGA text memory or the pixels of a
screendump) with a timeout; no fixed sleeps stand in for "the guest is
probably ready". Exit code 0 only if every shot was taken. build.py points
OUTDIR at an empty directory and only replaces the published shots when the
whole set worked.

From 0.28.0 the default GRUB entry boots into Raster, the graphical launcher,
on a 1024x768 framebuffer. Those releases get Raster shots and a selftest run
from Raster; older ones boot to the shell in VGA text mode and get a boot log
shot instead. The layout and colors below follow BooleOS's user/raster.c and
its tools/test/cases/raster.py.
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

QEMU = os.environ.get("QEMU", "qemu-system-x86_64")
POLL = 0.1

FB_RE = r"\[FB\]\s+Framebuffer (\d+)x(\d+)x\d+ at"
RASTER_UP_RE = r"raster: entries (\d+)"
PROMPT_RE = r"\n> "
TITLEBAR = 0x304A68
TILE = 0x384858
TILE_SEL = 0xD08030
TITLE_H, HINT_H, TILE_W, TILE_H, GAP, MARGIN = 48, 80, 240, 128, 32, 32

KEYS = {" ": "spc", ".": "dot", "-": "minus", "/": "slash", "\n": "ret",
        ",": "comma", "=": "equal", "_": ("shift", "minus"),
        ">": ("shift", "dot"), "|": ("shift", "backslash")}


class Vm:
    def __init__(self, iso, disk):
        self.dir = tempfile.mkdtemp(prefix="bos-shot-")
        self.disk = os.path.join(self.dir, "disk.img")
        shutil.copyfile(disk, self.disk)
        self.serial_path = os.path.join(self.dir, "serial.log")
        self.qmp_path = os.path.join(self.dir, "qmp.sock")
        args = [QEMU, "-boot", "d", "-cdrom", iso,
                "-drive", "file=%s,format=raw,if=ide" % self.disk,
                "-m", "256M", "-no-shutdown", "-no-reboot",
                "-display", "none",
                "-serial", "file:%s" % self.serial_path,
                "-qmp", "unix:%s,server,nowait" % self.qmp_path]
        self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 15
        while True:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(self.qmp_path)
                self.sock = s
                break
            except OSError:
                s.close()
                if time.monotonic() > deadline:
                    raise RuntimeError("QMP socket did not come up")
                time.sleep(POLL)
        self.buf = b""
        self._read()
        self.cmd("qmp_capabilities")

    def _read(self):
        while b"\n" not in self.buf:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError("QMP closed")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        return json.loads(line)

    def cmd(self, name, **args):
        self.sock.sendall(json.dumps({"execute": name, "arguments": args}).encode() + b"\n")
        while True:
            msg = self._read()
            if "return" in msg:
                return msg["return"]
            if "error" in msg:
                raise RuntimeError("%s: %s" % (name, msg["error"]))

    def serial(self):
        try:
            with open(self.serial_path, "rb") as f:
                return f.read().decode("latin-1")
        except OSError:
            return ""

    def screen(self):
        """The 80x25 VGA text buffer as text."""
        path = os.path.join(self.dir, "vga.bin")
        self.cmd("pmemsave", val=0xB8000, size=4000, filename=path)
        deadline = time.monotonic() + 5
        while not (os.path.exists(path) and os.path.getsize(path) == 4000):
            if time.monotonic() > deadline:
                return ""
            time.sleep(POLL)
        with open(path, "rb") as f:
            raw = f.read()
        rows = []
        for r in range(25):
            rows.append("".join(chr(raw[(r * 80 + c) * 2]) if 32 <= raw[(r * 80 + c) * 2] < 127 else " "
                                for c in range(80)).rstrip())
        return "\n".join(rows)

    def wait(self, test, timeout, what):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if test():
                return
            if self.proc.poll() is not None:
                raise RuntimeError("QEMU exited while waiting for " + what)
            time.sleep(POLL)
        raise RuntimeError("timed out waiting for " + what)

    def wait_serial(self, regex, timeout, after=0):
        self.wait(lambda: re.search(regex, self.serial()[after:]), timeout, repr(regex))

    def wait_screen(self, needle, timeout):
        self.wait(lambda: needle in self.screen(), timeout, repr(needle))

    def key(self, *names):
        self.cmd("send-key", keys=[{"type": "qcode", "data": n} for n in names])

    def type(self, text):
        for ch in text:
            k = KEYS.get(ch)
            if k is None:
                if ch.isupper():
                    k = ("shift", ch.lower())
                else:
                    k = ch
            self.key(*(k if isinstance(k, tuple) else (k,)))
            time.sleep(0.03)  # key repeat spacing for the PS/2 ring buffer

    def run(self, line, timeout=30):
        """Type a shell line and wait for the next prompt on serial."""
        mark = len(self.serial())
        self.type(line + "\n")
        self.wait_serial(r"\n> ", timeout, after=mark)

    def pixels(self):
        """(width, height, RGB bytes) of the screen, from a PPM screendump."""
        path = os.path.join(self.dir, "screen.ppm")
        if os.path.exists(path):
            os.remove(path)
        self.cmd("screendump", filename=path)
        self.wait(lambda: os.path.exists(path) and os.path.getsize(path) > 0, 10, "screendump")
        with open(path, "rb") as f:
            data = f.read()
        m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
        if not m:
            raise RuntimeError("screendump is not a PPM")
        w, h = int(m.group(1)), int(m.group(2))
        return w, h, data[m.end():m.end() + w * h * 3]

    def shot(self, path):
        tmp = path + ".tmp.png"
        self.cmd("screendump", filename=tmp, format="png")
        self.wait(lambda: os.path.exists(tmp) and os.path.getsize(tmp) > 0, 10, "screendump")
        os.replace(tmp, path)
        print("  shot", os.path.basename(path))

    def close(self):
        try:
            self.cmd("quit")
        except Exception:
            pass
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        shutil.rmtree(self.dir, ignore_errors=True)


class Raster:
    """Where Raster draws its tiles (user/raster.c layout()), so a shot can
    wait until the screen shows what it should."""

    def __init__(self, vm, w, h, ntiles):
        self.vm, self.w, self.h, self.n = vm, w, h, ntiles
        self.cols = max(1, min(ntiles, (w - 2 * MARGIN + GAP) // (TILE_W + GAP)))
        self.rows = max(1, (h - TITLE_H - HINT_H - 2 * GAP + GAP) // (TILE_H + GAP))
        used = min(self.rows, (ntiles + self.cols - 1) // self.cols)
        self.grid_x = (w - (self.cols * TILE_W + (self.cols - 1) * GAP)) // 2
        self.grid_y = TITLE_H + (h - TITLE_H - HINT_H - (used * TILE_H + (used - 1) * GAP)) // 2
        self.px = b""

    def pixel(self, x, y):
        o = (y * self.w + x) * 3
        r, g, b = self.px[o:o + 3]
        return (r << 16) | (g << 8) | b

    def tile(self, i):
        x = self.grid_x + (i % self.cols) * (TILE_W + GAP)
        y = self.grid_y + (i // self.cols) * (TILE_H + GAP)
        return self.pixel(x + 8, y + 8)

    def only_selected(self, sel):
        w, h, self.px = self.vm.pixels()
        if (w, h) != (self.w, self.h) or self.pixel(2, 2) != TITLEBAR:
            return False
        shown = min(self.n, self.cols * self.rows)
        return all(self.tile(i) == (TILE_SEL if i == sel else TILE) for i in range(shown))

    def wait_selected(self, sel, timeout=20):
        self.vm.wait(lambda: self.only_selected(sel), timeout, "Raster with tile %d selected" % sel)


def gui_shots(vm, out):
    """0.28.0 and later: Raster at boot, a selftest run from it, then the
    shell on the framebuffer console."""
    m = re.search(FB_RE, vm.serial())
    if not m:
        raise RuntimeError("Raster came up but there is no [FB] line on serial")
    n = int(re.search(RASTER_UP_RE, vm.serial()).group(1))
    ras = Raster(vm, int(m.group(1)), int(m.group(2)), n)
    ras.wait_selected(0)
    # The selftest tile, picked with the arrow keys like a person would.
    sel = 2
    for _ in range(sel):
        vm.key("right")
    ras.wait_selected(sel)
    vm.shot(os.path.join(out, "raster.png"))
    mark = len(vm.serial())
    vm.key("ret")
    vm.wait_serial(r"Selftest: \d+/\d+ passed", 180, after=mark)
    vm.wait_serial(r"raster: press a key to go back", 30, after=mark)
    vm.shot(os.path.join(out, "raster_run.png"))
    vm.key("spc")
    ras.wait_selected(sel)
    mark = len(vm.serial())
    vm.key("esc")
    vm.wait_serial(r"raster: done", 15, after=mark)
    vm.wait_serial(PROMPT_RE, 15, after=mark)


def shell_shots(iso, disk, out):
    vm = Vm(iso, disk)
    try:
        vm.wait_serial(PROMPT_RE + "|" + RASTER_UP_RE, 90)
        if re.search(RASTER_UP_RE, vm.serial()):
            gui_shots(vm, out)
        else:
            vm.shot(os.path.join(out, "boot.png"))
        vm.run("clear")
        vm.run("fetch")
        vm.run("ls")
        vm.run("ps")
        vm.shot(os.path.join(out, "shell.png"))
        vm.run("clear")
        vm.run("lspci")
        vm.run("ping 10.0.2.2", timeout=60)
        vm.shot(os.path.join(out, "hardware.png"))
        if os.path.exists(os.path.join(out, "raster_run.png")):
            return
        vm.run("clear")
        mark = len(vm.serial())
        vm.type("run selftest\n")
        vm.wait_serial(r"Selftest: \d+/\d+ passed", 180, after=mark)
        vm.shot(os.path.join(out, "selftest.png"))
    finally:
        vm.close()


def safemode_shot(iso, disk, out):
    vm = Vm(iso, disk)
    try:
        # GRUB menu: wait until it is drawn, then pick the Safe Mode entry.
        vm.wait_screen("Safe Mode", 30)
        vm.wait(lambda: "executed automatically" in vm.screen(), 30, "the GRUB countdown line")
        lines = vm.screen().splitlines()
        # 0.28.0 split the menu into the GUI and text mode entries.
        name = "menu.png" if any("(text mode)" in l for l in lines) else "grub.png"
        vm.shot(os.path.join(out, name))
        entries = [l for l in lines if "BooleOS" in l]
        idx = next(i for i, l in enumerate(entries) if "Safe Mode" in l)
        for _ in range(idx):
            vm.key("down")
        vm.key("ret")
        vm.wait(lambda: "GNU GRUB" not in vm.screen() and "Safe Mode" in vm.screen(), 60, "Safe Mode menu")
        vm.wait(lambda: re.search(r"\n\s*\d[.)]", vm.screen()) is not None, 30, "menu items")
        vm.shot(os.path.join(out, "safemode.png"))
    finally:
        vm.close()


def main():
    iso, disk, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    ok = True
    for fn in (safemode_shot, shell_shots):
        try:
            fn(iso, disk, out)
        except Exception as e:
            ok = False
            print("screens: %s failed: %s" % (fn.__name__, e), file=sys.stderr)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
