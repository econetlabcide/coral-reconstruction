"""
select_sharp_frames.py  -  move blurry frames away, with one fixed threshold

Sharpness of an image = variance of the Laplacian (how strong its edges are), the same focus
measure as in the PyImageSearch blur-detection example. A blurry image has weak edges, so a
low value. Every frame is compared with the same fixed value (--threshold, default 100):
    sharpness <  threshold  ->  blurry, moved to the subfolder "blurry" (never deleted)
    sharpness >= threshold  ->  kept

To choose the threshold, look at the distribution first:
    python select_sharp_frames.py frames_coral1 --dry-run
It prints the spread of the values and saves sharpness_histogram.png (one bar per range of
sharpness, red line = threshold) and sharpness.csv (the value of every image). Then run it
for real with the threshold you chose:
    python select_sharp_frames.py frames_coral1 --threshold 80

Note: the value depends on the image size, so every image is first scaled to 960 pixels wide.
That way the same threshold means the same thing for videos of different resolution.

Needs: pip install opencv-python numpy matplotlib
"""
import argparse
import csv
import os
import shutil

import cv2
import numpy as np


def variance_of_laplacian(path, width=960):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return np.nan
    if img.shape[1] > width:
        img = cv2.resize(img, (width, int(img.shape[0] * width / img.shape[1])),
                         interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(img, cv2.CV_64F).var())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="folder with the extracted frames")
    ap.add_argument("--threshold", type=float, default=80.0,
                    help="frames with sharpness below this are moved to 'blurry'")
    ap.add_argument("--dry-run", action="store_true", help="only measure and show, move nothing")
    args = ap.parse_args()

    exts = (".jpg", ".jpeg", ".png")
    names = sorted(f for f in os.listdir(args.folder)
                   if f.lower().endswith(exts) and not f.startswith("sharpness_histogram"))
    if not names:
        raise SystemExit("No .jpg / .png images in that folder")
    print(f"Measuring sharpness of {len(names)} images ...")
    s = np.array([variance_of_laplacian(os.path.join(args.folder, f)) for f in names])
    blurry = (s < args.threshold) | np.isnan(s)

    # the distribution, to choose the threshold
    p = np.nanpercentile(s, [0, 10, 25, 50, 75, 90, 100])
    print(f"Sharpness: min {p[0]:.0f} | 10% {p[1]:.0f} | 25% {p[2]:.0f} | median {p[3]:.0f} | "
          f"75% {p[4]:.0f} | 90% {p[5]:.0f} | max {p[6]:.0f}   (mean {np.nanmean(s):.0f})")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(7, 4))
        plt.hist(s[np.isfinite(s)], bins=30, color="0.6", edgecolor="white")
        plt.axvline(args.threshold, color="red", label=f"threshold {args.threshold:g}")
        plt.xlabel("sharpness (variance of Laplacian)")
        plt.ylabel("number of images")
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(args.folder, "sharpness_histogram.png"), dpi=120)
        plt.close()
    except ImportError:
        print("(matplotlib not installed: no histogram)")

    with open(os.path.join(args.folder, "sharpness.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["image", "sharpness", "blurry"])
        for f, v, b in zip(names, s, blurry):
            w.writerow([f, round(v, 2), bool(b)])

    if not args.dry_run and blurry.any():
        out = os.path.join(args.folder, "blurry")
        os.makedirs(out, exist_ok=True)
        for f in np.array(names)[blurry]:
            shutil.move(os.path.join(args.folder, f), os.path.join(out, f))
    verb = "would be moved" if args.dry_run else "moved to 'blurry'"
    print(f"Threshold {args.threshold:g}: {(~blurry).sum()} kept, {blurry.sum()} {verb}")
    print("Saved sharpness.csv and sharpness_histogram.png in the frames folder")


if __name__ == "__main__":
    main()
