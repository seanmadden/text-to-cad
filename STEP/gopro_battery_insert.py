"""GoPro battery insert built into the official Multibin bin (2-up).

Takes the official "1x1x1 CU - Bin - Multibin Insert" shell (imported as a mesh
from STL/multibin_insert_base.stl) and fuses an internal block into it that
holds TWO GoPro Enduro batteries standing upright. A raised internal floor lifts
the cells so their tops stand proud of the bin rim for easy grabbing -- no
finger scoops.

Why two, not three: the bin's interior corners are heavily rounded (~8 mm
radius), so the usable straight width can't fit three cells once the insert is
pulled inside the real rounded corners (a square insert would bulge out past
them and not seat). Two cells leave generous clearance and sturdy dividers.

The internal block is modeled cleanly in build123d -- crucially with its corners
rounded to clear the shell's ~8 mm interior corners (and the keyhole corner-
connection notches in the rim) so it lives entirely inside the shell -- then
tessellated and mesh-unioned (trimesh + manifold3d) with the official mesh.
Output is STL + 3MF (the native shell only exists as a mesh).

Input dependency (not a derived artifact): STL/multibin_insert_base.stl is the
official "1x1x1 CU - Bin - Multibin Insert" by MultiBuild (Thangs model
1126695). Like all CAD binaries in this repo it is kept locally, not committed;
drop that STL in place before regenerating.

Coordinate system (matches the imported bin)
    X : across the two slots (left-right)
    Y : front-to-back
    Z : up; bin sits on Z = 0, internal floor at ~4.2, rim at 42.6
"""

from pathlib import Path
import tempfile

import trimesh
from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Locations,
    Mode,
    Plane,
    Pos,
    RectangleRounded,
    export_stl,
    extrude,
)

_HERE = Path(__file__).resolve().parent
BIN_STL = _HERE.parent / "STL" / "multibin_insert_base.stl"
STL_OUT = _HERE.parent / "STL" / "gopro_battery_insert.stl"
MF3_OUT = _HERE.parent / "3MF" / "gopro_battery_insert.3mf"

# --- Battery (measured from an actual GoPro Enduro cell) -----------------
BATT_T = 12.41               # thickness (packs along X)
BATT_W = 33.45               # width     (spans Y)
BATT_H = 37.74               # body height (stands up Z); pull tab adds ~3 mm

# --- Official bin interface (measured from the imported mesh) -------------
BIN_RIM_Z = 42.6             # top of the bin walls
BIN_FLOOR_Z = 4.2            # top surface of the bin's recessed floor
BIN_INNER = 40.96            # interior clear width between the 1 mm walls
BIN_CORNER_R = 8.0           # interior corner radius -- insert must round to this

# --- Insert block ---------------------------------------------------------
N = 2                        # batteries held
POCKET_T = BATT_T + 1.8      # slot thickness along X (0.9 mm/side -- +1 mm looser per feedback)
POCKET_W = BATT_W + 1.6      # slot width along Y (0.8 mm/side)
DIVIDER = 3.0                # sturdy wall between the two slots
FLOOR_TOP_Z = 12.0           # raised floor: battery tops then clear the rim by ~7 mm
BLOCK_XY = 41.6             # footprint overlaps into the 1 mm walls so the block fuses
                            # flush along the flat sides (no perimeter gap).
BLOCK_CORNER_R = 10.0       # block corner fillet -- larger than the bin's 8 mm so the
                            # block pulls IN at the corners and never intrudes into the
                            # keyhole corner-connection notches in the rim.
BLOCK_BASE_Z = 3.5           # start inside the bin floor so the union fuses solidly


def _pocket_centers():
    pitch = POCKET_T + DIVIDER
    start = -pitch * (N - 1) / 2.0
    return [start + i * pitch for i in range(N)]


def _build_block():
    """Clean build123d solid: rounded-corner base with two upright slots."""
    with BuildPart() as block:
        with BuildSketch(Plane.XY.offset(BLOCK_BASE_Z)):
            RectangleRounded(BLOCK_XY, BLOCK_XY, BLOCK_CORNER_R)
        extrude(amount=BIN_RIM_Z - BLOCK_BASE_Z)
        with Locations(*[Pos(cx, 0, BIN_RIM_Z) for cx in _pocket_centers()]):
            Box(
                POCKET_T,
                POCKET_W,
                BIN_RIM_Z - FLOOR_TOP_Z,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
                mode=Mode.SUBTRACT,
            )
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
    print("pocket centers X:", [round(c, 2) for c in _pocket_centers()])
    print("watertight:", m.is_watertight)
    print("bbox size:", [round(v, 2) for v in m.extents])
    print("battery body top z:", round(FLOOR_TOP_Z + BATT_H, 2), "(rim", BIN_RIM_Z, ")")
    print("wrote:", STL_OUT.name, "+", MF3_OUT.name)
