"""Page layouts for the art-magazine deck."""

from __future__ import annotations

from .core import (
    CONTENT_W, FONTS, FOOT_RULE_Y, MARGIN, PAGE_H, PAGE_W, TOP,
    Deck, contrast_accent, fit_size, measure_height,
)


# ----------------------------------------------------------------- helpers --


def _img(section, i=0):
    images = section.get("images") or []
    if not images:
        return None
    return images[i % len(images)]


def _focus(img) -> tuple[float, float]:
    f = img.get("focus") if isinstance(img, dict) else None
    if isinstance(f, (list, tuple)) and len(f) == 2:
        return (float(f[0]), float(f[1]))
    return (0.5, 0.5)


def _path(img) -> str:
    return img["path"] if isinstance(img, dict) else str(img)


def _mode(img):
    if isinstance(img, dict):
        mode = img.get("mode")
        if mode:
            return str(mode)
    return None


def _caption(deck: Deck, slide, x, y, w, img, *, align="left", color=None) -> None:
    if not isinstance(img, dict):
        return
    caption = (img.get("caption") or "").strip()
    if not caption:
        return
    deck.text(slide, x, y, w, 0.34, caption, font=FONTS["sans_zh"], size=7.2,
              color=color or deck.theme.muted, line=1.35, align=align)


def _title_block(deck: Deck, slide, x, y, w, zh: str, en: str, *, size: float = 30,
                 color=None, en_color=None, rule: bool = True, gap: float = 0.16) -> float:
    """Draw a Chinese title with its English counterpart; return the bottom edge."""
    color = color or deck.theme.ink
    en_color = en_color or deck.theme.muted
    size = fit_size([zh], w, 1.05, [size, size - 3, size - 6, size - 9], 1.16)
    h = measure_height([zh], w, size, 1.16)
    deck.text(slide, x, y, w, h + 0.05, zh, font=FONTS["serif_zh"], size=size,
              color=color, line=1.16, bold=False)
    bottom = y + h
    if en:
        deck.text(slide, x, bottom + gap, w, 0.26, en, font=FONTS["serif_en"], size=8.5,
                  color=en_color, tracking=0.16, line=1.2)
        bottom += gap + 0.24
    if rule:
        deck.rule(slide, x, bottom + 0.12, min(1.5, w), deck.theme.rule, 0.6)
        bottom += 0.12
    return bottom


def _body(deck: Deck, slide, x, y, w, h, paragraphs, *, size=10.2, color=None,
          align="left", line=1.75, space_after=7) -> float:
    paragraphs = [p for p in paragraphs if p]
    if not paragraphs:
        return y
    size = fit_size(paragraphs, w, h, [size, size - 0.7, size - 1.4, size - 2.2, 8.2],
                    line, space_after)
    deck.text(slide, x, y, w, h, "", paragraphs=paragraphs, font=FONTS["sans_zh"],
              size=size, color=color or deck.theme.ink, line=line, align=align,
              space_after=space_after)
    return y + min(h, measure_height(paragraphs, w, size, line, space_after=space_after))


def _running(deck: Deck, section) -> str:
    parts = [deck.short_title]
    if section.get("en") or section.get("title_en"):
        parts.append(section.get("en") or section.get("title_en"))
    return "  ·  ".join(p for p in parts if p)


# ------------------------------------------------------------------ cover --


