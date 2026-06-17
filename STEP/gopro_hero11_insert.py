"""GoPro HERO11 + SD-card insert built into the official 2x1 Multibin bin.

Takes the official "2x1x1 CU - Bin - Multibin Insert" shell (imported as a mesh
from STL/multibin_insert_2x1_base.stl) and fuses an internal block into it that
holds a HERO11 Black standing upright in a loose cradle at one end, plus a bank
of card slots at the other end: one full-size SD slot and three microSD slots.

Design carries over everything dialed in on the battery insert
(STEP/gopro_battery_insert.py):
  * block corners filleted LARGER than the shell's interior radius so the block
    pulls in at the corners and never touches the keyhole corner-connection
    notches in the rim;
  * flat sides overlap into the 1 mm walls so there is no perimeter gap;
  * the block never bulges past the shell outline;
  * one watertight fused body (mesh union via trimesh + manifold3d);
  * loose clearances and raised floors so the camera / cards stand proud of the
    rim and are easy to grab.

Cards stand on end as thin slots running along Y (lined up across X):
  * full-size SD : 24 x 32 x 2.1 mm  -> slot ~3.0 x 25.5, stands 32 mm tall
  * microSD      : 11 x 15 x 1.0 mm  -> slot ~2.0 x 12.0, stands 15 mm tall
microSD slots get ~0.5 mm/side so they wiggle in/out easily (thin FDM slots
tend to print undersized).

HERO11 Black is 71 x 51 x 34 mm; upright is the only orientation that fits the
44-wide cavity and it stands ~12 mm proud of the rim. The 34 mm depth already
includes the lens bump, so a loose rectangular pocket holds the whole camera.

Input dependency (not a derived artifact): STL/multibin_insert_2x1_base.stl is
the official MultiBuild "2x1x1 CU - Bin - Multibin Insert". Like all CAD
binaries in this repo it is kept locally, not committed.

Coordinate system (matches the imported bin)
    X : long axis of the bin (camera at +X end, cards at -X end)
    Y : short axis (front-to-back)
    Z : up; bin floor ~4.3, rim at 42.6
"""

from pathlib import Path
import tempfile

import trimesh
from build123d import (
    BuildPart,
    BuildSketch,
    Locations,
    Mode,
    Plane,
    Rectangle,
    RectangleRounded,
    export_stl,
    extrude,
)

_HERE = Path(__file__).resolve().parent
BIN_STL = _HERE.parent / "STL" / "multibin_insert_2x1_base.stl"
STL_OUT = _HERE.parent / "STL" / "gopro_hero11_insert.stl"
MF3_OUT = _HERE.parent / "3MF" / "gopro_hero11_insert.3mf"

# --- Official 2x1 bin interface (measured from the imported mesh) ---------
BIN_RIM_Z = 42.6
INNER_X_MIN, INNER_X_MAX = -20.44, 70.52      # interior between the 1 mm walls
INNER_Y_MIN, INNER_Y_MAX = -20.47, 20.51
CENTER_X = (INNER_X_MIN + INNER_X_MAX) / 2.0
CENTER_Y = (INNER_Y_MIN + INNER_Y_MAX) / 2.0

# --- Insert block ---------------------------------------------------------
WALL_OVERLAP = 0.3            # block overlaps into the 1 mm walls -> flush, no gap
BLOCK_X = (INNER_X_MAX - INNER_X_MIN) + 2 * WALL_OVERLAP
BLOCK_Y = (INNER_Y_MAX - INNER_Y_MIN) + 2 * WALL_OVERLAP
BLOCK_CORNER_R = 10.0         # > shell's ~8 mm interior radius -> clears the rim notches
BLOCK_BASE_Z = 3.5

# --- Card compartment at the -X end --------------------------------------
SD_ZONE_W = 14.5             # length (X) reserved for cards
DIVIDER = 2.0                # wall between cards and the camera cradle
SD_WALL = 1.0                # wall between adjacent card slots
N_MICRO = 3
# slot specs: (x width, y width, rest floor Z). Card stands on end along Y.
FULL_SD = (2.1 + 0.9, 24.0 + 1.5, 17.0)   # 32 mm tall, ~6 mm proud of rim
MICRO_SD = (1.0 + 1.0, 11.0 + 1.0, 33.0)  # 15 mm tall, ~5 mm proud; ~0.5 mm/side wiggle

