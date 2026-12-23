"""Corne LP (corne-chocolate v3 / Helidox) wrap case, parametric model.

Two printed parts per half:
  shell  deck (= switch plate) + walls + controller hump, wraps to the bottom
  floor  drops in from below; countersunk M2 screws go up through floor + PCB and thread
         into bosses under the deck, clamping shell, PCB and floor together

Coords: X,Y = KiCad PCB coords with Y flipped; Z = 0 at PCB top. The left half is
the PCB as drawn, the right half is its mirror. pcb.json holds Edge.Cuts and
footprint positions from foostan/crkbd@v3-final corne-chocolate.kicad_pcb.
Footprint angles are KiCad's (counter-clockwise on screen), so they carry over as-is.

Mesh CSG (manifold3d) with lofted skins; outputs STL.
Build:  uv run --python 3.12 --with manifold3d==3.3.2 --with shapely --with numpy case.py
"""
import json
import math
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType, set_circular_segments, triangulate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely import affinity
from shapely.ops import polygonize, unary_union

set_circular_segments(64)
HERE = Path(__file__).parent
P = dict(
    clr=0.5,            # PCB edge -> inner wall
    wall=1.6,           # minimum wall at the bottom edge
    corner_r=5.0,       # plan-view rounding
    key_top=9.4,        # resting keytop above PCB
    key_gap=0.4,        # recess below mating plane
    glass_gap=0.5,      # minimum stacked cap to glass clearance
    magnet=(5.0, 2.0),  # disc diameter and thickness
    mag_fit=0.1,        # total diameter allowance, tune on a PETG coupon
    mag_skin=0.6,       # three 0.2 mm layers above all five discs
    mag_margin=0.25,    # minimum flat contact beyond the bore on every side
    outer_mag=(63.5, 61.3),  # pinky corner
    inner_mag=(170, 61.18),  # beside the USB tunnel
    thumb_mags=((106.5, 124.0), (113.3, 124.0)),  # inside the rounded rim end
    lower_mag=(193.5, 124.6),  # beyond TRRS, above the angled thumb
    top_end=175.5,      # the straight top edge drops back here, before the USB opening
    top_return_r=3.3,   # inside radius of that step
    key_clr=1.05,       # keycaps to the rim, all the way round
    well_r=3.0,         # corners where the rim follows the key stagger
    rim_r=1.0,          # rim edge round-over, both sides
    hump_r=2.5,         # deeper round-over beside column six: finger room
    hump_end_r=8.0,     # hump corners above the angled thumb
    top_r=3.0,          # deck edge round-over, under the thumb
    wall_stock=3.6,     # before tuck and corner rounding, which also cuts into the wall
    tuck_in=1.75,        # soft under-curve: how far the skin pulls in at the bottom
    tuck_r=5.0,         # its upper radius; below that a 45 deg chamfer (prints upright)
    pcb_t=1.6,
    plate_z=2.2,        # deck bottom = choc plate height above PCB
    deck_t=1.3,         # deck = integrated switch plate
    key_hole=15.8,      # switches are soldered: deck is a cover that drops over the 15 mm top housings
    switch_top=15.0,    # choc top housing; the PCB + switches go in from below, so the cavity clears it
    switch_body=13.8, switch_h=5.0,  # choc lower housing, housing top above PCB
    cap=(17.5, 16.5),   # 1u keycap, on every key including the 1.5u thumb position
    socket_clear=2.0,   # hotswap sockets are 1.85
    battery=(34.0, 49.0, 6.0),  # EEMB 603449 (w, l, t)
    battery_at=(118.0, 100.0),  # centre (KiCad coords), long side along X
    battery_gap=0.3,
    floor_t=1.2,
    floor_tol=0.2,
    # controller column: nice!nano direct-soldered over Kapton. The Pro Micro footprint has
    # two sets of holes 1.27 mm apart; both nanos are in the outer set, flush with the PCB edge
    nano=(185.80, 85.74), nano_size=(18.0, 33.0, 1.6),
    nano_z=0.3,         # estimated Kapton + solder gap under board
    nano_parts=1.2,     # tallest component above nano (estimate)
    hump_x=174.5, hump_y=(60.0, 120.2),  # key side; USB cut start and cavity end, just beyond TRRS
    roof_gap=dict(left=0.8, right=0.6),  # module to roof underside
    hump_wall=1.6,
    oled=(185.1, 87.6, 12.0, 38.0), oled_z=5.6,  # cx, cy, w, h; module underside above PCB: 3.6 to 5.6 fits
    oled_t=1.6,         # module thickness including glass
    oled_gap=0.5,       # clearance over nano components
    oled_win=(185.1, 87.85, 12.4, 32.8),  # cx, cy, w, h: the module less its header, as in the Fusion case
    win_flare=0.6,      # 45 deg flare round the window
    # raised bezel round the OLED; it drops into a recess round the TrackPoint when the halves are
    # stacked, so a knock in the bag loads the cases and not the stick
    bezel=(1.9, 4.5, 0.65, 0.3), bezel_clr=0.15,  # width, corner r, height, taper
    trrs=(182.7, 194.7, 111.9, 119.7, 5.0),  # x0, x1, ky0, ky1, h: MJ-4PP-9, both sides' footprints
    reset=(192.9, 107.0), reset_hole=3.2,
    # loose printed pin in the reset hole, rests on the switch; flange keeps it in
    reset_sw=(3.5, 6.0, 4.3),  # tact switch w, l, top above PCB (height estimated)
    reset_pin=(2.8, 4.2, 0.8, 0.3),  # stem d, flange d, flange t, top below hump surface
    plug=(12.35, 6.5),  # maximum USB-C overmold, slides through the opening to seat
    usb=(13.5, 8.0),    # w, h; centred on the nano's mid-mount USB-C. The plug enters ~4 mm
    # holykeebs TrackPoint module (Sprintek SK8707-01-004) on the right nano: header pins come up
    # through the nano, a header spacer on top holds the adapter PCB above it with the driver
    # board in the gap, and the sensor is soldered flat on the adapter (holykeebs guide)
    tp_at=(185.75, 86.25),  # stick, KiCad coords (roughly central on the nano: estimated)
    tp_sensor=(13.8, 18.29, 0.8),  # sensor PCB w, l, t; 2.4 mm square stick (datasheet DS0048)
    tp_gap=2.5, tp_adapter_t=1.6,  # header spacer nano -> adapter, adapter PCB (estimated)
    tp_stem=2.4,        # square shaft width
    tp_cap=(8.0, 4.5),  # red cap d, top above the sensor PCB (estimated)
    tp_hole_clr=1.5,    # roof hole = cap + this, so the cap can tilt
    screws=[(79.5, 86.75), (79.5, 105.5), (122.75, 122.75), (169.25, 130.5), (155.5, 83.0)],
    # countersunk M2 from below, threading into a pilot hole in a boss under the deck
    screw_len=12.0, head_sink=1.6, csk_d=4.0,  # head sits in a well so M2x12 stops inside the deck
    clear_d=2.3, pilot_d=1.8,
    pilot_extra=0.5,    # pilot depth past the screw tip: 3.5-4 mm heads seat up to 0.35 deeper
    boss_d=6.6, standoff_d=6.0,  # standoff: the socket of key (165, 74.75) is 3.5 from the screw
    magsafe=(141.0, 96.0, 56.5, 45.5, 0.6),  # cx, cy, OD, ID, depth
    # 3M SJ5376 bumpons (8 x 2.8) in shallow recesses, staggered between the halves so they
    # nest when stacked back to back (both in left-half coords: flipped over, the right half
    # lines up with the left)
    foot=(8.0, 0.6, 0.3),  # d, recess depth, clearance
    feet=dict(left=[(67.0, 74.0), (67.0, 118.0), (188.0, 74.0), (176.0, 143.0)],
              right=[(78.0, 74.0), (78.0, 118.0), (188.0, 84.0), (163.0, 137.0)]),
)

