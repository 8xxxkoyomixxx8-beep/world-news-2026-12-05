#!/usr/bin/env python3
"""Build-time renderer for the news-image-20261205 front page.

Running this script produces entry.png, a single-page newspaper summary
of Saturday 5 December 2026.  It is only ever run while preparing the
submission; the committed entry point (main.py) ships the finished PNG
and never renders anything itself.
"""

from PIL import Image, ImageDraw, ImageFont

SHEET_W = 1024
SHEET_H = 1024

PAPER = (247, 243, 233)
INK = (26, 24, 20)
MUTED = (96, 90, 80)
CRIMSON = (168, 18, 38)
RULE = (26, 24, 20)
CARD_BG = (253, 251, 246)
CARD_EDGE = (120, 112, 98)
TICKER_BG = (26, 24, 20)
TICKER_FG = (247, 243, 233)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SERIF_BOLD = FONT_DIR + "/DejaVuSerif-Bold.ttf"
SERIF = FONT_DIR + "/DejaVuSerif.ttf"
SANS_BOLD = FONT_DIR + "/DejaVuSans-Bold.ttf"
SANS = FONT_DIR + "/DejaVuSans.ttf"

_font_cache = {}


def face(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


_probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))


def text_w(font, text):
    return _probe.textlength(text, font=font)


def wrap_lines(font, text, max_w):
    """Greedy word wrap; returns the list of lines that fit max_w."""
    lines = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if text_w(font, trial) <= max_w:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit_block(text, path, start_size, max_w, max_h, min_size=10, leading=1.18):
    """Shrink a text block until its wrapped lines fit the given box.

    Returns (font, lines, line_height).  The block is set at the largest
    size, from start_size down, whose wrapped height stays within max_h.
    """
    size = start_size
    while size > min_size:
        font = face(path, size)
        lines = wrap_lines(font, text, max_w)
        line_h = int(size * leading)
        if line_h * len(lines) <= max_h:
            return font, lines, line_h
        size -= 2
    font = face(path, min_size)
    return font, wrap_lines(font, text, max_w), int(min_size * leading)


def fit_single_line(text, path, start_size, max_w, min_size=10):
    """Largest font size at which text fits on one line of width max_w."""
    size = start_size
    while size > min_size and text_w(face(path, size), text) > max_w:
        size -= 2
    return face(path, size)


class Story:
    def __init__(self, section, headline, deck):
        self.section = section
        self.headline = headline
        self.deck = deck


LEAD = Story(
    "STRAIT OF HORMUZ",
    "US F-16 down over Strait of Hormuz",
    "The pilot was rescued with the help of a drone boat after the "
    "fighter crashed near the strait on Friday.",
)

GRID = [
    Story(
        "DIPLOMACY",
        "Putin to skip Florida G20 summit",
        "Trump says the Russian leader is unlikely to attend the summit "
        "he hosts; Russia will send a top official instead.",
    ),
    Story(
        "TRADE",
        "EU moves to curb critical-mineral exports",
        "Brussels plans restrictions on scrap metal and mineral waste "
        "exports to tackle dependence on China.",
    ),
    Story(
        "ECONOMY",
        "US sheds jobs in November",
        "Payrolls fell by 6,000, missing expectations ahead of the "
        "Federal Reserve's meeting.",
    ),
    Story(
        "RUSSIA",
        "Blast at Russian nuclear centre kills five",
        "A munitions explosion at a nuclear arms research centre, "
        "authorities say.",
    ),
]

BOTTOM_LEFT = Story(
    "DAVOS",
    "Lagarde to chair the World Economic Forum",
    "The outgoing ECB chief accepts the Davos role after a unanimous "
    "board vote.",
)

BOTTOM_RIGHT = Story(
    "JAPAN",
    "Japan court recognises overseas same-sex marriage",
    "A ruling reported by AFP.",
)

TICKER_ITEMS = [
    "KIM JONG UN RETURNS HOME AFTER BEIJING VISIT",
    "VATICAN REPORT: NUNS AND FRIARS ABUSED BY SUPERIORS",
    "ANCIENT ROME ENGINEERING MARVEL REOPENS TO THE PUBLIC",
]


def paint_masthead(draw, y):
    """Centred nameplate with rules below it; returns the next y."""
    title = "THE WORLD IN ONE PAGE"
    font = fit_single_line(title, SERIF_BOLD, 76, SHEET_W - 120)
    w = text_w(font, title)
    draw.text(((SHEET_W - w) / 2, y), title, font=font, fill=INK)
    y += int(font.size * 1.15)
    draw.rectangle([48, y, SHEET_W - 48, y + 6], fill=RULE)
    draw.rectangle([48, y + 10, SHEET_W - 48, y + 12], fill=RULE)
    return y + 24


def paint_dateband(draw, y):
    """The day, spelled out large in crimson so no reader can miss it."""
    wording = "SATURDAY 5 DECEMBER 2026"
    font = fit_single_line(wording, SANS_BOLD, 58, SHEET_W - 110)
    w = text_w(font, wording)
    draw.text(((SHEET_W - w) / 2, y), wording, font=font, fill=CRIMSON)
    y += int(font.size * 1.12)
    tagline = "THE WORLD'S NEWS OF ONE DAY, SUMMED UP ON ONE PAGE"
    tag_font = fit_single_line(tagline, SANS, 22, SHEET_W - 320)
    tw = text_w(tag_font, tagline)
    draw.text(((SHEET_W - tw) / 2, y), tagline, font=tag_font, fill=MUTED)
    y += int(tag_font.size * 1.2)
    draw.line([48, y, SHEET_W - 48, y], fill=RULE, width=2)
    return y + 12


