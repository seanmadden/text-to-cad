"""Headboard reading-light bracket.

An inverted-U "saddle" that slides over the top edge of a 117 mm wide
headboard. A U-shaped handle stands up on top of the bridge, centered over the
board, so a clip light clamped (or hung) there loads straight down onto the
saddle instead of cantilevering off the front face -- this is what keeps the
bracket from tipping forward.

Coordinate system
    X : band depth, along the top edge of the headboard (left-right)
    Y : across the headboard thickness, room-side to wall-side (front-back)
    Z : vertical; legs hang down toward Z = 0, bridge at the top

The U saddle cross-section is drawn in the Y-Z plane and extruded along X.
The top handle is also drawn in the Y-Z plane: its bar runs front-to-back
(across the board thickness) so there is room for a wide clip, and it is
extruded a narrow amount along X and centered over the board.
"""

from build123d import (
    BuildLine,
    BuildPart,
    BuildSketch,
    Plane,
    Polyline,
    Pos,
    extrude,
    make_face,
)

# --- Headboard fit -------------------------------------------------------
BOARD_WIDTH = 117.0          # measured headboard thickness
CLEARANCE = 3.0              # total slide-on clearance (1.5 mm per face)
INNER_GAP = BOARD_WIDTH + CLEARANCE   # 120 mm slot

# --- Saddle body ---------------------------------------------------------
WALL = 6.0                   # leg / wall thickness
BRIDGE = 6.0                 # thickness of the top spanning the headboard
LEG_DROP = 55.0              # how far the legs hang down each face
DEPTH = 40.0                 # band depth along the headboard edge (X)
MOUTH_CHAMFER = 3.0          # lead-in flare at the slot mouth

OUTER_WIDTH = INNER_GAP + 2 * WALL    # 132 mm
TOTAL_HEIGHT = LEG_DROP + BRIDGE      # 61 mm (top surface of the bridge)

# --- Top U-handle --------------------------------------------------------
# The bar runs front-to-back (Y) so a wide clip can slide over it.
CLIP_WIDTH = 75.0            # the reading-light clip this must accept
CLIP_SLACK = 5.0            # extra clear gap so the clip seats easily
HANDLE_POST = 6.0            # post / crossbar thickness
HANDLE_OPENING = CLIP_WIDTH + CLIP_SLACK   # 80 mm clear gap between posts (Y)
HANDLE_CLEAR = 29.0          # clear height under the crossbar (Z)
HANDLE_WIDTH = 18.0          # handle thickness along the headboard edge (X)
HANDLE_OVERLAP = 6.0         # how far the posts root into the bridge

HANDLE_SPAN = HANDLE_OPENING + 2 * HANDLE_POST   # 92 mm outer span (Y)
HANDLE_TOP = TOTAL_HEIGHT + HANDLE_CLEAR + HANDLE_POST   # 96 mm overall height


def _u_profile_points():
    """Closed (y, z) outline of the downward-opening saddle, flared mouth."""
    w = OUTER_WIDTH
    inner_l = WALL
    inner_r = w - WALL
    bridge_z = TOTAL_HEIGHT - BRIDGE
    mc = MOUTH_CHAMFER
    return [
        (0.0, 0.0),                 # outer bottom-left
        (0.0, TOTAL_HEIGHT),        # outer top-left
        (w, TOTAL_HEIGHT),          # outer top-right
        (w, 0.0),                   # outer bottom-right
        (inner_r + mc, 0.0),        # right leg inner bottom (flared out)
        (inner_r, mc),              # right mouth chamfer top
        (inner_r, bridge_z),        # right, underside of bridge
        (inner_l, bridge_z),        # left, underside of bridge
        (inner_l, mc),              # left mouth chamfer top
        (mc, 0.0),                  # left leg inner bottom (flared out)
    ]


def _handle_profile_points():
    """Closed (y, z) outline of the top U-handle, spanning front-to-back."""
    center = OUTER_WIDTH / 2.0
    outer_f = center - HANDLE_SPAN / 2.0
    outer_b = center + HANDLE_SPAN / 2.0
    inner_f = outer_f + HANDLE_POST
    inner_b = outer_b - HANDLE_POST
    base = TOTAL_HEIGHT - HANDLE_OVERLAP          # root into the bridge
    crossbar_z = HANDLE_TOP - HANDLE_POST         # underside of the crossbar
    return [
        (outer_f, base),            # front post, outer bottom
        (outer_f, HANDLE_TOP),      # front post, outer top
        (outer_b, HANDLE_TOP),      # back post, outer top
        (outer_b, base),            # back post, outer bottom
        (inner_b, base),            # back post, inner bottom
        (inner_b, crossbar_z),      # back post, up to crossbar underside
        (inner_f, crossbar_z),      # crossbar underside, across
        (inner_f, base),            # front post, inner bottom
    ]


def _build():
    with BuildPart() as body:
        with BuildSketch(Plane.YZ):
            with BuildLine():
                Polyline(_u_profile_points(), close=True)
            make_face()
        extrude(amount=DEPTH)

    with BuildPart() as handle:
        with BuildSketch(Plane.YZ):
            with BuildLine():
                Polyline(_handle_profile_points(), close=True)
            make_face()
        # Extrude symmetrically about X = 0 so it can be centered on the band.
        extrude(amount=HANDLE_WIDTH / 2.0, both=True)

    # Slide the narrow handle to the middle of the band depth.
    handle_solid = Pos(X=DEPTH / 2.0) * handle.part
    return body.part + handle_solid


def gen_step():
    shape = _build()
    return {
        "shape": shape,
        "step_output": "headboard_light_bracket.step",
        "export_stl": True,
        "stl_output": "../STL/headboard_light_bracket.stl",
        "export_3mf": True,
        "3mf_output": "../3MF/headboard_light_bracket.3mf",
    }


if __name__ == "__main__":
    part = _build()
    bbox = part.bounding_box()
    print("bbox size:", bbox.size)
    print("volume mm^3:", round(part.volume, 1))