def cover(deck: Deck, spec) -> None:
    theme = deck.theme
    cover_cfg = spec.get("cover") or {}
    img = cover_cfg.get("image") or spec.get("cover_image")
    title = spec.get("title") or ""
    subtitle = spec.get("title_en") or spec.get("subtitle") or ""
    kicker = spec.get("kicker") or ""
    issue = spec.get("issue") or ""
    layout = cover_cfg.get("layout") or ("full" if img else "plain")

    if layout == "framed" and img:
        slide = deck.slide(bg=theme.bg)
        deck.image(slide, 6.5, 0, PAGE_W - 6.5, PAGE_H, img, focus=_focus({"focus": cover_cfg.get("focus")}))
        deck.rect(slide, 6.5, 0, 0.014, PAGE_H, theme.ink, alpha=0.18)
        x, w = MARGIN, 5.25
        deck.label(slide, x, 0.72, w, kicker, color=theme.accent)
        deck.vrule(slide, x, 1.02, 0.5, theme.accent, 1.2)
        size = fit_size([title], w, 2.9, [62, 54, 48, 42, 36], 1.12)
        h = measure_height([title], w, size, 1.12)
        deck.text(slide, x, 1.62, w, h + 0.1, title, font=FONTS["serif_zh"], size=size,
                  color=theme.ink, line=1.12)
        if subtitle:
            deck.text(slide, x, 1.62 + h + 0.2, w, 0.9, subtitle, font=FONTS["serif_en"],
                      size=15, color=theme.muted, italic=True, line=1.35)
        lead_text = cover_cfg.get("lead") or spec.get("cover_lead") or ""
        if lead_text:
            deck.rule(slide, x, 3.95, 1.1, theme.rule, 0.5)
            deck.text(slide, x, 4.16, w, 1.2, lead_text, font=FONTS["sans_zh"], size=10.2,
                      color=theme.ink, line=1.9)
        deck.rule(slide, x, 6.2, 2.2, theme.rule, 0.6)
        deck.text(slide, x, 6.34, w, 0.4, issue, font=FONTS["serif_en"], size=7.5,
                  color=theme.muted, tracking=0.16, line=1.4)
        deck.furniture(slide, "", rule=False, page=False)
        return

    if layout == "full" and img:
        slide = deck.slide(bg=theme.night)
        deck.image(slide, 0, 0, PAGE_W, PAGE_H, img, mode="dim", focus=_focus({"focus": cover_cfg.get("focus")}))
        deck.rect(slide, 0, 0, PAGE_W, PAGE_H, theme.night, alpha=0.2)
        deck.rect(slide, 0, 0, PAGE_W * 0.68, PAGE_H, theme.night, alpha=0.28)
        deck.scrim(slide, 0, 0, PAGE_W, PAGE_H, color="#0B0906", start=0.02, end=0.86)
        white = theme.night_ink
        deck.rect(slide, MARGIN, 0.66, 0.62, 0.03, white, alpha=0.75)
        if kicker:
            deck.text(slide, MARGIN, 0.8, 7.0, 0.24, kicker.upper(), font=FONTS["serif_en"],
                      size=7.6, color=white, tracking=0.2, line=1.0)
        tw = 8.1
        size = fit_size([title], tw, 2.5, [68, 60, 54, 48, 42, 36], 1.1)
        h = measure_height([title], tw, size, 1.1)
        sub_h = 0.0
        if subtitle:
            sub_h = measure_height([subtitle], tw, 14, 1.4) + 0.18
        block_h = h + sub_h
        top = 6.35 - block_h
        deck.text(slide, MARGIN, top, tw, h + 0.08, title, font=FONTS["serif_zh"], size=size,
                  color=white, line=1.1)
        if subtitle:
            deck.text(slide, MARGIN, top + h + 0.18, tw, 0.9, subtitle,
                      font=FONTS["serif_en"], size=14, color=white, italic=True,
                      line=1.4, tracking=0.02)
        deck.rule(slide, MARGIN, 6.72, CONTENT_W * 0.62, white, 0.4)
        if issue:
            deck.text(slide, MARGIN, 6.84, CONTENT_W * 0.6, 0.24, issue.upper(),
                      font=FONTS["serif_en"], size=6.8, color=white, tracking=0.16,
                      line=1.0, italic=False)
        return

    # plain typographic cover
    slide = deck.slide()
    deck.label(slide, MARGIN, 0.72, 6, kicker, color=theme.accent)
    h = measure_height([title], CONTENT_W * 0.8, 58, 1.12)
    deck.text(slide, MARGIN, 2.1, CONTENT_W * 0.85, h + 0.1, title, font=FONTS["serif_zh"],
              size=58, color=theme.ink, line=1.12)
    deck.rule(slide, MARGIN, 5.3, CONTENT_W, theme.rule, 0.5)
    if subtitle:
        deck.text(slide, MARGIN, 5.5, CONTENT_W * 0.7, 0.5, subtitle, font=FONTS["serif_en"],
                  size=14, color=theme.muted, italic=True, line=1.4)
    deck.text(slide, MARGIN, 6.4, 6, 0.3, issue, font=FONTS["serif_en"], size=7.2,
              color=theme.muted, tracking=0.16)
    deck.furniture(slide, "", rule=False, page=False)


# -------------------------------------------------------------------- toc --


