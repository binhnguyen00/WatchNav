#!/usr/bin/env python3
"""Changes the iPhone bundle ID inside an UNSIGNED watch app, without a rebuild.

Sideloading tools append a Team ID to the bundle ID, and the watch app only talks to an exact match.
Doing this locally keeps the Team ID out of public build logs.

  tools/set-phone-package.py build/gt2/VietWatchNav-unsigned.bin com.vietwatchnav.app.TEAMID
"""
import re
import struct
import sys
from pathlib import Path

PATTERN = re.compile(rb"(PHONE_PACKAGE\s*=\s*\\*['\"])([A-Za-z0-9.\-]+)(?=\\*['\"])")


def field(data, pos, fmt):
    size = struct.calcsize(fmt)
    length = struct.unpack(fmt, data[pos:pos + size])[0]
    end = pos + size + length
    if end > len(data):
        raise ValueError("unexpected file layout")
    return data[pos + size:end], end


def main():
    if len(sys.argv) != 3 or not re.fullmatch(r"[A-Za-z0-9.\-]+", sys.argv[2]):
        sys.exit(__doc__)
    path, package = Path(sys.argv[1]), sys.argv[2].encode()
    data = path.read_bytes()
    if data[:1] != b"\xbe" or data[-32:-16] == b"hw signed app   ":
        sys.exit("Not an unsigned watch app .bin")

    _, pos = field(data, 1, ">I")
    out, changed = data[:pos], 0
    while pos < len(data):
        start = pos
        _, pos = field(data, pos, ">I")      # file name
        _, pos = field(data, pos, ">I")      # folder
        head = data[start:pos]
        body, pos = field(data, pos, ">Q")
        body, count = PATTERN.subn(lambda m: m[1] + package, body)
        changed += count
        out += head + struct.pack(">Q", len(body)) + body
    if not changed:
        sys.exit("PHONE_PACKAGE not found, nothing changed")
    path.write_bytes(out)
    print(f"{path}: iPhone bundle ID set to {package.decode()} ({changed}x)")


if __name__ == "__main__":
    main()