def paint_story(draw, box, story, head_start, deck_start, accent=False, frame=True):
    """Draw one story inside box = (x0, y0, x1, y1).

    Layout: a small section label, the headline, then the deck.  Headline
    and deck are each shrunk with fit_block so their text always stays
    within the box.  With frame=False no card outline is drawn (used for
    the two halves of the split bottom card).
    """
    x0, y0, x1, y1 = box
    if frame:
        draw.rounded_rectangle(box, radius=14, fill=CARD_BG, outline=CARD_EDGE, width=2)
    if accent:
        draw.rounded_rectangle([x0, y0, x0 + 14, y1], radius=7, fill=CRIMSON)
        draw.rectangle([x0 + 7, y0, x0 + 14, y1], fill=CRIMSON)
    pad = 26
    inner_x = x0 + pad + (10 if accent else 0)
    inner_w = x1 - inner_x - pad
    cy = y0 + 12

    label_font = face(SANS_BOLD, 19)
    draw.rectangle([inner_x, cy + 3, inner_x + 13, cy + 16], fill=CRIMSON)
    draw.text((inner_x + 22, cy), story.section, font=label_font, fill=CRIMSON)
    cy += 28

    head_room = (y1 - y0) * 0.48
    head_font, head_lines, head_lh = fit_block(
        story.headline, SERIF_BOLD, head_start, inner_w, head_room
    )
    for line in head_lines:
        draw.text((inner_x, cy), line, font=head_font, fill=INK)
        cy += head_lh
    cy += 5

    deck_room = y1 - cy - 10
    deck_font, deck_lines, deck_lh = fit_block(
        story.deck, SERIF, deck_start, inner_w, deck_room
    )
    for line in deck_lines:
        draw.text((inner_x, cy), line, font=deck_font, fill=(52, 48, 42))
        cy += deck_lh
    return cy


def paint_split_card(draw, box, left, right):
    """One wide card holding two short stories side by side."""
    x0, y0, x1, y1 = box
    mid = (x0 + x1) // 2
    draw.rounded_rectangle(box, radius=14, fill=CARD_BG, outline=CARD_EDGE, width=2)
    draw.line([mid, y0 + 16, mid, y1 - 16], fill=CARD_EDGE, width=2)
    paint_story(draw, (x0 + 4, y0 + 4, mid - 10, y1 - 4), left, 27, 18, frame=False)
    paint_story(draw, (mid + 10, y0 + 4, x1 - 4, y1 - 4), right, 27, 18, frame=False)


def paint_ticker(draw, box):
    """Black footer band carrying three short items, dot-separated."""
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=TICKER_BG)
    joined = "  •  ".join(TICKER_ITEMS)
    font, lines, line_h = fit_block(joined, SANS_BOLD, 24, (x1 - x0) - 56, (y1 - y0) - 18)
    total_h = line_h * len(lines)
    cy = y0 + ((y1 - y0) - total_h) // 2
    for line in lines:
        w = text_w(font, line)
        draw.text((x0 + ((x1 - x0) - w) / 2, cy), line, font=font, fill=TICKER_FG)
        cy += line_h


def build_page():
    page = Image.new("RGB", (SHEET_W, SHEET_H), PAPER)
    draw = ImageDraw.Draw(page)
    # double frame around the whole sheet
    draw.rectangle([10, 10, SHEET_W - 11, SHEET_H - 11], outline=INK, width=3)
    draw.rectangle([18, 18, SHEET_W - 19, SHEET_H - 19], outline=INK, width=1)

    y = paint_masthead(draw, 26)
    y = paint_dateband(draw, y)

    margin = 40
    right = SHEET_W - margin
    gap = 12

    lead_box = (margin, y, right, y + 170)
    paint_story(draw, lead_box, LEAD, 48, 25, accent=True)
    y = lead_box[3] + gap

    cell_w = (right - margin - gap) // 2
    row_h = 166
    for row in range(2):
        for col in range(2):
            story = GRID[row * 2 + col]
            box = (
                margin + col * (cell_w + gap),
                y + row * (row_h + gap),
                margin + col * (cell_w + gap) + cell_w,
                y + row * (row_h + gap) + row_h,
            )
            paint_story(draw, box, story, 31, 20)
    y += 2 * row_h + gap + gap

    split_box = (margin, y, right, y + 166)
    paint_split_card(draw, split_box, BOTTOM_LEFT, BOTTOM_RIGHT)
    y = split_box[3] + gap

    ticker_box = (margin, y, right, SHEET_H - 30)
    if ticker_box[3] - ticker_box[1] < 56:
        raise RuntimeError("layout overrun: ticker band too short")
    paint_ticker(draw, ticker_box)
    return page


def render(target="entry.png"):
    page = build_page()
    page.save(target, format="PNG", optimize=True)
    return target


if __name__ == "__main__":
    print("rendered", render())
