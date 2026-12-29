# -*- coding: utf-8 -*-
"""
FreeCAD macro: 240 L LN2 storage dewar, similar to the Soviet ХБ-200 class
vessels, but with

  * a much LONGER NECK (less heat leak -> lower LN2 boil-off),
  * a CORRUGATED ("accordion") INNER NECK TUBE with smooth rounded convolutions
    made of alternating horizontal rings and vertical rings connected by smooth
    transition arcs (the outer vertical ring connects outer edges of horizontal
    rings, and the inner vertical ring connects inner edges of horizontal rings),
    giving the metal wall a longer conduction path without sharp corners,
  * a LONG BOTTLE-CORK-LIKE STOPPER (tapered plug + flat-topped head +
    bracket handle) with a SEALED VACUUM CAVITY inside the plug to cut the
    axial heat leak; the cavity's top and bottom heads are slightly rounded
    (dished) to reduce the stress from the outside atmospheric pressure,
    while the very top lid (the horizontal head disk) stays solid with a
    perfectly FLAT top - no vacuum in it; a hand-sized bent-tube bracket
    handle on the lid is used to pull the stopper out,
  * a DISHED (rounded) inner-vessel BOTTOM head like the other heads, so
    the bottom is not overloaded by a flat plate under LN2 pressure,
  * a separate FLAT FLOOR sheet resting on the dished bottom (on a small
    central support pad and at its welded rim) so boxes stand upright,
  * 4 long diagonal SUPPORT WIRES in the vacuum, each running from the
    bottom of the inner vessel's side wall up to the top of the outer
    jacket's side wall (the longest straight path between the shells),
  * HORIZONTAL SUPPORT WIRES at the top and at the bottom of the inner
    vessel, each pair skewed tangentially in opposite directions and
    attached to short rings welded to the inner vessel's top and bottom
    heads (the top set runs to the top of the jacket's side wall, the
    bottom set to the bottom of the jacket's side wall).

Usage
-----
  FreeCAD GUI : Macro -> Macros... -> select this file -> Execute
                (or open it in the FreeCAD editor and press "Execute macro")
  Console     : exec(open(r"path/to/dewar_xb200_long_neck.py").read())
  Headless    : FreeCADCmd dewar_xb200_long_neck.py

The Z axis is the vertical axis of the dewar, Z = 0 is the floor.
All dimensions are in millimetres.

Change the input parameters below, not the derived radii or joint heights.
VES_R_IN drives the overall width: the jacket and skirt follow it, and a
wider vessel is automatically shorter because the volume is fixed. The
shell openings, profile-matched joints, flange and cork follow the neck
bore and length automatically. RIB_ANGLE and RIB_AMPL set the corrugation's
cone angle and radial protrusion (both lengthen the heat path). CORK_LEN is
the requested maximum; the plug is shortened when necessary to keep its tip
clear of the vessel. Impossible parameter combinations raise ValueError
before document updates.

RIB_WALL is the true thickness perpendicular to each conical face, not a
radial offset. Its default follows VES_T; this is NOT a structural rating.
Sharp folds are a CAD idealization: a manufactured bellows needs bend radii,
material / weld specifications and load, pressure, buckling and fatigue checks.
Increasing wall thickness increases conduction; extra metal volume alone
does not reduce the steady-state heat leak. The stopper must remain vented.

Structure (bodies of revolution about Z, except the support wires)
-------------------------------------------------------------------
  Skirt        - support ring under the outer jacket
  Jacket       - outer shell (vacuum jacket) with dished heads
  InnerVessel  - inner LN2 vessel with dished heads on BOTH ends; the
                 cavity volume above the floor hits TARGET_VOLUME_L
  Floor        - flat internal floor sheet (with a central support pad)
                 standing on the dished bottom so boxes stand still
  SupportWires - 4 long diagonal rods in the vacuum, each from the BOTTOM
                 of the inner vessel's side wall up to the TOP of the
                 outer jacket's side wall, spanning the full vacuum height,
                 plus horizontal top and bottom sets attached to rings on
                 the inner vessel's heads
  NeckOuter    - outer neck tube + top flange with a profile-matched seat
  NeckCorrug   - corrugated (accordion) inner neck tube
  Cork         - long tapered stopper with a sealed vacuum cavity in the
                 plug (rounded cavity heads; flat solid top lid disk +
                 hand-sized bent-tube bracket handle)

The space between the jacket and the inner vessel / between the two neck
tubes is the vacuum (+ insulation) space.

Set SECTION_VIEW to choose the cut:
  False / None / ""  -> no cut
  True / "front"     -> remove the front half (y < 0), so the FreeCAD FRONT
                        view (camera at -Y) shows the internals
  "top"              -> make the top part invisible (remove everything
                        above SECTION_Z)
  "bottom"           -> make the bottom part invisible (remove everything
                        below SECTION_Z)
SECTION_Z is the Z coordinate of the horizontal cut for "top" / "bottom".
"""

import math

import FreeCAD as App
import Part

# ============================================================================
#                              PARAMETERS (mm)
# ============================================================================
TARGET_VOLUME_L = 240.0      # nominal LN2 capacity of the inner vessel

# ---- inner vessel (the WIDTH driver) ---------------------------------------
# VES_R_IN sets the overall width: the jacket and skirt follow it. A wider
# vessel is automatically shorter because the volume is fixed.
VES_R_IN = 360.0             # inner radius of the LN2 vessel  (D = 600)
VES_T = 2.0                  # wall thickness of the inner vessel
VES_HEAD_D = 100.0           # depth of the dished heads (inner side)

# ---- internal floor (flat sheet standing on the dished vessel bottom) -------
FLOOR_T = 3.0                # thickness of the flat internal floor sheet
FLOOR_PAD_R = 40.0           # radius of the central pad that carries the
# floor on the dished bottom head

# ---- outer jacket ----------------------------------------------------------
JAC_T = 2.5                  # jacket wall thickness
JAC_HEAD_D = 110.0           # depth of the dished heads (inner side)
RADIAL_GAP = 65.5            # vacuum gap, jacket cavity <-> vessel (side)
GAP_BOTTOM = 45.0            # vacuum gap between the BOTTOM HEAD APEXES
# of the jacket cavity and the vessel
GAP_TOP = 60.0               # vacuum gap, jacket cavity <-> vessel (top)

# ---- skirt / stand ---------------------------------------------------------
SKIRT_H = 45.0               # height of the jacket apex above the floor
SKIRT_INSET = 100.0          # skirt outer radius inset from the jacket radius
SKIRT_T = 6.0                # wall thickness of the skirt ring

# ---- support wires ----------------------------------------------------------
WIRE_R = 4.0                 # radius of the thin vessel support wires
WIRE_SKEW_DEG = 60           # tangential skew of the horizontal support wires
WIRE_BOTTOM_INNER_R = 80.0   # inner attachment radius of the bottom wire set

