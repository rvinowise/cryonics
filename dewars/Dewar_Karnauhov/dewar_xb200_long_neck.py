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
    jacket's side wall (the longest straight path between the shells).
    The outer jacket's TOP SHOULDER is ROUNDED (dished) but raised all the
    way to the top of the neck, so the side wall is much taller and the
    wires are longer, which lowers their thermal conduction.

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
  Jacket       - outer shell (vacuum jacket) with ROUNDED heads; the top
                 head is raised to the top of the neck so the support
                 wires are longer and conduct less heat
  InnerVessel  - inner LN2 vessel with a dished bottom and a RAISED dished
                 top head that follows the jacket's top head GAP_TOP below
                 it, reclaiming the former vacuum pocket as vessel volume.
                 A central riser (well) and a smooth collar just outside
                 the corrugated neck carry that raised roof down to the
                 bottom of the corrugation. A low annular LN2 cup (floor +
                 lip) hangs at the neck level between the wide vessel wall
                 (wall B) and the cup lip (wall C), so LN2 sits right next
                 to the neck; its lip stops short of the roof, leaving a
                 gap that lets the cup communicate with the neck channel
  Floor        - flat internal floor sheet (with a central support pad)
                 standing on the dished bottom so boxes stand still
  SupportWires - 4 long diagonal rods in the vacuum, each from the BOTTOM
                 of the inner vessel's side wall up to the TOP of the
                 outer jacket's side wall, spanning the full vacuum height
  NeckCorrug   - corrugated (accordion) inner neck tube, still full length
  Cork         - long tapered stopper with a sealed vacuum cavity in the
                 plug (rounded cavity heads; flat solid top lid disk +
                 hand-sized bent-tube bracket handle)

The space between the jacket and the inner vessel / between the corrugated
neck and its smooth collar is the vacuum (+ insulation) space.

Set SECTION_VIEW = True to cut away the front (y<0) half, so the FreeCAD
FRONT view (camera at -Y) shows the internals: the section plane is y = 0.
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
VES_R_IN = 400.0             # inner radius of the LN2 vessel  (D = 800)
VES_T = 2.0                  # wall thickness of the inner vessel
VES_HEAD_D = 100.0           # depth of the dished heads (inner side)

# ---- internal floor (flat sheet standing on the dished vessel bottom) -------
FLOOR_T = 3.0                # thickness of the flat internal floor sheet
FLOOR_PAD_R = 40.0           # radius of the central pad that carries the
# floor on the dished bottom head

# ---- outer jacket ----------------------------------------------------------
JAC_T = 2.5                  # jacket wall thickness
JAC_HEAD_D = 110.0           # depth of the BOTTOM dished head (inner side)
JAC_TOP_HEAD_D = 150.0       # depth of the TOP shoulder head (inner side).
# A deeper top head makes the shoulder steeper, which lowers the bending
# strain from the external atmospheric pressure. It also lowers the top of
# the side wall (and therefore shortens the support wires), so it is a
# deliberate trade-off between vacuum strength and wire length.
RADIAL_GAP = 55.0            # vacuum gap, jacket cavity <-> vessel (side)
GAP_BOTTOM = 45.0            # vacuum gap between the BOTTOM HEAD APEXES
# of the jacket cavity and the vessel
GAP_TOP = 60.0               # vacuum gap, jacket cavity <-> vessel (top)

# ---- skirt / stand ---------------------------------------------------------
SKIRT_H = 45.0               # height of the jacket apex above the floor
SKIRT_INSET = 100.0          # skirt outer radius inset from the jacket radius
SKIRT_T = 6.0                # wall thickness of the skirt ring

# ---- support wires ----------------------------------------------------------
WIRE_R = 4.0                 # radius of the thin vessel support wires
WIRE_SKEW_DEG = 60         # tangential skew of the horizontal support wires
WIRE_BOTTOM_INNER_R = 80.0   # inner attachment radius of the bottom wire set