def contents(deck: Deck, sections) -> None:
    theme = deck.theme
    slide = deck.slide()
    deck.label(slide, MARGIN, 0.78, 5, deck.meta.get("toc_label", "INDEX"), color=theme.accent)
    deck.text(slide, MARGIN, 1.02, 6.4, 0.95, deck.meta.get("toc_title", "目录"),
              font=FONTS["serif_zh"], size=44, color=theme.ink, line=1.0)
    deck.text(slide, MARGIN, 1.9, 6.4, 0.3, "CONTENTS", font=FONTS["serif_en"], size=9,
              color=theme.muted, tracking=0.34, line=1.0)

    img = deck.meta.get("toc_image")
    right_w = 3.05
    if img:
        deck.image(slide, PAGE_W - MARGIN - right_w, 1.02, right_w, 5.55, img, mode="mono")
    rows_w = CONTENT_W - (right_w + 0.7 if img else 0)
    rows = sections[:7]
    step = min(0.82, 4.6 / max(1, len(rows)))
    y = 2.62
    for i, section in enumerate(rows):
        deck.rule(slide, MARGIN, y, rows_w, theme.rule, 0.5)
        no = section.get("no") or f"{i + 1:02d}"
        deck.text(slide, MARGIN, y + 0.13, 0.7, 0.24, no, font=FONTS["serif_en"], size=8.5,
                  color=theme.accent, tracking=0.14)
        title = section.get("title") or section.get("zh") or ""
        deck.text(slide, MARGIN + 0.62, y + 0.06, rows_w * 0.55, 0.4, title,
                  font=FONTS["serif_zh"], size=19, color=theme.ink, line=1.2)
        en = section.get("en") or section.get("title_en") or ""
        if en:
            deck.text(slide, MARGIN + rows_w * 0.58, y + 0.14, rows_w * 0.38, 0.24, en.upper(),
                      font=FONTS["serif_en"], size=7.2, color=theme.muted, tracking=0.16,
                      align="right", line=1.0)
        sub = section.get("label") or ""
        if sub:
            deck.text(slide, MARGIN + rows_w * 0.58, y + 0.38, rows_w * 0.38, 0.22, sub,
                      font=FONTS["sans_zh"], size=7.6, color=theme.muted, align="right", line=1.1)
        y += step
    deck.rule(slide, MARGIN, y, rows_w, theme.rule, 0.5)
    deck.furniture(slide, deck.short_title)


# ---------------------------------------------------------------- divider --


def divider(deck: Deck, section, *, dark: bool = True) -> None:
    theme = deck.theme
    bg = theme.night if dark else theme.bg
    ink = theme.night_ink if dark else theme.ink
    muted = "#9C9182" if dark else theme.muted
    slide = deck.slide(bg=bg)
    no = section.get("no") or ""
    accent = contrast_accent(theme.accent, dark)
    if no:
        deck.text(slide, MARGIN - 0.06, 0.62, 4.4, 2.6, no, font=FONTS["serif_en"], size=150,
                  color=accent if dark else theme.rule, line=0.95)
    deck.vrule(slide, MARGIN + 2.62, 1.15, 5.7, accent if dark else theme.rule, 1.0)
    x = MARGIN + 3.02
    deck.label(slide, x, 1.2, 5, section.get("label") or "CHAPTER", color=accent)
    title = section.get("title") or section.get("zh") or ""
    h = measure_height([title], 5.4, 36, 1.16)
    deck.text(slide, x, 1.5, 5.4, h + 0.1, title, font=FONTS["serif_zh"], size=36,
              color=ink, line=1.16)
    en = section.get("en") or section.get("title_en") or ""
    cursor = 1.5 + h
    if en:
        deck.text(slide, x, cursor + 0.16, 5.4, 0.3, en.upper(), font=FONTS["serif_en"],
                  size=8, color=muted, tracking=0.22, line=1.2)
        cursor += 0.46
    lead = section.get("lead") or ""
    if lead:
        lead_y = max(2.6, cursor + 0.42)
        deck.rule(slide, x, lead_y, 1.1, accent if dark else theme.rule, 0.8)
        deck.text(slide, x, lead_y + 0.2, 4.7, 1.3, lead, font=FONTS["sans_zh"], size=10.4,
                  color=ink, line=1.85)
    raw_img = section.get("divider_image") or _img(section)
    img = {"path": raw_img} if isinstance(raw_img, str) else raw_img
    if img:
        deck.image(slide, PAGE_W - MARGIN - 3.5, 1.15, 3.5, 5.72, _path(img),
                   mode=_mode(img) or ("dim" if dark else "muted"), focus=_focus(img))
    deck.furniture(slide, _running(deck, section), dark=dark)


