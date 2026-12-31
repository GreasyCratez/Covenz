#!/usr/bin/env python3
"""Covenz skin: writes the Plugin Skins folder (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

  PANEL  the steel panel (its knobs, plates and lamp live where they sit on it) and a deck with four Q-Link columns.
  TOUCH  five bridges and six gates as large plates, pressure / latch / drift / clear.
  PATCH  seven sources by thirteen inputs, and the four CV trimmers.
  VOICE  the outside source, the loop's trims, the keys.

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--scene <dir> [--page touch]]
MIT, (c) 2026 GreasyCratez.
"""
import argparse
import json
import math
import os
import shutil
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, button_data, knob_overlay_data, menu_overlay_data, overlay_component)  # noqa: E402
import face3d as F  # noqa: E402
import spec        # noqa: E402
import stomp3d     # noqa: E402
import skin        # noqa: E402

PAGES = ("panel", "touch", "patch", "voice")
CHASSIS = {p: "chassis" if p == "panel" else "chassis_" + p for p in PAGES}
VALUE_COL = (232, 236, 246)
P = spec.INDEX
R = "%d %d %d %d"
BGC = "ff4a3424"
CHOICES = {p[0]: p[4] for p in spec.P if p[2] == spec.C}
BOOLS = [p[0] for p in spec.P if p[2] in (spec.B, spec.A)]
with_dump = {}

# Q-Link columns, top to bottom
COLUMNS = {
    "panel": [[p for p, _ in col] for col in F.DECK],
    "touch": [[p for p, _ in F.TOUCH_SIDE]],
    "patch": [[p for p, _ in F.PATCH_SIDE]],
    "voice": [[p for p, _ in items] for _, items in F.VOICE],
}
KEYTEXT = {"drone": ("OFF", "ON"), "latch": ("OFF", "ON"), "clear": ("CLEAR", "CLEAR"), "key_track": ("OFF", "ON"),
           "key_sync": ("OFF", "ON"), "clear_patch": ("PULL", "PULL")}


def H(p):
    return "Parameter %d" % P[p]


def knob(wg, p, cx, cy, d, style, wy=None, wx=None, ww=88, idp=""):
    wg.append(dict(kind="knob", id=idp + p, param=p, cx=cx, cy=cy, size=d, style=style, wy=wy, wx=wx if wx is not None else cx,
                   ww=ww, wh=30, overlay="menu overlay" if p in CHOICES else "knob overlay"))


def key(wg, p, cx, cy):
    t = KEYTEXT[p]
    wg.append(dict(kind="button", id=p, param=p, cx=cx, cy=cy, w=84, h=50, sizes=[22], text=t[0], text_on=t[1], lit=(255, 128, 186),
                   ink=(16, 18, 26), ink_on=(44, 0, 22), off="key_%s_off.png" % p, on="key_%s_on.png" % p, pad=8, pad_y=8,
                   pure=1.0, glow=.75))


def plate(wg, p, cx, cy, d, rnd, ident):
    wg.append(dict(kind="plate", id=ident, param=p, cx=cx, cy=cy, d=d, round=rnd))


