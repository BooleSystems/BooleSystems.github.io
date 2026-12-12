#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Boot a BooleOS release ISO in QEMU (headless) and save screenshots.

Usage: screens.py ISO DISK OUTDIR

Every wait polls a condition (serial log or VGA text memory) with a timeout;
no fixed sleeps stand in for "the guest is probably ready". Exit code 0 only
if every shot was taken; a failed shot leaves the previous PNG in place.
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


def shell_shots(iso, disk, out):
    vm = Vm(iso, disk)
    try:
        vm.wait_serial(r"\n> ", 90)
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
        vm.shot(os.path.join(out, "grub.png"))
        lines = vm.screen().splitlines()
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