# ---- neck ------------------------------------------------------------------
NECK_LENGTH = 520.0          # from the top of the inner vessel to the flange
# (a real ХБ-200 has ~ 250-300 -> "longer neck")
NECK_BORE_R = 150.0          # smallest radius of the bore (D = 300)
NECK_GAP = 40.0              # vacuum gap between the corrugated tube and the
# outer neck tube (keeps the two neck walls apart)
NECK_OUT_T = 2.0             # wall of the outer neck tube
NECK_RING_H = 20.0           # how far the support rings protrude beyond the
# inner vessel's top ceiling / bottom head (kept short to save space)
FLANGE_OVERHANG = 13.0       # flange overhang beyond the outer tube wall
FLANGE_T = 8.0               # thickness of the top flange
NECK_JOINT_MARGIN = 2.0      # clearance above heads / construction-cut margin

# ---- corrugated (accordion) inner neck tube --------------------------------
RIB_AMPL = 65.0               # radial protrusion of the rings (longer heat path)
RIB_VERT_HEIGHT = 0.1         # height of vertical ring segments (mm)
RIB_TRANSITION_R = 10.0        # bend radius between horizontal and vertical rings (mm)
RIB_WALL = VES_T             # wall thickness; draft default follows vessel
RIB_ANGLE = 55.0             # legacy parameter, kept for backwards compatibility

# ---- cork / stopper --------------------------------------------------------
CORK_LEN = 330.0             # maximum plug length; shortened for a short neck
CORK_CLEARANCE = 0.5         # radial clearance to the narrowest neck bore
CORK_TAPER = 2.0             # radial reduction from the plug top to its tip
CORK_TIP_CLEARANCE = 5.0     # axial clearance above the vessel head
CORK_HEAD_H = 24.0           # height of the head (the flat top lid disk)
CORK_HANDLE_R = 10.0         # rod radius of the bent-tube handle (D = 20,
# comfortable grip for a gloved hand)
CORK_HANDLE_SPAN = 70.0      # half-distance between the handle legs
# (90 mm of straight bar to grip)
CORK_HANDLE_H = 50.0         # height of the handle bar above the flat lid
# (40 mm of clearance under the bar for a hand)
CORK_HANDLE_BEND_R = 25.0    # radius of the smooth 90-degree tube bends
CORK_LIFT = 0.0              # lift the cork out of the neck (0 = inserted)
CORK_WALL = 3.0              # wall thickness of the vacuum-insulated plug
CORK_ROUND_D = 30.0           # rounding (dishing) depth of the cork top and
# bottom and of the vacuum cavity heads

# ---- colors (RGB, each component 0..1) -------------------------------------
SKIRT_COLOR = (0.30, 0.30, 0.32)
JACKET_COLOR = (0.80, 0.82, 0.85)
VESSEL_COLOR = (0.55, 0.60, 0.70)
FLOOR_COLOR = (0.65, 0.45, 0.30)
NECK_OUTER_COLOR = (0.80, 0.82, 0.85)
NECK_CORRUG_COLOR = (0.90, 0.60, 0.25)
CORK_COLOR = (0.30, 0.55, 0.95)   # blue, representing glass
WIRE_COLOR = (0.90, 0.15, 0.15)   # red

# ---- section view ----------------------------------------------------------
# SECTION_VIEW selects the cut:
#   False / None / ""  -> no cut
#   True / "front"     -> remove the front half (y < 0), as before
#   "top"              -> make the top part invisible (remove above SECTION_Z)
#   "bottom"           -> make the bottom part invisible (remove below SECTION_Z)
SECTION_VIEW = "front"
#SECTION_Z = 750      # Z coordinate of the horizontal cut for "top"/"bottom"
SECTION_Z = 80

# ---- misc ------------------------------------------------------------------
EXPORT_STEP = ""             # e.g. r"C:\temp\dewar.step" ; "" = do not export

# ============================================================================
#                              HELPERS
# ============================================================================
VEC = App.Vector


def V(x, z):
    """Point in the XZ plane (the revolve profile plane)."""
    return VEC(x, 0.0, z)


def revolve_profile(wire):
    """Revolve a closed wire lying in the XZ plane around the Z axis."""
    face = Part.Face(wire)
    return face.revolve(VEC(0, 0, 0), VEC(0, 0, 1), 360)


def polygon_solid(pts):
    """Solid of revolution from a list of (r, z) points (closed polygon)."""
    pl = [V(r, z) for r, z in pts]
    pl.append(pl[0])
    return revolve_profile(Part.makePolygon(pl))


def arc_edge(p1, p2, p_center, clockwise):
    """Circular arc from p1 to p2 around p_center."""
    v1 = p1.sub(p_center)
    v2 = p2.sub(p_center)
    r = v1.Length
    a1 = math.atan2(v1.z, v1.x)
    a2 = math.atan2(v2.z, v2.x)
    if clockwise:
        if a2 > a1:
            a2 -= 2.0 * math.pi
    else:
        if a2 < a1:
            a2 += 2.0 * math.pi
    amid = 0.5 * (a1 + a2)
    pmid = VEC(p_center.x + r * math.cos(amid), 0.0, p_center.z + r * math.sin(amid))
    return Part.Arc(p1, pmid, p2).toShape()


def cap_arc(r, z0, d, up):
    """Spherical dished head: arc from (r, z0) to the axis apex."""
    s = 1.0 if up else -1.0
    big_r = (r * r + d * d) / (2.0 * d)
    cz = z0 + s * (d - big_r)
    phi = math.asin(r / big_r)
    mid = V(big_r * math.sin(phi / 2.0), cz + s * big_r * math.cos(phi / 2.0))
    return Part.Arc(V(r, z0), mid, V(0.0, z0 + s * d)).toShape()


def capsule(r, z0, z1, d0, d1):
    """Cylinder (r) between junction heights z0..z1 with dished heads
    of depth d0 (bottom) and d1 (top)."""
    e_bot = cap_arc(r, z0, d0, up=False)
    e_cyl = Part.makeLine(V(r, z0), V(r, z1))
    e_top = cap_arc(r, z1, d1, up=True)
    e_axis = Part.makeLine(V(0.0, z1 + d1), V(0.0, z0 - d0))
    wire = Part.Wire([e_bot, e_cyl, e_top, e_axis])
    return revolve_profile(wire)


def cap_height(r, d, rr):
    """Height of a dished head surface above its apex at radius rr
    (head defined by base radius r and depth d)."""
    big_r = (r * r + d * d) / (2.0 * d)
    return big_r - math.sqrt(big_r * big_r - rr * rr)


# Tiny axial hole radius. Revolving a profile that touches the Z axis
# creates degenerate apex faces, and some OCC versions then silently miss
# the intersection in booleans with such a tool. Trimming tools below are
# therefore revolved with a 0.001 mm axial hole instead (far below any
# manufacturing tolerance and invisible in the model).
EPS_R = 1.0e-3


def cap_arc_eps(r, z0, d, up):
    """Spherical dished head arc from (r, z0) ending at the tiny EPS_R
    axial radius instead of the axis itself (for boolean cut tools;
    see EPS_R)."""
    s = 1.0 if up else -1.0
    big_r = (r * r + d * d) / (2.0 * d)
    cz = z0 + s * (d - big_r)
    phi = math.asin(r / big_r)
    pe = math.asin(EPS_R / big_r)
    tm = 0.5 * (phi + pe)
    mid = V(big_r * math.sin(tm), cz + s * big_r * math.cos(tm))
    z_end = cz + s * math.sqrt(big_r * big_r - EPS_R * EPS_R)
    return Part.Arc(V(r, z0), mid, V(EPS_R, z_end)).toShape()


