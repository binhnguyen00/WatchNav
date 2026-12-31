#!/usr/bin/env python3
"""Calculates the watch's developer UDID, for watches that don't report one (e.g. GT 2).

Huawei Health derives it as SHA-256 of serial number + Bluetooth MAC. HuaSideload users confirmed
this on newer watches; on a GT 2 it is unverified. Runs offline and saves nothing.
"""
import getpass
import hashlib
import re
import sys


def developer_udid(serial, mac):
    return hashlib.sha256((serial + mac.replace(":", "")).encode()).hexdigest().upper()


def main():
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    serial = getpass.getpass("So serial (khong hien khi go): ").strip().upper()
    mac = getpass.getpass("Dia chi MAC, vd AA:BB:CC:DD:EE:FF (khong hien khi go): ").strip().upper().replace("-", ":")
    if not re.fullmatch(r"[A-Z0-9]{8,32}", serial):
        sys.exit("LOI: so serial khong hop le.")
    if not re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", mac):
        sys.exit("LOI: dia chi MAC khong hop le.")
    print("UDID:", developer_udid(serial, mac))


if __name__ == "__main__":
    main()