Z_DECK = P["plate_z"] + P["deck_t"]
M = P["key_top"] + P["key_gap"]
Z_PCB_BOT = -P["pcb_t"]
Z_SOCK = Z_PCB_BOT - P["socket_clear"]
Z_FLOOR = Z_SOCK - P["battery"][2] - P["battery_gap"]
Z_BOT = Z_FLOOR - P["floor_t"]


# ---- PCB data ----------------------------------------------------------------
def _arc(a, m, b, n=24):
    (x1, y1), (x2, y2), (x3, y3) = a, m, b
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    t1, t2, t3 = (math.atan2(p[1] - uy, p[0] - ux) for p in (a, m, b))
    ccw = lambda f, t: (t - f) % (2 * math.pi)
    sweep = ccw(t1, t3)
    if ccw(t1, t2) > sweep:
        sweep -= 2 * math.pi
    pts = [(ux + r * math.cos(t1 + sweep * i / n), uy + r * math.sin(t1 + sweep * i / n)) for i in range(n + 1)]
    pts[0], pts[-1] = a, b
    return pts


def pcb_data():
    return json.loads((HERE / "pcb.json").read_text())


def pcb_outline() -> Polygon:
    seen, lines = [], []

    def snap(p):  # the KiCad outline has a 2 um gap
        for q in seen:
            if abs(p[0] - q[0]) < 0.01 and abs(p[1] - q[1]) < 0.01:
                return q
        seen.append(p)
        return p

    for s in pcb_data()["segs"]:
        a, b = snap((s["start"][0], -s["start"][1])), snap((s["end"][0], -s["end"][1]))
        pts = [a, b] if s["kind"] == "line" else _arc(a, (s["mid"][0], -s["mid"][1]), b)
        lines.append(LineString(pts))
    biggest = max(polygonize(unary_union(lines)), key=lambda p: p.area)
    return Polygon(biggest.exterior)  # drop the LED windows


