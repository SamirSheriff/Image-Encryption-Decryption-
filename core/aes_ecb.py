"""AES in ECB mode with ciphertext stealing.

Ciphertext stealing keeps the output exactly as long as the input, so an
encrypted channel has the same number of pixels as the original and can be
decrypted perfectly (no padding bytes to lose).
"""
import hashlib
from Crypto.Cipher import AES


BLOCK = AES.block_size  # 16


def derive_key(password: str) -> bytes:
    """Any text -> 256-bit AES key (SHA-256)."""
    return hashlib.sha256(password.encode("utf-8")).digest()


def _check(data: bytes) -> None:
    if len(data) < BLOCK:
        raise ValueError("Image is too small (needs at least 16 pixels).")


def ecb_encrypt(data: bytes, key: bytes) -> bytes:
    _check(data)
    cipher = AES.new(key, AES.MODE_ECB)
    r = len(data) % BLOCK
    if r == 0:
        return cipher.encrypt(data)

    full = len(data) - r
    head, p_prev, tail = data[:full - BLOCK], data[full - BLOCK:full], data[full:]
    e = cipher.encrypt(p_prev)
    c_prev = cipher.encrypt(tail + e[r:])           # steal bytes from e
    return cipher.encrypt(head) + c_prev + e[:r]


def ecb_decrypt(data: bytes, key: bytes) -> bytes:
    _check(data)
    cipher = AES.new(key, AES.MODE_ECB)
    r = len(data) % BLOCK
    if r == 0:
        return cipher.decrypt(data)

    full = len(data) - r
    head_c, c_prev, e_head = data[:full - BLOCK], data[full - BLOCK:full], data[full:]
    d = cipher.decrypt(c_prev)                       # partial plaintext + stolen bytes
    tail, e = d[:r], e_head + d[r:]
    p_prev = cipher.decrypt(e)
    return cipher.decrypt(head_c) + p_prev + tail
