"""Core primitives for the editorial deck builder: colors, type, rules, images."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from PIL import Image, ImageEnhance
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree


# ---------------------------------------------------------------- geometry --

PAGE_W = 13.333
PAGE_H = 7.5
MARGIN = 0.62
CONTENT_W = PAGE_W - MARGIN * 2
TOP = 0.42
FOOT_RULE_Y = 7.03
FOOT_Y = 7.12


def hex_to_rgb(value: str) -> RGBColor:
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def mix(a: str, b: str, ratio: float) -> str:
    """Blend hex color a toward b by ratio (0..1)."""
    ar, ag, ab = (int(a[i : i + 2], 16) for i in (1, 3, 5))
    br, bg, bb = (int(b[i : i + 2], 16) for i in (1, 3, 5))
    out = [round(x + (y - x) * ratio) for x, y in ((ar, br), (ag, bg), (ab, bb))]
    return "#%02X%02X%02X" % tuple(out)


def _hexstr(value: str) -> str:
    return value.strip().lstrip("#").upper().rjust(6, "0")[:6]


# ---------------------------------------------------------------- palettes --

PALETTES = {
    "paper": {
        "bg": "#F5F1E8",
        "ink": "#17140F",
        "muted": "#8B8271",
        "rule": "#D8CFBD",
        "accent": "#A8542E",
        "night": "#17130F",
        "paper": "#F5F1E8",
        "night_ink": "#EFE7D6",
        "image_mode": "muted",
    },
    "mono": {
        "bg": "#F7F6F2",
        "ink": "#101010",
        "muted": "#7E7C75",
        "rule": "#D9D7CF",
        "accent": "#101010",
        "night": "#0F0F0F",
        "paper": "#F7F6F2",
        "night_ink": "#F2F0EA",
        "image_mode": "mono",
    },
    "moss": {
        "bg": "#EEEDE3",
        "ink": "#1A1D16",
        "muted": "#727663",
        "rule": "#CFD1C0",
        "accent": "#5C6A45",
        "night": "#191C15",
        "paper": "#EEEDE3",
        "night_ink": "#E9E9DA",
        "image_mode": "muted",
    },
    "night": {
        "bg": "#141210",
        "ink": "##F0E9D9",
        "muted": "#A2977F",
        "rule": "#3B352C",
        "accent": "#C0824F",
        "night": "#0E0C0A",
        "paper": "#F0E9D9",
        "night_ink": "#F0E9D9",
        "image_mode": "warm",
    },
    "clay": {
        "bg": "#F4EEE6",
        "ink": "#21160F",
        "muted": "#8C7462",
        "rule": "#DCCDBB",
        "accent": "#B4552F",
        "night": "#241811",
        "paper": "#F4EEE6",
        "night_ink": "#F7EFE2",
        "image_mode": "warm",
    },
}


@dataclass
class Theme:
    bg: str
    ink: str
    muted: str
    rule: str
    accent: str
    night: str
    paper: str
    night_ink: str
    image_mode: str

    @classmethod
    def load(cls, name: str = "paper", accent: str | None = None) -> "Theme":
        base = dict(PALETTES.get(name, PALETTES["paper"]))
        if accent:
            base["accent"] = accent
        return cls(**base)

    def rgb(self, key: str) -> RGBColor:
        return hex_to_rgb(getattr(self, key))


FONTS = {
    "serif_zh": "宋体",
    "sans_zh": "微软雅黑",
    "serif_en": "Georgia",
    "sans_en": "Arial",
}


# ------------------------------------------------------------------ type ----

CJK_RANGES = (
    (0x2E80, 0x9FFF),
    (0xF900, 0xFAFF),
    (0xFE30, 0xFE4F),
    (0xFF00, 0xFF60),
    (0xFFE0, 0xFFE6),
    (0x3000, 0x303F),
)


def is_cjk(ch: str) -> bool:
    code = ord(ch)
    return any(lo <= code <= hi for lo, hi in CJK_RANGES)


def char_width(ch: str) -> float:
    """Approximate advance width in em units."""
    if ch == " ":
        return 0.28
    if is_cjk(ch):
        return 1.0
    if ch in ".,:;'|!i l":
        return 0.28
    if ch in "mwMW@%":
        return 0.82
    if ch.isupper():
        return 0.66
    if ch.isdigit():
        return 0.53
    return 0.5


def wrapped_lines(text: str, width_pt: float, size_pt: float, tracking: float = 0) -> int:
    lines = 0
    for raw in text.split("\n"):
        if not raw:
            lines += 1
            continue
        limit = width_pt / size_pt
        used = 0.0
        n = 1
        for ch in raw:
            w = char_width(ch) + tracking
            if used + w > limit and used > 0:
                n += 1
                used = w
            else:
                used += w
        lines += n
    return max(lines, 1)


def measure_height(
    paragraphs: Sequence[str],
    width_in: float,
    size_pt: float,
    line_factor: float = 1.55,
    tracking: float = 0,
    space_after: float = 0,
) -> float:
    """Estimated text height in inches."""
    total = 0.0
    for p in paragraphs:
        total += wrapped_lines(p, width_in * 72, size_pt, tracking) * size_pt * line_factor
        total += space_after
    return total / 72


def fit_size(
    paragraphs: Sequence[str],
    width_in: float,
    height_in: float,
    candidates: Iterable[float],
    line_factor: float = 1.55,
    space_after: float = 0,
) -> float:
    chosen = list(candidates)[-1]
    for size in candidates:
        if measure_height(paragraphs, width_in, size, line_factor, 0, space_after) <= height_in:
            return size
    return chosen


# ------------------------------------------------------------- text pieces --


def _set_font(run, font: str, size_pt: float, color: RGBColor, bold=False, italic=False,
              tracking: float = 0.0) -> None:
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = font
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)
    if tracking:
        rPr.set("spc", str(int(round(tracking * 100 * size_pt))))




def _luminance(value: str) -> float:
    h = value.strip().lstrip("#").rjust(6, "0")[:6]
    channels = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_accent(accent: str, dark: bool) -> str:
    """Keep the accent readable on the page it lands on."""
    lum = _luminance(accent)
    if dark and lum < 0.07:
        return mix(accent if accent.startswith("#") else "#" + accent, "#FFFFFF", 0.72)
    if not dark and lum > 0.76:
        return mix(accent, "#000000", 0.45)
    return accent


class Deck:
    """Owns the presentation, the theme, and the shared page furniture."""

    def __init__(self, prs, theme: Theme, meta: dict):
        self.prs = prs
        self.theme = theme
        self.meta = meta
        self.index = 0
        self.total = 0
        self.short_title = meta.get("short_title") or meta.get("kicker") or ""
        self.images: list[str] = []
        self.notes: dict[int, str] = {}

    # -- page -------------------------------------------------------------
    def slide(self, bg: str | None = None):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.index += 1
        bg = bg or self.theme.bg
        self.rect(s, 0, 0, PAGE_W, PAGE_H, bg)
        return s

    # -- shapes -----------------------------------------------------------
    def rect(self, slide, x, y, w, h, color: str, alpha: float | None = None, line=None,
             line_w: float = 0.75):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.shadow.inherit = False
        shape.fill.solid()
        shape.fill.fore_color.rgb = hex_to_rgb(color)
        if alpha is not None:
            self._alpha(shape, alpha)
        if line:
            shape.line.color.rgb = hex_to_rgb(line)
            shape.line.width = Pt(line_w)
        else:
            shape.line.fill.background()
        shape.text_frame.word_wrap = True
        return shape

    @staticmethod
    def _alpha(shape, alpha: float) -> None:
        alpha = max(0.0, min(1.0, alpha))
        spPr = shape.fill._xPr
        solid = spPr.find(qn("a:solidFill"))
        if solid is None:
            return
        srgb = solid.find(qn("a:srgbClr"))
        if srgb is None:
            return
        for old in srgb.findall(qn("a:alpha")):
            srgb.remove(old)
        el = etree.SubElement(srgb, qn("a:alpha"))
        el.set("val", str(int(round(alpha * 100000))))

    def rule(self, slide, x, y, w, color: str | None = None, weight: float = 0.6):
        return self.rect(slide, x, y, w, weight / 72, color or self.theme.rule)

    def vrule(self, slide, x, y, h, color: str | None = None, weight: float = 0.6):
        return self.rect(slide, x, y, weight / 72, h, color or self.theme.rule)

    # -- text -------------------------------------------------------------
    def text(
        self,
        slide,
        x,
        y,
        w,
        h,
        text: str,
        *,
        font: str | None = None,
        size: float = 11,
        color: str | None = None,
        bold: bool = False,
        italic: bool = False,
        align: str = "left",
        anchor: str = "top",
        tracking: float = 0.0,
        line: float = 1.35,
        space_after: float = 0,
        paragraphs: Sequence[str] | None = None,
    ):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.auto_size = None
        tf.margin_left = 0
        tf.margin_right = 0
        tf.margin_top = 0
        tf.margin_bottom = 0
        tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                              "bottom": MSO_ANCHOR.BOTTOM}[anchor]
        items = list(paragraphs) if paragraphs is not None else [text]
        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                           "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}[align]
            p.line_spacing = line
            p.space_before = Pt(0)
            p.space_after = Pt(space_after)
            run = p.add_run()
            run.text = item
            _set_font(run, font or FONTS["sans_zh"], size, hex_to_rgb(color or self.theme.ink),
                      bold, italic, tracking)
        return box

    def label(self, slide, x, y, w, text: str, *, color: str | None = None, size: float = 7.5,
              align: str = "left", font: str | None = None):
        return self.text(slide, x, y, w, 0.22, text.upper(),
                         font=font or FONTS["serif_en"], size=size,
                         color=color or self.theme.muted, tracking=0.14, line=1.0, align=align)

    # -- images -----------------------------------------------------------
    def image(self, slide, x, y, w, h, path: str, *, mode: str | None = None,
              focus=(0.5, 0.5), radius: float = 0.0):
        from .imaging import prepare

        prepared = prepare(path, w, h, mode or self.theme.image_mode, focus)
        pic = slide.shapes.add_picture(prepared, Inches(x), Inches(y), Inches(w), Inches(h))
        return pic

    def scrim(self, slide, x, y, w, h, *, color: str = "#0B0906",
              start: float = 0.0, end: float = 0.78, angle: float = 90.0):
        """Linear gradient veil used to keep type legible over photography."""
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.shadow.inherit = False
        shape.line.fill.background()
        spPr = shape._element.spPr
        for tag in ("a:noFill", "a:solidFill", "a:gradFill", "a:pattFill", "a:blipFill"):
            for el in spPr.findall(qn(tag)):
                spPr.remove(el)
        grad = etree.SubElement(spPr, qn("a:gradFill"))
        grad.set("rotWithShape", "1")
        gs_lst = etree.SubElement(grad, qn("a:gsLst"))
        for pos, alpha in ((0, start), (100000, end)):
            gs = etree.SubElement(gs_lst, qn("a:gs"))
            gs.set("pos", str(pos))
            srgb = etree.SubElement(gs, qn("a:srgbClr"))
            srgb.set("val", _hexstr(color))
            a = etree.SubElement(srgb, qn("a:alpha"))
            a.set("val", str(int(round(max(0.0, min(1.0, alpha)) * 100000))))
        lin = etree.SubElement(grad, qn("a:lin"))
        lin.set("ang", str(int(round(angle * 60000))))
        lin.set("scaled", "0")
        return shape

    # -- furniture --------------------------------------------------------
    def furniture(self, slide, running: str, *, dark: bool = False, page: bool = True,
                  rule: bool = True) -> None:
        ink = self.theme.night_ink if dark else self.theme.muted
        if rule:
            self.rule(slide, MARGIN, FOOT_RULE_Y, CONTENT_W,
                      self.theme.rule if not dark else "#4A4238", 0.5)
        if running:
            self.text(slide, MARGIN, FOOT_Y, 7.5, 0.2, running.upper(),
                      font=FONTS["serif_en"], size=6.5, color=ink, tracking=0.12, line=1.0)
        if page:
            self.text(slide, PAGE_W - MARGIN - 2.0, FOOT_Y, 2.0, 0.2,
                      f"{self.index:02d} — {self.total:02d}",
                      font=FONTS["serif_en"], size=6.5, color=ink, tracking=0.1,
                      align="right", line=1.0)

    def note(self, slide, text: str | None) -> None:
        if not text:
            return
        slide.notes_slide.notes_text_frame.text = text


def notes_for(deck: Deck, text: str | None) -> None:
    slide = deck.prs.slides[-1]
    deck.note(slide, text)