def page_widgets(page):
    wg = []
    if page == "panel":
        for p, x, y, d, style in F.OBJ:
            cx, cy = F.at(x, y)
            knob(wg, p, cx, cy, d, style, idp="face_")
        for p, (x, y, d, rnd) in F.PLATES_PANEL.items():
            cx, cy = F.at(x, y)
            plate(wg, p, cx, cy, d, rnd, "face_" + p)
        wg.append(dict(kind="led", id="lamp", param="drone", cx=F.LAMP_XY[0], cy=F.LAMP_XY[1], colors=[(255, 70, 40)], frames=2,
                       strip="lamp.png", r=7.0, glow_box=64))
        for cx, col in zip(F.DECK_X, F.DECK):
            for r, (p, _) in enumerate(col):
                cy = F.DECK_Y[r]
                if p in BOOLS:
                    key(wg, p, cx, cy + 6)
                else:
                    knob(wg, p, cx, cy, F.KNOB_SIDE, "disc", wy=cy + 49, ww=84)
    elif page == "touch":
        for i, x in enumerate(F.BRIDGE_X):
            plate(wg, "bridge%d" % (i + 1), x, F.TOUCH_Y[0], F.BRIDGE_D, True, "bridge%d" % (i + 1))
        for i, x in enumerate(F.GATE_X):
            plate(wg, "gate%d" % (i + 1), x, F.TOUCH_Y[1], F.GATE_D, False, "gate%d" % (i + 1))
        for r, (p, _) in enumerate(F.TOUCH_SIDE):
            cy = F.SIDE_Y[r]
            if p in BOOLS:
                key(wg, p, F.SIDE_X, cy + 6)
            else:
                knob(wg, p, F.SIDE_X, cy, F.KNOB_SIDE, "disc", wy=cy + 47, ww=88)
    elif page == "patch":
        for s in range(len(spec.SOURCES)):
            for d in range(len(spec.DESTS)):
                x, y = F.patch_xy(s, d)
                p = "patch_%d_%d" % (s + 1, d + 1)
                wg.append(dict(kind="cord", id=p, param=p, cx=x, cy=y, src=s))
        for r, (p, _) in enumerate(F.PATCH_SIDE):
            cy = F.SIDE_Y[r]
            knob(wg, p, F.SIDE_X, cy, F.KNOB_SIDE, "disc", wy=cy + 47, ww=88)
    else:
        for x, (_, items) in zip(F.PCOL, F.VOICE):
            for r, (p, _) in enumerate(items):
                y = F.PROW[r]
                if p in BOOLS:
                    key(wg, p, x + 56, y)
                else:
                    knob(wg, p, x - 58, y, F.KNOB_V, "disc", wy=y + 19, wx=x + 55, ww=108)
    return wg


def place(ch, wg):
    face = skin.place(ch, [w for w in wg if w["kind"] in ("knob", "button", "led")])
    for w in wg:
        if w["kind"] in ("plate", "cord"):
            x, y = ch.at(w["cx"], w["cy"])
            if w["kind"] == "plate":
                sl = ch.slab_at(w["cx"], w["cy"])
                scale = (ch.at(w["cx"] + 50, w["cy"], sl)[0] - ch.at(w["cx"] - 50, w["cy"], sl)[0]) / 100.0
                d = int(round(w["d"] * scale))
                bw = max(48, d + 12)
                face.append(dict(w, px=d, box=[int(round(x - bw / 2)), int(round(y - bw / 2)), bw, bw],
                                 on="plate_%d_%s_on.png" % (d, "o" if w["round"] else "s"), off="clear.png", pcx=x, pcy=y))
            else:
                face.append(dict(w, box=[int(round(x)) - 34, int(round(y)) - 30, 68, 60], on="cord_%d_on.png" % w["src"], off="cord_off.png"))
    return face


def even(ch, page, face):
    """One width, top and foot for each Q-Link column, the printed names inside the touch cells: the MPC's frame then sits
    evenly round controls and names alike."""
    for i, names in enumerate(COLUMNS[page]):
        mine = [w for w in face if w["param"] in names and w["kind"] in ("knob", "button") and not w["id"].startswith("face_")]
        x0, y0, x1, y1, slab = FRAME[page][i]
        mid, half = (x0 + x1) / 2, (x1 - x0) / 2
        sx = [int(round(ch.at(mid + d, (y0 + y1) / 2, slab)[0])) for d in (-half + 4, half - 4)]
        for w in mine:
            bx, by, bw, bh = w.get("cell") or w["box"]
            top, foot = by, by + bh
            if w is mine[0]:                                      # the column's top takes in the first name
                top = min(top, int(round(ch.at(mid, y0 + 4, slab)[1])))
            else:
                top = min(top, int(round(ch.at(mid, w["cy"] - {"panel": 64, "voice": 30}.get(page, 61), slab)[1])))
                prev = mine[mine.index(w) - 1]
                pb = prev.get("cell") or prev["box"]
                top = max(top, pb[1] + pb[3])
            if w is mine[-1]:                                     # and every column ends on the same line
                foot = max(foot, int(round(ch.at(mid, y1 - 2, slab)[1])))
            if w["kind"] == "knob":
                w["cell"] = [sx[0], top, sx[1] - sx[0], foot - top]
                w["knob"] = [w["knob"][0] + bx - sx[0], w["knob"][1] + by - top] + list(w["knob"][2:])
                w["value"] = [w["value"][0] + bx - sx[0], w["value"][1] + by - top] + list(w["value"][2:])
            else:
                w["pad_to"] = (bx - sx[0], by - top, sx[1] - sx[0], foot - top)
                w["box"] = [sx[0], top, sx[1] - sx[0], foot - top]