def dome_region(r, z0, d, skirt=50.0):
    """Region UNDER the top dished head surface (exact sphere) above
    z0 - skirt, revolved with a tiny EPS_R axial hole (see EPS_R)."""
    big_r = (r * r + d * d) / (2.0 * d)
    cz = z0 + d - big_r                       # sphere centre (below dome)
    t0 = math.asin(EPS_R / big_r)
    t1 = math.asin(r / big_r)
    tm = 0.5 * (t0 + t1)
    arc = Part.Arc(
        V(r, z0),
        V(big_r * math.sin(tm), cz + big_r * math.cos(tm)),
        V(EPS_R, cz + math.sqrt(big_r * big_r - EPS_R * EPS_R))).toShape()
    wire = Part.Wire([
        Part.makeLine(V(EPS_R, z0 - skirt),
                      V(EPS_R, cz + math.sqrt(big_r * big_r - EPS_R * EPS_R))),
        arc,
        Part.makeLine(V(r, z0), V(r, z0 - skirt)),
        Part.makeLine(V(r, z0 - skirt), V(EPS_R, z0 - skirt)),
    ])
    return revolve_profile(wire)


def cylinder(r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, VEC(0, 0, z0), VEC(0, 0, 1))


def cap_volume(r, d):
    return math.pi * d * (3.0 * r * r + d * d) / 6.0


def require(condition, message):
    """Reject incompatible dimensions before creating document objects."""
    if not condition:
        raise ValueError(message)


# Basic input checks also protect the spherical-cap formulae from invalid
# square roots and the revolve profiles from zero / negative dimensions.
for parameter in (
        "TARGET_VOLUME_L", "VES_R_IN", "VES_T", "VES_HEAD_D",
        "FLOOR_T", "FLOOR_PAD_R",
        "JAC_T", "JAC_HEAD_D", "RADIAL_GAP", "GAP_BOTTOM", "GAP_TOP",
        "SKIRT_H", "SKIRT_INSET", "SKIRT_T", "NECK_LENGTH", "NECK_BORE_R",
        "NECK_GAP", "NECK_OUT_T", "NECK_RING_H", "FLANGE_OVERHANG", "FLANGE_T",
        "NECK_JOINT_MARGIN", "RIB_AMPL", "RIB_VERT_HEIGHT", "RIB_TRANSITION_R",
        "RIB_ANGLE", "RIB_WALL", "CORK_LEN",
        "CORK_CLEARANCE", "CORK_TAPER", "CORK_TIP_CLEARANCE", "CORK_HEAD_H",
        "CORK_HANDLE_R", "CORK_HANDLE_SPAN", "CORK_HANDLE_H",
        "CORK_HANDLE_BEND_R", "WIRE_R", "WIRE_SKEW_DEG",
        "WIRE_BOTTOM_INNER_R", "CORK_WALL", "CORK_ROUND_D"):
    require(math.isfinite(globals()[parameter]) and globals()[parameter] > 0.0,
            "%s must be finite and greater than zero" % parameter)
require(math.isfinite(CORK_LIFT) and CORK_LIFT >= 0.0,
        "CORK_LIFT must be finite and non-negative")
require(0.0 < RIB_ANGLE < 90.0,
        "RIB_ANGLE must be between 0 and 90 degrees")
require(RIB_VERT_HEIGHT > 0.0,
        "RIB_VERT_HEIGHT must be greater than zero")
require(RIB_TRANSITION_R > 0.0,
        "RIB_TRANSITION_R must be greater than zero")
require(VES_HEAD_D <= VES_R_IN,
        "VES_HEAD_D must not exceed VES_R_IN")
require(FLOOR_PAD_R < VES_R_IN,
        "FLOOR_PAD_R must be smaller than VES_R_IN")
require(2.0 * WIRE_R < min(GAP_TOP, GAP_BOTTOM),
        "The support wires must be thinner than the head gaps")
require(CORK_HEAD_H > 10.0,
        "The cork head must be thick enough for its chamfer and the handle")
require(CORK_HANDLE_H > CORK_HANDLE_R,
        "CORK_HANDLE_H must exceed the handle rod radius")


# ============================================================================
#                              GEOMETRY
# ============================================================================
# ---- inner vessel dimensions: cylinder length for the required volume -----
# The usable volume is the cavity MINUS the floor solid (the flat sheet and
# its support pad): cylinder + both heads - floor. We want that to equal
# TARGET_VOLUME_L, so the floor volume is ADDED to the cavity budget.
v_target = TARGET_VOLUME_L * 1.0e6                                # mm^3
v_heads = 2.0 * cap_volume(VES_R_IN, VES_HEAD_D)              # both heads
floor_disk_vol = math.pi * VES_R_IN ** 2 * FLOOR_T             # floor sheet
pad_h = cap_height(VES_R_IN, VES_HEAD_D, FLOOR_PAD_R)
floor_pad_vol = (math.pi * FLOOR_PAD_R ** 2 * VES_HEAD_D
                 - cap_volume(FLOOR_PAD_R, pad_h))
ves_cyl_h = ((v_target - v_heads + floor_disk_vol + floor_pad_vol)
             / (math.pi * VES_R_IN ** 2))
require(ves_cyl_h > 0.0,
        "TARGET_VOLUME_L must exceed the volume of the heads minus the "
        "floor sheet and the floor support pad")

# ---- derived widths: jacket and skirt follow the vessel radius -------------
JAC_R_OUT = VES_R_IN + VES_T + RADIAL_GAP + JAC_T
SKIRT_R = JAC_R_OUT - SKIRT_INSET
require(JAC_HEAD_D <= JAC_R_OUT - JAC_T,
        "JAC_HEAD_D must not exceed the jacket cavity radius")
require(0.0 < SKIRT_T < SKIRT_R < JAC_R_OUT,
        "The skirt requires SKIRT_T < SKIRT_R < JAC_R_OUT")

# ---- vertical layout (Z) ---------------------------------------------------
z_jb = SKIRT_H                                  # jacket outer bottom apex
jac_d_out = JAC_HEAD_D + JAC_T                  # outer head depth
z_jac_cav_bot = z_jb + JAC_T                    # jacket cavity bottom apex

jac_r_in = JAC_R_OUT - JAC_T
ves_r_out = VES_R_IN + VES_T
ves_d_out = VES_HEAD_D + VES_T
# Dished vessel bottom: GAP_BOTTOM is the apex-to-apex clearance between
# the jacket cavity bottom head and the vessel outer bottom head. At the
# vessel's outer radius the (much shallower) jacket head leaves a larger
# clearance automatically.
z_vb = z_jac_cav_bot + GAP_BOTTOM               # vessel outer bottom apex
z_v0 = z_vb + ves_d_out                 # vessel cylinder bottom junction
z_v1 = z_v0 + ves_cyl_h                 # vessel cylinder top junction
z_va = z_v1 + ves_d_out                         # vessel outer top apex

z_ja = z_va + GAP_TOP                           # jacket cavity top apex
z_j0 = z_jb + jac_d_out                         # jacket cylinder bottom junction
z_j1 = z_ja - JAC_HEAD_D                        # jacket cylinder top junction
z_jat = z_ja + JAC_T                            # jacket outer top apex