def keys():
    return [(x, -y, r) for n, x, y, r in pcb_data()["fps"] if "Choc" in n]


def xy(x, ky):
    return (x, -ky)


def key_rect(x, y, r, w, h=None):
    return affinity.rotate(rect(x, y, w, h or w), r, origin=(x, y))


def cap_rect(x, y, r):
    return key_rect(x, y, r, *P["cap"])


# ---- 2D (shapely) -------------------------------------------------------------
def off(poly, d):
    return poly.buffer(d, join_style="round", quad_segs=16)


def round2d(poly, r):
    return off(off(off(off(poly, r), -r), -r), r)


def rect(cx, cy, w, h, r=0.0):
    b = box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    return round2d(b, r) if r else b


def cs(poly) -> CrossSection:
    loops = []
    for p in (q for q in getattr(poly, "geoms", [poly]) if q.area > 0.01):
        p = orient(p, 1.0)
        loops.append(np.array(p.exterior.coords[:-1]))
        loops += [np.array(h.coords[:-1]) for h in p.interiors]
    return CrossSection(loops)


# ---- 3D -------------------------------------------------------------------------
def slab(poly, z0, z1):
    return Manifold.extrude(cs(poly), z1 - z0).translate((0, 0, z0))


def union(parts):
    return Manifold.batch_boolean(parts, OpType.Add)


def cyl(x, y, z0, z1, d):
    return Manifold.cylinder(z1 - z0, d / 2).translate((x, y, z0))


def cube(cx, cy, cz, w, d, h, rot=0.0):
    return Manifold.cube((w, d, h), center=True).rotate((0, 0, rot)).translate((cx, cy, cz))


def loft(base, profile, n=1600, scale=None):
    """Smooth solid through (z, inset) sections of `base`. Each section's points are
    projections of the base ring's points, so the side quads don't twist.
    Insets must stay below the base's smallest convex corner radius. `scale(x, y)` stretches
    the profile per point, about the top, to vary an edge radius along the outline."""
    br = orient(base, 1.0).exterior
    start = br.project(Point(br.centroid.x, br.centroid.y + 1000))
    pts = [br.interpolate((start + br.length * i / n) % br.length) for i in range(n)]
    rings = []
    for z, ins in profile:
        r = orient(off(base, -ins), 1.0).exterior if ins > 1e-6 else br
        rings.append([(q.x, q.y, z) for q in (r.interpolate(r.project(p)) for p in pts)])
    rings = np.array(rings)
    if scale:
        k = np.array([scale(p.x, p.y) for p in pts])[None, :]
        rings[1:, :, :2] = rings[0, :, :2] + (rings[1:, :, :2] - rings[0, :, :2]) * k[..., None]
        rings[1:, :, 2] = profile[-1][0] + (rings[1:, :, 2] - profile[-1][0]) * k
    verts = rings.reshape(-1, 3).astype(np.float32)
    tris = []
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris += [(a + i, a + j, b + j), (a + i, b + j, b + i)]
    for k, flip in ((0, True), (len(rings) - 1, False)):
        for t in triangulate([rings[k, :, :2]]):
            t = [int(i) + k * n for i in t]
            tris.append((t[0], t[2], t[1]) if flip else tuple(t))
    m = Manifold(Mesh(vert_properties=verts, tri_verts=np.array(tris, dtype=np.uint32)))
    assert m.status().name == "NoError", m.status()
    return m


def round_over(z0, z1, inset, n):
    """quarter circle: straight at z0, fully inset at z1"""
    return [(z0 + (z1 - z0) * math.sin(a), inset * (1 - math.cos(a)))
            for a in (k / n * math.pi / 2 for k in range(n + 1))]


def tuck(n):
    return [(z, tuck_inset(z)) for z in np.linspace(Z_BOT, Z_BOT + tuck_h(), n + 1)]


def tuck_inset(z):
    """45 deg chamfer up from the bed, then an arc that ends tangent to the wall"""
    r, ti = P["tuck_r"], P["tuck_in"]
    aw, ah = r * (1 - math.sqrt(0.5)), r * math.sqrt(0.5)  # arc width / height
    cw = ti - aw                                            # chamfer width = height
    u = z - Z_BOT
    if u <= cw:
        return ti - u
    if u >= cw + ah:
        return 0.0
    return r - math.sqrt(r * r - (ah - (u - cw)) ** 2)


def tuck_h():
    r = P["tuck_r"]
    return P["tuck_in"] - r * (1 - math.sqrt(0.5)) + r * math.sqrt(0.5)