def plate_image(d, rnd, box):
    """the light of a touched plate: a warm sheen on the metal and a halo round it"""
    S = 4
    n = box * S
    a = (box - d) / 2 * S
    shape = lambda dr, grow, **kw: (dr.ellipse if rnd else lambda xy, **k: dr.rounded_rectangle(xy, radius=7 * S, **k))(  # noqa: E731
        [a - grow, a - grow, n - a + grow, n - a + grow], **kw)
    glow = Image.new("L", (n, n), 0)
    shape(ImageDraw.Draw(glow), 2 * S, outline=255, width=7 * S)
    glow = glow.filter(ImageFilter.GaussianBlur(3 * S))
    im = Image.new("RGBA", (n, n), (255, 60, 140, 0))
    im.putalpha(glow)
    top = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dr = ImageDraw.Draw(top)
    shape(dr, -S, fill=(255, 248, 251, 196))
    shape(dr, 2 * S, outline=(255, 92, 160, 255), width=int(3.6 * S))
    r = 7 * S
    dr.ellipse([n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r], fill=(236, 62, 132, 255))
    im.alpha_composite(top)
    return im.resize((box, box), Image.LANCZOS)


def cord_image(col, on):
    """one patch point: a small jack; with a cord in, a white plug with its cord falling away"""
    S = 4
    w, h = 68 * S, 60 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = lambda x, y, r, **kw: d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], **kw)  # noqa: E731
    if on:
        d.rounded_rectangle([5 * S, 3 * S, 63 * S, 57 * S], radius=12 * S, fill=(255, 96, 164, 40), outline=(255, 134, 188, 255), width=2 * S)
        d.arc([30 * S, 12 * S, 70 * S, 64 * S], 100, 190, fill=col + (255,), width=6 * S)
        c(34, 30, 16, fill=(240, 240, 236, 255))
        c(34, 30, 10, fill=col + (255,))
        c(31, 27, 3, fill=(255, 255, 255, 220))
    else:
        c(34, 30, 13, fill=(92, 98, 112, 255))
        c(34, 30, 11, fill=(188, 192, 200, 255))
        c(34, 30, 7, fill=(58, 62, 74, 255))
        c(34, 30, 4.5, fill=(8, 9, 12, 255))
    return im.resize((68, 60), Image.LANCZOS)


CORD_COL = [(214, 130, 52), (196, 52, 98), (84, 150, 196), (200, 180, 120), (110, 168, 120), (150, 112, 196), (222, 224, 230)]


def padded(im, pad):
    out = Image.new("RGBA", pad[2:], (0, 0, 0, 0))
    out.paste(im, pad[:2])
    return out


def parts(page, ch, face, save):
    skin.save_parts(ch, [w for w in face if w["kind"] in ("button", "led")], save, {}, F.BOLD)
    for w in face:                                        # widen the keys' pictures to their column
        if "pad_to" in w:
            for k in ("on", "off"):
                save(w[k], padded(Image.open(os.path.join(save.out, w[k])).convert("RGBA"), w["pad_to"]))
    done = set()
    for w in face:
        if w["kind"] == "knob":
            w["strip"] = "ptr_%s_%s_%d.png" % (page, w["style"], w["size"])
            if w["strip"] not in done:
                done.add(w["strip"])
                opt = dict(color=(242, 243, 240), edge=None)
                opt.update(F.PTR[w["style"]])
                save(w["strip"], ch.pointer_strip(w["style"], w["size"], sweep=280.0, **opt))
        elif w["kind"] == "plate" and w["on"] not in done:
            done.add(w["on"])
            save(w["on"], plate_image(w["px"], w["round"], w["box"][2]))
        elif w["kind"] == "cord" and w["on"] not in done:
            done.add(w["on"])
            save(w["on"], cord_image(CORD_COL[w["src"]], True))
            save("cord_off.png", cord_image(CORD_COL[w["src"]], False))


