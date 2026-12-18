"""Pixels <-> binary strings.

One pixel value is 8 characters, e.g. a red value of 108 -> "01101100".
"""
import numpy as np


def channel_to_binary_string(channel: np.ndarray) -> str:
    """2-D uint8 array -> one long string of '0'/'1' (8 chars per pixel)."""
    bits = np.unpackbits(np.ascontiguousarray(channel, dtype=np.uint8).reshape(-1))
    return (bits + 48).astype(np.uint8).tobytes().decode("ascii")


def binary_string_to_bytes(bin_str: str) -> bytes:
    """'0110110001...' -> raw bytes."""
    bits = np.frombuffer(bin_str.encode("ascii"), dtype=np.uint8) - 48
    return np.packbits(bits).tobytes()


def bytes_to_binary_string(data: bytes) -> str:
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8))
    return (bits + 48).astype(np.uint8).tobytes().decode("ascii")


def pixel_bits(channel: np.ndarray, count: int = 4) -> list[str]:
    """First `count` pixels of a channel as 8-bit strings (for display)."""
    flat = np.asarray(channel).reshape(-1)[:count]
    return [format(int(v), "08b") for v in flat]