# ---- neck ------------------------------------------------------------------
NECK_LENGTH = 520.0          # from the top of the inner vessel to the flange
# (a real ХБ-200 has ~ 250-300 -> "longer neck")
NECK_BORE_R = 150.0          # smallest radius of the bore (D = 300)
NECK_GAP = 32.0              # vacuum gap between the corrugated neck and its
# smooth collar (keeps the two vertical neck walls apart)
NECK_OUT_T = 2.0             # wall of the outer neck tube
NECK_RING_H = 20.0           # how far the support rings protrude beyond the
# inner vessel's top ceiling / bottom head (kept short to save space)
FLANGE_OVERHANG = 13.0       # flange overhang beyond the outer tube wall
FLANGE_T = 8.0               # thickness of the top flange
NECK_JOINT_MARGIN = 2.0      # clearance above heads / construction-cut margin

# ---- neck-level LN2 cup inside the inner vessel ----------------------------
# A low annular receptacle hangs inside the vessel at the height of the bottom
# of the corrugated neck. Its inner wall is the smooth collar itself (the
# external straight wall of the neck), so the cup is as voluminous as possible.
# Its floor runs from the collar outward to the wide vessel wall (wall B) and
# is HORIZONTAL (the simpler single floor). The cup is open at the top to the
# vessel interior. Two rectangular tunnels cut through the cup floor on
# opposite sides of the neck, connecting the main vessel volume below to the
# cup above so LN2 and objects can pass between them.
NECK_CUP_SLANT = 0.0         # the cup floor is horizontal (no slant)
NECK_TUNNEL_W = 80.0         # circumferential width of the rectangular tunnels
NECK_TUNNEL_D = 40.0         # radial depth of the rectangular tunnels
NECK_TUNNEL_TOP_GAP = 80.0   # gap between the tunnel top and the inner ceiling
NECK_TUNNEL_WALL = 3.0       # wall thickness of the tunnel walls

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

# ---- LN2 charging pipe (a separate tool inserted through the neck) ----------
# The pipe is a bent tube: a funnel, a vertical drop, a horizontal run to the
# LN2-charging tunnel, a vertical rise through the tunnel, a short horizontal
# turn to the right, and a downward hook that directs the LN2 into the cup.
# All segment lengths are direct parameters. The pipe is shown in its inserted
# position: the bottom horizontal run sits just below the neck bottom and the
# hook reaches the tunnel top.
CHARGE_PIPE_R = 10.0          # radius of the charging pipe
CHARGE_FUNNEL_R = 60.0       # top radius of the funnel
CHARGE_FUNNEL_H = 80.0       # height of the funnel
CHARGE_DROP_LEN = 1000.0      # length of the first vertical segment (funnel to
# the bottom horizontal run)
CHARGE_SIDE_LEN = 259.0      # horizontal run from the axis to the tunnel
# (must be < the neck bore diameter and land inside the tunnel)
CHARGE_RISE_LEN = 485.7      # length of the vertical rise through the tunnel
CHARGE_RIGHT_LEN = 60.0      # horizontal turn to the right (must be < the
# tunnel width and > half of it so the hook clears the tunnel opening)
CHARGE_HOOK_LEN = 30.0       # downward hook length

# ---- misc ------------------------------------------------------------------
SECTION_VIEW = False          # cut away the FRONT (y<0) half so the Front
# view shows the internals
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