# --- HERO11 camera cradle (measured) --------------------------------------
# Contoured: the pocket hugs the flat body depth (27.65) and a lens relief at
# the top deepens the front by the lens protrusion (33.58 - 27.65 = 5.93) so the
# ~32 mm lens box nests. The relief is a single square box on the +X (far)
# end -- INSERT the camera lens-toward-front (-Y), lens at the far (+X) end
# (opinionated orientation, per request).
CAM_W = 71.35
CAM_D_MAX = 33.58           # depth including the lens bump
CAM_D_BODY = 27.65          # flat body depth (no lens)
CAM_H = 50.71
CAM_WIGGLE = 1.3            # per side -- loosened (0.8 was too tight to seat)
CAM_POCKET_X = CAM_W + 2 * CAM_WIGGLE
CAM_POCKET_R = 7.0          # matches the camera's rounded vertical edges
CAM_FLOOR_Z = 6.0           # camera rests here (~14 mm stands above the rim)
CAM_ZONE_MIN = INNER_X_MIN + SD_ZONE_W + DIVIDER
CAM_CX = (CAM_ZONE_MIN + INNER_X_MAX) / 2.0
# Orientation (flip these two signs to rotate the camera 180 deg):
FRONT_SIGN = 1.0      # lens faces +Y  (was -1.0 before the 180 deg flip)
LENS_X_SIGN = -1.0    # lens at the -X (left) end -> "top left"
# Y layout: camera max depth centered at CENTER_Y; lens toward FRONT_SIGN*Y
CAM_LENS_FRONT_Y = CENTER_Y + FRONT_SIGN * CAM_D_MAX / 2.0
CAM_BACK_Y = CENTER_Y - FRONT_SIGN * CAM_D_MAX / 2.0
CAM_BODY_FRONT_Y = CAM_BACK_Y + FRONT_SIGN * CAM_D_BODY
BODY_POCKET_Y = CAM_D_BODY + 2 * CAM_WIGGLE
BODY_POCKET_CY = (CAM_BACK_Y + CAM_BODY_FRONT_Y) / 2.0
# lens relief: a single square box, full height (no ledge), at the lens corner,
# inset from the pocket edge to stay clear of the bin's rounded corner.
LENS_BOX = 32.0
LENS_RELIEF_X_W = LENS_BOX + 4.0                       # 36, ~2 mm clearance each side of the lens box
LENS_LEFT_MARGIN = 3.0                                 # lens box inset from the camera's near edge
_CAM_LENS_EDGE = CAM_CX + LENS_X_SIGN * CAM_W / 2.0
# center the relief on the lens box (balanced margins -> no lopsided gap, no rub)
LENS_RELIEF_CX = _CAM_LENS_EDGE - LENS_X_SIGN * (LENS_LEFT_MARGIN + LENS_BOX / 2.0)
LENS_Z_BOTTOM = CAM_FLOOR_Z                            # full height -> no ledge
LENS_RELIEF_FRONT_Y = CAM_LENS_FRONT_Y + FRONT_SIGN * CAM_WIGGLE
LENS_RELIEF_BACK_Y = CAM_BODY_FRONT_Y - FRONT_SIGN * 2.0   # overlap into the body pocket
LENS_RELIEF_CY = (LENS_RELIEF_FRONT_Y + LENS_RELIEF_BACK_Y) / 2.0
LENS_RELIEF_Y = abs(LENS_RELIEF_BACK_Y - LENS_RELIEF_FRONT_Y)


def _card_slots():
    """(x_center, x_width, y_width, floor_z) for the full-SD + microSD slots."""
    specs = [FULL_SD] + [MICRO_SD] * N_MICRO
    total = sum(s[0] for s in specs) + SD_WALL * (len(specs) + 1)
    zone_center = INNER_X_MIN + SD_ZONE_W / 2.0
    x = zone_center - total / 2.0 + SD_WALL
    out = []
    for xw, yw, floor in specs:
        out.append((x + xw / 2.0, xw, yw, floor))
        x += xw + SD_WALL
    return out


def _build_block():
    with BuildPart() as block:
        # rounded-corner base filling the interior, raised on the bin floor
        with BuildSketch(Plane.XY.offset(BLOCK_BASE_Z)):
            with Locations((CENTER_X, CENTER_Y)):
                RectangleRounded(BLOCK_X, BLOCK_Y, BLOCK_CORNER_R)
        extrude(amount=BIN_RIM_Z - BLOCK_BASE_Z)

        # HERO11 cradle: snug body pocket ...
        with BuildSketch(Plane.XY.offset(BIN_RIM_Z)):
            with Locations((CAM_CX, BODY_POCKET_CY)):
                RectangleRounded(CAM_POCKET_X, BODY_POCKET_Y, CAM_POCKET_R)
        extrude(amount=-(BIN_RIM_Z - CAM_FLOOR_Z), mode=Mode.SUBTRACT)
        # ... plus a deeper SQUARE lens relief box at the top-front, -X (card) end
        with BuildSketch(Plane.XY.offset(BIN_RIM_Z)):
            with Locations((LENS_RELIEF_CX, LENS_RELIEF_CY)):
                Rectangle(LENS_RELIEF_X_W, LENS_RELIEF_Y)
        extrude(amount=-(BIN_RIM_Z - LENS_Z_BOTTOM), mode=Mode.SUBTRACT)

        # card slots (full-size SD + microSD), each cut to its own rest depth
        for cx, xw, yw, floor in _card_slots():
            with BuildSketch(Plane.XY.offset(BIN_RIM_Z)):
                with Locations((cx, CENTER_Y)):
                    Rectangle(xw, yw)
            extrude(amount=-(BIN_RIM_Z - floor), mode=Mode.SUBTRACT)
    return block.part


def _to_trimesh(part):
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tmp:
        tmp_path = tmp.name
    export_stl(part, tmp_path)
    mesh = trimesh.load(tmp_path)
    Path(tmp_path).unlink(missing_ok=True)
    return mesh


def _build_merged():
    bin_mesh = trimesh.load(str(BIN_STL))
    block_mesh = _to_trimesh(_build_block())
    return trimesh.boolean.union([bin_mesh, block_mesh])


def generate():
    merged = _build_merged()
    MF3_OUT.parent.mkdir(parents=True, exist_ok=True)
    STL_OUT.parent.mkdir(parents=True, exist_ok=True)
    merged.export(str(STL_OUT))
    merged.export(str(MF3_OUT))
    return merged


if __name__ == "__main__":
    import warnings

    warnings.filterwarnings("ignore")
    m = generate()
    print("camera pocket X:", round(CAM_POCKET_X, 2), "(clr/side", round((CAM_POCKET_X - CAM_W) / 2, 2), ")")
    print("card slots (cx,xw,yw,floor):", [tuple(round(v, 1) for v in s) for s in _card_slots()])
    print("watertight:", m.is_watertight, " bodies:", len(m.split(only_watertight=False)))
    print("bbox size:", [round(v, 2) for v in m.extents])
    print("wrote:", STL_OUT.name, "+", MF3_OUT.name)