# ---- parts ------------------------------------------------------------------
def tp_z():
    """TrackPoint sensor PCB underside above the keyboard PCB"""
    return P["nano_z"] + P["nano_size"][2] + P["tp_gap"] + P["tp_adapter_t"]


def roof_z(side):
    """underside of the hump roof; its top is flush with the rim at M"""
    module = P["oled_z"] + P["oled_t"] if side == "left" else tp_z() + P["tp_sensor"][2]
    return module + P["roof_gap"][side]


def feet(side="left"):
    return [xy(x, y) for x, y in P["feet"][side]]


def outlines():
    """PCB, cavity, skin, hump, and everything that rises to the mating plane (rim + hump)"""
    pcb = pcb_outline()
    # cavity runs straight down so the PCB with soldered switches slides in from below
    tops = unary_union([key_rect(x, y, r, P["switch_top"]) for x, y, r in keys()])
    inner = off(off(off(pcb.union(tops), P["clr"]), 3.0), -3.0)  # close: fill the small steps
    outer = round2d(off(inner, P["wall_stock"]), P["corner_r"])
    # one straight top edge from the pinky corner to the USB opening
    x0, y0, x1, y1 = outer.bounds
    r = P["top_return_r"]
    skin = off(off(outer.union(box(x0, y1 - 20, P["top_end"], y1)), r), -r)
    skin = off(off(skin, -P["corner_r"]), P["corner_r"])
    # the cavity's small steps leave shallow nicks in the straight runs round the main keys
    skin = skin.union(off(off(skin, 20), -20).intersection(box(x0, y0, P["thumb_mags"][0][0] - 10, y1)))

    # the hump ends parallel to the angled thumb key
    hx, r, g = P["hump_x"], P["hump_end_r"], P["key_clr"]
    x, y, angle = keys()[-1]
    slope = math.tan(math.radians(angle - 90))
    end = [(u, y + (P["cap"][0] / 2 + g) * math.hypot(1, slope) + slope * (u - x)) for u in (x1, hx)]
    hump = off(off(Polygon([(hx, 0), (x1, 0), *end]), -r), r).intersection(skin)

    # the well is the main keys' caps plus an even gap, open to the edge at the thumbs
    r = P["well_r"]
    caps = unary_union([cap_rect(*k) for k in keys()[:-3]])
    caps = caps.buffer(1.3, join_style="mitre").buffer(-1.3, join_style="mitre")  # close the gaps between caps
    well = off(off(caps, g + r), -r)
    (mx, my), wall = P["thumb_mags"][1], P["magnet"][0] / 2 + P["mag_fit"] / 2 + P["wall"] + 0.12  # + rim round-over
    seat = skin.difference(well).intersection(box(mx - 0.5, y0, mx, -my + wall + 1)).bounds
    seat = box(mx - 12, seat[1], mx + wall, seat[3])  # rim end, rounded about the last disc
    seat = off(off(seat, -wall), wall)
    raised = skin.difference(well).difference(box(mx - 6, y0, x1, -P["hump_y"][1] + 10))
    raised = raised.union(seat.intersection(skin)).union(hump)
    raised = off(off(raised, 0.8), -0.8)
    raised = off(off(raised, -1.3), 1.3)
    return pcb, inner, skin, hump, raised


def hump_parts(side="left"):
    """what sits under the hump, at real sizes, as (outline, z0, z1)"""
    (nx, ny), (nw, nl, nt) = P["nano"], P["nano_size"]
    tx0, tx1, ty0, ty1, th = P["trrs"]
    rw, rl, rh = P["reset_sw"]
    out = [(rect(nx, -ny, nw, nl), P["nano_z"], P["nano_z"] + nt),
           (box(tx0, -ty1, tx1, -ty0), 0.0, th),
           (rect(*xy(*P["reset"]), rw, rl), 0.0, rh)]
    if side == "left":
        ox, oy, ow, oh = P["oled"]
        out.append((rect(ox, -oy, ow, oh), P["oled_z"], P["oled_z"] + P["oled_t"]))
    else:  # TrackPoint: driver + adapter between the nano and the sensor (the stick goes up the hole)
        sw, sl, st = P["tp_sensor"]; z = tp_z()
        out += [(rect(nx, -ny, nw, nl), P["nano_z"] + nt, z),
                (rect(*xy(*P["tp_at"]), sw, sl), z, z + st)]
    return out


def internals(side="left"):
    """the PCB and everything soldered to it, as (outline, z0, z1)"""
    out = [(pcb_outline(), Z_PCB_BOT, 0.0)]
    for x, y, r in keys():
        out.append((key_rect(x, y, r, P["switch_body"]), 0.0, P["plate_z"]))
        out.append((key_rect(x, y, r, P["switch_top"]), P["plate_z"], P["switch_h"]))
    return out + hump_parts(side)