def capsule_flat_top(r, z0, z1, d0):
    """Cylinder (r) between junction heights z0..z1 with a dished bottom
    head of depth d0 and a FLAT horizontal top at z1 (no sloped shoulder).
    The flat top lets the support wires run all the way up to z1, which
    makes them longer and lowers their thermal conduction."""
    e_bot = cap_arc(r, z0, d0, up=False)
    e_axis = Part.makeLine(V(0.0, z0 - d0), V(0.0, z1))
    e_top = Part.makeLine(V(0.0, z1), V(r, z1))
    e_cyl = Part.makeLine(V(r, z1), V(r, z0))
    wire = Part.Wire([e_bot, e_axis, e_top, e_cyl])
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
        "NECK_GAP", "NECK_OUT_T", "NECK_RING_H",
        "FLANGE_OVERHANG", "FLANGE_T",
        "JAC_TOP_HEAD_D",
        "NECK_TUNNEL_W", "NECK_TUNNEL_D", "NECK_TUNNEL_TOP_GAP",
        "NECK_JOINT_MARGIN", "RIB_AMPL", "RIB_VERT_HEIGHT", "RIB_TRANSITION_R",
        "RIB_ANGLE", "RIB_WALL", "CORK_LEN",
        "CORK_CLEARANCE", "CORK_TAPER", "CORK_TIP_CLEARANCE", "CORK_HEAD_H",
        "CORK_HANDLE_R", "CORK_HANDLE_SPAN", "CORK_HANDLE_H",
        "CORK_HANDLE_BEND_R", "WIRE_R", "WIRE_SKEW_DEG",
        "WIRE_BOTTOM_INNER_R", "CORK_WALL", "CORK_ROUND_D",
        "CHARGE_PIPE_R", "CHARGE_FUNNEL_R", "CHARGE_FUNNEL_H",
        "CHARGE_DROP_LEN", "CHARGE_SIDE_LEN", "CHARGE_RISE_LEN",
        "CHARGE_RIGHT_LEN", "CHARGE_HOOK_LEN"):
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
require(JAC_TOP_HEAD_D <= JAC_R_OUT - JAC_T,
        "JAC_TOP_HEAD_D must not exceed the jacket cavity radius")
require(0.0 < SKIRT_T < SKIRT_R < JAC_R_OUT,
        "The skirt requires SKIRT_T < SKIRT_R < JAC_R_OUT")

# ---- vertical layout (Z) ---------------------------------------------------
z_jb = SKIRT_H                                  # jacket outer bottom apex
jac_d_out = JAC_HEAD_D + JAC_T                  # outer BOTTOM head depth
jac_top_d_out = JAC_TOP_HEAD_D + JAC_T          # outer TOP shoulder depth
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

# The corrugated neck keeps its full length: it runs from the original body
# junction all the way to the jacket's cavity apex.
z_corr_bot = z_v0 + ves_cyl_h                   # bottom of the corrugated neck
z_ja = z_corr_bot + ves_d_out + NECK_LENGTH     # jacket cavity top apex
z_nt = z_ja                                     # top of the neck / corrugation

# ---- raised inner-vessel top ------------------------------------------------
# The old dished roof sat NECK_LENGTH below the jacket's top head, leaving a
# large unused vacuum pocket. The inner vessel's top head is now raised so it
# follows the jacket's top head GAP_TOP below it, reclaiming that pocket as
# usable vessel volume. The neck is still long: a central riser (well) carries
# the corrugation down to the original body junction.
z_va = z_ja - GAP_TOP                           # vessel outer top apex (raised)
z_v1 = z_va - ves_d_out                         # vessel cylinder top junction

# The jacket's top shoulder is ROUNDED (dished) and raised to the top of the
# neck: its side wall reaches much higher, so the support wires are longer and
# conduct less heat.
z_j0 = z_jb + jac_d_out                         # jacket cylinder bottom junction
z_j1 = z_ja - JAC_TOP_HEAD_D                    # jacket cylinder top junction
z_jat = z_ja + JAC_T                            # jacket outer top apex

# ---- rounded corrugated neck: fitted pitch and smooth profile -------------
# Start the construction profile at the head's cylinder junction, safely
# inside the vessel cavity. The curved cavity trims away all hidden rings;
# the finished bellows has smooth horizontal and vertical rings connected by
# transition fillets without sharp corners.
z_c0 = z_corr_bot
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
CORK_R_TOP = NECK_BORE_R - CORK_CLEARANCE
CORK_R_BOT = CORK_R_TOP - CORK_TAPER
CORK_HEAD_R = NECK_CORRUG_OUT_R + 20.0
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
# There is no separate outer neck tube or flange any more: the inner
# corrugated neck passes directly through the raised top head.
z_start = z_j1
z_cork_limit = (z_corr_bot + NECK_JOINT_MARGIN + CORK_TIP_CLEARANCE)
cork_len = min(CORK_LEN, z_nt - z_cork_limit)
require(cork_len > 0.0,
        "CORK_TIP_CLEARANCE leaves no room for the cork in this neck")