z_nt = z_va + NECK_LENGTH                       # top of neck flange

# ---- rounded corrugated neck: fitted pitch and smooth profile -------------
# Start the construction profile at the head's cylinder junction, safely
# inside the vessel cavity. The curved cavity trims away all hidden rings;
# the finished bellows has smooth horizontal and vertical rings connected by
# transition fillets without sharp corners.
z_c0 = z_v1
z_c1 = z_nt
c_len = z_c1 - z_c0

# Effective transition radius clamped to avoid self-intersection on small amplitudes
rc_eff = min(RIB_TRANSITION_R, 0.45 * RIB_AMPL)
rc_eff = max(rc_eff, RIB_WALL * 0.55)

if "RIB_ANGLE" in globals() and RIB_ANGLE != 55.0:
    nom_period = max(2.0 * rc_eff + 1.0, 2.0 * RIB_AMPL / math.tan(math.radians(RIB_ANGLE)))
else:
    nom_period = 2.0 * RIB_VERT_HEIGHT + 4.0 * rc_eff
n_rib = max(1, int(round(c_len / nom_period)))
pitch = c_len / n_rib

scale = pitch / nom_period
hv_fit = RIB_VERT_HEIGHT * scale
rc_fit = rc_eff * scale

rin_c = NECK_BORE_R + RIB_WALL / 2.0
rout_c = rin_c + RIB_AMPL
t = RIB_WALL

NECK_CORRUG_OUT_R = rout_c + t / 2.0
NECK_OUT_R_IN = NECK_CORRUG_OUT_R + NECK_GAP
NECK_OUT_R_OUT = NECK_OUT_R_IN + NECK_OUT_T
FLANGE_R = NECK_OUT_R_OUT + FLANGE_OVERHANG
CORK_R_TOP = NECK_BORE_R - CORK_CLEARANCE
CORK_R_BOT = CORK_R_TOP - CORK_TAPER
CORK_HEAD_R = FLANGE_R + 2.0
require(NECK_CORRUG_OUT_R < VES_R_IN,
        "The corrugated neck opening must be smaller than VES_R_IN")
require(NECK_OUT_R_IN - VES_T > NECK_CORRUG_OUT_R,
        "NECK_GAP leaves no vacuum gap between the corrugation "
        "and its smooth collar")
require(NECK_OUT_R_OUT < jac_r_in,
        "The outer neck opening must be smaller than the jacket cavity radius")
require(CORK_R_BOT > 2.0,
        "The neck bore is too small for the cork clearance, taper and tip")
require(CORK_HEAD_R - 5.0 > CORK_HANDLE_SPAN + CORK_HANDLE_R,
        "The cork handle legs must fit on the head disk inside its chamfer")

# ---- derived outer tube / flange heights and stopper fit ------------------
z_start = (z_ja - cap_height(jac_r_in, JAC_HEAD_D, NECK_OUT_R_OUT)
           - NECK_JOINT_MARGIN)
z_fl = z_nt - FLANGE_T
require(z_fl > z_jat - cap_height(JAC_R_OUT, jac_d_out, NECK_CORRUG_OUT_R)
        + NECK_JOINT_MARGIN,
        "NECK_LENGTH is too short to keep the flange above the jacket head")
require(z_fl > z_start,
        "NECK_LENGTH is too short for the outer tube and flange")
z_cork_limit = (z_va - cap_height(ves_r_out, ves_d_out, NECK_BORE_R)
                + NECK_JOINT_MARGIN + CORK_TIP_CLEARANCE)
cork_len = min(CORK_LEN, z_nt - z_cork_limit)
require(cork_len > 0.0,
        "CORK_TIP_CLEARANCE leaves no room for the cork in this neck")

# ---- inner vessel (shell) --------------------------------------------------
ves_outer = capsule(ves_r_out, z_v0, z_v1, ves_d_out, ves_d_out)
ves_cavity = capsule(VES_R_IN, z_v0, z_v1, VES_HEAD_D, VES_HEAD_D)
ves_shell = ves_outer.cut(ves_cavity)
# The opening is cut below using the ACTUAL corrugated envelope, not a
# constant-radius cylinder that would leave gaps beside the sloping rings.

# ---- support rings on the inner vessel (for the horizontal support wires) ---
# Top ring: a short ring welded to the inner vessel's top head around the neck,
# protruding above the head so the top horizontal support wires can attach to
# it. Its radius matches the outer neck tube's inner radius (the smooth collar
# radius in the reference design).
r_collar = NECK_OUT_R_IN
z_inner_ceiling = (z_v1 + VES_HEAD_D
                   - cap_height(VES_R_IN, VES_HEAD_D, r_collar))
z_collar_top = z_va - cap_height(ves_r_out, ves_d_out, r_collar)
z_ring_top = z_inner_ceiling + NECK_RING_H
ring = polygon_solid([
    (r_collar - VES_T, z_collar_top - 2.0),
    (r_collar + 0.5, z_collar_top - 2.0),
    (r_collar + 0.5, z_ring_top),
    (r_collar - VES_T, z_ring_top)])
ves_shell = ves_shell.fuse(ring).removeSplitter()
# Bottom ring: protrudes downward from the inner vessel's bottom head so the
# bottom horizontal support wires can attach to it.
r_bot_ring_in = WIRE_BOTTOM_INNER_R - VES_T
r_bot_ring_out = WIRE_BOTTOM_INNER_R + 0.5
z_inner_bot = z_vb + cap_height(ves_r_out, ves_d_out, WIRE_BOTTOM_INNER_R)
z_bot_ring_bot = z_inner_bot - NECK_RING_H
z_bot_ring_top = z_inner_bot + 1.0
bot_ring = polygon_solid([
    (r_bot_ring_in, z_bot_ring_bot),
    (r_bot_ring_out, z_bot_ring_bot),
    (r_bot_ring_out, z_bot_ring_top),
    (r_bot_ring_in, z_bot_ring_top)])
ves_shell = ves_shell.fuse(bot_ring).removeSplitter()

# ---- outer jacket (shell) --------------------------------------------------
jac_outer = capsule(JAC_R_OUT, z_j0, z_j1, jac_d_out, jac_d_out)
jac_cavity = capsule(jac_r_in, z_j0, z_j1, JAC_HEAD_D, JAC_HEAD_D)
jac_shell = jac_outer.cut(jac_cavity)
# opening for the outer neck tube in the top head: hole at the tube OUTER
# radius, deep enough to fully open the curved head
jac_hole_bot = z_start
jac_shell = jac_shell.cut(cylinder(NECK_OUT_R_OUT, jac_hole_bot,
                                   z_jat + NECK_JOINT_MARGIN))

# ---- skirt -----------------------------------------------------------------
sk_ro = SKIRT_R
sk_ri = SKIRT_R - SKIRT_T
sk_top = z_jb + cap_height(JAC_R_OUT, jac_d_out, sk_ri) + 1.5
skirt = polygon_solid([(sk_ri, 0.0), (sk_ro, 0.0), (sk_ro, sk_top), (sk_ri, sk_top)])