# ------------------------------------------------------------------ split --


def split(deck: Deck, section, *, image_side: str = "left") -> None:
    theme = deck.theme
    slide = deck.slide()
    img = _img(section)
    img_w = 6.55
    text_w = 5.2
    gap = 0.5
    img_x = MARGIN if image_side == "left" else PAGE_W - MARGIN - img_w
    text_x = MARGIN if image_side == "right" else PAGE_W - MARGIN - text_w
    if img:
        deck.image(slide, img_x, 0.92, img_w, 5.86, _path(img), focus=_focus(img), mode=_mode(img))
        cap = (img.get("caption") if isinstance(img, dict) else "") or ""
        if cap:
            deck.text(slide, img_x, 6.84, img_w, 0.24, cap, font=FONTS["sans_zh"],
                      size=6.8, color=theme.muted, line=1.2)
    deck.label(slide, text_x, 0.95, text_w, section.get("label") or "", color=theme.accent)
    bottom = _title_block(deck, slide, text_x, 1.22, text_w,
                          section.get("title") or section.get("zh") or "",
                          section.get("en") or section.get("title_en") or "",
                          size=30)
    body_top = bottom + 0.34
    lead = section.get("lead") or ""
    if lead:
        lead_h = measure_height([lead], text_w, 12, 1.7)
        deck.text(slide, text_x, body_top, text_w, lead_h + 0.05, lead,
                  font=FONTS["serif_zh"], size=12, color=theme.ink, line=1.7)
        body_top += lead_h + 0.28
    body = section.get("body") or []
    _body(deck, slide, text_x, body_top, text_w, 6.85 - body_top, body, size=10, line=1.8,
          space_after=6)
    deck.furniture(slide, _running(deck, section))


# ------------------------------------------------------------------- full --


def full_image(deck: Deck, section) -> None:
    theme = deck.theme
    img = _img(section)
    slide = deck.slide(bg=theme.night)
    if img:
        deck.image(slide, 0, 0, PAGE_W, PAGE_H, _path(img), mode=_mode(img) or "dim", focus=_focus(img))
    deck.rect(slide, 0, 0, PAGE_W, PAGE_H, theme.night, alpha=0.12)
    deck.scrim(slide, 0, 0, PAGE_W, PAGE_H, color="#0A0806", start=0.0, end=0.8)
    white = theme.night_ink
    label = section.get("label") or ""
    if label:
        deck.text(slide, MARGIN, 0.62, 6, 0.24, label.upper(), font=FONTS["serif_en"],
                  size=7.4, color=white, tracking=0.2, line=1.0)
    title = section.get("title") or section.get("zh") or ""
    if title:
        size = fit_size([title], 8.6, 0.95, [34, 30, 26, 22], 1.16)
        h = measure_height([title], 8.6, size, 1.16)
        deck.text(slide, MARGIN, 5.18 - h, 8.6, h + 0.08, title, font=FONTS["serif_zh"],
                  size=size, color=white, line=1.16)
    lead = section.get("lead") or ""
    if lead:
        deck.text(slide, MARGIN, 5.36, 7.2, 0.8, lead, font=FONTS["sans_zh"], size=9.2,
                  color=white, line=1.65)
    en = section.get("en") or section.get("title_en") or ""
    if en:
        deck.text(slide, MARGIN, 6.52, CONTENT_W * 0.7, 0.24, en.upper(),
                  font=FONTS["serif_en"], size=7, color=white, tracking=0.18, line=1.0)
    deck.furniture(slide, _running(deck, section), dark=True)


# ------------------------------------------------------------------- grid --