# ---- inner vessel (shell) --------------------------------------------------
# Tall capsule whose top head is raised to just below the jacket's top head.
ves_outer = capsule(ves_r_out, z_v0, z_v1, ves_d_out, ves_d_out)
ves_cavity = capsule(VES_R_IN, z_v0, z_v1, VES_HEAD_D, VES_HEAD_D)
ves_shell = ves_outer.cut(ves_cavity)

# A central riser (well) through the raised top head reaches down to the
# bottom of the corrugated neck. The smooth collar wall just outside the
# corrugation joins that bottom to the raised roof; its interior is the
# vacuum gap around the neck.
r_collar = NECK_OUT_R_IN                              # smooth wall (vacuum side)
z_collar_top = z_va - cap_height(ves_r_out, ves_d_out, r_collar)
# The inner ceiling is the cavity's top head inner surface at the collar
# radius. The tunnel top is placed NECK_TUNNEL_TOP_GAP below it, so the gap
# between the tunnel's top opening and the inner ceiling is adjustable.
z_inner_ceiling = (z_v1 + VES_HEAD_D
                   - cap_height(VES_R_IN, VES_HEAD_D, r_collar))
z_tunnel_top = z_inner_ceiling - NECK_TUNNEL_TOP_GAP
NECK_TUNNEL_H = z_tunnel_top - z_corr_bot
require(NECK_TUNNEL_H > 0.0,
        "NECK_TUNNEL_TOP_GAP leaves no room for the tunnel below the ceiling")
# A ring at the top of the smooth collar protrudes above the inner vessel's
# sloping rounded ceiling. The top support wires attach to this ring, so they
# stay above the ceiling (and are not split by the cavity) while still being
# long. The ring protrudes NECK_RING_H above the inner ceiling and must stay
# below the jacket's top cavity head so it never shorts the vacuum.
z_jac_cav_collar = z_ja - cap_height(jac_r_in, JAC_TOP_HEAD_D, r_collar)
z_ring_top = z_inner_ceiling + NECK_RING_H
require(z_ring_top < z_jac_cav_collar,
        "NECK_RING_H makes the ring touch the jacket cavity")
riser_well = cylinder(r_collar, z_corr_bot, z_va + ves_d_out + 5.0)
ves_shell = ves_shell.cut(riser_well)
collar = polygon_solid([
    (r_collar - VES_T, z_corr_bot), (r_collar, z_corr_bot),
    (r_collar, z_collar_top), (r_collar - VES_T, z_collar_top)])
ves_shell = ves_shell.fuse(collar).removeSplitter()

# ---- neck-level LN2 cup (annular receptacle around the neck) ----------------
# The cup's inner wall IS the smooth collar (the external straight wall of the
# neck), so there is no separate lip and no wasted vacuum gap. The floor is a
# single HORIZONTAL ring from the corrugated neck's outer wall all the way out
# to the wide vessel wall. It seals the bottom of the smooth collar and forms
# the bottom of the LN2 cup. The cup is open at the top to the vessel interior.
# Two rectangular tunnels cut through the floor on opposite sides of the neck,
# connecting the main vessel volume below to the cup above.
z_cup_floor = z_corr_bot
cup_floor = polygon_solid([
    (NECK_CORRUG_OUT_R, z_cup_floor),
    (VES_R_IN + VES_T, z_cup_floor),
    (VES_R_IN + VES_T, z_cup_floor - VES_T),
    (NECK_CORRUG_OUT_R, z_cup_floor - VES_T)])