def hatch(bg, face):
    """the face of the touch plates, laid over the baked metal: clean champagne, a soft sheen, a very fine hatch"""
    S = 3
    for w in face:
        if w["kind"] != "plate":
            continue
        d = w["px"] - 5
        n = d * S
        g = Image.new("RGB", (64, 64))
        px = g.load()
        for y in range(64):
            for x in range(64):
                t = (x + y) / 126.0
                shine = math.exp(-((t - .34) / .17) ** 2)
                c = [a + (b - a) * t for a, b in zip((236, 227, 198), (204, 190, 152))]
                px[x, y] = tuple(int(min(255, v + k * shine)) for v, k in zip(c, (17, 19, 26)))
        tex = g.resize((n, n), Image.BICUBIC).convert("RGBA")
        lines = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lines)
        for k in range(0, n, 2 * S):
            dr.line([(k, 0), (k, n)], fill=(110, 90, 46, 14), width=S)
            dr.line([(0, k + S), (n, k + S)], fill=(255, 252, 236, 22), width=S)
        tex.alpha_composite(lines)
        c = n // 2
        ImageDraw.Draw(tex).ellipse([c - 2 * S, c - 2 * S, c + 2 * S, c + 2 * S], fill=(120, 100, 62, 255))
        m = Image.new("L", (n, n), 0)
        md = ImageDraw.Draw(m)
        (md.ellipse if w["round"] else lambda xy, **kw: md.rounded_rectangle(xy, radius=5 * S, **kw))([0, 0, n - 1, n - 1], fill=242)
        tex.putalpha(m)
        tex = tex.resize((d, d), Image.LANCZOS)
        bg.alpha_composite(tex, (int(round(w["pcx"] - d / 2)), int(round(w["pcy"] - d / 2))))


def page_children(face):
    order = {"led": 0, "plate": 1, "cord": 1, "knob": 2, "button": 3}
    out = []
    for w in sorted(face, key=lambda w_: order[w_["kind"]]):
        remap = [("Data", H(w["param"]))]
        if w["kind"] in ("plate", "cord"):
            out.append(entry(w["id"], "Button", button_data(w["on"], w["off"], 1, 1), R % tuple(w["box"]), "No", "Hide", "Always", remap=remap))
        else:
            out.append(skin.entry_for(w, H, remap))
    return out


FRAME = {"panel": [(F.DECK_X[i] - 50, 24, F.DECK_X[i] + 50, 608, "deck") for i in range(4)],
         "touch": [(F.SIDE_X - 64, 40, F.SIDE_X + 64, 586, "box")],
         "patch": [(F.SIDE_X - 64, 40, F.SIDE_X + 64, 586, "box")],
         "voice": [(x - 144, 134, x + 144, 557, "box") for x in F.PCOL]}


def rects_of(ch, page, face):
    """One frame per Q-Link column, the same 3 px round its cells (which take in the printed names and windows)."""
    out = []
    for names in COLUMNS[page]:
        mine = [w.get("cell") or w["box"] for w in face if w["param"] in names and w["kind"] in ("knob", "button")
                and not w["id"].split(" ", 1)[-1].startswith("face_")]
        x0, y0 = min(v[0] for v in mine), min(v[1] for v in mine)
        x1, y1 = max(v[0] + v[2] for v in mine), max(v[1] + v[3] for v in mine)
        out.append(R % (x0 - 3, y0 - 3, x1 - x0 + 6, y1 - y0 + 6))
    return out


def build_tui(faces, cells, rects):
    defs = list(cells.items())
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), BGC)))
    defs.append(("menu overlay", overlay_component("MenuOverlay", menu_overlay_data(), BGC)))

    def tab(name, i, kids, bg, q):
        return obj(("version", 1), ("tabName", name), ("fnKeyIndex", i), ("fnKeySubIndex", 0),
                   ("componentDefinition", component_definition([], kids, BGC, bg_image=bg)), ("qlinkBoundsData", q))
    tabs = [tab(p.upper(), i, page_children(faces[p]), "bg_%s.png" % p, rects[p]) for i, p in enumerate(PAGES)]
    replacements = [obj(("key", H(n)), ("value", list(c))) for n, c in CHOICES.items()]
    replacements += [obj(("key", H(n)), ("value", ["Off", "On"])) for n in BOOLS]
    names = [k for k, _ in defs]
    if len(set(names)) != len(names):
        sys.exit("make_skin: a definition name is used twice")
    return obj(("pageData", obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []), ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements), ("info", obj(("version", 1), ("type", "CompleteDescription"))), ("tabs", tabs))))


