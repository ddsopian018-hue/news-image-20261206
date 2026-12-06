#!/usr/bin/env python3
"""THE WORLD TODAY - one-page newspaper image summing up the world news
of Sunday, 6 December 2026. Pure standard library only: draws with a
built-in 5x7 bitmap font and writes a deterministic PNG (zlib + struct)
to $MAKEFUN_OUTPUT_DIR/entry.png. No network, no fonts from disk, no
randomness, so two runs write identical bytes.

Layout (1024x1024 broadsheet): masthead + dateline, one lead story,
two second stories, six sections x three stories, an "Also today"
strip, and a sources footer - 30 stories across six continents.
"""
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (247, 243, 232)
INK = (18, 18, 18)
RED = (176, 32, 32)
GREY = (110, 105, 95)
RULE = (60, 55, 45)
BOX_BG = (255, 253, 246)

# ---------------------------------------------------------------- font
# 5x7 bitmap font, one glyph per line: 7 rows of 5 bits, '#' = ink.
# Only capitals, digits and the punctuation the copy uses; the renderer
# upper-cases everything, so the page reads as a classic broadsheet.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            base = (yy * self.w + x) * 3
            self.px[base:base + w * 3] = bytes(color) * w

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def box(self, x, y, w, h, color, thick=1):
        self.hline(x, y, w, color, thick)
        self.hline(x, y + h - thick, w, color, thick)
        self.vline(x, y, h, color, thick)
        self.vline(x + w - thick, y, h, color, thick)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color, bold=False):
    """Draw upper-cased text; unknown glyphs render as a blank."""
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph:
            for r, row in enumerate(glyph):
                for c, bit in enumerate(row):
                    if bit == "1":
                        for dy in range(scale):
                            for dx in range(scale):
                                cv.set(cx + c * scale + dx,
                                       y + r * scale + dy, color)
                                if bold:
                                    cv.set(cx + c * scale + dx + 1,
                                           y + r * scale + dy, color)
        cx += 6 * scale
    return cx


def wrap(s, max_chars):
    """Greedy word wrap; over-long words are hard-split."""
    lines, cur = [], ""
    for word in s.upper().split(" "):
        while len(word) > max_chars:
            lines.append(word[:max_chars])
            word = word[max_chars:]
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word) if cur else word
    if cur:
        lines.append(cur)
    return lines