# Two rectangular tunnels through the cup floor, on opposite sides of the neck.
# Each tunnel is a vertical rectangular passage with walls. The inner wall is
# the smooth collar itself. The outer and side walls are solid material fused
# to the cup floor. The tunnel is open at the bottom (through the floor) and
# open at the top (into the cup), so vapour can pass but liquid cannot pour
# down quickly. The walls overlap the collar and the floor slightly to avoid
# coincident faces in the boolean operations.
# The cup floor is horizontal, so its underside is flat. The tunnel void starts
# 1 mm below the floor's underside so it pierces the floor, while the tunnel
# walls stop flush with the floor's underside (they do not protrude below it).
z_tunnel_bottom = z_corr_bot - VES_T - 1.0
tunnel_voids = []
tunnel_walls = []
for phi in (0.0, 180.0):
    # Tunnel void: the empty passage. It extends below the floor so the
    # tunnel is open at the bottom, and above the material so the tunnel is
    # open at the top.
    # The void starts 1 mm below the wall block so its bottom face never
    # coincides with the wall block's bottom face (which would leave a thin
    # membrane and close the floor hole).
    void = Part.makeBox(
        NECK_TUNNEL_D, NECK_TUNNEL_W,
        NECK_TUNNEL_H + VES_T + 1.0 + (z_corr_bot - VES_T - 0.5 - z_tunnel_bottom) + 1.0,
        VEC(r_collar, -NECK_TUNNEL_W / 2.0, z_tunnel_bottom - 1.0))
    void.rotate(VEC(0.0, 0.0, 0.0), VEC(0.0, 0.0, 1.0), phi)
    tunnel_voids.append(void)
    # Tunnel material: the solid block around the void. Its bottom sits flush
    # with the floor's underside, so it connects tightly to the floor without
    # protruding below it. Its inner edge is the collar itself (no overlap with
    # the riser well).
    z_wall_bot = z_corr_bot - VES_T
    material = Part.makeBox(
        NECK_TUNNEL_D + NECK_TUNNEL_WALL + 0.5,
        NECK_TUNNEL_W + 2.0 * NECK_TUNNEL_WALL,
        NECK_TUNNEL_H + VES_T + (z_corr_bot - VES_T - z_wall_bot),
        VEC(r_collar, -NECK_TUNNEL_W / 2.0 - NECK_TUNNEL_WALL,
            z_wall_bot))
    material.rotate(VEC(0.0, 0.0, 0.0), VEC(0.0, 0.0, 1.0), phi)
    walls = material.cut(void)
    tunnel_walls.append(walls)

cup = cup_floor
for void in tunnel_voids:
    cup = cup.cut(void)
for walls in tunnel_walls:
    cup = cup.fuse(walls)
cup = cup.removeSplitter()
ves_shell = ves_shell.fuse(cup).removeSplitter()

# Clip the collar and cup (built a little taller on purpose) to the domed roof.
# The tunnel walls are already inside the vessel envelope, so the common step
# only trims the collar and cup to the domed roof.
ves_shell = ves_shell.common(ves_outer).removeSplitter()
# Ring at the top of the smooth collar, protruding above the inner vessel's
# rounded ceiling so the top support wires can attach to it without being
# split by the cavity. It is added AFTER the common(ves_outer) clip because
# it deliberately rises above the vessel's outer top head. Its outer radius
# is 0.5 mm larger than the collar so it overlaps the vessel shell below the
# dome (no coincident faces) and its inner radius matches the collar.
ring = polygon_solid([
    (r_collar - VES_T, z_collar_top - 2.0),
    (r_collar + 0.5, z_collar_top - 2.0),
    (r_collar + 0.5, z_ring_top),
    (r_collar - VES_T, z_ring_top)])
