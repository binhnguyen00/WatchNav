#!/usr/bin/env python3
"""Replaces the .bc files in an UNSIGNED release-mode watch app with ones an API 3 watch (GT 2) can run.

The OpenHarmony SDK writes JerryScript snapshots in format 49; older watches only accept format 24.
Pass a jerry-snapshot built from openharmony/third_party_jerryscript, branch OpenHarmony_1.0.1_release
(ES5.1 profile, 16-bit compressed pointers). The iPhone bundle ID has to be set here as well, because
it ends up in the bytecode.

  tools/embed-bytecode.py IN.bin OUT.bin --snapshot PATH/jerry-snapshot \\
      --phone com.vietwatchnav.app.TEAMID --version-code 1000002
"""
import argparse
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_PHONE = b'"com.vietwatchnav.app"'
SNAPSHOT_VERSION = 24


def field(data, pos, fmt):
    size = struct.calcsize(fmt)
    length = struct.unpack(fmt, data[pos:pos + size])[0]
    end = pos + size + length
    if end > len(data):
        raise ValueError("unexpected file layout")
    return data[pos + size:end], end


def compile_js(tool, source):
    with tempfile.TemporaryDirectory() as tmp:
        js, bc = Path(tmp, "in.js"), Path(tmp, "out.bc")
        js.write_bytes(source)
        result = subprocess.run([tool, "generate", "-o", bc, js], capture_output=True, text=True)
        if result.returncode or not bc.exists():
            sys.exit(f"jerry-snapshot failed: {result.stdout}{result.stderr}")
        data = bc.read_bytes()
    if data[:4] != b"JRRY" or struct.unpack("<I", data[4:8])[0] != SNAPSHOT_VERSION:
        sys.exit(f"jerry-snapshot does not write format {SNAPSHOT_VERSION}")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--phone", required=True)
    parser.add_argument("--version-code", type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9.\-]+", args.phone):
        sys.exit("--phone is not a valid bundle ID")
    data = args.source.read_bytes()
    if data[:1] != b"\xbe" or data[-32:-16] == b"hw signed app   ":
        sys.exit("Not an unsigned watch app .bin")

    _, pos = field(data, 1, ">I")
    prefix, files = data[:pos], []
    while pos < len(data):
        start = pos
        name, pos = field(data, pos, ">I")
        folder, pos = field(data, pos, ">I")
        head = data[start:pos]
        body, pos = field(data, pos, ">Q")
        files.append([(folder, name), head, body])

    phones = 0
    for item in files:
        name = item[0][1]
        if name.endswith(b".js"):
            phones += item[2].count(DEFAULT_PHONE)
            item[2] = item[2].replace(DEFAULT_PHONE, b'"' + args.phone.encode() + b'"')
        elif args.version_code and name in (b"config.json", b"manifest.json"):
            item[2], n = re.subn(rb'("(?:code|versionCode)"\s*:\s*)\d+', rb"\g<1>%d" % args.version_code, item[2])
            if n != 1:
                sys.exit(f"version code not found in {name.decode()}")
    if phones != 1:
        sys.exit(f"iPhone bundle ID found {phones}x instead of once")

    scripts = {key: body for key, _, body in files if key[1].endswith(b".js")}
    done = 0
    for item in files:
        folder, name = item[0]
        if name.endswith(b".bc"):
            item[2] = compile_js(args.snapshot, scripts[(folder, name[:-3] + b".js")])
            done += 1
    if done != len(scripts):
        sys.exit("Not every script has a .bc file: build with build_mode=release")
    args.output.write_bytes(prefix + b"".join(h + struct.pack(">Q", len(b)) + b for _, h, b in files))
    print(f"{args.output}: {done} bytecode files in format {SNAPSHOT_VERSION}")


if __name__ == "__main__":
    main()