def grid(deck: Deck, section) -> None:
    theme = deck.theme
    images = [i for i in (section.get("images") or [])][:4]
    slide = deck.slide()
    deck.label(slide, MARGIN, 0.62, 5, section.get("label") or "", color=theme.accent)
    title = section.get("title") or section.get("zh") or ""
    deck.text(slide, MARGIN, 0.86, 6.2, 0.55, title, font=FONTS["serif_zh"], size=26,
              color=theme.ink, line=1.16)
    lead = section.get("lead") or ""
    if lead:
        deck.text(slide, PAGE_W - MARGIN - 5.4, 0.92, 5.4, 0.5, lead, font=FONTS["sans_zh"],
                  size=8.6, color=theme.muted, align="right", line=1.6)

    n = len(images)
    top = 1.72
    if n <= 1:
        full_image(deck, section)
        return
    if n == 2:
        gap = 0.34
        w = (CONTENT_W - gap) / 2
        h = min(4.15, 6.05)
        for i, im in enumerate(images):
            x = MARGIN + i * (w + gap)
            deck.image(slide, x, top, w, h, _path(im), focus=_focus(im), mode=_mode(im))
            _caption(deck, slide, x, top + h + 0.12, w, im)
        _grid_note(deck, slide, section)
    elif n == 3:
        gap = 0.3
        w = (CONTENT_W - gap * 2) / 3
        h = 3.45
        for i, im in enumerate(images):
            x = MARGIN + i * (w + gap)
            deck.image(slide, x, top + (0.0 if i != 1 else 0.32), w, h, _path(im), focus=_focus(im), mode=_mode(im))
            _caption(deck, slide, x, top + h + 0.12 + (0.0 if i != 1 else 0.32), w, im)
        _grid_note(deck, slide, section, y=5.9)
    else:
        gap = 0.3
        w = (CONTENT_W - gap) / 2
        h = 2.28
        positions = [(MARGIN, top), (MARGIN + w + gap, top),
                     (MARGIN, top + h + 0.42), (MARGIN + w + gap, top + h + 0.42)]
        for im, (x, y) in zip(images, positions):
            deck.image(slide, x, y, w, h, _path(im), focus=_focus(im), mode=_mode(im))
            _caption(deck, slide, x, y + h + 0.08, w, im)
        _grid_note(deck, slide, section, y=6.62)
    deck.furniture(slide, _running(deck, section))


def _grid_note(deck: Deck, slide, section, y: float = 5.95) -> None:
    body = section.get("body") or []
    if body:
        text = " ".join(body)
        deck.text(slide, MARGIN, y, 7.9, 0.6, text, font=FONTS["sans_zh"], size=8.4,
                  color=deck.theme.muted, line=1.7)


# ------------------------------------------------------------------ quote --


def quote(deck: Deck, section) -> None:
    theme = deck.theme
    slide = deck.slide()
    img = _img(section)
    if img:
        deck.image(slide, PAGE_W - MARGIN - 3.55, 1.05, 3.55, 5.45, _path(img), mode=_mode(img) or "mono",
                   focus=_focus(img))
        text_w = 7.15
    else:
        text_w = 9.3
    x = MARGIN
    deck.rect(slide, x, 1.28, 1.1, 0.03, theme.accent)
    deck.label(slide, x, 1.42, 4.4, section.get("label") or "QUOTE", color=theme.accent)
    body = (section.get("quote") or section.get("lead") or "").strip()
    size = fit_size([body], text_w, 2.9, [32, 28, 24, 21, 18], 1.55)
    h = measure_height([body], text_w, size, 1.55)
    top = 1.95 if h < 3.4 else 1.9
    deck.text(slide, x, top, text_w, h + 0.1, body, font=FONTS["serif_zh"], size=size,
              color=theme.ink, line=1.55)
    y = top + h + 0.4
    deck.rule(slide, x, y, 1.6, theme.rule, 0.5)
    by = section.get("by") or section.get("author") or ""
    if by:
        deck.text(slide, x, y + 0.16, text_w, 0.26, by.upper(), font=FONTS["serif_en"], size=7.6,
                  color=theme.muted, tracking=0.18, line=1.2)
        y += 0.55
    en = section.get("quote_en") or ""
    if en:
        deck.text(slide, x, y + 0.1, min(text_w, 6.2), 0.9, en, font=FONTS["serif_en"], size=9.4,
                  color=theme.muted, italic=True, line=1.6)
    deck.furniture(slide, _running(deck, section))


# ------------------------------------------------------------------- text --


