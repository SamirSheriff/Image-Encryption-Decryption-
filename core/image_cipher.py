"""Image-level pipeline:

  image -> R, G, B channels -> binary strings -> AES-ECB -> binary strings
        -> pixels -> merged image
"""
from typing import Callable, Optional

import numpy as np
from PIL import Image

from .aes_ecb import derive_key, ecb_decrypt, ecb_encrypt
from .binary_utils import (binary_string_to_bytes, bytes_to_binary_string,
                           channel_to_binary_string)

CHANNEL_NAMES = ("R", "G", "B")
Progress = Optional[Callable[[float, str], None]]


def split_channels(img: Image.Image) -> list[np.ndarray]:
    rgb = np.array(img.convert("RGB"), dtype=np.uint8)
    return [rgb[:, :, i] for i in range(3)]


def merge_channels(channels: list[np.ndarray]) -> Image.Image:
    return Image.fromarray(np.stack(channels, axis=2))


def _transform(img: Image.Image, password: str, encrypt: bool,
               progress: Progress) -> Image.Image:
    report = progress or (lambda fraction, message: None)
    verb = "encrypting" if encrypt else "decrypting"
    key = derive_key(password)

    report(0.02, "Splitting image into R, G, B channels")
    channels = split_channels(img)
    height, width = channels[0].shape

    out = []
    for i, (name, channel) in enumerate(zip(CHANNEL_NAMES, channels)):
        start = 0.06 + i * 0.30

        report(start, f"{name}: pixels to binary string")
        bin_str = channel_to_binary_string(channel)
        data = binary_string_to_bytes(bin_str)

        report(start + 0.12, f"{name}: AES-256 ECB {verb}")
        data = ecb_encrypt(data, key) if encrypt else ecb_decrypt(data, key)

        report(start + 0.24, f"{name}: binary string back to pixels")
        pixels = binary_string_to_bytes(bytes_to_binary_string(data))
        out.append(np.frombuffer(pixels, dtype=np.uint8).reshape(height, width))

    report(0.97, "Merging channels")
    return merge_channels(out)


def encrypt_image(img: Image.Image, password: str, progress: Progress = None) -> Image.Image:
    return _transform(img, password, True, progress)


def decrypt_image(img: Image.Image, password: str, progress: Progress = None) -> Image.Image:
    return _transform(img, password, False, progress)