def check_fit(shell, side):
    """the PCB with everything on it has to slide straight in from below"""
    swept = union([slab(p, Z_BOT - 1, z1) for p, _, z1 in internals(side)])
    v = (shell ^ swept).volume()
    assert v < 0.01, f"{side}: PCB assembly hits the shell on the way in ({v:.2f} mm3)"


def window():
    cx, cy, w, h = P["oled_win"]
    return rect(cx, -cy, w, h, 0.5)


def magnets(fit=0.0):
    """Plan sections shared by the pockets and render proxies, before mirroring."""
    for pos in (P["outer_mag"], P["inner_mag"], *P["thumb_mags"], P["lower_mag"]):
        yield pos, Point(xy(*pos)).buffer((P["magnet"][0] + fit) / 2)


def bezel(grow=0.0):
    """raised OLED bezel standing on M, as a tapered solid; grown and flipped, its recess"""
    cx, cy, w, h = P["oled_win"]
    bw, r, bh, taper = P["bezel"]
    o = off(rect(cx, -cy, w + 2 * bw, h + 2 * bw, r), grow)
    if grow:  # recess: same taper, opening upwards
        z = M - bh - grow
        return (slab(off(o, -taper), z, z + 0.01) + slab(o, M, M + 0.01)).hull()
    return (slab(o, M - 0.5, M) + slab(off(o, -taper), M + bh - 0.01, M + bh)).hull()