# ---- support wires (vessel <-> jacket, inside the vacuum) -------------------
# 4 long diagonal rods, each from the BOTTOM of the inner vessel's side wall
# (the bottom head / cylinder junction) up to the TOP of the outer jacket's
# side wall (the top head / cylinder junction). They span the full height of
# the vacuum gap, maximising the conduction path. Each rod is run THROUGH
# both shell walls (its axis ends sit mid-wall), and every protruding round
# cap is trimmed FLUSH with the inner and outer shell surfaces, so the rods
# look welded into the walls and no flat cylinder end is ever exposed (the
# rods are fatter than the walls, so a cap can never hide inside a wall -
# it must be cut flush by the surface it crosses).
WIRE_COUNT = 4


def end_zone(cx, cy, z0, z1, hw=6.0):
    """Small box around a rod end point: limits a flush trim to that end
    only, so the middle of the rod in the vacuum is never touched."""
    return Part.makeBox(2.0 * hw, 2.0 * hw, z1 - z0,
                        VEC(cx - hw, cy - hw, z0))


trim_r = JAC_R_OUT + 5.0
# region below the vessel outer surface (lower rod caps)
trim_lo = Part.makeBox(2.0 * trim_r, 2.0 * trim_r, z_v0 + 10.0,
                       VEC(-trim_r, -trim_r, -10.0)).cut(ves_outer)
# region OUTSIDE the jacket outer envelope: the rods graze tangentially, so
# their outer edges protrude through the jacket surface over the last ~15 mm
# of their run - trim all of that flush with the jacket outer surface
trim_out = Part.makeBox(2.0 * trim_r, 2.0 * trim_r,
                        (z_nt + 50.0) - (z_v0 - 10.0),
                        VEC(-trim_r, -trim_r, z_v0 - 10.0)).cut(jac_outer)
wires = []
for k in range(WIRE_COUNT):
    # Wires at 0 / 90 / 180 / 270 deg: in the SECTION_VIEW front cut (plane
    # y = 0, front half removed) the opposite wires at 0 deg and 180 deg
    # lie ON the cut plane, are sliced in half and stay visible on the
    # right and on the left; the back wire (90 deg) remains whole and the
    # front one (270 deg) is removed with the front half.
    phi = math.radians(90.0 * k)
    c, s = math.cos(phi), math.sin(phi)
    p0 = VEC((ves_r_out - 0.5 * VES_T) * c,
             (ves_r_out - 0.5 * VES_T) * s, z_v0)   # mid-wall start
    p1 = VEC((jac_r_in + 0.5 * JAC_T) * c,
             (jac_r_in + 0.5 * JAC_T) * s, z_j1)    # mid-wall end
    axis = p1.sub(p0)
    rod = Part.makeCylinder(WIRE_R, axis.Length, p0, axis.normalize())
    # flush-trim everything that must not be seen:
    # - the rod's inner sliver along the vessel cavity (the rod is fatter
    #   than the wall, so it grazes the cavity over ~40 mm of its run)
    # - the cap below the vessel outer head surface
    # - the sliver outside the jacket outer envelope (grazing exit)
    # - the end cap sliver in the jacket vacuum-side cavity (zone-limited,
    #   so the rod's middle in the gap is never touched)
    rod = rod.cut(ves_cavity)
    rod = rod.cut(trim_lo)
    # remove the sliver outside the jacket outer envelope (grazing exit)
    rod = rod.cut(trim_out)
    rod = rod.cut(jac_cavity.common(
        end_zone(jac_r_in * c, jac_r_in * s, z_j1 - 5.0, z_j1 + 5.0)))
    wires.append(rod.removeSplitter())

# ---- additional horizontal support wires (top and bottom sets) --------------
# Top set: from the very top of the jacket's outer side wall to the top ring
# on the inner vessel's top head. Bottom set: from the very bottom of the
# jacket's outer side wall to the bottom ring that hangs below the inner
# vessel's bottom head. Each wire is skewed tangentially to maximise its
# length. For each outer attachment point there are TWO wires, skewed in
# opposite directions, so the pair shares the outer point but has two
# different inner points. This keeps the soft ropes from unwinding/straightening.
for k in range(WIRE_COUNT):
    phi = math.radians(90.0 * k)
    c, s = math.cos(phi), math.sin(phi)
    for skew in (WIRE_SKEW_DEG, -WIRE_SKEW_DEG):
        phi_in = phi + math.radians(skew)
        ci, si = math.cos(phi_in), math.sin(phi_in)

        # Top set: from the very top of the jacket's outer side wall to the
        # top ring on the inner vessel's top head.
        p0 = VEC((JAC_R_OUT - 0.5 * JAC_T) * c,
                 (JAC_R_OUT - 0.5 * JAC_T) * s, z_j1)
        p1 = VEC((r_collar - 0.5 * VES_T) * ci,
                 (r_collar - 0.5 * VES_T) * si, z_ring_top - WIRE_R)
        axis = p1.sub(p0)
        rod = Part.makeCylinder(WIRE_R, axis.Length, p0, axis.normalize())
        rod = rod.cut(ves_cavity)
        rod = rod.cut(trim_lo)
        rod = rod.cut(trim_out)
        rod = rod.cut(jac_cavity.common(
            end_zone(jac_r_in * c, jac_r_in * s, z_j1 - 5.0, z_j1 + 5.0)))
        wires.append(rod.removeSplitter())

        # Bottom set: from the very bottom of the jacket's outer side wall to
        # the bottom ring that hangs below the inner vessel's bottom head.
        p0 = VEC((JAC_R_OUT - 0.5 * JAC_T) * c,
                 (JAC_R_OUT - 0.5 * JAC_T) * s, z_j0)
        p1 = VEC(WIRE_BOTTOM_INNER_R * ci, WIRE_BOTTOM_INNER_R * si,
                 z_bot_ring_bot + WIRE_R)
        axis = p1.sub(p0)
        rod = Part.makeCylinder(WIRE_R, axis.Length, p0, axis.normalize())
        # The bottom wire lives in the vacuum gap below the vessel's bottom
        # head. Do not cut it with ves_cavity (it would split the wire into
        # two solids) and do not trim it with trim_lo.
        rod = rod.cut(trim_out)
        rod = rod.cut(jac_cavity.common(
            end_zone(jac_r_in * c, jac_r_in * s, z_j0 - 5.0, z_j0 + 5.0)))
        wires.append(rod.removeSplitter())