ves_shell = ves_shell.fuse(ring).removeSplitter()
# Bottom ring: protrudes downward from the inner vessel's bottom head so the
# bottom support wires can attach to it. It is added after the common(ves_outer)
# clip because it deliberately hangs below the vessel's outer bottom head.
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
# Actual wetted cavity: the full capsule minus the central riser well and the
# cup solids that now occupy part of that cavity. The tunnels are voids in the
# cup floor, so they remain part of the wetted volume.
step1 = ves_cavity.cut(riser_well)
# The cup overlaps the riser well near the collar, so subtract only the part
# of the cup that actually lies inside the remaining cavity.
ves_cavity_actual = step1.cut(cup.common(step1)).removeSplitter()
# Boolean subtraction of the cup from the cavity is numerically fragile here
# (the cup overlaps the riser well and the slanted floor), so report the
# wetted volume analytically instead: cavity minus riser well minus cup, plus
# the small part of the cup floor that lies inside the riser well.
cup_overlap_riser = math.pi * (r_collar ** 2 - NECK_CORRUG_OUT_R ** 2) * VES_T
ves_cavity_actual_volume = (ves_cavity.Volume - riser_well.Volume
                            - cup.Volume + cup_overlap_riser)
# The neck opening is cut below using the ACTUAL corrugated envelope, not a
# constant-radius cylinder that would leave gaps beside the sloping rings.

# ---- outer jacket (shell) --------------------------------------------------
# Both heads are ROUNDED (dished). The top head is raised to the very top
# of the corrugation and is deeper than the bottom head, so the shoulder is
# steeper and better resists the vacuum load.
jac_outer = capsule(JAC_R_OUT, z_j0, z_j1, jac_d_out, jac_top_d_out)
jac_cavity = capsule(jac_r_in, z_j0, z_j1, JAC_HEAD_D, JAC_TOP_HEAD_D)
jac_shell = jac_outer.cut(jac_cavity)
# The inner corrugated neck passes directly through the raised top head;
# the hole is cut later with the neck's own outer envelope (neck_envelope).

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
    # End the rod at the top of the raised side wall (the head/cylinder
    # junction), still inside the wall.
    z_wire_end = z_j1
    p1 = VEC((jac_r_in + 0.5 * JAC_T) * c,
             (jac_r_in + 0.5 * JAC_T) * s, z_wire_end)  # mid-wall end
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
        end_zone(jac_r_in * c, jac_r_in * s,
                 z_wire_end - 5.0, z_wire_end + 5.0)))
    wires.append(rod.removeSplitter())

# ---- additional horizontal support wires (top and bottom sets) --------------
# Top set: from the very top of the jacket's outer side wall to the very top
# of the smooth neck. Bottom set: from the very bottom of the jacket's outer
# side wall to the bottom of the inner vessel's rounded floor, slightly away
# from the centre. Each wire is skewed tangentially to maximise its length.
# For each outer attachment point there are TWO wires, skewed in opposite
# directions, so the pair shares the outer point but has two different inner
# points. This keeps the soft ropes from unwinding/straightening.
for k in range(WIRE_COUNT):
    phi = math.radians(90.0 * k)
    c, s = math.cos(phi), math.sin(phi)
    for skew in (WIRE_SKEW_DEG, -WIRE_SKEW_DEG):
        phi_in = phi + math.radians(skew)
        ci, si = math.cos(phi_in), math.sin(phi_in)

        # Top set: from the very top of the jacket's outer side wall to the
        # top of the ring that protrudes above the inner vessel's rounded
        # ceiling. The ring keeps the wire above the ceiling, so the cavity
        # never splits it, while the wire stays long.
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

# The corrugation now starts at the bottom of the central riser, so there is
# no vessel dome to trim it against; its lower end simply sits inside the
# riser well.

# Envelope solid to cut matching seats in the vessel head and the jacket's
# raised top head (the inner neck passes directly through the shoulder).
# The envelope is extended ABOVE z_nt so it cuts the whole thickness of the
# jacket's top head, not just the part below the cavity apex.
env_top = Part.makeLine(outer_edges[-1].Vertexes[1].Point,
                        V(0.0, z_jat + NECK_JOINT_MARGIN))