def build(side="left"):
    pcb, inner, skin, hp, raised = outlines()
    hc = off(hp, -P["hump_wall"]).intersection(inner)
    hc = hc.intersection(box(inner.bounds[0], -P["hump_y"][1], *inner.bounds[2:]))
    roof = roof_z(side)
    tip = Z_BOT + P["head_sink"] + P["screw_len"]
    rxy = xy(*P["reset"])
    sd, fd, ft, sink = P["reset_pin"]
    bw, bl, bt = P["battery"]; bx, by = P["battery_at"]
    bat = rect(bx, -by, bl + 0.8, bw + 0.8)
    mx, my, od, idd, dep = P["magsafe"]

    assert P["oled_z"] >= P["nano_z"] + P["nano_size"][2] + P["nano_parts"] + P["oled_gap"]
    # sanity checks
    pilot_z = tip + P["pilot_extra"]  # blind end
    assert 2.0 < tip and pilot_z < Z_DECK - 0.4, f"screw tip {tip:.1f}: too little thread or shows through deck"
    assert off(skin, -P["tuck_in"]).contains(off(inner, P["wall"])), "bottom edge wall too thin"
    assert P["reset_sw"][2] + ft < roof - 0.5, "reset pin flange above roof underside"
    assert Point(rxy).buffer(fd / 2 + 0.2).within(hc.intersection(inner)), "reset pin flange hits wall"
    assert sd + 0.3 <= P["reset_hole"] < fd - 0.6, "reset pin vs hole"
    for p, z0, z1 in hump_parts(side):
        assert z1 < roof - 0.3 and hc.contains(off(p, 0.3)), f"{side}: part at {p.centroid.coords[0]} outside hump"
    assert min(cap_rect(*k).distance(hp) for k in keys()) > 0.5, "keycap rubs the hump"
    assert M - roof >= P["hump_wall"], "module too tall for a flush roof"
    if side == "right":
        tp = Point(xy(*P["tp_at"])); hole_d = P["tp_cap"][0] + P["tp_hole_clr"]
        assert M - P["bezel"][2] - P["bezel_clr"] - roof >= P["hump_wall"] - 1e-6, "roof too thin under the recess"
        assert tp.distance(Point(rxy)) > (hole_d + P["reset_hole"]) / 2 + 2.0, "stick hole too near the reset hole"
        cap_top = tp_z() + P["tp_sensor"][2] + P["tp_cap"][1]
        assert cap_top >= M - P["bezel"][2] + 2.0, "cap barely stands proud of its recess"
        assert cap_top + P["oled_z"] + P["oled_t"] <= 2 * M - P["glass_gap"]
        assert window().contains(tp.buffer(hole_d / 2)), "cap tilt envelope outside window"
    fd_, fdep, fclr = P["foot"]
    for f in feet(side):
        c = Point(f).buffer(fd_ / 2 + fclr)
        assert off(inner, -P["floor_tol"] - 1.0).contains(c), f"foot at {f} off the floor"
        assert c.distance(Point(mx, -my).buffer(od / 2)) > 1.0, f"foot at {f} on the MagSafe ring"
        assert min(c.distance(Point(xy(x, y))) for x, y in P["screws"]) > P["csk_d"] / 2 + 1.0, f"foot at {f} on a screw"
    assert all(Point(a).distance(Point(b)) > fd_ + 1.0 for a in feet("left") for b in feet("right")), \
        "feet don't nest back to back"
    assert off(inner, -1).contains(off(bat, 1.2)), "battery bay outside floor"
    assert off(inner, -1.5).contains(Point(mx, -my).buffer(od / 2)), "MagSafe ring off the floor"
    for x, y in P["screws"]:
        assert Point(x, -y).distance(bat) > P["standoff_d"] / 2 + 0.5, f"standoff {x},{y} hits battery"
        d = Point(mx, -my).distance(Point(x, -y))
        assert not (idd / 2 - P["csk_d"] / 2 - 0.5 < d < od / 2 + P["csk_d"] / 2 + 0.5), f"screw {x},{y} on ring"

    r = P["rim_r"]
    shell = loft(skin, tuck(16)[:-1] + round_over(Z_DECK - P["top_r"], Z_DECK, P["top_r"], 16))
    # The rim's outer wall is the same skin carried up to M; its plan runs past the skin, so no two
    # surfaces nearly coincide and leave slivers.
    wall = loft(skin, tuck(16)[:-1] + round_over(M - r, M, r, 16))
    past = off(skin, 3).difference(skin.buffer(-0.5)).intersection(
        box(-1e3, -1e3, P["thumb_mags"][1][0], 1e3).union(box(P["hump_x"], -P["trrs"][3], 1e3, 1e3)
        ).union(box(-1e3, -P["hump_y"][0] - 10, 1e3, 1e3)))
    raised = raised.union(past)

    # Rim and hump rise as one piece; the edge round-over deepens beside column six.
    ends = -65.5, max(v for u, v in hp.exterior.coords if u < P["hump_x"] + 0.01 and v < -100)

    def edge(x, y):
        t = min((ends[0] - y) / 6, (y - ends[1] + 6) / 6, (P["hump_x"] + 3 - x) / 2.5, 1)
        t = max(t, 0) if x > P["hump_x"] - 0.05 else 0
        return 1 + (P["hump_r"] / P["rim_r"] - 1) * t * t * (3 - 2 * t)

    shell += wall ^ loft(raised, [(Z_DECK - P["top_r"] - 0.5, 0.0)] + round_over(M - r, M, r, 16), n=2400, scale=edge)

    kh = P["key_hole"]
    holes = union([cube(x, y, 5, kh, kh, 20, r) for x, y, r in keys()])
    cav = [slab(inner, Z_BOT - 0.01, P["plate_z"]), holes, slab(hc, 0.0, roof)]
    if side == "right":
        cav.append(cyl(*xy(*P["tp_at"]), roof - 0.01, 30, hole_d))
        cav.append(bezel(P["bezel_clr"]))
    uw, uh = P["usb"]
    assert P["top_end"] + P["top_return_r"] <= P["nano"][0] - uw / 2, "top fill lengthens USB tunnel"
    usb = Manifold.extrude(cs(rect(0, 0, uw, uh, 2.0)), 12).rotate((90, 0, 0))
    uz = P["nano_z"] + P["nano_size"][2] / 2  # mid-mount USB-C: centred on the board
    cav.append(usb.translate((P["nano"][0], -P["hump_y"][0], uz)))
    reset_hole = cyl(*rxy, 0, 30, P["reset_hole"])
    cav.append(reset_hole)
    if side == "left":
        f, z = P["win_flare"], M + P["bezel"][2]
        flare = slab(window(), z - f, z - f + 0.01) + slab(off(window(), f + 0.01), z, z + 0.01)
        cav += [slab(window(), 0, 30), flare.hull()]
        shell += bezel()
    shell -= union(cav)
    # guide under the thin roof so the loose pin can't tilt off the switch
    guide_z = P["reset_sw"][2] + ft + 1.0
    if guide_z < roof:
        guide = cyl(*rxy, guide_z, roof + 0.01, P["reset_hole"] + 2.4)
        if side == "left":
            ox, oy, ow, oh = P["oled"]
            guide -= slab(rect(ox, -oy, ow + 1.2, oh + 1.2), 0, 30)
        shell += guide - reset_hole
    # bosses under the deck clamp the PCB against the floor standoffs; the screws thread
    # into them and nothing shows on top
    shell += union([cyl(*xy(x, y), 0, P["plate_z"] + 0.01, P["boss_d"]) for x, y in P["screws"]]) - holes
    shell -= union([cyl(*xy(x, y), -0.1, pilot_z, P["pilot_d"]) for x, y in P["screws"]])
    # Same centres before mirroring, all embedded in the rim.
    face = M - P["mag_skin"]
    base = face - P["magnet"][1]
    bottom = base - P["wall"]
    assert 0 < P["mag_skin"] and bottom > uz + uh / 2
    keepouts = [window(), Point(xy(*P["tp_at"])).buffer((P["tp_cap"][0] + P["tp_hole_clr"]) / 2),
                Point(rxy).buffer(fd / 2), hump_parts("right")[-1][0]]
    adapter, _, adapter_top = hump_parts("right")[-2]
    bores, pockets = [], {}
    keepouts += [Point(xy(*pos)).buffer(P["boss_d"] / 2) for pos in P["screws"]]
    for pos, pocket in magnets(P["mag_fit"]):
        pad = off(pocket, P["wall"] / math.cos(math.pi / 32))  # allow for chord sag
        assert skin.covers(pad) and skin.boundary.distance(pocket) >= P["wall"], pos
        assert all(pad.disjoint(k) for k in keepouts), pos
        assert all(pad.distance(cap_rect(*k)) >= 0.75 for k in keys()), pos
        assert bottom > adapter_top or pad.disjoint(adapter), pos
        assert all(pocket.distance(other) >= P["wall"] for other in pockets.values()), pos
        pockets[pos] = pocket
        bores.append(slab(pocket, base, face))
    for pos, pocket in pockets.items():
        required = slab(off(pocket, P["wall"]), bottom, face)
        # Check the complete roof against the finished rounds, up to the mating plane.
        skin_check = slab(off(pocket, P["mag_margin"]), face, M)
        assert (skin_check - shell).volume() < 1e-5, f"{side}: thin skin at {pos}"
        assert (required - shell).volume() < 1e-4, f"{side}: thin magnet wall at {pos}"
    # Cut after all unions so overlapping lands cannot refill a bore.
    shell -= union(bores)
    assert sum(part.volume() < 0 for part in shell.decompose()) == len(bores), "unsealed magnet pocket"
    assert shell.status().name == "NoError" and not shell.is_empty(), shell.status()
    check_fit(shell, side)
    # Sweep the full rectangular overmold from outside the case to the nano edge.
    pw, ph = P["plug"]
    entry = skin.bounds[3]
    port = -P["nano"][1] + P["nano_size"][1] / 2
    plug = cube(P["nano"][0], (entry + port) / 2, uz, pw, entry - port, ph)
    assert (shell ^ plug).volume() < 1e-5, f"{side}: USB-C plug obstructed"
    # Check the finished mesh over the full 3 mm stroke, including rotated thumbs.
    assert 6.8 - 3.0 > Z_DECK, "bottomed cap hits deck"
    sweep = union([slab(off(cap_rect(*k), 0.75), 6.8 - 3.0, P["key_top"]) for k in keys()])
    assert (shell ^ sweep).volume() < 1e-5, f"{side}: cap clearance below 0.75 mm"


    # floor
    floor = slab(off(inner, -P["floor_tol"]), Z_BOT, Z_FLOOR)
    floor += union([cyl(*xy(x, y), Z_FLOOR - 0.01, Z_PCB_BOT, P["standoff_d"]) for x, y in P["screws"]])
    corners = unary_union([Point(c).buffer(7, cap_style="square") for c in bat.exterior.coords[:4]])
    floor += slab(off(bat, 1.2).difference(bat).intersection(corners), Z_FLOOR - 0.01, Z_FLOOR + 2.5)
    cuts = [cyl(*xy(x, y), Z_BOT - 1, 40, P["clear_d"]) for x, y in P["screws"]]
    ch = (P["csk_d"] - P["clear_d"]) / 2  # 90 deg countersink depth
    zh = Z_BOT + P["head_sink"]
    cuts += [cyl(*xy(x, y), Z_BOT - 1, zh, P["csk_d"] + 0.2) for x, y in P["screws"]]
    cuts += [Manifold.cylinder(ch + 0.1, P["csk_d"] / 2 + 0.1, P["clear_d"] / 2).translate((*xy(x, y), zh - 0.01))
             for x, y in P["screws"]]
    ringp = Point(mx, -my).buffer(od / 2, 64).difference(Point(mx, -my).buffer(idd / 2, 64))
    cuts.append(slab(ringp, Z_BOT - 1, Z_BOT + dep))
    cuts += [cyl(*f, Z_BOT - 1, Z_BOT + fdep, fd_ + 2 * fclr) for f in feet(side)]
    floor -= union(cuts)

    if side == "right":
        shell, floor = shell.mirror((1, 0, 0)), floor.mirror((1, 0, 0))
    return shell, floor


