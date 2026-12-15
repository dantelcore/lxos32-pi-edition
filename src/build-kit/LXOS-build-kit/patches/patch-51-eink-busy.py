#!/usr/bin/env python3
"""patch-51-eink-busy.py - the e-ink panel waits for itself again (no more static).

Seen 6-8 Dec 2026: the whole panel showed random black/white static with a
faint ghost of the menu, and a service restart did not clear it.

Cause (proved on the card): patch-48 set GPIOZERO_PIN_FACTORY=rpigpio to stop
gpiozero's lgpio threads (13.5 % CPU -> 0.5 %). With that factory,
gpiozero.Button cannot add edge detection on this kernel ("export_store:
invalid GPIO 24/27" in dmesg), so epdconfig._pin() swapped the BUSY pin for a
_DeadPin whose .value is always 0 = "never busy". ReadBusy() then returned at
once and the next picture was sent while the panel was still refreshing.
  rpigpio: BUSY = _DeadPin, value 0      lgpio: BUSY = Button, value 1 (busy)

Fix: when gpiozero cannot make a pin, try the plain RPi.GPIO stand-ins that
epdconfig already has (_RPiButton / _RPiLED: setup + input/output, no edge
detection) before giving up with _DeadPin. CPU stays at the patch-48 level.

Usage (one line each):
  on the card:   sudo python3 patch-51-eink-busy.py /
  on the tree:   sudo python3 patch-51-eink-busy.py ~/lxos32-payload/payload
  check only:    sudo python3 patch-51-eink-busy.py / --dry-run
  undo:          sudo python3 patch-51-eink-busy.py / --undo
"""
import os
import shutil
import subprocess
import sys

TAG = ".bak-p51"
MARK = "patch-51"
REL = "opt/lxos-eink/python/lib/TP_lib/epdconfig.py"

OLD = '''def _pin(factory, number, **kwargs):
    try:
        return factory(number, **kwargs)
    except Exception as exc:                    # noqa: BLE001
        logging.info("GPIO %s unavailable (%s) - deferred", number, exc)
        return _DeadPin(exc)
'''
NEW = '''def _pin(factory, number, **kwargs):
    try:
        return factory(number, **kwargs)
    except Exception as exc:                    # noqa: BLE001
        # patch-51: gpiozero on the rpigpio factory cannot add edge detection
        # on this kernel, so Button() fails. A _DeadPin BUSY reads 0 = "never
        # busy": the driver then sends the next picture mid-refresh and the
        # panel shows static. Plain RPi.GPIO input/output needs no edge
        # detection - use it before giving up.
        plain = _RPiButton if factory is _BUTTON else (_RPiLED if factory is _LED else None)
        if plain is not None and plain is not factory:
            try:
                p = plain(number, **kwargs)
                logging.info("GPIO %s: gpiozero failed (%s) - plain RPi.GPIO", number, exc)
                return p
            except Exception as exc2:           # noqa: BLE001
                exc = exc2
        logging.info("GPIO %s unavailable (%s) - deferred", number, exc)
        return _DeadPin(exc)
'''

PROBE = r'''
import logging, sys
logging.basicConfig(level=logging.INFO, format="%(message)s")
sys.path.insert(0, sys.argv[1])
from TP_lib import epdconfig as e
print("BUSY", type(e.GPIO_BUSY_PIN).__name__, e.GPIO_BUSY_PIN.value)
print("INT", type(e.GPIO_INT).__name__)
print("RST", type(e.GPIO_RST_PIN).__name__)
print("DC", type(e.GPIO_DC_PIN).__name__)
'''


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def probe(libdir):
    env = dict(os.environ, GPIOZERO_PIN_FACTORY="rpigpio", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-c", PROBE, libdir], capture_output=True,
                       text=True, env=env, timeout=60)
    out = {}
    for line in r.stdout.splitlines():
        parts = line.split()
        if parts:
            out[parts[0]] = parts[1:]
    return out, r.stdout + r.stderr


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        fail("give the target: / for the card, or the payload folder")
    base = os.path.abspath(args[0])
    p = os.path.join(base, REL)
    if "--undo" in sys.argv:
        if os.path.exists(p + TAG):
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print("restored " + REL)
            if base == "/":
                subprocess.run(["systemctl", "restart", "lxos-eink"])
                print("   lxos-eink restarted")
        else:
            print("nothing to undo")
        return

    text = open(p).read()
    if MARK in text:
        print("already patched: " + REL)
        return
    if text.count(OLD) != 1:
        fail("%s: the _pin() block found %d times" % (REL, text.count(OLD)))
    for need in ("class _RPiButton", "class _RPiLED", "_BUTTON = ", "_LED = "):
        if need not in text:
            fail("%s has no %s" % (REL, need))
    new = text.replace(OLD, NEW)
    try:
        compile(new, REL, "exec")
    except SyntaxError as e:
        fail("new file does not compile: %s" % e)
    if "--dry-run" in sys.argv:
        print("dry run OK")
        return

    shutil.copy2(p, p + TAG)
    with open(p + ".p51tmp", "w") as f:
        f.write(new)
    shutil.copymode(p, p + ".p51tmp")
    os.replace(p + ".p51tmp", p)
    print("patched  " + REL + "   (backup " + TAG + ")")

    # behaviour: on the card, the BUSY pin must be a real pin now
    if base == "/" and os.geteuid() == 0:
        out, raw = probe(os.path.dirname(os.path.dirname(p)))
        busy = (out.get("BUSY") or ["?"])[0]
        ok = busy not in ("_DeadPin", "?")
        print("   %-34s %s" % ("BUSY pin (rpigpio factory)", busy + (" OK" if ok else " FAIL")))
        if not ok:
            shutil.copy2(p + TAG, p)
            os.remove(p + TAG)
            print(raw)
            fail("BUSY is still a dead pin - original restored")
        subprocess.run(["systemctl", "restart", "lxos-eink"])
        print("   lxos-eink restarted - the panel redraws in ~30 s")
    print("patch-51 done.")


if __name__ == "__main__":
    main()
