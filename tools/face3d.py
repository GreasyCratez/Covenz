"""Covenz's four pages as stomp3d scenes, in flat page positions: a matte blue-black steel panel with white circuit lines,
disc knobs, jacks and pale champagne touch plates on the desk, a deck in the same steel. make_skin.py --scene exports them,
tools/stomp3d/bake.py bakes tools/chassis*/. The kind of object follows the reference photos in the research notes; every
line, glyph and letter here is drawn by this code. MIT, (c) 2026 GreasyCratez."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "stomp3d"))
import stomp3d  # noqa: E402
import gc_mark  # noqa: E402
import skin     # noqa: E402
import lettering as L  # noqa: E402
import spec     # noqa: E402

BOLD = os.path.join(HERE, "fonts", "TitilliumWeb-Bold.ttf")

# ---- colours ------------------------------------------------------------------------------------------------------
STEEL_TOP, STEEL = (33, 37, 50), (26, 29, 39)
RIM_DARK = (13, 14, 18)
INK = (236, 237, 240)
FAINT = (128, 134, 150)
CHAMP = (196, 178, 130)                 # thin rules and rings
PLATE = (232, 222, 192)                 # the touch plates: pale champagne metal
RED = (196, 52, 98)
GLASS, RIMW = (6, 8, 12), (150, 154, 166)
WHITE, BLACK = (234, 234, 230), (17, 18, 21)

_disc = dict(shape="discflute", skirt=BLACK, cap_color=WHITE, rough=.34, coat=.45, cap_rough=.30)
STYLES = {"big": dict(_disc, height=.34, cap=.82, flutes=52, depth=.055),
          "disc": dict(_disc, height=.27, cap=.76, flutes=30, depth=.07),
          "trim": dict(shape="trim", height=.30, skirt=(20, 21, 24), rough=.36, coat=.3)}
PTR = {"big": dict(width=8.0), "disc": dict(width=5.6), "trim": dict(width=3.2, color=(214, 216, 222))}

# ---- the PANEL page --------------------------------------------------------------------------------------------------
BOX = (12, 70, 810, 486)
DECKBOX = (836, 14, 434, 600)
DECK_X = (900, 1002, 1104, 1206)
DECK_Y = (96, 240, 384, 528)
KNOB_DECK = 58
SIDE_Y = (116, 248, 380, 512)
KNOB_SIDE = 52


def at(x, y):
    return (BOX[0] + x * BOX[2], BOX[1] + y * BOX[3])


# the object's own knobs: id -> (parameter, x, y, size, style)
OBJ = [("strength", .061, .298, 42, "trim"), ("external", .056, .398, 44, "disc"), ("warp", .180, .290, 44, "disc"),
       ("interfere", .179, .437, 44, "disc"), ("activation", .178, .602, 44, "disc"), ("tones", .272, .602, 44, "disc"),
       ("wake_cv", .178, .735, 44, "disc"), ("tones_cv", .272, .735, 44, "disc"), ("tonic", .309, .422, 66, "big"),
       ("fine", .372, .243, 42, "trim"), ("time_fine", .440, .243, 42, "trim"), ("flutter", .522, .165, 44, "disc"),
       ("time", .472, .398, 70, "big"), ("decay", .562, .550, 44, "disc"), ("time_cv", .468, .737, 44, "disc"),
       ("decay_cv", .556, .737, 44, "disc"), ("absorb", .638, .755, 44, "disc"), ("blend", .787, .172, 44, "disc"),
       ("level", .856, .250, 42, "trim"), ("filter", .774, .398, 70, "big"), ("speed", .764, .737, 44, "disc"),
       ("angle", .856, .737, 44, "disc"), ("filter_cv", .946, .737, 44, "disc")]
# plates: id -> (x, y, size, round)
PLATES_PANEL = {"gate1": (.245, .230, 48, False), "gate2": (.636, .195, 48, False), "gate3": (.585, .318, 48, False),
                "gate4": (.670, .345, 48, False), "gate5": (.905, .490, 48, False), "gate6": (.050, .672, 48, False),
                "bridge1": (.066, .540, 52, True), "bridge2": (.357, .698, 52, True), "bridge3": (.405, .565, 52, True),
                "bridge4": (.700, .580, 52, True), "bridge5": (.945, .378, 52, True)}
TOP_JACKS = (.046, .125, .193, .288, .352, .447, .710, .854, .954)
LOW_JACKS = (.044, .105, .182, .272, .340, .440, .498, .556, .636, .748, .808, .876, .954)
LAMP_XY = at(.810, .686)
SOCK_R = 15.5

# deck: (parameter, label)
DECK = [[("tonic", "tonic"), ("tones", "tones"), ("activation", "wake"), ("interfere", "crackle")],
        [("time", "time"), ("decay", "decay"), ("filter", "filter"), ("absorb", "absorb")],
        [("blend", "blend"), ("speed", "speed"), ("angle", "angle"), ("level", "level")],
        [("fine", "fine"), ("warp", "warp"), ("flutter", "flutter"), ("drone", "drone")]]

# ---- TOUCH / PATCH / VOICE -------------------------------------------------------------------------------------------
PAGEBOX = (12, 12, 1256, 604)
BRIDGE_X = tuple(150 + 205 * i for i in range(5))
GATE_X = tuple(112 + 180 * i for i in range(6))
TOUCH_Y = (172, 420)
BRIDGE_D, GATE_D = 116, 124
SIDE_X = 1190
TOUCH_SIDE = [("pressure", "pressure"), ("latch", "latch"), ("drift", "drift"), ("clear", "untouch")]
PATCH_X0, PATCH_W, PATCH_Y0, PATCH_H = 156, 72, 128, 65
PATCH_SIDE = [("wake_cv", "wake cv"), ("tones_cv", "tones cv"), ("time_cv", "time cv"), ("filter_cv", "filter cv")]
PCOL = (168, 480, 800, 1112)
PHALF = 146
PROW = (172, 286, 400, 514)
VOICE = [("outside", [("strength", "strength"), ("outside", "source"), ("external", "external"), ("grit", "grit")]),
         ("the loop", [("time_fine", "time fine"), ("decay_cv", "decay cv"), ("glide", "glide"), ("key_track", "key track")]),
         ("keys", [("attack", "attack"), ("release", "release"), ("velocity", "velocity"), ("octave", "octave")]),
         ("and", [("key_sync", "stir sync"), ("touch_time", "touch time"), ("bend", "bend"), ("clear_patch", "unpatch")])]
KNOB_V = 58


def patch_xy(s, d):
    return PATCH_X0 + PATCH_W * (d + .5), PATCH_Y0 + PATCH_H * (s + .5)


def scene(slabs, **kw):
    kw.setdefault("camera", dict(zoom=.985, sy=-.003, tilt=8.0))
    return stomp3d.Scene(slabs=slabs, styles=STYLES, desk_value=.9, **kw)


def steel(ident, rect, height, **kw):
    return dict(id=ident, rect=list(rect), height=height, radius=10, color=STEEL_TOP, color2=STEEL, finish="powder", bevel=.04,
                finish_opts=dict(rough=.50, coat=.06, spec=.30, bump=.10, scale=110), ink_glow=.20, **kw)


def rect_pts(cx, cy, s, r=5):
    out = []
    a = s / 2
    for ox, oy, a0 in ((a - r, a - r, 0), (-a + r, a - r, 90), (-a + r, -a + r, 180), (a - r, -a + r, 270)):
        for i in range(7):
            t = math.radians(a0 + 15 * i)
            out.append((cx + ox + r * math.cos(t), cy + oy + r * math.sin(t)))
    return out


def disc_pts(cx, cy, d, n=56):
    return [(cx + d / 2 * math.cos(math.tau * i / n), cy + d / 2 * math.sin(math.tau * i / n)) for i in range(n)]


def plate(sc, slab, cx, cy, d, rnd):
    pr = sc.print
    pts = disc_pts(cx, cy, d) if rnd else rect_pts(cx, cy, d)
    ring = disc_pts(cx, cy, d + 9) if rnd else rect_pts(cx, cy, d + 10, 8)
    pr.d.line(ring + ring[:1], fill=INK + (255,) if not rnd else CHAMP + (255,), width=1.6, caps=False)
    sc.plate(slab, [[pts]], .034, PLATE, metal=.55, rough=.32, coat=.3, bevel=.006)


# ---- little drawings ----------------------------------------------------------------------------------------------
def line(pr, pts, col=INK, w=1.8):
    pr.d.line(pts, fill=col + (255,), width=w)


def arrow(pr, x, y, dx, dy, col=INK, s=8.0, w=1.8):
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    line(pr, [(x - ux * s - uy * s * .6, y - uy * s + ux * s * .6), (x, y), (x - ux * s + uy * s * .6, y - uy * s - ux * s * .6)], col, w)


def ring(pr, x, y, r, col=INK, w=1.6):
    pts = disc_pts(x, y, 2 * r, 40)
    pr.d.line(pts + pts[:1], fill=col + (255,), width=w, caps=False)


def stick(pr, x0, y0, x1, y1, ticks, col=INK, ends=True):
    """our hatched stick: a line, crossed strokes, small knots at the ends"""
    line(pr, [(x0, y0), (x1, y1)], col, 1.6)
    ux, uy = x1 - x0, y1 - y0
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    for t, lean in ticks:
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        line(pr, [(px - uy * 7 + ux * lean, py + ux * 7 + uy * lean), (px + uy * 7 - ux * lean, py - ux * 7 - uy * lean)], col, 1.6)
    if ends:
        ring(pr, x0, y0, 3.2, col)
        ring(pr, x1, y1, 3.2, col)


def plus_minus(pr, x, y):
    for dx, plus in ((-22, False), (22, True)):
        ring(pr, x + dx, y, 7, INK, 1.4)
        line(pr, [(x + dx - 3.5, y), (x + dx + 3.5, y)], INK, 1.4)
        if plus:
            line(pr, [(x + dx, y - 3.5), (x + dx, y + 3.5)], INK, 1.4)


def spiral(pr, x, y):
    for k, r in enumerate((21, 26, 31)):
        pr.d.arc([x - r, y - r - k, x + r, y + r - k], 70 + 14 * k, 330 - 10 * k, fill=INK + (255,), width=1.7)


def slot(pr, x, y, w, col):
    pr.d.rounded_rectangle([x - w / 2, y - 4, x + w / 2, y + 4], radius=4, fill=col + (255,))


def panel_art(sc):
    pr = sc.print
    P = lambda *q: [at(x, y) for x, y in q]  # noqa: E731
    x0, y0, w, h = BOX
    pr.d.rounded_rectangle([x0 + 3, y0 + 3, x0 + w - 3, y0 + h - 3], radius=9, outline=RIM_DARK + (255,), width=6)
    # champagne rings under the top jacks, white tiles under the patch inputs
    for x in (.046, .125, .193, .288, .352, .447, .854, .954):
        ring(pr, *at(x, .142), SOCK_R + 3.5, CHAMP, 3.0)
    for x, y in [(.710, .142)] + [(x, .860) for x in (.182, .272, .440, .556, .636, .808, .954)]:
        cx, cy = at(x, y)
        pr.d.rounded_rectangle([cx - 22, cy - 24, cx + 22, cy + 24], radius=3, fill=(226, 228, 232, 255))
    for x in (.044, .105, .340, .498, .748, .876):
        ring(pr, *at(x, .860), SOCK_R + 3.5, CHAMP, 2.4)
    # white circuit lines, bends at 45 degrees
    for q in (((.030, .236), (.030, .315), (.045, .340), (.125, .340), (.140, .320), (.140, .236)),
              ((.046, .175), (.046, .186)), ((.125, .175), (.125, .186)),
              ((.193, .175), (.193, .235), (.180, .255), (.180, .290)),
              ((.180, .290), (.196, .340), (.262, .340), (.290, .398), (.309, .398)),
              ((.256, .280), (.256, .340), (.290, .398), (.309, .398)),
              ((.372, .243), (.372, .300), (.350, .330), (.309, .398)),
              ((.440, .243), (.440, .300), (.472, .398)),
              ((.447, .160), (.468, .165), (.522, .165), (.522, .280), (.500, .310), (.472, .398)),
              ((.605, .205), (.590, .205), (.555, .262), (.555, .300), (.515, .398), (.472, .398)),
              ((.560, .318), (.545, .340), (.530, .398), (.472, .398)),
              ((.472, .470), (.472, .510)),
              ((.472, .570), (.480, .582), (.480, .700), (.496, .720), (.498, .840)),
              ((.670, .375), (.670, .398), (.690, .430), (.730, .430)),
              ((.897, .478), (.880, .455), (.820, .430)),
              ((.774, .470), (.774, .560), (.795, .595), (.935, .595), (.954, .622), (.954, .720)),
              ((.710, .175), (.740, .175), (.787, .175)),
              ((.050, .640), (.050, .620), (.070, .600), (.085, .600), (.105, .610)),
              ((.182, .790), (.182, .830)), ((.272, .790), (.272, .830)), ((.556, .590), (.556, .690)),
              ((.468, .790), (.455, .815), (.440, .830)), ((.556, .790), (.556, .830)), ((.638, .790), (.636, .830)),
              ((.764, .790), (.790, .815), (.808, .830)), ((.946, .790), (.954, .830))):
        line(pr, P(*q))
    # the normals: champagne arrows
    for q in (((.352, .095), (.352, .085), (.368, .058), (.430, .058), (.447, .085), (.447, .098)),
              ((.876, .918), (.876, .962), (.936, .962), (.936, .918))):
        line(pr, P(*q), CHAMP, 2.4)
        (a, b), (c, d) = P(q[-2], q[-1])
        arrow(pr, c, d, c - a, d - b, CHAMP, 9, 2.4)
    for q in (((.158, .150), (.158, .262), (.130, .330), (.130, .480)), ((.402, .150), (.402, .510)),
              ((.402, .650), (.402, .920)), ((.141, .730), (.141, .920)),
              ((.822, .150), (.822, .300), (.975, .300)), ((.705, .930), (.705, .668), (.900, .668), (.900, .930))):
        line(pr, P(*q), CHAMP, 2.0)
    for x, y in ((.085, .400), (.372, .485), (.694, .058)):
        a, b = at(x, y), at(x + .050, y)
        line(pr, [a, b], CHAMP, 2.2)
        arrow(pr, b[0], b[1], 1, 0, CHAMP, 8, 2.2)
    for x, y in ((.105, .370), (.380, .455)):
        L.draw(pr, *at(x, y), 13, "t/f", CHAMP + (255,), note=False)
    # the four red dots and their rays
    cx, cy = at(.118, .668)
    for dx, dy in ((0, -9), (-8, 0), (8, -2), (1, 8)):
        pr.d.ellipse([cx + dx - 3.6, cy + dy - 3.6, cx + dx + 3.6, cy + dy + 3.6], fill=RED + (255,))
    for q in (((.083, .672), (.100, .672)), ((.052, .840), (.108, .700)), ((.135, .655), (.150, .635)),
              ((.133, .690), (.160, .718)), ((.122, .645), (.158, .598))):
        line(pr, P(*q), INK, 1.6)
    # glyphs
    stick(pr, *at(.082, .505), *at(.103, .460), [(.42, 4), (.62, 4)])
    stick(pr, *at(.368, .642), *at(.384, .555), [(.30, 3), (.45, -3), (.60, 3), (.75, -3)])
    stick(pr, *at(.443, .640), *at(.425, .590), [(.3, 0)], ends=False)
    stick(pr, *at(.618, .545), *at(.683, .568), [(.20, 4), (.36, 4), (.52, 4), (.68, 4)])
    stick(pr, *at(.862, .300), *at(.918, .360), [(.45, 5), (.60, 5), (.75, 5)])
    stick(pr, *at(.644, .430), *at(.700, .515), [(.55, 3), (.68, 3)])
    stick(pr, *at(.700, .435), *at(.648, .505), [])
    for x, y in ((.180, .668), (.270, .668), (.466, .668), (.556, .668), (.946, .668)):
        plus_minus(pr, *at(x, y))
    for x, ax in ((.046, .060), (.193, .163), (.447, .464)):
        a = at(ax, .050)
        line(pr, [(a[0], a[1]), (a[0] + 16, a[1] + 16)])
        arrow(pr, a[0] + 16, a[1] + 16, 1, 1, INK, 7)
    for ax, ay in ((.137, .078), (.866, .070), (.922, .058)):
        a = at(ax, ay)
        line(pr, [(a[0], a[1]), (a[0] + 15, a[1] - 15)])
        arrow(pr, a[0] + 15, a[1] - 15, 1, -1, INK, 7)
    wave = [at(.270, .070), at(.284, .044), at(.300, .078), at(.312, .060)]
    line(pr, wave)
    for x in (.044, .105):
        a = at(x, .775)
        line(pr, [(a[0] - 11, a[1] + 8), (a[0] + 7, a[1] - 8), (a[0] + 7, a[1] + 8), (a[0] + 13, a[1] + 8)])
    a = at(.764, .655)
    pr.d.arc([a[0] - 26, a[1] - 8, a[0] + 26, a[1] + 34], 195, 345, fill=INK + (255,), width=2.0)
    for x in (.748, .870):
        a = at(x, .796)
        line(pr, [(a[0] - 12, a[1] + 6), (a[0] - 5, a[1] - 6), (a[0] + 3, a[1] - 6), (a[0] + 12, a[1] + 6)])
    spiral(pr, *at(.748, .860))
    for x, y, col in ((.062, .780, (86, 90, 100)), (.474, .585, (214, 130, 52)), (.842, .505, (214, 130, 52)), (.858, .365 + .03, (86, 90, 100))):
        slot(pr, *at(x, y), 34, col)
    slot(pr, *LAMP_XY, 40, (60, 30, 34))
    # names, in our scratched hand
    for x, y, t, hh in ((.082, .208, "strength", 16), (.318, .305, "tonic", 16), (.212, .513, "wake", 16), (.300, .513, "tones", 16),
                        (.474, .540, "time", 17), (.566, .457, "decay", 16), (.648, .6636, "absorb", 16), (.832, .570, "filter", 16),
                        (.710, .222, "blend", 17), (.927, .247, "level", 16), (.904, .096, "out", 16),
                        (.340, .925, "v/oct", 16)):
        L.draw(pr, *at(x, y), hh, t, INK + (255,))
    L.draw(pr, *at(.612, .072), 27, "covenz", INK + (255,), weight=3.0)
    for x in (.533, .691):
        a = at(x, .072)
        d = -1 if x < .6 else 1
        line(pr, [(a[0] - d * 2, a[1]), (a[0] + d * 12, a[1])])
        arrow(pr, a[0] + d * 12, a[1], d, 0, INK, 6)


def screws(rect, xs=(.035, .50, .965), ys=(.050, .945)):
    return [(rect[0] + x * rect[2], rect[1] + y * rect[3]) for x in xs for y in ys]



def common(sc, widgets):
    skin.scene(sc, [w for w in widgets if w["kind"] in ("knob", "button", "led")], BOLD, window=GLASS, rim=RIMW, key=(200, 203, 212))


def _panel(widgets):
    socks = [(*at(x, .142), SOCK_R) for x in TOP_JACKS] + [(*at(x, .860), SOCK_R) for x in LOW_JACKS]
    sc = scene([steel("box", BOX, .55, screws=screws(BOX, ys=(.052, .945)), sockets=socks), steel("deck", DECKBOX, .24)])
    pr = sc.print
    panel_art(sc)
    for pid, (x, y, d, rnd) in PLATES_PANEL.items():
        plate(sc, "box", *at(x, y), d, rnd)
    dx0, dy0, dw, dh = DECKBOX
    pr.d.rounded_rectangle([dx0 + 3, dy0 + 3, dx0 + dw - 3, dy0 + dh - 3], radius=9, outline=RIM_DARK + (255,), width=6)
    for i, sx in enumerate((951, 1053, 1155)):
        line(pr, [(sx, 40), (sx, 200 + 40 * i), (sx + (3, -3, 3)[i], 206 + 40 * i), (sx + (3, -3, 3)[i], 588)], CHAMP, 1.4)
    for x, names in zip(DECK_X, DECK):
        for r, (p, lab) in enumerate(names):
            L.draw(pr, x, DECK_Y[r] - 54 - (0 if p != "drone" else -6), min(19.0, 80.0 / L.width(lab, 1.0)), lab, INK + (255,))
    pr.mark(gc_mark, DECK_X[3], 582, 66, INK)
    common(sc, widgets)
    return sc


def page_slab(**kw):
    return steel("box", PAGEBOX, .34, screws=[(28, 28), (1252, 26), (28, 600), (1252, 600)], **kw)


def rim(pr):
    x, y, w, h = PAGEBOX
    pr.d.rounded_rectangle([x + 3, y + 3, x + w - 3, y + h - 3], radius=9, outline=RIM_DARK + (255,), width=6)


def _touch(widgets):
    sc = scene([page_slab()], camera=dict(zoom=.99, sy=0.0, tilt=5.0))
    pr = sc.print
    rim(pr)
    L.draw(pr, 560, 56, 30, "touch a bridge and a gate", INK + (255,))
    # the body between them: one champagne thread, a stub to every plate
    line(pr, [(90, 300), (1076, 300)], CHAMP, 2.0)
    for x in BRIDGE_X:
        line(pr, [(x, TOUCH_Y[0] + 98), (x, 286), (x + 14, 300)], CHAMP, 2.0)
        ring(pr, x + 14, 300, 4, INK)
    for x in GATE_X:
        line(pr, [(x - 14, 300), (x, 314), (x, TOUCH_Y[1] - 72)], INK, 1.8)
        arrow(pr, x, TOUCH_Y[1] - 72, 0, 1, INK, 8)
    for i, (x, n) in enumerate(zip(BRIDGE_X, spec.BRIDGES)):
        plate(sc, "box", x, TOUCH_Y[0], BRIDGE_D, True)
        L.draw(pr, x, TOUCH_Y[0] + 80, 22, n, INK + (255,))
        stick(pr, x + 66, TOUCH_Y[0] + 30, x + 92, TOUCH_Y[0] - 30, [(.35 + .13 * k, 3 if i % 2 else -3) for k in range(i % 3 + 2)])
    for x, n in zip(GATE_X, spec.GATES):
        plate(sc, "box", x, TOUCH_Y[1], GATE_D, False)
        L.draw(pr, x, TOUCH_Y[1] + 92, 22, n, INK + (255,))
    L.draw(pr, 118, 56, 20, "bridges", CHAMP + (255,))
    L.draw(pr, 1020, 562, 20, "gates", CHAMP + (255,))
    line(pr, [(1108, 50), (1108, 578)], CHAMP, 1.6)
    for r, (p, lab) in enumerate(TOUCH_SIDE):
        L.draw(pr, SIDE_X, SIDE_Y[r] - 52, 18, lab, INK + (255,))
    pr.mark(gc_mark, 1000, 58, 100, INK)
    common(sc, widgets)
    return sc


def two_lines(name):
    a = name.lower().split(" ")
    return a if len(a) == 2 else [a[0], ""]


def _patch(widgets):
    sc = scene([page_slab()], camera=dict(zoom=.99, sy=0.0, tilt=5.0))
    pr = sc.print
    rim(pr)
    for d, name in enumerate(spec.DESTS):
        x = PATCH_X0 + PATCH_W * (d + .5)
        a, b = two_lines(name)
        pr.text((x, 82), a, BOLD, 19, INK, track=.2)
        if b:
            pr.text((x, 105), b, BOLD, 19, INK, track=.2)
        line(pr, [(x, 118), (x, PATCH_Y0 + 6)], CHAMP, 1.4)
    for s, name in enumerate(spec.SOURCES):
        y = PATCH_Y0 + PATCH_H * (s + .5)
        L.draw(pr, 90, y, 20, name.lower(), INK + (255,))
        line(pr, [(148, y), (PATCH_X0 + PATCH_W * 13, y)], (76, 82, 100), 1.6)
    L.draw(pr, 90, 66, 16, "from", CHAMP + (255,))
    L.draw(pr, 560, 46, 18, "into", CHAMP + (255,))
    # the two cords that are there until something else is plugged in
    for s, d in ((4, 2), (5, 12)):
        x, y = patch_xy(s, d)
        pts = rect_pts(x, y, 52, 10)
        line(pr, pts + pts[:1], CHAMP, 2.2)
    pr.text((600, 598 - 3), "champagne squares are wired already: a cord into that input replaces them", BOLD, 22, CHAMP, track=.3)
    line(pr, [(1104, 40), (1104, 578)], CHAMP, 1.6)
    for r, (p, lab) in enumerate(PATCH_SIDE):
        L.draw(pr, SIDE_X, SIDE_Y[r] - 52, 18, lab, INK + (255,))
    pr.mark(gc_mark, 1024, 48, 92, INK)
    common(sc, widgets)
    return sc


def _voice(widgets):
    sc = scene([page_slab()], camera=dict(zoom=.99, sy=0.0, tilt=5.0))
    pr = sc.print
    rim(pr)
    for i, (title, items) in enumerate(VOICE):
        x = PCOL[i]
        L.draw(pr, x, 72, 28, title, INK + (255,))
        line(pr, [(x - 130, 104), (x + 130, 104)], CHAMP, 2.0)
        ring(pr, x - 136, 104, 4)
        ring(pr, x + 136, 104, 4)
        if i:
            line(pr, [(x - 160, 60), (x - 160, 560)], (76, 82, 100), 1.8)
        for r, (p, lab) in enumerate(items):
            y = PROW[r]
            if spec.P[spec.INDEX[p]][2] in (spec.B, spec.A):
                L.draw(pr, x - 58, y, 20, lab, INK + (255,))
            else:
                L.draw(pr, x + 55, y - 21, 18, lab, INK + (255,))
    pr.mark(gc_mark, 640, 584 - 8, 92, INK)
    common(sc, widgets)
    return sc


def build(page, widgets):
    return {"panel": _panel, "touch": _touch, "patch": _patch, "voice": _voice}[page](widgets)