def proxies(side="left"):
    """non-printed parts for renders: PCB, switches + keycaps, nano, OLED/TrackPoint, battery"""
    (pcb, z0, z1), *parts = internals(side)
    pcb = slab(pcb, z0, z1)
    caps = union([slab(off(off(cap_rect(*k), -1.2), 1.2), 6.8, P["key_top"]) for k in keys()])
    misc = [slab(p, z0, z1) for p, z0, z1 in parts]
    bw, bl, bt = P["battery"]
    misc.append(slab(rect(P["battery_at"][0], -P["battery_at"][1], bl, bw, 1.5), Z_FLOOR, Z_FLOOR + bt))
    if side == "right":  # TrackPoint cap (size estimated)
        st = tp_z() + P["tp_sensor"][2]
        misc.append(slab(rect(*xy(*P["tp_at"]), P["tp_stem"], P["tp_stem"]), st, st + 1.0))
        cap = cyl(*xy(*P["tp_at"]), st + 1.0, st + P["tp_cap"][1], P["tp_cap"][0])
    fd_, fdep, _ = P["foot"]
    misc += [cyl(*f, Z_BOT + fdep - 2.8, Z_BOT + fdep, fd_) for f in feet(side)]
    misc.append(reset_pin().translate((*xy(*P["reset"]), P["reset_sw"][2])))
    out = dict(pcb=pcb, caps=caps, misc=union(misc))
    if side == "left":
        top = P["oled_z"] + P["oled_t"]
        out["glass"] = slab(off(window(), -0.4), top, top + 0.05)
    face = M - P["mag_skin"]
    out["magnets"] = union([slab(shape, face - P["magnet"][1], face) for _, shape in magnets()])
    if side == "right":
        out["stick"] = cap
    return {k: v.mirror((1, 0, 0)) for k, v in out.items()} if side == "right" else out


