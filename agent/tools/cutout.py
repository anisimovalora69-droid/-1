#!/usr/bin/env python3
"""Cut a product out of a photo with a plain white/light background.

Usage:
  python3 -I cutout.py SRC OUT.png --box X1 Y1 X2 Y2 [--thr 248] [--open 4]

- --box   crop region in SRC pixels (keep only the product, no captions)
- --thr   pixels with every channel >= thr count as background (white)
- --open  removes thin lines (size arrows) and small text touching the product

Keeps only the largest connected object, fills holes, softens the edge.
Works for white-background catalogue shots; for photos in a room do not
cut out: crop the clean region and use a "photo" slide instead.
"""
import argparse
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--box", nargs=4, type=int, required=True)
ap.add_argument("--thr", type=int, default=248)
ap.add_argument("--open", dest="open_r", type=int, default=4)
a = ap.parse_args()

im = Image.open(a.src).convert("RGB").crop(tuple(a.box))
px = np.asarray(im).astype(int)
fg = px.min(axis=2) < a.thr
fg = nd.binary_closing(fg, structure=np.ones((5, 5)))
fg = nd.binary_fill_holes(fg)
k = 2 * a.open_r + 1
fg = nd.binary_opening(fg, structure=np.ones((k, k)))
lab, n = nd.label(fg)
if n == 0:
    raise SystemExit("nothing found: check --box / --thr")
sizes = nd.sum(fg, lab, range(1, n + 1))
fg = nd.binary_fill_holes(lab == (int(np.argmax(sizes)) + 1))
mask = Image.fromarray((fg * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0))
out = im.convert("RGBA")
out.putalpha(mask)
out = out.crop(mask.getbbox())
out.save(a.out)
print(a.out, out.size)
