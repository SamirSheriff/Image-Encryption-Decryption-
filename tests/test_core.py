import unittest

import numpy as np
from PIL import Image

from ..core import decrypt_image, encrypt_image
from ..core.aes_ecb import derive_key, ecb_decrypt, ecb_encrypt
from ..core.binary_utils import binary_string_to_bytes, channel_to_binary_string


class CoreTests(unittest.TestCase):
    def test_binary_string_format(self):
        s = channel_to_binary_string(np.array([[108]], dtype=np.uint8))
        self.assertEqual(s, "01101100")
        self.assertEqual(binary_string_to_bytes(s), bytes([108]))

    def test_ecb_keeps_length_and_roundtrips(self):
        key = derive_key("k")
        for n in (16, 17, 31, 32, 100, 1001):
            data = bytes(range(256)) * 5
            data = data[:n]
            enc = ecb_encrypt(data, key)
            self.assertEqual(len(enc), n)
            self.assertEqual(ecb_decrypt(enc, key), data)

    def test_image_roundtrip_and_wrong_key(self):
        rng = np.random.default_rng(0)
        for w, h in [(4, 4), (5, 7), (33, 17), (120, 90)]:
            arr = rng.integers(0, 256, (h, w, 3), dtype=np.uint8)
            img = Image.fromarray(arr)
            enc = encrypt_image(img, "secret")
            self.assertEqual(enc.size, img.size)
            self.assertTrue(np.array_equal(np.array(decrypt_image(enc, "secret")), arr))
            self.assertFalse(np.array_equal(np.array(decrypt_image(enc, "nope")), arr))


if __name__ == "__main__":
    unittest.main()