def build_qlinks():
    def qmap(cols):
        m = {}
        for c, params in enumerate(cols):
            for r, p in enumerate(params):
                m[13 + c - 4 * r] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    entries = [obj(("Tab", i + 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(COLUMNS[p]))) for i, p in enumerate(PAGES)]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))), ("Program Mode Q-Links", qmap(COLUMNS["panel"])))


def shown(p):
    """value and unit, as the MPC writes them"""
    q = with_dump.get(P[p])
    return ("%s %s" % (q.get("display", ""), q.get("label") or "")).strip() if q else ""


def norm_of(p):
    q = with_dump.get(P[p])
    return float(q.get("default", 0)) if q else 0.0


def render_preview(bg, face, assets, rects=(), norm=norm_of):
    im = bg.convert("RGBA")
    font = ImageFont.truetype(F.BOLD, 22)
    order = {"led": 0, "plate": 1, "cord": 1, "knob": 2, "button": 3}
    for w in sorted(face, key=lambda w_: order[w_["kind"]]):
        if w["kind"] in ("plate", "cord"):
            im.alpha_composite(assets[w["on"] if norm(w["param"]) >= .5 else w["off"]], tuple(w["box"][:2]) if norm(w["param"]) >= .5 or w["kind"] == "cord" else tuple(w["box"][:2]))
        else:
            skin.preview(im, w, assets, norm, shown(w["param"]), font, VALUE_COL)
    for q in rects:
        x, y, w_, h = map(int, q.split())
        ImageDraw.Draw(im).rounded_rectangle([x, y, x + w_, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--scene")
    ap.add_argument("--page")
    a = ap.parse_args()
    if a.scene:
        page = a.page or "panel"
        F.build(page, page_widgets(page)).export(a.scene)
        return
    with open(a.params, encoding="utf-8") as f:
        dump = json.load(f)["params"]
    with_dump.update(enumerate(dump))
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)
    save.out = a.out

    faces, bgs, rects = {}, {}, {}
    for p in PAGES:
        ch = stomp3d.Chassis(os.path.join(HERE, CHASSIS[p]))
        face = place(ch, page_widgets(p))
        even(ch, p, face)
        for w in face:
            if w["kind"] == "button":
                w["on"], w["off"] = p + "_" + w["on"], p + "_" + w["off"]
        bgs[p] = ch.background().convert("RGBA")
        hatch(bgs[p], face)
        parts(p, ch, face, save)
        bgs[p].convert("RGB").save(os.path.join(a.out, "bg_%s.png" % p), optimize=True)
        faces[p] = face
        rects[p] = rects_of(ch, p, face)

    cells = {}
    for p in PAGES:
        for w in faces[p]:
            w["id"] = "%s %s" % (p, w["id"])
        cells.update(skin.defs([w for w in faces[p] if w["kind"] == "knob"], VALUE_COL, height=24.0))
    tui = build_tui(faces, cells, rects)
    for name, data in (("TUI.json", tui), ("Q-Links.json", build_qlinks())):
        with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(dump_json(data) + "\n")

    if a.preview:
        if os.path.isdir(a.preview):
            shutil.rmtree(a.preview)
        os.makedirs(a.preview)
        demo = dict(bridge3=1, gate4=1, gate1=1, patch_3_10=1, patch_6_9=1, patch_5_2=1)
        dn = lambda p: demo.get(p, norm_of(p))  # noqa: E731
        for p in PAGES:
            for tail, q in (("", ()), (" (Q-Links)", rects[p])):
                render_preview(bgs[p], faces[p], assets, q).convert("RGB").save(os.path.join(a.preview, "Covenz - %s%s.png" % (p.upper(), tail)))
            if p in ("touch", "patch"):
                render_preview(bgs[p], faces[p], assets, (), dn).convert("RGB").save(os.path.join(a.preview, "Covenz - %s (lit).png" % p.upper()))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
