#!/usr/bin/env python3
"""make.fun bounty news-image-20261126 entry.

Renders a 1024x1024 PNG front page summarizing six real world news
stories from 26 November 2026, using only the Python standard library
(zlib + struct for the PNG encoder, a hand-written 5x7 bitmap font for
captions, and simple filled-shape primitives for icons). No network
access and no third-party packages are used or required.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

BG_COLOR = (8, 12, 26)
TITLE_BAR_COLOR = (16, 22, 44)
CARD_BG_COLOR = (17, 22, 40)
TITLE_TEXT_COLOR = (245, 247, 252)
SUBTITLE_TEXT_COLOR = (150, 172, 214)
BODY_TEXT_COLOR = (228, 232, 240)

# ---------------------------------------------------------------------------
# 5x7 bitmap font: each glyph is 7 rows of a 5-char '0'/'1' string.
# Covers A-Z, 0-9, space and the punctuation used in the captions below:
# . , ' - : $ % /
# ---------------------------------------------------------------------------
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10101", "10011", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11110", "00001", "00001", "00110", "00001", "00001", "11110"),
    '4': ("10010", "10010", "10010", "11111", "00010", "00010", "00010"),
    '5': ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "01100", "10000"),
    "'": ("01000", "01000", "10000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '%': ("10010", "10100", "01000", "00100", "00010", "00101", "01001"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
}
FONT_DEFAULT = FONT[' ']

# ---------------------------------------------------------------------------
# Canvas primitives (flat RGB bytearray buffer)
# ---------------------------------------------------------------------------


def new_canvas(w, h, bg):
    row = bytes(bg) * w
    return bytearray(row * h)


def fill_rect(buf, w, h, x0, y0, rw, rh, color):
    if rw <= 0 or rh <= 0:
        return
    x1 = max(0, x0)
    y1 = max(0, y0)
    x2 = min(w, x0 + rw)
    y2 = min(h, y0 + rh)
    if x1 >= x2 or y1 >= y2:
        return
    span = bytes(color) * (x2 - x1)
    stride = w * 3
    for y in range(y1, y2):
        start = y * stride + x1 * 3
        buf[start:start + len(span)] = span


def set_pixel(buf, w, h, x, y, color):
    if 0 <= x < w and 0 <= y < h:
        idx = (y * w + x) * 3
        buf[idx] = color[0]
        buf[idx + 1] = color[1]
        buf[idx + 2] = color[2]


def fill_circle(buf, w, h, cx, cy, r, color):
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        rem = r2 - dy * dy
        if rem < 0:
            continue
        dx = int(rem ** 0.5)
        fill_rect(buf, w, h, cx - dx, y, 2 * dx + 1, 1, color)


def fill_triangle(buf, w, h, p0, p1, p2, color):
    xs = (p0[0], p1[0], p2[0])
    ys = (p0[1], p1[1], p2[1])
    x0, x1 = max(0, min(xs)), min(w, max(xs) + 1)
    y0, y1 = max(0, min(ys)), min(h, max(ys) + 1)

    def sign(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    for y in range(y0, y1):
        for x in range(x0, x1):
            d1 = sign(p0[0], p0[1], p1[0], p1[1], x, y)
            d2 = sign(p1[0], p1[1], p2[0], p2[1], x, y)
            d3 = sign(p2[0], p2[1], p0[0], p0[1], x, y)
            has_neg = d1 < 0 or d2 < 0 or d3 < 0
            has_pos = d1 > 0 or d2 > 0 or d3 > 0
            if not (has_neg and has_pos):
                set_pixel(buf, w, h, x, y, color)


# ---------------------------------------------------------------------------
# Text rendering
# ---------------------------------------------------------------------------

CHAR_ADVANCE = 6  # 5px glyph + 1px gap, multiplied by scale


def draw_char(buf, w, h, x, y, ch, scale, color):
    rows = FONT.get(ch.upper(), FONT_DEFAULT)
    for ry, rowstr in enumerate(rows):
        for rx, bit in enumerate(rowstr):
            if bit == '1':
                fill_rect(buf, w, h, x + rx * scale, y + ry * scale, scale, scale, color)


def draw_text(buf, w, h, x, y, text, scale, color):
    cx = x
    for ch in text:
        draw_char(buf, w, h, cx, y, ch, scale, color)
        cx += CHAR_ADVANCE * scale


def text_px_width(text, scale):
    return len(text) * CHAR_ADVANCE * scale


def max_chars_for_width(width_px, scale):
    return width_px // (CHAR_ADVANCE * scale)


# ---------------------------------------------------------------------------
# Icons (simple geometric shapes only: circles / rects / triangles)
# ---------------------------------------------------------------------------


def icon_handshake(buf, w, h, cx, cy, r, color):
    # Two overlapping circles -> diplomacy / summit meeting.
    fill_circle(buf, w, h, cx - r // 2, cy, int(r * 0.7), color)
    fill_circle(buf, w, h, cx + r // 2, cy, int(r * 0.7), color)


def icon_missile(buf, w, h, cx, cy, r, color):
    # Upward triangle with a small rect body -> intercepted missile.
    fill_rect(buf, w, h, cx - r // 6, cy, r // 3, r, color)
    fill_triangle(buf, w, h, (cx - r // 2, cy), (cx + r // 2, cy), (cx, cy - r), color)


def icon_rocket(buf, w, h, cx, cy, r, color):
    # Rect body with a triangular nose cone -> crewed spaceflight.
    body_w = r // 2
    fill_rect(buf, w, h, cx - body_w // 2, cy - r // 4, body_w, int(r * 1.1), color)
    fill_triangle(buf, w, h, (cx - body_w // 2, cy - r // 4), (cx + body_w // 2, cy - r // 4), (cx, cy - r), color)
    fill_triangle(buf, w, h, (cx - body_w, cy + r * 3 // 4), (cx - body_w // 2, cy + r // 4), (cx - body_w // 2, cy + r * 3 // 4), color)
    fill_triangle(buf, w, h, (cx + body_w, cy + r * 3 // 4), (cx + body_w // 2, cy + r // 4), (cx + body_w // 2, cy + r * 3 // 4), color)


def icon_trade(buf, w, h, cx, cy, r, color):
    # Two offset rects -> trade / tariff boxes.
    box = int(r * 0.9)
    fill_rect(buf, w, h, cx - box, cy - box // 2, box, box, color)
    fill_rect(buf, w, h, cx - box // 3, cy - box // 6, box, box, color)


def icon_flood(buf, w, h, cx, cy, r, color):
    # A triangular mine/mountain shape with a rect "water line" over it.
    fill_triangle(buf, w, h, (cx - r, cy + r), (cx + r, cy + r), (cx, cy - r), color)
    water = (70, 120, 170)
    fill_rect(buf, w, h, cx - r, cy + r // 5, 2 * r, r, water)


def icon_target(buf, w, h, cx, cy, r, color):
    # Concentric circles with a crosshair -> airstrike target.
    fill_circle(buf, w, h, cx, cy, r, color)
    fill_circle(buf, w, h, cx, cy, int(r * 0.6), BG_COLOR)
    fill_circle(buf, w, h, cx, cy, int(r * 0.25), color)
    fill_rect(buf, w, h, cx - r, cy - 2, 2 * r, 4, BG_COLOR)
    fill_rect(buf, w, h, cx - 2, cy - r, 4, 2 * r, BG_COLOR)


# ---------------------------------------------------------------------------
# PNG encoder: signature + IHDR + IDAT (zlib-compressed raw RGB scanlines,
# no per-row filtering) + IEND, each chunk framed with length/type/crc32.
# ---------------------------------------------------------------------------


def _chunk(tag, data):
    return (
        struct.pack('>I', len(data))
        + tag
        + data
        + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def write_png(path, w, h, buf):
    signature = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)  # bit depth 8, color type 2 = RGB

    stride = w * 3
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0 (none) for every scanline
        start = y * stride
        raw.extend(buf[start:start + stride])

    idat = zlib.compress(bytes(raw), 9)

    with open(path, 'wb') as f:
        f.write(signature)
        f.write(_chunk(b'IHDR', ihdr))
        f.write(_chunk(b'IDAT', idat))
        f.write(_chunk(b'IEND', b''))


# ---------------------------------------------------------------------------
# Story data: six real 26 November 2026 world news stories.
# Each caption line length is checked against the card's text area at
# render time (see render_card) so nothing is ever clipped or overflows.
# ---------------------------------------------------------------------------

STORIES = [
    {
        "accent": (235, 178, 58),
        "icon": icon_handshake,
        "lines": ["US - NATO SUMMIT", "TRUMP HOSTS RUTTE", "ON UKRAINE AND IRAN"],
    },
    {
        "accent": (219, 68, 68),
        "icon": icon_missile,
        "lines": ["SAUDI MISSILE DEFENSE", "HOUTHI STRIKES ON", "RIYADH JEDDAH JAZAN"],
    },
    {
        "accent": (86, 180, 233),
        "icon": icon_rocket,
        "lines": ["SHENZHOU-24 LAUNCH", "TO TIANGONG STATION", "FIRST PAKISTANI CREW"],
    },
    {
        "accent": (96, 200, 140),
        "icon": icon_trade,
        "lines": ["US SETS NEW TARIFFS", "25% DUTY ON INDIA", "GOODS TRADE DISPUTE"],
    },
    {
        "accent": (184, 150, 110),
        "icon": icon_flood,
        "lines": ["INDONESIA MINE FLOOD", "WEST JAVA DISASTER", "9 DEAD 17 MISSING"],
    },
    {
        "accent": (210, 90, 90),
        "icon": icon_target,
        "lines": ["GAZA CITY AIRSTRIKE", "HAMAS OFFICIAL KILLED", "WIFE AND TWO DAUGHTERS"],
    },
]


def render_card(buf, w, h, x, y, cw, ch, story):
    fill_rect(buf, w, h, x, y, cw, ch, CARD_BG_COLOR)
    # Thin border for card separation.
    border = (34, 42, 68)
    fill_rect(buf, w, h, x, y, cw, 2, border)
    fill_rect(buf, w, h, x, y + ch - 2, cw, 2, border)
    fill_rect(buf, w, h, x + cw - 2, y, 2, ch, border)

    accent_w = 8
    fill_rect(buf, w, h, x, y, accent_w, ch, story["accent"])

    pad = 14
    content_x = x + accent_w + pad
    content_w = cw - accent_w - 2 * pad
    content_h = ch - 2 * pad

    # Caption lines, scale chosen so every line fits content_w.
    scale = 2
    max_chars = max_chars_for_width(content_w, scale)
    line_h = 7 * scale + 10
    text_block_h = len(story["lines"]) * line_h

    icon_r = 50
    icon_gap = 26
    block_h = 2 * icon_r + icon_gap + text_block_h
    top = y + pad + max(0, (content_h - block_h) // 2)

    icon_cx = content_x + content_w // 2
    icon_cy = top + icon_r
    story["icon"](buf, w, h, icon_cx, icon_cy, icon_r, story["accent"])

    text_y = top + 2 * icon_r + icon_gap
    for line in story["lines"]:
        assert len(line) <= max_chars, (
            f"caption line too long: {line!r} ({len(line)} chars > "
            f"{max_chars} max for content_w={content_w}, scale={scale})"
        )
        draw_text(buf, w, h, content_x, text_y, line, scale, BODY_TEXT_COLOR)
        text_y += line_h


def render():
    buf = new_canvas(WIDTH, HEIGHT, BG_COLOR)

    # Title bar.
    fill_rect(buf, WIDTH, HEIGHT, 0, 0, WIDTH, 130, TITLE_BAR_COLOR)
    title = "WORLD NEWS"
    title_scale = 6
    title_x = (WIDTH - text_px_width(title, title_scale)) // 2
    draw_text(buf, WIDTH, HEIGHT, title_x, 26, title, title_scale, TITLE_TEXT_COLOR)

    subtitle = "26 NOVEMBER 2026"
    subtitle_scale = 3
    subtitle_x = (WIDTH - text_px_width(subtitle, subtitle_scale)) // 2
    draw_text(buf, WIDTH, HEIGHT, subtitle_x, 92, subtitle, subtitle_scale, SUBTITLE_TEXT_COLOR)

    # 2x3 grid of story cards.
    margin = 16
    gap = 16
    cols, rows = 3, 2
    grid_top = 150
    grid_bottom = HEIGHT - margin

    col_w = (WIDTH - 2 * margin - (cols - 1) * gap) // cols
    row_h = (grid_bottom - grid_top - (rows - 1) * gap) // rows

    for i, story in enumerate(STORIES):
        r, c = divmod(i, cols)
        x = margin + c * (col_w + gap)
        y = grid_top + r * (row_h + gap)
        render_card(buf, WIDTH, HEIGHT, x, y, col_w, row_h, story)

    return buf


def main():
    # Entry point: MAKEFUN_OUTPUT_DIR is set by the bounty harness at run
    # time; /output is the documented fallback when it is unset.
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, "entry.png")

    buf = render()
    write_png(out_path, WIDTH, HEIGHT, buf)


if __name__ == "__main__":
    main()
