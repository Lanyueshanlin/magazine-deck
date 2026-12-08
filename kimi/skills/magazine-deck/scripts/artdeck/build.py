"""Assemble a deck from a JSON-like spec."""

from __future__ import annotations

import json
import os
from typing import Any

from pptx import Presentation
from pptx.util import Inches

from .core import PAGE_H, PAGE_W, FONTS, Deck, Theme
from . import layouts


PAGE_KINDS = {"split", "full", "grid", "quote", "text", "stats"}


def _as_paragraphs(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
        return blocks or [text]
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            out.extend(_as_paragraphs(item))
        return out
    raise ValueError("copy must be a string or a list of strings")


def _normalize_images(raw: Any) -> list[dict]:
    images: list[dict] = []
    if not raw:
        return images
    if isinstance(raw, (str, dict)):
        raw = [raw]
    for item in raw:
        if isinstance(item, str):
            images.append({"path": item})
        elif isinstance(item, dict):
            path = item.get("path") or item.get("file") or item.get("image")
            if not path:
                raise ValueError(f"image entry needs a path: {item!r}")
            focus = item.get("focus")
            images.append({
                "path": path,
                "caption": item.get("caption") or "",
                "mode": item.get("mode") or "",
                "focus": tuple(focus) if isinstance(focus, (list, tuple)) and len(focus) == 2 else (0.5, 0.5),
            })
        else:
            raise ValueError(f"unsupported image entry: {item!r}")
    return images


def normalize_spec(spec: dict, base_dir: str) -> dict:
    """Resolve paths and coerce every section into one shape."""
    def resolve(p: str) -> str:
        if not p:
            return p
        if os.path.isabs(p):
            return p
        candidate = os.path.normpath(os.path.join(base_dir, p))
        return candidate

    out = dict(spec)
    cover = dict(spec.get("cover") or {})
    if cover.get("image"):
        cover["image"] = resolve(cover["image"])
    elif spec.get("cover_image"):
        cover["image"] = resolve(spec["cover_image"])
    out["cover"] = cover
    if spec.get("toc_image"):
        out["toc_image"] = resolve(spec["toc_image"])

    sections = []
    for i, raw in enumerate(spec.get("sections") or []):
        s = dict(raw)
        s.setdefault("no", f"{i + 1:02d}")
        s["images"] = [
            {**image, "path": resolve(image["path"])}
            for image in _normalize_images(raw.get("images"))
        ]
        if isinstance(raw.get("divider_image"), str) and raw["divider_image"]:
            s["divider_image"] = resolve(raw["divider_image"])
        body_raw = raw.get("body")
        if body_raw is None:
            for key in ("copy", "text", "content"):
                if raw.get(key) is not None:
                    body_raw = raw[key]
                    break
        s["body"] = _as_paragraphs(body_raw)
        s["quote"] = _as_paragraphs(raw.get("quote"))
        s["quote"] = " ".join(s["quote"]) if s["quote"] else ""
        sections.append(s)
    out["sections"] = sections

    closing = dict(spec.get("closing") or {})
    if closing.get("image"):
        closing["image"] = resolve(closing["image"])
    out["closing"] = closing
    return out


def _pick_layout(section: dict) -> str:
    explicit = (section.get("layout") or "").strip()
    if explicit in PAGE_KINDS:
        return explicit
    if section.get("stats"):
        return "stats"
    if section.get("quote"):
        return "quote"
    images = section.get("images") or []
    body = section.get("body") or []
    lead = section.get("lead") or ""
    if len(images) >= 2:
        return "grid"
    if len(images) == 1:
        return "split" if (body or lead) else "full"
    if body and not lead and len("".join(body)) < 96:
        return "quote"
    return "text"


def plan(spec: dict) -> list[dict]:
    pages: list[dict] = [{"kind": "cover"}]
    sections = spec.get("sections") or []
    if spec.get("contents", True) and len(sections) > 1:
        pages.append({"kind": "contents"})
    split_side = "left"
    for section in sections:
        if section.get("divider"):
            pages.append({"kind": "divider", "section": section})
        kind = _pick_layout(section)
        pages.append({"kind": kind, "section": section, "side": split_side})
        if kind == "split":
            split_side = "right" if split_side == "left" else "left"
    if spec.get("closing", True) is not False:
        pages.append({"kind": "closing"})
    return pages


def build(spec_path: str, out_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8-sig") as fh:
        raw = json.load(fh)
    base = os.path.dirname(os.path.abspath(spec_path))
    spec = normalize_spec(raw, base)

    missing = []
    for section in spec["sections"]:
        for image in section["images"]:
            if not os.path.isfile(image["path"]):
                missing.append(image["path"])
    if spec["cover"].get("image") and not os.path.isfile(spec["cover"]["image"]):
        missing.append(spec["cover"]["image"])
    if missing:
        raise FileNotFoundError("missing image files: " + "; ".join(missing))

    prs = Presentation()
    prs.slide_width = Inches(PAGE_W)
    prs.slide_height = Inches(PAGE_H)

    theme = Theme.load(spec.get("theme") or "paper", spec.get("accent"))
    for key, value in (spec.get("fonts") or {}).items():
        if key in FONTS and value:
            FONTS[key] = value

    meta = {
        "kicker": spec.get("kicker"),
        "short_title": spec.get("short_title") or spec.get("title"),
        "toc_title": spec.get("toc_title") or "目录",
        "toc_label": spec.get("toc_label") or "INDEX",
        "toc_image": spec.get("toc_image"),
        "author": spec.get("author"),
    }
    deck = Deck(prs, theme, meta)
    pages = plan(spec)
    deck.total = len(pages)

    for page in pages:
        kind = page["kind"]
        section = page.get("section") or {}
        if kind == "cover":
            layouts.cover(deck, spec)
        elif kind == "contents":
            layouts.contents(deck, spec["sections"])
        elif kind == "divider":
            layouts.divider(deck, section, dark=spec.get("divider_dark", True))
        elif kind == "split":
            layouts.split(deck, section, image_side=page.get("side", "left"))
        elif kind == "full":
            layouts.full_image(deck, section)
        elif kind == "grid":
            layouts.grid(deck, section)
        elif kind == "quote":
            layouts.quote(deck, section)
        elif kind == "text":
            layouts.text_page(deck, section)
        elif kind == "stats":
            layouts.stats(deck, section)
        elif kind == "closing":
            layouts.closing(deck, spec)
        else:
            raise ValueError(f"unknown page kind: {kind}")

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    prs.save(out_path)
    return {
        "path": os.path.abspath(out_path),
        "slides": len(prs.slides),
        "theme": spec.get("theme") or "paper",
        "pages": [p["kind"] for p in pages],
    }
