# AES-ECB Image Cipher

Encrypt and decrypt images with AES-256 in ECB mode, channel by channel,
through a modern dark GUI.

## Pipeline
1. Open an image and split it into **R, G, B** channels
2. Convert every channel to a **binary string** (one pixel = 8 chars, e.g. `01101100`)
3. Turn the binary string into bytes and run **AES-ECB** with the user's key
4. Convert the result back to a binary string, then to pixels
5. Merge the three channels into the output image

The key you type is hashed with SHA-256 to form a 256-bit AES key.
Ciphertext stealing keeps the encrypted channel exactly the same size as the
original, so decryption restores the image perfectly.

## Run
```
python -m pip install -r requirements.txt
python main.py
```

## Project layout
```
main.py              entry point
core/
  binary_utils.py    pixels <-> binary strings
  aes_ecb.py         key derivation + AES-ECB (ciphertext stealing)
  image_cipher.py    split / encrypt / decrypt / merge pipeline
gui/
  theme.py           colours, fonts, styles
  widgets.py         ImagePanel (preview + R/G/B thumbnails)
  app.py             main window
tests/test_core.py   round-trip tests   (python -m unittest)
```

## Notes
* Save the encrypted result as **PNG**. JPEG changes pixel values and cannot be decrypted.
* ECB encrypts identical 16-byte blocks identically, so flat areas of an image can
  still leave a visible pattern. Fine for learning, not for real security.