# ---- internal floor (flat sheet standing on the dished bottom) --------------
# A flat disk the full cavity radius, welded to the vessel wall at the
# bottom head / cylinder junction, plus a central support pad following
# the exact spherical bottom head (analytic revolve, no booleans): together
# they carry the floor on the dished bottom so boxes stand still.
z_floor_bot = z_v0                              # head / cylinder junction
z_floor_top = z_floor_bot + FLOOR_T
floor_disk = cylinder(VES_R_IN, z_floor_bot, z_floor_top)
big_b = (VES_R_IN ** 2 + VES_HEAD_D ** 2) / (2.0 * VES_HEAD_D)
cz_b = z_v0 - VES_HEAD_D + big_b                # bottom head sphere centre
t0 = math.asin(EPS_R / big_b)
t1 = math.asin(FLOOR_PAD_R / big_b)
tm = 0.5 * (t0 + t1)
pad_arc = Part.Arc(
    V(EPS_R, cz_b - math.sqrt(big_b * big_b - EPS_R * EPS_R)),
    V(big_b * math.sin(tm), cz_b - big_b * math.cos(tm)),
    V(FLOOR_PAD_R, cz_b - math.sqrt(big_b * big_b - FLOOR_PAD_R ** 2))
).toShape()
floor_pad = revolve_profile(Part.Wire([
    Part.makeLine(V(EPS_R, z_floor_bot),
                  V(EPS_R, cz_b - math.sqrt(big_b * big_b - EPS_R * EPS_R))),
    pad_arc,
    Part.makeLine(V(FLOOR_PAD_R, cz_b - math.sqrt(big_b * big_b
                                                  - FLOOR_PAD_R ** 2)),
                  V(FLOOR_PAD_R, z_floor_bot)),
    Part.makeLine(V(FLOOR_PAD_R, z_floor_bot), V(EPS_R, z_floor_bot)),
]))
floor_part = floor_disk.fuse(floor_pad).removeSplitter()

# ---- corrugated ("accordion") inner neck tube ------------------------------
# Smooth profile of alternating horizontal and vertical rings with rounded
# corner fillets (lines + arcs revolved around Z).
inner_edges = []
outer_edges = []
inner_pts = [(rout_c - t / 2.0, z_c0)]

for i in range(n_rib):
    z0 = z_c0 + i * pitch

    # 1. Outer vertical
    p_in_start = V(rout_c - t / 2.0, z0)
    p_in_end = V(rout_c - t / 2.0, z0 + hv_fit)
    p_out_start = V(rout_c + t / 2.0, z0)
    p_out_end = V(rout_c + t / 2.0, z0 + hv_fit)
    inner_edges.append(Part.makeLine(p_in_start, p_in_end))
    outer_edges.append(Part.makeLine(p_out_start, p_out_end))
    inner_pts.append((rout_c - t / 2.0, z0 + hv_fit))

    # 2. Corner 1: turns UP to LEFT (counterclockwise)
    c1 = V(rout_c - rc_fit, z0 + hv_fit)
    r_in_1 = rc_fit - t / 2.0
    r_out_1 = rc_fit + t / 2.0
    p_in_c1 = V(c1.x, c1.z + r_in_1)
    p_out_c1 = V(c1.x, c1.z + r_out_1)
    inner_edges.append(arc_edge(p_in_end, p_in_c1, c1, clockwise=False))
    outer_edges.append(arc_edge(p_out_end, p_out_c1, c1, clockwise=False))
    inner_pts.append((c1.x, c1.z + r_in_1))

    # 3. Horizontal inward
    p_in_h1 = V(rin_c + rc_fit, z0 + hv_fit + rc_fit - t / 2.0)
    p_out_h1 = V(rin_c + rc_fit, z0 + hv_fit + rc_fit + t / 2.0)
    inner_edges.append(Part.makeLine(p_in_c1, p_in_h1))
    outer_edges.append(Part.makeLine(p_out_c1, p_out_h1))
    inner_pts.append((rin_c + rc_fit, z0 + hv_fit + rc_fit - t / 2.0))

    # 4. Corner 2: turns LEFT to UP (clockwise)
    c2 = V(rin_c + rc_fit, z0 + hv_fit + 2.0 * rc_fit)
    r_in_2 = rc_fit + t / 2.0
    r_out_2 = rc_fit - t / 2.0
    p_in_c2 = V(rin_c - t / 2.0, c2.z)
    p_out_c2 = V(rin_c + t / 2.0, c2.z)
    inner_edges.append(arc_edge(p_in_h1, p_in_c2, c2, clockwise=True))
    outer_edges.append(arc_edge(p_out_h1, p_out_c2, c2, clockwise=True))
    inner_pts.append((rin_c - t / 2.0, c2.z))

    # 5. Inner vertical
    p_in_v2 = V(rin_c - t / 2.0, c2.z + hv_fit)
    p_out_v2 = V(rin_c + t / 2.0, c2.z + hv_fit)
    inner_edges.append(Part.makeLine(p_in_c2, p_in_v2))
    outer_edges.append(Part.makeLine(p_out_c2, p_out_v2))
    inner_pts.append((rin_c - t / 2.0, c2.z + hv_fit))

    # 6. Corner 3: turns UP to RIGHT (clockwise)
    c3 = V(rin_c + rc_fit, c2.z + hv_fit)
    r_in_3 = rc_fit + t / 2.0
    r_out_3 = rc_fit - t / 2.0
    p_in_c3 = V(c3.x, c3.z + r_in_3)
    p_out_c3 = V(c3.x, c3.z + r_out_3)
    inner_edges.append(arc_edge(p_in_v2, p_in_c3, c3, clockwise=True))
    outer_edges.append(arc_edge(p_out_v2, p_out_c3, c3, clockwise=True))
    inner_pts.append((c3.x, c3.z + r_in_3))

    # 7. Horizontal outward
    p_in_h2 = V(rout_c - rc_fit, c3.z + rc_fit + t / 2.0)
    p_out_h2 = V(rout_c - rc_fit, c3.z + rc_fit - t / 2.0)
    inner_edges.append(Part.makeLine(p_in_c3, p_in_h2))
    outer_edges.append(Part.makeLine(p_out_c3, p_out_h2))
    inner_pts.append((rout_c - rc_fit, c3.z + rc_fit + t / 2.0))

    # 8. Corner 4: turns RIGHT to UP (counterclockwise)
    c4 = V(rout_c - rc_fit, z0 + 2.0 * hv_fit + 4.0 * rc_fit)
    r_in_4 = rc_fit - t / 2.0
    r_out_4 = rc_fit + t / 2.0
    p_in_c4 = V(rout_c - t / 2.0, c4.z)
    p_out_c4 = V(rout_c + t / 2.0, c4.z)
    inner_edges.append(arc_edge(p_in_h2, p_in_c4, c4, clockwise=False))
    outer_edges.append(arc_edge(p_out_h2, p_out_c4, c4, clockwise=False))
    inner_pts.append((rout_c - t / 2.0, c4.z))

top_edge = Part.makeLine(inner_edges[-1].Vertexes[1].Point, outer_edges[-1].Vertexes[1].Point)
bot_edge = Part.makeLine(outer_edges[0].Vertexes[0].Point, inner_edges[0].Vertexes[0].Point)
rev_outer = [e.reversed() for e in reversed(outer_edges)]
corrug_wire = Part.Wire(inner_edges + [top_edge] + rev_outer + [bot_edge])
neck_corrug = revolve_profile(corrug_wire)

# Trim lower portion flush to curved inner head
neck_corrug = neck_corrug.cut(
    dome_region(VES_R_IN, z_v1, VES_HEAD_D)).removeSplitter()

# Envelope solid to cut matching seats in vessel head and flange
env_top = Part.makeLine(outer_edges[-1].Vertexes[1].Point, V(0.0, z_c1))
env_axis = Part.makeLine(V(0.0, z_c1), V(0.0, z_c0))
env_bot = Part.makeLine(V(0.0, z_c0), outer_edges[0].Vertexes[0].Point)
env_wire = Part.Wire(outer_edges + [env_top, env_axis, env_bot])
neck_envelope = revolve_profile(env_wire)
ves_shell = ves_shell.cut(neck_envelope).removeSplitter()
n_rib_visible = sum(1 for i in range(n_rib)
                    if z_c0 + (i + 1) * pitch > neck_corrug.BoundBox.ZMin)