def check_stack(halves):
    """face to face the halves only touch, and the bezel stops them sliding or twisting"""
    (left, lp), (right, rp) = halves["left"], halves["right"]
    lower = union([right, rp["caps"], rp["stick"]]).mirror((1, 0, 0))  # back to left-half coords
    upper = union([left, lp["caps"], lp["misc"]]).mirror((0, 0, 1)).translate((0, 0, 2 * M))
    assert (upper ^ lower).volume() < 0.05, "stacked halves collide"
    for dx, dy, rot in ((0.4, 0, 0), (-0.4, 0, 0), (0, 0.4, 0), (0, -0.4, 0), (0, 0, 2), (0, 0, -2)):
        cx, cy = xy(*P["oled_win"][:2])
        moved = upper.translate((-cx, -cy, 0)).rotate((0, 0, rot)).translate((cx + dx, cy + dy, 0))
        assert (moved ^ lower).volume() > 0.1, f"stack free to move by {dx, dy, rot}"
        assert (moved ^ rp["stick"].mirror((1, 0, 0))).volume() < 1e-6, "slide loads the TrackPoint"


def reset_pin():
    """pin standing on its flange at the origin, length so its top sits just under the hump surface"""
    sd, fd, ft, sink = P["reset_pin"]
    return cyl(0, 0, 0, ft, fd) + cyl(0, 0, 0, M - sink - P["reset_sw"][2], sd)


def write_stl(m: Manifold, path: Path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    # Float32 STL coordinates can collapse a short loft edge to one point.
    tri = v[np.asarray(mesh.tri_verts)]
    tri = tri[np.any(tri != np.roll(tri, 1, axis=1), axis=2).all(axis=1)]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as f:
        f.write(b"corne-lp-case".ljust(80, b" "))
        f.write(np.uint32(len(tri)).tobytes())
        f.write(rec.tobytes())


if __name__ == "__main__":
    import sys
    models = HERE / "models"; models.mkdir(exist_ok=True)
    preview = HERE / ".preview"; preview.mkdir(exist_ok=True)
    print(f"Z: bottom {Z_BOT:.1f}  floor top {Z_FLOOR:.1f}  PCB 0  deck {Z_DECK:.1f}  rim and hump {M:.1f}\n"
          f"height: keys {P['key_top'] - Z_BOT:.1f}  PCB top above desk {-Z_BOT:.1f}")
    (preview / "stack.json").write_text(json.dumps(dict(m=M, tp=P["tp_at"], mag=P["outer_mag"])))
    write_stl(reset_pin(), models / "reset_pin.stl")  # stand it on the flange
    halves = {}
    for side in sys.argv[1:] or ["left", "right"]:
        shell, floor = build(side)
        write_stl(shell, models / f"{side}_shell.stl")
        write_stl(floor, models / f"{side}_floor.stl")
        extra = proxies(side)
        halves[side] = shell, extra
        parts = dict(shell=shell, floor=floor, **extra)
        if side == "left":
            for name in ("shell", "magnets"):
                # Isolate a thin slice so the far wall cannot obscure the fillet.
                x, y = xy(*P["outer_mag"])
                section = parts[name] ^ cube(x - 0.5, y, M, 1, 20, 20)
                write_stl(section, preview / f"mag_{name}.stl")
        cut = -P["tp_at"][1]  # through the OLED / TrackPoint
        for name, part in parts.items():
            if name not in ("shell", "floor"):
                write_stl(part, preview / f"{side}_{name}.stl")
            write_stl(part.trim_by_plane((0, 1, 0), cut), preview / f"{side}_sec_{name}.stl")
        print(side, "shell genus", shell.genus(), "tris", shell.num_tri(), "floor tris", floor.num_tri())
    if len(halves) == 2:
        check_stack(halves)