def text_page(deck: Deck, section) -> None:
    theme = deck.theme
    slide = deck.slide()
    deck.label(slide, MARGIN, 0.72, 5, section.get("label") or "", color=theme.accent)
    title_w = 4.7
    bottom = _title_block(deck, slide, MARGIN, 1.05, title_w,
                          section.get("title") or section.get("zh") or "",
                          section.get("en") or section.get("title_en") or "", size=38)
    lead = section.get("lead") or ""
    if lead:
        lh = measure_height([lead], title_w, 13, 1.8)
        deck.text(slide, MARGIN, bottom + 0.45, title_w, lh + 0.05, lead,
                  font=FONTS["serif_zh"], size=13, color=theme.ink, line=1.8)
    body_x = MARGIN + title_w + 0.95
    body_w = PAGE_W - MARGIN - body_x
    deck.vrule(slide, body_x - 0.42, 1.05, 5.7, theme.rule, 0.5)
    body = section.get("body") or []
    if body:
        first = body[0]
        rest = body[1:]
        size = fit_size(body, body_w, 5.4, [11.2, 10.6, 10, 9.4, 8.8], 1.9, 8)
        deck.text(slide, body_x, 1.05, body_w, 5.6, "", paragraphs=[first],
                  font=FONTS["serif_zh"], size=size + 1.6, color=theme.ink, line=1.85)
        fh = measure_height([first], body_w, size + 1.6, 1.85)
        if rest:
            deck.text(slide, body_x, 1.05 + fh + 0.3, body_w, 5.6 - fh - 0.3, "",
                      paragraphs=rest, font=FONTS["sans_zh"], size=size, color=theme.ink,
                      line=1.9, space_after=9)
    deck.furniture(slide, _running(deck, section))


# ------------------------------------------------------------------ stats --


def stats(deck: Deck, section) -> None:
    theme = deck.theme
    slide = deck.slide(bg=theme.night)
    ink = theme.night_ink
    accent = contrast_accent(theme.accent, True)
    deck.label(slide, MARGIN, 0.78, 5, section.get("label") or "FACTS", color=accent)
    title = section.get("title") or section.get("zh") or ""
    deck.text(slide, MARGIN, 1.08, 7.6, 0.9, title, font=FONTS["serif_zh"], size=34,
              color=ink, line=1.2)
    deck.rule(slide, MARGIN, 3.0, CONTENT_W, "#423A30", 0.6)
    items = section.get("stats") or []
    n = max(1, min(4, len(items)))
    col_w = CONTENT_W / n
    for i, item in enumerate(items[:n]):
        x = MARGIN + i * col_w
        value = str(item.get("value", ""))
        unit = item.get("unit") or ""
        deck.text(slide, x, 3.3, col_w - 0.3, 1.0, value, font=FONTS["serif_en"], size=54,
                  color=ink, line=1.0)
        if unit:
            deck.text(slide, x + 0.02, 4.42, col_w - 0.3, 0.26, unit, font=FONTS["sans_zh"],
                      size=10, color=accent, line=1.2)
        label = item.get("label") or ""
        deck.text(slide, x, 4.88, col_w - 0.35, 0.3, label.upper(), font=FONTS["serif_en"],
                  size=7.2, color="#9C9182", tracking=0.16, line=1.2)
        note = item.get("note") or ""
        if note:
            deck.text(slide, x, 5.2, col_w - 0.4, 0.9, note, font=FONTS["sans_zh"],
                      size=8.2, color="#8E8677", line=1.6)
        if i and i < n:
            deck.vrule(slide, x - 0.22, 3.35, 2.6, "#3B342B", 0.5)
    deck.furniture(slide, _running(deck, section), dark=True)


# ---------------------------------------------------------------- closing --


def closing(deck: Deck, spec) -> None:
    theme = deck.theme
    cfg = spec.get("closing") or {}
    slide = deck.slide()
    deck.label(slide, MARGIN, 0.78, 5, cfg.get("label") or "END", color=theme.accent)
    title = cfg.get("title") or "谢谢观看"
    deck.text(slide, MARGIN, 2.15, 7.6, 1.1, title, font=FONTS["serif_zh"], size=46,
              color=theme.ink, line=1.1)
    en = cfg.get("title_en") or "THANK YOU FOR READING"
    deck.text(slide, MARGIN, 3.35, 7.6, 0.3, en.upper(), font=FONTS["serif_en"], size=8.5,
              color=theme.muted, tracking=0.28)
    deck.rule(slide, MARGIN, 4.05, CONTENT_W, theme.rule, 0.5)
    note = cfg.get("note") or spec.get("author") or ""
    if note:
        deck.text(slide, MARGIN, 4.25, 6.2, 1.0, note, font=FONTS["sans_zh"], size=9.4,
                  color=theme.muted, line=1.85)
    contact = cfg.get("contact") or []
    if contact:
        deck.text(slide, MARGIN, 5.4, 6.4, 0.9, "", paragraphs=contact,
                  font=FONTS["serif_en"], size=8.2, color=theme.muted, line=1.7)
    img = cfg.get("image")
    if img:
        deck.image(slide, 8.2, 1.05, 4.5, 5.6, img, mode="mono")
    deck.furniture(slide, deck.short_title)