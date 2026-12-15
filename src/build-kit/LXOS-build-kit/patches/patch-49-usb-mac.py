#!/usr/bin/env python3
"""patch-49-usb-mac.py - the USB network has the same address every boot.

Seen 5 Dec 2026: the USB gadget (g_ether) picked RANDOM MAC addresses every
boot (ba:d3:8c:... then 42:0d:70:... then e6:63:69:...). The laptop's
NetworkManager profile could not recognise the Pi by address, so it was tied
to the port's interface NAME (enp0s20f0u2u3). Plugged into another USB port
(enp0s20f0u8u3) the LXOS profile did not apply at all; another profile that
happened to use 10.0.0.1 picked it up by luck.

Fix: fixed, locally-administered MACs made from THIS Pi's serial number, on
the kernel command line (read by the module wherever it loads - the initramfs
loads g_ether early, so /etc/modprobe.d would need an initramfs rebuild):
    g_ether.dev_addr  = 02:4c:58:SS:SS:SS   the Pi's usb0
    g_ether.host_addr = 06:4c:58:SS:SS:SS   the laptop's side
("4c:58" = "LX"; SS = last 3 bytes of the serial.)
The laptop profile can then match the host_addr on ANY port.

cmdline.txt is one line and a broken one stops the boot, so: backup, the line
is only APPENDED to (every existing word kept, in order), still one line,
checked before the swap, written with fsync.

Card only (the serial is per Pi). Takes effect at the next boot.

Usage (one line each):
  on the card:   sudo python3 patch-49-usb-mac.py /
  check only:    sudo python3 patch-49-usb-mac.py / --dry-run
  undo:          sudo python3 patch-49-usb-mac.py / --undo
"""
import os
import re
import shutil
import sys

CMD = "/boot/firmware/cmdline.txt"
TAG = ".bak-p49"


def fail(msg):
    print("ABORT: " + msg)
    print("Nothing was changed.")
    sys.exit(1)


def macs():
    serial = None
    for line in open("/proc/cpuinfo"):
        if line.startswith("Serial"):
            serial = line.split(":", 1)[1].strip()
    if not serial or not re.fullmatch(r"[0-9a-f]{16}", serial) or int(serial, 16) == 0:
        fail("no usable serial number in /proc/cpuinfo")
    tail = ":".join(serial[-6:][i:i + 2] for i in (0, 2, 4))
    return "02:4c:58:" + tail, "06:4c:58:" + tail


def write_atomic(path, text):
    t = path + ".p49tmp"
    with open(t, "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(t, path)
    d = os.open(os.path.dirname(path), os.O_RDONLY)
    os.fsync(d)
    os.close(d)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args != ["/"]:
        fail("card only: give / (the MACs come from this Pi's serial number)")
    if os.geteuid() != 0:
        fail("run with sudo")
    if "--undo" in sys.argv:
        if os.path.exists(CMD + TAG):
            shutil.copyfile(CMD + TAG, CMD + ".p49undo")
            os.replace(CMD + ".p49undo", CMD)
            os.remove(CMD + TAG)
            print("restored %s - random MACs again from the next boot" % CMD)
        else:
            print("nothing to undo")
        return

    dev, host = macs()
    old = open(CMD).read()
    if "g_ether.dev_addr=" in old or "g_ether.host_addr=" in old:
        if "g_ether.dev_addr=%s" % dev in old and "g_ether.host_addr=%s" % host in old:
            print("already patched: dev %s host %s" % (dev, host))
            return
        fail("cmdline.txt already sets other g_ether addresses - look at it first")
    lines = old.rstrip("\n").split("\n")
    if len(lines) != 1:
        fail("cmdline.txt is not one line (%d) - not touching it" % len(lines))
    words = lines[0].split()
    for need in ("root=", "rootwait", "modules-load=dwc2,g_ether"):
        if not any(w.startswith(need) for w in words):
            fail("cmdline.txt has no %s - not the file this was written for" % need)
    new_line = lines[0].rstrip() + " g_ether.dev_addr=%s g_ether.host_addr=%s" % (dev, host)
    new = new_line + "\n"
    # behaviour check: one line, every old word still there in order, 2 new words
    nw = new_line.split()
    if new.count("\n") != 1 or nw[:len(words)] != words or len(nw) != len(words) + 2:
        fail("the new line failed its check")
    if len(new) > 4000:
        fail("cmdline too long")

    print("Pi side   usb0      %s" % dev)
    print("laptop side         %s   <- the laptop profile matches this" % host)
    if "--dry-run" in sys.argv:
        print("dry run OK: would append 2 words to %s" % CMD)
        return
    shutil.copyfile(CMD, CMD + TAG)
    write_atomic(CMD, new)
    back = open(CMD).read()
    if back != new:
        shutil.copyfile(CMD + TAG, CMD)
        fail("read-back differs - original restored")
    print("patched  %s   (backup: cmdline.txt%s)" % (CMD, TAG))
    print("patch-49 done. Reboot, then: cat /sys/class/net/usb0/address  ->  %s" % dev)


if __name__ == "__main__":
    main()
