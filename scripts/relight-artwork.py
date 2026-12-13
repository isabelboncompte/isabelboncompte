import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

PAPER_WHITE = 0.93
DARK_PAPER = 0.012


def to_linear(srgb):
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def luminance(lin):
    return lin @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def white_reference(small, small_lin):
    lum = luminance(small_lin)
    thr = np.percentile(lum, 97)
    return np.median(small_lin[lum >= thr], axis=0)


def classify(srgb):
    h, w = srgb.shape[:2]
    s = 384 / max(h, w)
    small = cv2.resize(srgb, (max(8, int(w * s)), max(8, int(h * s))), interpolation=cv2.INTER_AREA)
    small_lin = to_linear(small).astype(np.float32)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2Lab)
    hh, ww = small.shape[:2]
    b = max(3, int(0.05 * min(hh, ww)))
    ring = np.zeros((hh, ww), bool)
    ring[:b] = ring[-b:] = True
    ring[:, :b] = ring[:, -b:] = True
    med = np.median(lab[ring], axis=0)
    if med[0] < 32 and np.hypot(med[1], med[2]) < 14 and (np.linalg.norm(lab[ring] - med, axis=1) < 14).mean() > 0.72:
        return "dark", med, None
    white = white_reference(small, small_lin)
    wlab = cv2.cvtColor(to_srgb(white / white.max()).reshape(1, 1, 3).astype(np.float32), cv2.COLOR_RGB2Lab)[0, 0]
    warm = wlab[2] > 0
    if np.hypot(wlab[1], wlab[2]) > (9 if warm else 22) or luminance(white) < 0.30:
        return "painting", med, None
    bal = np.clip(small_lin / white * luminance(white), 0, 1)
    blab = cv2.cvtColor(to_srgb(bal).astype(np.float32), cv2.COLOR_RGB2Lab)
    wl = cv2.cvtColor(to_srgb(np.full((1, 1, 3), luminance(white), np.float32)), cv2.COLOR_RGB2Lab)[0, 0, 0]
    mask = (np.hypot(blab[..., 1], blab[..., 2]) < 6) & (blab[..., 0] > wl - 30)
    if mask[ring].mean() < 0.6 or mask.mean() < 0.25:
        return "painting", med, None
    return "paper", med, (white, mask, small_lin)


def paper_gain(shape, white, mask, small_lin):
    hh, ww = mask.shape
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    yy = yy / hh * 2 - 1
    xx = xx / ww * 2 - 1
    basis = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], -1)
    keep = mask.copy()
    logl = np.log(np.maximum(luminance(small_lin), 1e-3))
    for _ in range(4):
        coef, *_ = np.linalg.lstsq(basis[keep], logl[keep], rcond=None)
        resid = logl - basis @ coef
        keep = mask & (resid > -0.06) & (resid < 0.12)
    gains = []
    for c in range(3):
        cc, *_ = np.linalg.lstsq(basis[keep], np.log(np.maximum(small_lin[..., c][keep], 1e-3)), rcond=None)
        gains.append(np.clip(PAPER_WHITE / np.exp(basis @ cc), 0.75, 2.4))
    gain = np.stack(gains, -1).astype(np.float32)
    return cv2.resize(gain, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC)


def background_field(srgb, lin, med, sigma_frac=0.12):
    h, w = srgb.shape[:2]
    s = 384 / max(h, w)
    small = cv2.resize(srgb, (max(8, int(w * s)), max(8, int(h * s))), interpolation=cv2.INTER_AREA)
    small_lin = cv2.resize(lin, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2Lab)
    mask = ((np.abs(lab[..., 0] - med[0]) < 16) &
            (np.hypot(lab[..., 1] - med[1], lab[..., 2] - med[2]) < 9)).astype(np.float32)
    mask = cv2.erode(mask, np.ones((3, 3), np.uint8))
    sigma = sigma_frac * max(small.shape[:2])
    weight = cv2.GaussianBlur(mask, (0, 0), sigma)
    field = np.stack([cv2.GaussianBlur(small_lin[..., c] * mask, (0, 0), sigma) for c in range(3)], -1)
    glob = (small_lin * mask[..., None]).sum((0, 1)) / max(mask.sum(), 1)
    conf = np.clip(weight / 0.08, 0, 1)[..., None]
    field = conf * field / np.maximum(weight, 1e-4)[..., None] + (1 - conf) * glob
    return cv2.resize(field.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC), float(mask.mean())


def tone(lin, lo_pct, hi_pct, lo_target, hi_target, max_gain):
    lum = luminance(lin)
    lo, hi = np.percentile(lum, [lo_pct, hi_pct])
    gain = min(max_gain, (hi_target - lo_target) / max(hi - lo, 1e-3))
    gain = max(gain, 1.0)
    lo_shift = min(lo, max(0.0, lo - lo_target / gain))
    return np.clip((lin - lo_shift) * gain, 0, 1), gain


def midtone(lin, target_mid, strength, cap=1.3):
    lum = luminance(lin)
    mid = float(np.clip(np.median(lum), 1e-3, 0.99))
    gamma = np.log(target_mid) / np.log(mid)
    gamma = float(np.clip(1 + strength * (gamma - 1), 1 / cap, cap))
    new = np.clip(lum, 1e-5, 1) ** gamma
    return np.clip(lin * (new / np.clip(lum, 1e-5, 1))[..., None], 0, 1)


def finish(srgb, contrast=0.10, sat=1.04, sharpen=0.35):
    lab = cv2.cvtColor(srgb.astype(np.float32), cv2.COLOR_RGB2Lab)
    L = lab[..., 0] / 100
    L = L + contrast * (L - 0.5) * (1 - (2 * L - 1) ** 2)
    blur = cv2.GaussianBlur(L, (0, 0), 1.2)
    L = L + sharpen * (L - blur)
    lab[..., 0] = np.clip(L, 0, 1) * 100
    lab[..., 1:] *= sat
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)


def relight(srgb, allow=("paper", "dark")):
    kind, med, paper = classify(srgb)
    if kind not in allow:
        kind = "painting"
    lin = to_linear(srgb).astype(np.float32)
    if kind == "paper":
        out = np.clip(lin * paper_gain(lin.shape, *paper), 0, 1)
        p = np.percentile(luminance(out), 0.5)
        if p > 0.02:
            k = min(p * 0.6, 0.05)
            out = np.clip((out - k) / (PAPER_WHITE - k) * PAPER_WHITE, 0, 1)
        return finish(to_srgb(out), contrast=0.06, sat=1.03), "paper"
    if kind == "dark":
        field, cover = background_field(srgb, lin, med)
        if cover >= 0.06:
            out = np.clip(lin - field + DARK_PAPER, 0, 1)
            out, _ = tone(out, 0, 99.9, 0.0, 0.85, 1.6)
            return finish(to_srgb(out), contrast=0.04, sat=1.0), "dark"
    out, _ = tone(lin, 0.4, 99.6, 0.004, 0.90, 1.35)
    out = midtone(out, 0.20, 0.35)
    return finish(to_srgb(out)), "painting"


def main(src, dst, allow=("paper", "dark")):
    im = ImageOps.exif_transpose(Image.open(src))
    alpha = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
    srgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255
    out, kind = relight(srgb, allow)
    res = Image.fromarray((out * 255 + 0.5).astype(np.uint8))
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    if alpha is not None:
        res.putalpha(alpha)
    if Path(dst).suffix.lower() == ".png":
        res.save(dst, optimize=True)
    else:
        res.convert("RGB").save(dst, quality=92, subsampling=0, optimize=True, icc_profile=im.info.get("icc_profile"))
    return kind


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))