env_axis = Part.makeLine(V(0.0, z_jat + NECK_JOINT_MARGIN), V(0.0, z_c0))
env_bot = Part.makeLine(V(0.0, z_c0), outer_edges[0].Vertexes[0].Point)
env_wire = Part.Wire(outer_edges + [env_top, env_axis, env_bot])
neck_envelope = revolve_profile(env_wire)
ves_shell = ves_shell.cut(neck_envelope).removeSplitter()
# Weld bead that overlaps both the corrugation wall and the vessel's seal ring,
# so the fuse below really produces one connected solid (not just edge contact).
weld_bead = polygon_solid([
    (NECK_CORRUG_OUT_R - 3.0, z_corr_bot - 3.0),
    (NECK_CORRUG_OUT_R + 3.0, z_corr_bot - 3.0),
    (NECK_CORRUG_OUT_R + 3.0, z_corr_bot + 3.0),
    (NECK_CORRUG_OUT_R - 3.0, z_corr_bot + 3.0)])
ves_shell = ves_shell.fuse(weld_bead).removeSplitter()
# Cut the jacket's raised top head with the same envelope, so the inner
# corrugated neck passes through it with an exactly matching surface.
# The boolean can leave a tiny detached cap above the hole; keep only the
# main jacket solid.
jac_shell = jac_shell.cut(neck_envelope).removeSplitter()
if len(jac_shell.Solids) > 1:
    jac_shell = max(jac_shell.Solids, key=lambda s: s.Volume)
# The corrugated neck's top is left at z_nt, so it runs a little way into
# the jacket's raised top head. That overlap is the direct weld to the
# sloped shoulder. Trim anything that pokes out ABOVE the shoulder's outer
# surface, so the corrugation never protrudes past the top of the jacket.
neck_corrug = neck_corrug.common(jac_outer).removeSplitter()
if len(neck_corrug.Solids) > 1:
    neck_corrug = max(neck_corrug.Solids, key=lambda s: s.Volume)
n_rib_visible = sum(1 for i in range(n_rib)
                    if z_c0 + (i + 1) * pitch > neck_corrug.BoundBox.ZMin)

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

# ---- LN2 charging pipe (separate tool, inserted through the neck) ----------
# The pipe is built as a chain of straight cylinders with spheres at the
# 90-degree joints, plus a funnel cone at the top. It is a separate part (not
# fused to the dewar) so it can be shown inserted or removed.
# The pipe is shown in its inserted position: the bottom horizontal run sits
# just below the neck bottom (the cup floor), and the hook reaches the tunnel
# top. During insertion the pipe is lowered until the bottom run reaches the
# floor, which puts the hook ~66 mm inside the tunnel.
z_charge_bottom = z_corr_bot - VES_T - CHARGE_PIPE_R - 1.0
z_charge_funnel_bot = z_charge_bottom + CHARGE_DROP_LEN
z_charge_turn = z_charge_bottom + CHARGE_RISE_LEN
require(CHARGE_SIDE_LEN < 2.0 * NECK_BORE_R,
        "CHARGE_SIDE_LEN must be smaller than the neck bore diameter")
require(r_collar < CHARGE_SIDE_LEN < r_collar + NECK_TUNNEL_D,
        "CHARGE_SIDE_LEN must land inside the LN2-charging tunnel")
require(NECK_TUNNEL_W / 2.0 < CHARGE_RIGHT_LEN < NECK_TUNNEL_W,
        "CHARGE_RIGHT_LEN must be less than the tunnel width and clear the "
        "tunnel opening")
require(CHARGE_PIPE_R < NECK_TUNNEL_D / 2.0,
        "CHARGE_PIPE_R must fit inside the tunnel's radial depth")
require(CHARGE_FUNNEL_R > CHARGE_PIPE_R,
        "CHARGE_FUNNEL_R must be larger than CHARGE_PIPE_R")
require(z_charge_funnel_bot > z_nt,
        "CHARGE_DROP_LEN leaves the funnel below the dewar opening")
require(z_charge_turn > z_tunnel_top,
        "CHARGE_RISE_LEN leaves the turn below the tunnel top")
require(z_charge_turn - CHARGE_HOOK_LEN > z_cup_floor,
        "CHARGE_HOOK_LEN leaves the hook below the cup floor")
