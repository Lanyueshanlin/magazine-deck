"""Image preparation: exact-aspect cropping, tonal treatment, small JPEG cache."""

from __future__ import annotations

import hashlib
import os
import tempfile

from PIL import Image, ImageEnhance, ImageOps


_CACHE_DIR = os.path.join(tempfile.gettempdir(), "artdeck-images")


def _cache_path(key: str) -> str:
    os.makedirs(_CACHE_DIR, exist_ok=True)
    return os.path.join(_CACHE_DIR, key + ".jpg")


def _crop_to_aspect(img: Image.Image, aspect: float, focus=(0.5, 0.5)) -> Image.Image:
    w, h = img.size
    current = w / h
    if abs(current - aspect) < 0.005:
        return img
    if current > aspect:
        new_w = round(h * aspect)
        left = round((w - new_w) * focus[0])
        left = max(0, min(w - new_w, left))
        return img.crop((left, 0, left + new_w, h))
    new_h = round(w / aspect)
    top = round((h - new_h) * focus[1])
    top = max(0, min(h - new_h, top))
    return img.crop((0, top, w, top + new_h))


def _tone(img: Image.Image, mode: str) -> Image.Image:
    if mode == "mono":
        gray = ImageOps.grayscale(img)
        gray = ImageEnhance.Contrast(gray).enhance(1.06)
        return gray.convert("RGB")
    if mode == "color":
        return img
    if mode == "muted":
        img = ImageEnhance.Color(img).enhance(0.62)
        img = ImageEnhance.Contrast(img).enhance(1.03)
        return _tint(img, (255, 246, 232), 0.05)
    if mode == "warm":
        img = ImageEnhance.Color(img).enhance(0.78)
        img = ImageEnhance.Brightness(img).enhance(1.02)
        return _tint(img, (255, 236, 210), 0.08)
    if mode == "dim":
        img = ImageEnhance.Brightness(img).enhance(0.82)
        return ImageEnhance.Color(img).enhance(0.7)
    return img


def _tint(img: Image.Image, color, strength: float) -> Image.Image:
    overlay = Image.new("RGB", img.size, color)
    return Image.blend(img, overlay, strength)


def _grain(img: Image.Image, amount: float) -> Image.Image:
    """Light film grain; also hides upscaling on small source photographs."""
    if amount <= 0:
        return img
    try:
        import numpy as np

        arr = np.asarray(img).astype(np.int16)
        noise = np.random.default_rng(7).normal(0.0, amount, arr.shape[:2])[..., None]
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGB")
    except Exception:  # noqa: BLE001 - grain is cosmetic
        return img


DEFAULT_GRAIN = {"mono": 3.0, "dim": 2.8, "muted": 1.8, "warm": 2.2, "color": 0.0}


def prepare(path: str, width_in: float, height_in: float, mode: str = "muted",
            focus=(0.5, 0.5), dpi: int = 150, grain: float | None = None) -> str:
    """Return a path to a cropped, toned JPEG sized for the slide rectangle."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"image not found: {path}")
    aspect = width_in / height_in
    target_w = max(320, min(2600, round(width_in * dpi)))
    target_h = max(180, min(2600, round(height_in * dpi)))
    grain = DEFAULT_GRAIN.get(mode, 0.0) if grain is None else grain
    stat = os.stat(path)
    key = hashlib.sha1(
        f"{os.path.abspath(path)}|{stat.st_mtime_ns}|{target_w}x{target_h}|{mode}|{focus[0]:.3f},{focus[1]:.3f}|{grain:.1f}".encode()
    ).hexdigest()[:20]
    out = _cache_path(key)
    if os.path.isfile(out):
        return out
    with Image.open(path) as raw:
        img = ImageOps.exif_transpose(raw).convert("RGB")
        img = _crop_to_aspect(img, aspect, focus)
        img = img.resize((target_w, target_h), Image.LANCZOS)
        img = _tone(img, mode)
        img = _grain(img, grain)
        img.save(out, "JPEG", quality=88, optimize=True, progressive=True)
    return out


def thumbnail(path: str, size=(480, 480)) -> str:
    key = hashlib.sha1(f"thumb|{path}".encode()).hexdigest()[:16]
    out = _cache_path("thumb-" + key)
    if os.path.isfile(out):
        return out
    with Image.open(path) as raw:
        img = ImageOps.exif_transpose(raw).convert("RGB")
        img = ImageOps.fit(img, size, Image.LANCZOS)
        img.save(out, "JPEG", quality=82, optimize=True)
    return out
