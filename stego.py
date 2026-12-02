#!/usr/bin/env python3
# SHADOW stego v4 — photo mein text chhupao / nikalo (LSB + password lock)
# Bina command ke: python stego.py  (banner + hacker prompt, phir pooch ke hide karta hai)
# Hide:    hide dog.png            (ya: python stego.py hide dog.png)
# Unhide:  unhide dog-secret.png  (ya: python stego.py read dog-secret.png)
# Sirf PNG ke saath use karo (JPG compress kar ke message khatam kar deta hai)

import os
import sys
import hashlib
from PIL import Image

MAGIC = b"SHDW"
SALT = b"shadow-stego-salt"
GREEN = "\033[92m"
RESET = "\033[0m"

BANNER = r"""
 ███████╗██╗  ██╗ █████╗ ██████╗  ██████╗ ██╗    ██╗
 ██╔════╝██║  ██║██╔══██╗██╔══██╗██╔═══██╗██║    ██║
 ███████╗███████║███████║██║  ██║██║   ██║██║ █╗ ██║
 ╚════██║██╔══██║██╔══██║██║  ██║██║   ██║██║███╗██║
 ███████║██║  ██║██║  ██║██████╔╝╚██████╔╝╚███╔███╔╝
 ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝  ╚═════╝  ╚══╝╚══╝ 
"""


def _ask(prompt, secret=False):
    if secret:
        try:
            import getpass
            return getpass.getpass(prompt)
        except Exception:
            return input(prompt)
    return input(prompt)


def show_banner():
    os.system("clear")
    print(GREEN + BANNER + RESET)


def _prompt_line():
    print(GREEN + "┌──(shadow@termux)-[~]" + RESET)


def interactive_hide():
    """Bina command ke run: banner, phir hacker prompt se ek-ek karke poochho."""
    show_banner()
    _prompt_line()
    img_path = input("└──╼ $ Image ka naam likho: ").strip()
    if not img_path:
        print("Image ka naam khali hai.")
        return
    if not os.path.exists(img_path):
        print("Image nahi mili:", img_path)
        return
    _prompt_line()
    message = input("└──╼ $ Secret message likho: ").strip()
    if not message:
        print("Message khali hai — kuch likho.")
        return
    _prompt_line()
    password = _ask("└──╼ $ Password likho: ", secret=True)
    password = password or None
    hide(img_path, message, password)


def _keystream(password, n):
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), SALT, 100000, dklen=32)
    out = bytearray()
    counter = 0
    while len(out) < n:
        out += hashlib.sha256(key + counter.to_bytes(4, "big")).digest()
        counter += 1
    return bytes(out[:n])


def _xor(password, data):
    ks = _keystream(password, len(data))
    return bytes(a ^ b for a, b in zip(data, ks))


def hide(img_path, message, password=None):
    img = Image.open(img_path).convert("RGB")
    raw = message.encode("utf-8")
    if password:
        payload = _xor(password, MAGIC + raw)
        flag = 1
    else:
        payload = raw
        flag = 0
    body = bytes([flag]) + len(payload).to_bytes(4, "big") + payload
    total_bits = len(body) * 8
    pixels = list(img.getdata())
    if total_bits > len(pixels) * 3:
        print("Message bahut lamba hai is photo ke liye.")
        return False
    bits = []
    for byte in body:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    need_px = (total_bits + 2) // 3
    new_pixels = []
    bi = 0
    for idx, (r, g, b) in enumerate(pixels):
        if idx < need_px:
            vals = []
            for v in (r, g, b):
                if bi < len(bits):
                    vals.append((v & ~1) | bits[bi])
                    bi += 1
                else:
                    vals.append(v)
            new_pixels.append(tuple(vals))
        else:
            new_pixels.append((r, g, b))
    out = Image.new("RGB", img.size)
    out.putdata(new_pixels)
    out_path = img_path.rsplit(".", 1)[0] + "-secret.png"
    out.save(out_path, "PNG")
    if password:
        print("Ho gaya! Message password lock ke saath chhupa diya:", out_path)
    else:
        print("Ho gaya! Message chhupa diya:", out_path)
    return True


def read(img_path, password=None):
    img = Image.open(img_path).convert("RGB")
    px = img.load()
    w, h = img.size

    def get_bit(n):
        pix = n // 3
        ch = n % 3
        x, y = pix % w, pix // w
        return px[x, y][ch] & 1

    def get_bytes(start_bit, nbytes):
        bits = [get_bit(start_bit + i) for i in range(nbytes * 8)]
        out = bytearray()
        for i in range(0, len(bits), 8):
            byte = 0
            for bit in bits[i:i + 8]:
                byte = (byte << 1) | bit
            out.append(byte)
        return bytes(out)

    flag = get_bytes(0, 1)[0]
    length = int.from_bytes(get_bytes(8, 4), "big")
    if flag not in (0, 1) or length <= 0 or length > 10_000_000:
        print("Is photo mein koi message nahi mila.")
        return None
    payload = get_bytes(40, length)
    if flag == 1:
        if not password:
            password = _ask("Password likho: ", secret=True)
        plain = _xor(password, payload)
        if not plain.startswith(MAGIC):
            print("Password galat hai.")
            return None
        plain = plain[len(MAGIC):]
    else:
        plain = payload
    try:
        msg = plain.decode("utf-8")
    except UnicodeDecodeError:
        print("Is photo mein koi message nahi mila.")
        return None
    print("Chhupa hua message:", msg)
    return msg


def _usage():
    print("Use: python stego.py")
    print("     (banner + hacker prompt, phir pooch ke hide karta hai)")
    print("     hide dog.png")
    print("     unhide dog-secret.png")
    print("     (ya: python stego.py hide dog.png / python stego.py read dog-secret.png)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        interactive_hide()
        sys.exit(0)
    mode = sys.argv[1]
    if mode == "hide":
        if len(sys.argv) < 3:
            _usage()
            sys.exit(1)
        img_path = sys.argv[2]
        if len(sys.argv) >= 4:
            message = sys.argv[3]
            password = sys.argv[4] if len(sys.argv) >= 5 else None
        else:
            message = _ask("Secret message likho: ")
            if not message:
                print("Message khali hai — kuch likho.")
                sys.exit(1)
            password = _ask("Password set karo (khali Enter agar nahi chahiye): ", secret=True)
            password = password or None
        hide(img_path, message, password)
    elif mode in ("read", "unhide"):
        if len(sys.argv) < 3:
            _usage()
            sys.exit(1)
        img_path = sys.argv[2]
        password = sys.argv[3] if len(sys.argv) >= 4 else None
        read(img_path, password)
    else:
        _usage()
        sys.exit(1)
