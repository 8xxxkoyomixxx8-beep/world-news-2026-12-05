"""Render the one-page newspaper for Saturday 5 December 2026.

Build-time only: this module is run once by the author to produce the
committed entry.png. It is NOT imported by main.py, and the submitted
program never renders at run time.

Deterministic PIL drawing: fixed canvas, fixed fonts, fixed text.
Every card's text is fitted to its card: headline and body font sizes
shrink until the whole wrapped block fits inside the card's height,
so nothing can overflow its border.
"""

import io

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (179, 0, 27)
GRAY = (90, 86, 78)
CARD_BG = (253, 250, 243)
WHITE = (255, 255, 255)

SERIF_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

_fonts = {}


def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def wrap(draw, s, fnt, max_w):
    """Greedy word wrap by pixel width."""
    lines = []
    cur = ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if text_w(draw, trial, fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_line(draw, s, path, start_size, max_w, min_size=10):
    """Largest size <= start_size at which s fits on one line of max_w."""
    size = start_size
    while size > min_size and text_w(draw, s, font(path, size)) > max_w:
        size -= 1
    return font(path, size)


def draw_card(draw, box, label, label_color, headline, body,
              head_max, head_min, body_max, body_min, pad=14, border=True):
    """Draw one story card, auto-shrinking text until it fits the box."""
    x0, y0, x1, y1 = box
    if border:
        draw.rounded_rectangle(box, radius=10, fill=CARD_BG, outline=INK,
                               width=2)
    inner_w = (x1 - x0) - 2 * pad
    label_f = font(SANS_BOLD, 17)
    label_h = 22

    # Try headline sizes from large to small; for each, fit the body too.
    chosen = None
    for hs in range(head_max, head_min - 1, -2):
        hf = font(SERIF_BOLD, hs)
        h_lines = wrap(draw, headline, hf, inner_w)
        h_lh = int(hs * 1.12)
        head_block = len(h_lines) * h_lh
        for bs in range(body_max, body_min - 1, -1):
            bf = font(SERIF, bs)
            b_lines = wrap(draw, body, bf, inner_w)
            b_lh = int(bs * 1.22)
            total = label_h + 6 + head_block + 6 + len(b_lines) * b_lh
            if total <= (y1 - y0) - 2 * pad:
                chosen = (hf, h_lines, h_lh, bf, b_lines, b_lh)
                break
        if chosen:
            break
    if chosen is None:
        raise ValueError("card text does not fit: %r" % headline)
    hf, h_lines, h_lh, bf, b_lines, b_lh = chosen

    y = y0 + pad
    draw.text((x0 + pad, y), label, font=label_f, fill=label_color)
    y += label_h + 6
    for line in h_lines:
        draw.text((x0 + pad, y), line, font=hf, fill=INK)
        y += h_lh
    y += 6
    for line in b_lines:
        draw.text((x0 + pad, y), line, font=bf, fill=INK)
        y += b_lh
    return y  # bottom of drawn text (for verification)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    bottoms = []  # (label, text bottom, card bottom) for verification

    # Outer frame
    d.rectangle([10, 10, W - 11, H - 11], outline=INK, width=3)
    d.rectangle([18, 18, W - 19, H - 19], outline=INK, width=1)

    margin = 40
    inner_w = W - 2 * margin

    # Masthead
    mast = fit_line(d, "THE WORLD IN ONE PAGE", SERIF_BOLD, 74, inner_w)
    d.text((W // 2, 30), "THE WORLD IN ONE PAGE", font=mast, fill=INK,
           anchor="ma")
    mast_h = mast.size * 1.15
    y = 30 + int(mast_h) + 8
    d.rectangle([margin, y, W - margin, y + 5], fill=INK)
    d.line([margin, y + 10, W - margin, y + 10], fill=INK, width=2)
    y += 22

    # Date line
    date_f = fit_line(d, "SATURDAY 5 DECEMBER 2026", SERIF_BOLD, 66, inner_w)
    d.text((W // 2, y), "SATURDAY 5 DECEMBER 2026", font=date_f, fill=RED,
           anchor="ma")
    y += int(date_f.size * 1.15) + 2
    sub_f = font(SANS, 19)
    d.text((W // 2, y), "THE WORLD'S NEWS OF ONE DAY, SUMMED UP ON ONE PAGE",
           font=sub_f, fill=GRAY, anchor="ma")
    y += 30
    d.line([margin, y, W - margin, y], fill=INK, width=2)
    y += 16

    # Lead story card
    lead_h = 186
    lead_box = (margin, y, W - margin, y + lead_h)
    d.rounded_rectangle(lead_box, radius=10, fill=CARD_BG, outline=INK,
                        width=3)
    d.rectangle([margin, y, margin + 12, y + lead_h], fill=RED)
    b = draw_card(
        d, (margin + 12, y, W - margin, y + lead_h),
        "■ DEFENCE — THE LEAD STORY", RED,
        "US F-16 down over Strait of Hormuz",
        "The pilot was rescued with the help of a drone boat after "
        "the fighter crashed near the strait on Friday.",
        head_max=52, head_min=30, body_max=26, body_min=16, pad=18,
        border=False)
    bottoms.append(("lead", b, y + lead_h))
    y += lead_h + 14

    # 2x2 grid
    gap = 14
    col_w = (inner_w - gap) // 2
    row_h = 146
    grid = [
        ("■ RUSSIA — G20 SUMMIT", (140, 30, 30),
         "Putin to skip Florida G20 summit",
         "Trump says the Russian leader is unlikely to attend the "
         "summit he hosts; Russia will send a top official instead."),
        ("■ EUROPEAN UNION", (30, 80, 140),
         "EU moves to curb critical-mineral exports",
         "Brussels plans restrictions on scrap metal and mineral "
         "waste exports to tackle dependence on China."),
        ("■ UNITED STATES — JOBS", (200, 120, 0),
         "US sheds jobs in November",
         "Payrolls fell by 6,000, missing expectations ahead of the "
         "Federal Reserve's meeting."),
        ("■ RUSSIA", (160, 60, 20),
         "Blast at Russian nuclear centre kills five",
         "A munitions explosion at a nuclear arms research centre, "
         "authorities say."),
    ]
    for i, (label, color, head, body) in enumerate(grid):
        cx = margin + (i % 2) * (col_w + gap)
        cy = y + (i // 2) * (row_h + gap)
        box = (cx, cy, cx + col_w, cy + row_h)
        b = draw_card(d, box, label, color, head, body,
                      head_max=30, head_min=18, body_max=19, body_min=12)
        bottoms.append((label, b, cy + row_h))
    y += 2 * row_h + gap + 14

    # Split bottom card
    bot_h = 108
    bot_box = (margin, y, W - margin, y + bot_h)
    d.rounded_rectangle(bot_box, radius=10, fill=CARD_BG, outline=INK,
                        width=2)
    mid = margin + inner_w // 2
    d.line([mid, y + 10, mid, y + bot_h - 10], fill=GRAY, width=1)
    b = draw_card(
        d, (margin, y, mid, y + bot_h),
        "■ BUSINESS — DAVOS", (90, 40, 120),
        "Lagarde to chair the World Economic Forum",
        "The outgoing ECB chief accepts the Davos role after a "
        "unanimous board vote.",
        head_max=25, head_min=16, body_max=17, body_min=11, border=False)
    bottoms.append(("bottom-left", b, y + bot_h))
    b = draw_card(
        d, (mid, y, W - margin, y + bot_h),
        "■ JAPAN — COURTS", (30, 120, 70),
        "Japan court recognises overseas same-sex marriage",
        "A ruling reported by AFP.",
        head_max=25, head_min=16, body_max=17, body_min=11, border=False)
    bottoms.append(("bottom-right", b, y + bot_h))
    y += bot_h + 14

    # Footer ticker: fixed height, font shrinks until the wrapped
    # text block fits inside the bar.
    tick_h = 76
    if y + tick_h > H - 34:
        raise ValueError("layout overrun: ticker would end at %d" %
                         (y + tick_h))
    d.rectangle([margin, y, W - margin, y + tick_h], fill=INK)
    ticker = ("KIM JONG UN RETURNS HOME AFTER BEIJING VISIT  •  "
              "VATICAN REPORT: NUNS AND FRIARS ABUSED BY SUPERIORS  •  "
              "ANCIENT ROME ENGINEERING MARVEL REOPENS TO THE PUBLIC")
    t_size = 21
    while t_size > 11:
        tf = font(SANS_BOLD, t_size)
        t_lines = wrap(d, ticker, tf, inner_w - 28)
        if len(t_lines) * int(t_size * 1.3) <= tick_h - 12:
            break
        t_size -= 1
    lh = int(t_size * 1.3)
    ty = y + (tick_h - len(t_lines) * lh) // 2
    for line in t_lines:
        d.text((W // 2, ty), line, font=tf, fill=WHITE, anchor="ma")
        ty += lh

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue(), bottoms


if __name__ == "__main__":
    data, bottoms = render()
    with open("entry.png", "wb") as f:
        f.write(data)
    print("entry.png:", len(data), "bytes")
    for label, text_bottom, card_bottom in bottoms:
        print("  %-24s text ends %4d, card ends %4d" %
              (label, text_bottom, card_bottom))