def para(cv, x, y, w, s, scale, color, leading=None, bold=False):
    """Draw wrapped text in a column of width w; return the y below it."""
    if leading is None:
        leading = 7 * scale + 3
    max_chars = max(1, (w + scale) // (6 * scale))
    for line in wrap(s, max_chars):
        draw_text(cv, x, y, line, scale, color, bold=bold)
        y += leading
    return y


def center_text(cv, y, s, scale, color, cx=W // 2, bold=False):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, color, bold=bold)


# ---------------------------------------------------------------- content
# All 30 stories were reported on Sunday 6 December 2026 (or on Saturday
# 5 December and carried as the day's news on the 6th). Lead first.
LEAD_KICKER = "LEAD STORY  -  UNITED STATES"
LEAD_HEAD = ["FORT HOOD GUNMAN", "EXECUTED BY FIRING SQUAD"]
LEAD_DECK = ("Nidal Hasan, who killed 13 people at the Texas base in 2009, "
             "was put to death by firing squad on Saturday after the US "
             "Supreme Court refused a last appeal.")

SECOND = [
    ("PAKISTAN",
     ["EIGHT HOSTAGES DIE IN", "PAKISTAN MINE ATTACK"],
     "Militants stormed the Reko Diq mine; Australians among the dead. "
     "Pakistan says all gunmen killed."),
    ("CHINA",
     ["CHINA TUNNEL FIRE", "KILLS 26 PEOPLE"],
     "A lorry caught fire in an expressway tunnel; the blaze swept "
     "through it, state media report."),
]

SECTIONS = [
    ("MIDDLE EAST", [
        ("F-16 DOWNED NEAR HORMUZ",
         "Pilot rescued by a drone boat; cause probed."),
        ("COALITION HITS HOUTHIS",
         "Saudi-led strikes answer threats to Riyadh."),
        ("HEZBOLLAH VOWS PROTESTS",
         "Beirut unrest enters a fifth day."),
    ]),
    ("AMERICAS", [
        ("WALTZ IS NEW PRESS CHIEF",
         "Starts 1 January; third comms chief of term."),
        ("BOLTON JAILED 6 MONTHS",
         "Guilty of mishandling classified material."),
        ("DEMOCRATS WIN 258 SEATS",
         "Largest House majority since 1992."),
    ]),
    ("EUROPE", [
        ("600,000 RUSSIANS KILLED",
         "Spy chief puts the toll past 600,000."),
        ("GREECE TAX SITE HACKED",
         "Revenue portal briefly taken offline."),
        ("TANKER CAPSIZES OFF IBIZA",
         "One crew member dead, officials say."),
    ]),
    ("ASIA", [
        ("CHINA TESTS SPACE WEAPON",
         "Reuters reports the satellite test."),
        ("900,000 AI CHIPS FOR CHINA",
         "Nvidia and AMD chips cleared in six months."),
        ("NEPAL: 3,915 FLOOD DEAD",
         "Missing since August floods declared dead."),
    ]),
    ("TECH & MARKETS", [
        ("NVIDIA DELAYS ITS 10-Q",
         "Material weaknesses in financial controls."),
        ("BITCOIN BELOW $41,000",
         "Halved in a month on AI encryption fears."),
        ("EA SHUTS DOWN BIOWARE",
         "Next Mass Effect game cancelled."),
    ]),
    ("SPORT", [
        ("HADJAR TAKES MAIDEN POLE",
         "First pole for the rookie in Abu Dhabi."),
        ("BRENTFORD HOLD MAN CITY",
         "Thiago's 88th-minute strike earns 1-1."),
        ("CHELSEA BEAT LIVERPOOL 3-0",
         "Caicedo shines in 3-0 cruise."),
    ]),
]

ALSO = [
    "Cuba slams leaflet plane",
    "Boat sinks off Mauritania",
    "Forest renamed for Wayne",
    "Mangione seeks 25-yr max",
    "Man Utd fans block bus",
    "Schumer re-elected leader",
    "Araghchi: US aims failed",
    "Choi murder convictions",
    "Fortnite adds 1st-person",
]

FOOTER = ("REPORTED ON SUNDAY 6 DECEMBER 2026  -  "
          "SOURCES: CNN, REUTERS, WSJ, AP, BBC")

# ---------------------------------------------------------------- drawing
M = 24  # outer margin


def draw():
    cv = Canvas(W, H, PAPER)
    # thin double frame
    cv.box(8, 8, W - 16, H - 16, RULE, 2)
    cv.box(13, 13, W - 26, H - 26, RULE, 1)

    # ---- masthead
    y = 26
    center_text(cv, y, "THE WORLD TODAY", 6, INK, bold=True)
    y += 6 * 7 + 10
    cv.hline(M, y, W - 2 * M, RULE, 3)
    y += 8
    center_text(cv, y, "SUNDAY, 6 DECEMBER 2026", 3, RED, bold=True)
    y += 3 * 7 + 8
    cv.hline(M, y, W - 2 * M, RULE, 1)
    y += 7
    center_text(cv, y, "THE WORLD'S NEWS IN ONE PAGE - 30 STORIES, SIX CONTINENTS",
                2, GREY)
    y += 2 * 7 + 10

    # ---- lead story
    lead_h = 148
    cv.rect(M, y, W - 2 * M, lead_h, BOX_BG)
    cv.box(M, y, W - 2 * M, lead_h, INK, 2)
    ly = y + 10
    draw_text(cv, M + 14, ly, LEAD_KICKER, 2, RED, bold=True)
    ly += 2 * 7 + 8
    for line in LEAD_HEAD:
        draw_text(cv, M + 14, ly, line, 4, INK, bold=True)
        ly += 4 * 7 + 6
    ly += 2
    para(cv, M + 14, ly, W - 2 * M - 28, LEAD_DECK, 2, INK)
    y += lead_h + 10

    # ---- second stories: two boxes side by side
    sec_h = 124
    col_w = (W - 2 * M - 12) // 2
    for i, (kicker, head, deck) in enumerate(SECOND):
        bx = M + i * (col_w + 12)
        cv.rect(bx, y, col_w, sec_h, BOX_BG)
        cv.box(bx, y, col_w, sec_h, INK, 1)
        by = y + 9
        draw_text(cv, bx + 12, by, kicker, 2, RED, bold=True)
        by += 2 * 7 + 6
        for line in head:
            draw_text(cv, bx + 12, by, line, 3, INK, bold=True)
            by += 3 * 7 + 4
        by += 1
        para(cv, bx + 12, by, col_w - 24, deck, 2, INK)
    y += sec_h + 10

    # ---- six sections: 3 columns x 2 rows
    cols, gap = 3, 10
    sw = (W - 2 * M - (cols - 1) * gap) // cols
    for row in range(2):
        row_y = y
        row_h = 0
        for col in range(cols):
            name, items = SECTIONS[row * cols + col]
            bx = M + col * (sw + gap)
            by = row_y + 8
            draw_text(cv, bx + 10, by, name, 2, RED, bold=True)
            by += 2 * 7 + 5
            cv.hline(bx + 10, by, sw - 20, RED, 2)
            by += 6
            for head, deck in items:
                by = para(cv, bx + 10, by, sw - 20, head, 2, INK,
                          leading=2 * 7 + 2, bold=True)
                by = para(cv, bx + 10, by, sw - 20, deck, 2, GREY,
                          leading=2 * 7 + 2)
                by += 4
            box_h = by - row_y + 4
            row_h = max(row_h, box_h)
        # draw the boxes now that the row height is known
        for col in range(cols):
            bx = M + col * (sw + gap)
            cv.box(bx, row_y, sw, row_h, INK, 1)
        y = row_y + row_h + 10

    # ---- also today strip
    strip_h = 104
    cv.rect(M, y, W - 2 * M, strip_h, BOX_BG)
    cv.box(M, y, W - 2 * M, strip_h, INK, 1)
    sy = y + 8
    draw_text(cv, M + 12, sy, "ALSO TODAY", 2, RED, bold=True)
    sy += 2 * 7 + 5
    cv.hline(M + 12, sy, W - 2 * M - 24, RED, 2)
    sy += 9
    cell_w = (W - 2 * M - 24) // 3
    for i, item in enumerate(ALSO):
        cx = M + 12 + (i % 3) * cell_w
        cy = sy + (i // 3) * 20
        draw_text(cv, cx, cy, "-", 2, RED, bold=True)
        para(cv, cx + 12, cy, cell_w - 16, item, 2, INK,
             leading=2 * 7 + 2)
    y += strip_h + 8

    # ---- footer
    cv.hline(M, y, W - 2 * M, RULE, 2)
    y += 8
    center_text(cv, y, FOOTER, 2, GREY)
    return cv


# ---------------------------------------------------------------- png
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(draw(), path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