# ---- outer neck tube + flange (NO straight inner mouth sleeve) -------------
r_o_in = NECK_OUT_R_IN
r_o_out = NECK_OUT_R_OUT
# Start with a full flange disk; the shared envelope cuts its bore to match
# the angled bellows all the way through the flange thickness to the mouth.
neck_outer = polygon_solid([
    (r_o_in, z_start),
    (r_o_out, z_start),
    (r_o_out, z_fl),
    (FLANGE_R, z_fl),
    (FLANGE_R, z_nt),
    (0.0, z_nt),
    (0.0, z_fl),
    (r_o_in, z_fl),
])
neck_outer = neck_outer.cut(neck_envelope).cut(jac_cavity).removeSplitter()

# ---- cork (long tapered stopper with a sealed vacuum cavity) ---------------
# The plug is a hollow shell: a SEALED VACUUM CAVITY inside the tapered plug
# interrupts the axial heat leak down the neck. The cavity's top and bottom
# heads and the outer tip are slightly rounded (dished), so the outside
# atmospheric pressure produces membrane rather than bending stress in the
# walls. The very top lid - the horizontal head disk - contains NO vacuum:
# the cavity ceiling stops CORK_WALL below the plug top, so everything
# at/above zc stays solid, and its top face is ALWAYS FLAT (no knob). A
# hand-sized bent-tube bracket handle on the flat lid is used to grip and
# pull the stopper out of the neck.
zc = z_nt + CORK_LIFT
z_tip = zc - cork_len                        # outer bottom apex
z_lid = zc + CORK_HEAD_H                     # FLAT top of the lid disk
require(cork_len > 2.0 * (CORK_WALL + CORK_ROUND_D),
        "The cork is too short for its vacuum cavity, wall and roundings")
require(CORK_R_TOP - CORK_WALL > 0.0,
        "The cork plug wall must be thinner than the plug radius")
cork = revolve_profile(Part.Wire([
    cap_arc(CORK_R_BOT, z_tip + CORK_ROUND_D, CORK_ROUND_D, up=False),
    # slightly rounded (dished) bottom tip
    Part.makeLine(V(0.0, z_tip), V(0.0, z_lid)),
    Part.makeLine(V(0.0, z_lid), V(CORK_HEAD_R - 5.0, z_lid)),   # flat top
    Part.makeLine(V(CORK_HEAD_R - 5.0, z_lid),
                  V(CORK_HEAD_R, zc + CORK_HEAD_H - 5.0)),       # rim chamfer
    Part.makeLine(V(CORK_HEAD_R, zc + CORK_HEAD_H - 5.0),
                  V(CORK_HEAD_R, zc)),
    Part.makeLine(V(CORK_HEAD_R, zc), V(CORK_R_TOP, zc)),
    Part.makeLine(V(CORK_R_TOP, zc),                  # taper
                  V(CORK_R_BOT, z_tip + CORK_ROUND_D)),
]))
# sealed vacuum cavity inside the plug (boolean tool -> EPS_R axial hole)
r_cav_bot = CORK_R_BOT - CORK_WALL
r_cav_top = CORK_R_TOP - CORK_WALL
cork_cavity = revolve_profile(Part.Wire([
    cap_arc_eps(r_cav_bot, z_tip + CORK_WALL + CORK_ROUND_D,
                CORK_ROUND_D, up=False),              # rounded cavity floor
    Part.makeLine(V(EPS_R, z_tip + CORK_WALL),
                  V(EPS_R, zc - CORK_WALL)),
    cap_arc_eps(r_cav_top, zc - CORK_WALL - CORK_ROUND_D,
                CORK_ROUND_D, up=True),               # rounded cavity ceiling
    Part.makeLine(V(r_cav_top, zc - CORK_WALL - CORK_ROUND_D),
                  V(r_cav_bot, z_tip + CORK_WALL + CORK_ROUND_D)),
]))
cork = cork.cut(cork_cavity).removeSplitter()
# Bent-tube bracket handle: ONE continuous pipe swept along a path of two
# legs, two smooth 90-degree bends and a cross bar, so the corners look
# like a real bent tube instead of stacked cylinders. The leg bottoms are
# embedded CORK_HEAD_H / 3 into the solid lid (far above the cavity
# ceiling); the bar sits CORK_HANDLE_H above the flat lid top.
h_pen = CORK_HEAD_H / 3.0
h_top = z_lid + CORK_HANDLE_H            # cross-bar axis height
bend = CORK_HANDLE_BEND_R
require(CORK_HANDLE_SPAN > bend + CORK_HANDLE_R,
        "The handle legs must be far enough apart for its bends")
require(CORK_HANDLE_H > bend + CORK_HANDLE_R,
        "The handle must stand high enough above the lid for its bends")
p_bot = z_lid - h_pen                    # embedded leg bottoms
handle_path = Part.Wire([
    Part.makeLine(VEC(-CORK_HANDLE_SPAN, 0.0, p_bot),
                  VEC(-CORK_HANDLE_SPAN, 0.0, h_top - bend)),
    arc_edge(VEC(-CORK_HANDLE_SPAN, 0.0, h_top - bend),
             VEC(-CORK_HANDLE_SPAN + bend, 0.0, h_top),
             VEC(-CORK_HANDLE_SPAN + bend, 0.0, h_top - bend), True),
    Part.makeLine(VEC(-CORK_HANDLE_SPAN + bend, 0.0, h_top),
                  VEC(CORK_HANDLE_SPAN - bend, 0.0, h_top)),
    arc_edge(VEC(CORK_HANDLE_SPAN - bend, 0.0, h_top),
             VEC(CORK_HANDLE_SPAN, 0.0, h_top - bend),
             VEC(CORK_HANDLE_SPAN - bend, 0.0, h_top - bend), True),
    Part.makeLine(VEC(CORK_HANDLE_SPAN, 0.0, h_top - bend),
                  VEC(CORK_HANDLE_SPAN, 0.0, p_bot)),
])
handle_profile = Part.Wire([Part.Circle(
    VEC(-CORK_HANDLE_SPAN, 0.0, p_bot), VEC(0.0, 0.0, 1),
    CORK_HANDLE_R).toShape()])
handle = handle_path.makePipeShell([handle_profile], True, False)
# The handle is built in the XZ plane (y = 0), which is exactly the
# SECTION_VIEW front-cut plane: in the Front view its WHOLE protrusion
# (span, bends and bar) stays visible, sliced in half lengthwise like
# the 0/180 deg support wires.
cork = cork.fuse(handle).removeSplitter()

# ============================================================================
#                              DOCUMENT
# ============================================================================
parts = [
    ("Skirt", skirt, SKIRT_COLOR),
    ("Jacket", jac_shell, JACKET_COLOR),
    ("InnerVessel", ves_shell, VESSEL_COLOR),
    ("Floor", floor_part, FLOOR_COLOR),
    ("NeckOuter", neck_outer, NECK_OUTER_COLOR),
    ("NeckCorrug", neck_corrug, NECK_CORRUG_COLOR),
    ("Cork", cork, CORK_COLOR),
]
parts += [("Wire%d" % (i + 1), w, WIRE_COLOR)
          for i, w in enumerate(wires)]

