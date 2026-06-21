"""Happy Birthday Danielle! greeting card.

Portrait 3x5in card with raised (embossed) text plus a modeled heart and
scattered confetti/terrazzo accents. Designed for a single height-based
filament color change on an FDM printer:

  - Base plate (0 .. BASE_T)            -> color 1 (background)
  - Everything raised above BASE_T      -> color 2 (text + heart + confetti)

Insert one color change in the slicer at z = BASE_T mm. The flat background
top sits exactly at BASE_T, so only the raised features print in color 2.

Origin: card center. XY = card face plane. +Z = up / emboss direction.
Units: mm.
"""

import random
from math import sqrt

from build123d import (
    Align,
    BuildPart,
    BuildSketch,
    Circle,
    Locations,
    Plane,
    Polygon,
    Rectangle,
    RectangleRounded,
    Text,
    extrude,
)

# ---- Card geometry (mm) ----
W = 76.2            # 3 in wide
H = 127.0           # 5 in tall
CORNER_R = 6.0

# ---- Layer plan for the color swap ----
BASE_T = 2.4        # color 1 thickness; do the filament change at this height
TEXT_RAISE = 1.0    # color 2 emboss height for text + heart
CONFETTI_RAISE = 0.6  # color 2 emboss height for confetti accents

# ---- Text ----
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
FS = 12.0
LINES = [
    ("Happy", 42.0),
    ("Birthday", 20.0),
    ("Danielle!", -2.0),
]

# ---- Heart (classic: a 45deg-rotated square body + two lobe circles) ----
HEART_CX, HEART_CY = 0.0, -39.0
HEART_L = 15.0  # rotated-square side; each lobe is a circle of radius HEART_L/2

# ---- Confetti scatter ----
MARGIN = 5.0
CONFETTI_COUNT = 46
CONFETTI_SEED = 20260621


def _heart_metrics():
    """Geometry of the heart: lobe radius r and rotated-square half-diagonal h."""
    r = HEART_L / 2.0
    h = HEART_L / sqrt(2.0)
    return r, h


def _heart(builder_locations):
    """Add a classic heart: a 45deg-rotated square plus two lobe circles.

    The square's bottom corner forms the point; circles sit on its two upper
    edges (diameter == edge length) to make round shoulders with a top notch.
    """
    r, h = _heart_metrics()
    with Locations((HEART_CX, HEART_CY)):
        Rectangle(HEART_L, HEART_L, rotation=45)
    with Locations((HEART_CX - h / 2.0, HEART_CY + h / 2.0)):
        Circle(r)
    with Locations((HEART_CX + h / 2.0, HEART_CY + h / 2.0)):
        Circle(r)


def _exclusion_boxes():
    """Keep-out rectangles (x0, x1, y0, y1) so confetti never lands on text."""
    boxes = []
    for txt, y in LINES:
        half_w = 0.34 * FS * len(txt)
        boxes.append((-half_w, half_w, y - 0.75 * FS, y + 0.75 * FS))
    r, h = _heart_metrics()
    half_w = h / 2.0 + r
    boxes.append(
        (
            HEART_CX - half_w - 2,
            HEART_CX + half_w + 2,
            HEART_CY - h - 2,
            HEART_CY + h / 2.0 + r + 2,
        )
    )
    return boxes


def gen_step():
    boxes = _exclusion_boxes()

    def blocked(x, y, pad):
        return any(
            x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad
            for (x0, x1, y0, y1) in boxes
        )

    with BuildPart() as card:
        # Base plate (color 1)
        with BuildSketch():
            RectangleRounded(W, H, CORNER_R)
        extrude(amount=BASE_T)

        # Raised text + heart (color 2)
        with BuildSketch(Plane.XY.offset(BASE_T)):
            for txt, y in LINES:
                with Locations((0, y)):
                    Text(txt, FS, font_path=FONT_PATH, align=Align.CENTER)
            _heart(Locations)
        extrude(amount=TEXT_RAISE)

        # Confetti / terrazzo accents (color 2), avoiding the text + heart
        random.seed(CONFETTI_SEED)
        placed = []
        with BuildSketch(Plane.XY.offset(BASE_T)):
            attempts = 0
            while len(placed) < CONFETTI_COUNT and attempts < 1500:
                attempts += 1
                x = random.uniform(-W / 2 + MARGIN, W / 2 - MARGIN)
                y = random.uniform(-H / 2 + MARGIN, H / 2 - MARGIN)
                s = random.uniform(1.3, 2.6)
                if blocked(x, y, s + 1.5):
                    continue
                if any(
                    (x - px) ** 2 + (y - py) ** 2 < (s + ps + 2.0) ** 2
                    for (px, py, ps) in placed
                ):
                    continue
                kind = random.choice(("circle", "square", "triangle"))
                rot = random.uniform(0.0, 360.0)
                with Locations((x, y)):
                    if kind == "circle":
                        Circle(s)
                    elif kind == "square":
                        Rectangle(1.8 * s, 1.8 * s, rotation=rot)
                    else:
                        Polygon(
                            (-s, -0.7 * s),
                            (s, -0.7 * s),
                            (0.0, 1.1 * s),
                            rotation=rot,
                            align=None,
                        )
                placed.append((x, y, s))
        extrude(amount=CONFETTI_RAISE)

    result = card.part
    result.label = "birthday_card_danielle"
    return result