# Path points: the tunnel at phi = 180 deg (-X) is used, so the "right" turn
# goes to +Y (the back half, which stays visible in SECTION_VIEW).
charge_pts = [
    VEC(0.0, 0.0, z_charge_funnel_bot + 2.0),   # inside the funnel
    VEC(0.0, 0.0, z_charge_bottom),             # bottom horizontal run
    VEC(-CHARGE_SIDE_LEN, 0.0, z_charge_bottom),  # tunnel bottom
    VEC(-CHARGE_SIDE_LEN, 0.0, z_charge_turn),  # tunnel top
    VEC(-CHARGE_SIDE_LEN, CHARGE_RIGHT_LEN, z_charge_turn),  # turn right
    VEC(-CHARGE_SIDE_LEN, CHARGE_RIGHT_LEN,
        z_charge_turn - CHARGE_HOOK_LEN),       # hook tip
]
charge_pipe = None
for a, b in zip(charge_pts[:-1], charge_pts[1:]):
    axis = b.sub(a)
    seg = Part.makeCylinder(CHARGE_PIPE_R, axis.Length, a, axis.normalize())
    charge_pipe = seg if charge_pipe is None else charge_pipe.fuse(seg)
for joint in charge_pts[1:-1]:
    charge_pipe = charge_pipe.fuse(Part.makeSphere(CHARGE_PIPE_R, joint))
funnel = Part.makeCone(CHARGE_PIPE_R, CHARGE_FUNNEL_R, CHARGE_FUNNEL_H,
                       VEC(0.0, 0.0, z_charge_funnel_bot), VEC(0.0, 0.0, 1.0))
charge_pipe = charge_pipe.fuse(funnel).removeSplitter()

# ============================================================================
#                              DOCUMENT
# ============================================================================
parts = [
    ("Skirt", skirt, (0.30, 0.30, 0.32)),
    ("Jacket", jac_shell, (0.80, 0.82, 0.85)),
    ("InnerVessel", ves_shell, (0.55, 0.60, 0.70)),
    ("Floor", floor_part, (0.65, 0.45, 0.30)),
    ("NeckCorrug", neck_corrug, (0.90, 0.60, 0.25)),
    ("Cork", cork, (0.78, 0.60, 0.38)),
    ("ChargePipe", charge_pipe, (0.20, 0.70, 0.85)),
]
parts += [("Wire%d" % (i + 1), w, (0.45, 0.45, 0.48))
          for i, w in enumerate(wires)]

# Fail instead of displaying disconnected or intersecting geometry for an
# incompatible input combination. Keep the displayed parts separate; these
# fusions only verify that each intended joint forms one connected solid.
for name, shape, color in parts:
    require(shape.isValid() and len(shape.Solids) == 1,
            "%s is not a valid single solid; check the input dimensions" % name)
for label, first, second in (
        ("vessel / corrugated neck", ves_shell, neck_corrug),
        ("corrugated neck / jacket", neck_corrug, jac_shell),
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
    y_max = max(s.BoundBox.YMax for n, s, c in parts) + 1.0
    z_min = min(s.BoundBox.ZMin for n, s, c in parts) - 1.0
    z_max = max(s.BoundBox.ZMax for n, s, c in parts) + 1.0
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
neck_bore_vol = math.pi * NECK_BORE_R ** 2 * (z_nt - z_corr_bot) / 1.0e6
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
    % ((ves_cavity_actual_volume - floor_part.Volume) / 1.0e6,
       ves_cavity_actual_volume / 1.0e6, neck_bore_vol, z_v1 - z_v0, z_nt,
       zc + CORK_HEAD_H + CORK_HANDLE_H + CORK_HANDLE_R,
       2 * JAC_R_OUT, NECK_LENGTH,
       2 * NECK_BORE_R, 2 * NECK_OUT_R_IN,
       n_rib_visible, pitch, RIB_AMPL,
       hv_fit, rc_fit,
       RIB_WALL, cork_len, CORK_LEN, CORK_WALL, CORK_ROUND_D)
)