# Fail instead of displaying disconnected or intersecting geometry for an
# incompatible input combination. Keep the displayed parts separate; these
# fusions only verify that each intended joint forms one connected solid.
for name, shape, color in parts:
    require(shape.isValid() and len(shape.Solids) == 1,
            "%s is not a valid single solid; check the input dimensions" % name)
for label, first, second in (
        ("vessel / conical neck", ves_shell, neck_corrug),
        ("conical neck / mouth flange", neck_corrug, neck_outer),
        ("jacket / outer neck", jac_shell, neck_outer),
        ("skirt / jacket", skirt, jac_shell)):
    joint = first.fuse(second).removeSplitter()
    require(joint.isValid() and len(joint.Solids) == 1,
            "Disconnected joint: %s; check the input dimensions" % label)
for i, wire in enumerate(wires):
    for other in (jac_shell, ves_shell):
        joint = wire.fuse(other).removeSplitter()
        require(joint.isValid() and len(joint.Solids) == 1,
                "Disconnected joint: support wire %d; check the gaps" % i)
require(ves_outer.cut(jac_cavity).Volume < 1.0e-5,
        "The inner vessel does not fit inside the jacket cavity; increase the gaps")
require(neck_corrug.common(jac_shell).Volume < 1.0e-5,
        "The corrugated neck intersects the jacket; check the neck and head dimensions")

if SECTION_VIEW:
    # Size the cut from the actual model, including arbitrarily long necks.
    x_min = min(s.BoundBox.XMin for n, s, c in parts) - 1.0
    x_max = max(s.BoundBox.XMax for n, s, c in parts) + 1.0
    y_min = min(s.BoundBox.YMin for n, s, c in parts) - 1.0
    y_max = max(s.BoundBox.YMax for n, s, c in parts) + 1.0
    z_min = min(s.BoundBox.ZMin for n, s, c in parts) - 1.0
    z_max = max(s.BoundBox.ZMax for n, s, c in parts) + 1.0
    mode = SECTION_VIEW if isinstance(SECTION_VIEW, str) else "front"
    if mode == "front":
        # Cut along the plane y = 0: remove the FRONT half (y < 0) that would
        # otherwise block the FreeCAD Front view (camera at -Y looking towards
        # +Y), so the FRONT view directly shows the internals. The opposite
        # support wires at 0 and 180 deg and the cork handle lie on the cut
        # plane: they are sliced in half but stay fully visible (right/left
        # wires and the whole handle protrusion).
        # But extend the cut box slightly beyond the wires' ends to avoid
        # rendering artifacts from the wire caps that are now flush with the
        # jacket skin.
        half = 1.5 * max(x_max - x_min, y_max)
        # Extend the cut box vertically to ensure the wire ends are fully clipped
        # (they are flush with the jacket skin, so they may still appear if the
        # cut is too tight)
        z_range = z_max - z_min
        cutter = Part.makeBox(2.0 * half, half, z_range + 50.0,
                              VEC(-half, -half - 10.0, z_min - 25.0))
    elif mode == "top":
        # Make the TOP part invisible: remove everything above SECTION_Z, so
        # the bottom part of the dewar remains visible.
        margin = 10.0
        cutter = Part.makeBox(
            (x_max - x_min) + 2.0 * margin,
            (y_max - y_min) + 2.0 * margin,
            (z_max - SECTION_Z) + margin,
            VEC(x_min - margin, y_min - margin, SECTION_Z))
    elif mode == "bottom":
        # Make the BOTTOM part invisible: remove everything below SECTION_Z,
        # so the top part of the dewar remains visible.
        margin = 10.0
        cutter = Part.makeBox(
            (x_max - x_min) + 2.0 * margin,
            (y_max - y_min) + 2.0 * margin,
            (SECTION_Z - z_min) + margin,
            VEC(x_min - margin, y_min - margin, z_min - margin))
    else:
        raise ValueError(
            "SECTION_VIEW must be False, True, 'front', 'top' or 'bottom'")
    parts = [(n, s.cut(cutter), c) for n, s, c in parts]
    # Drop any part that lies entirely in the removed half.
    parts = [(n, s, c) for n, s, c in parts if s.Solids]

doc = App.listDocuments().get("Dewar") or App.newDocument("Dewar")
App.setActiveDocument(doc.Name)
# Remove objects from previous runs that are no longer part of the model.
for o in list(doc.Objects):
    if o.Name not in set(name for name, shape, color in parts):
        doc.removeObject(o.Name)
objs = []
for name, shape, color in parts:
    # Re-running after parameter edits updates the assembly rather than
    # leaving the previous geometry visible as a second set of parts.
    o = doc.getObject(name) or doc.addObject("Part::Feature", name)
    o.Shape = shape
    try:
        o.ViewObject.ShapeColor = color
    except Exception:
        pass            # headless mode - no view objects
    objs.append(o)
doc.recompute()

try:
    import FreeCADGui
    FreeCADGui.SendMsgToActiveView("ViewFit")
    FreeCADGui.activeDocument().activeView().viewIsometric()
except Exception:
    pass

if EXPORT_STEP:
    import Import
    Import.export(objs, EXPORT_STEP)

# ============================================================================
#                              REPORT
# ============================================================================
neck_bore_vol = math.pi * NECK_BORE_R ** 2 * (z_nt - (z_v1 + VES_HEAD_D)) / 1.0e6
App.Console.PrintMessage(
    "\n=== Dewar (ХБ-200 style, long neck, corrugated inner neck) ===\n"
    "Usable volume above floor : %.1f L (cavity %.1f L, + ~%.1f L in the neck)\n"
    "Vessel cylinder length    : %.0f mm\n"
    "Overall height (cork off) : %.0f mm\n"
    "Overall height with cork  : %.0f mm\n"
    "Jacket outer diameter     : %.0f mm\n"
    "Neck length (vessel->top) : %.0f mm\n"
    "Neck bore diameter        : %.0f mm (outer tube D = %.0f mm)\n"
    "Corrugated neck ribs      : %d visible (pitch %.1f mm, depth %.1f mm, vert %.1f mm, radius %.1f mm)\n"
    "Bellows wall thickness    : %.2f mm (NOT structurally rated)\n"
    "Cork plug length          : %.1f mm (requested maximum %.1f mm)\n"
    "Cork vacuum cavity        : wall %.1f mm, dished heads %.1f mm deep\n"
    "                            (flat solid top lid + bracket handle)\n"
    % ((ves_cavity.Volume - floor_part.Volume) / 1.0e6,
       ves_cavity.Volume / 1.0e6, neck_bore_vol, ves_cyl_h, z_nt,
       zc + CORK_HEAD_H + CORK_HANDLE_H + CORK_HANDLE_R,
       2 * JAC_R_OUT, NECK_LENGTH,
       2 * NECK_BORE_R, 2 * NECK_OUT_R_IN,
       n_rib_visible, pitch, RIB_AMPL,
       hv_fit, rc_fit,
       RIB_WALL, cork_len, CORK_LEN, CORK_WALL, CORK_ROUND_D)
)
