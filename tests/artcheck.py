"""Printed art against itself and the parts: words clear of lines, jacks, screws, knobs and plates on every page,
lines and arrows clear of screws and jacks; then (on the built skin) knob pointers clear of titles by 6 px and every
Q-Link frame round its titles and windows. MIT, (c) 2026 GreasyCratez."""
import json
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT.parents[1] / "tools"))
import make_skin as M  # noqa: E402
import face3d as F     # noqa: E402
import lettering as L  # noqa: E402
import stomp3d         # noqa: E402

BAD = []


def seg_point(a, b, p):
    ax, ay, bx, by = *a, *b
    dx, dy = bx - ax, by - ay
    t = 0 if not (dx or dy) else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(ax + t * dx - p[0], ay + t * dy - p[1])


def seg_box(a, b, box):
    n = int(math.hypot(b[0] - a[0], b[1] - a[1])) + 1
    for i in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
        if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
            return True
    return False


def box_dist(box, p):
    return math.hypot(max(box[0] - p[0], 0, p[0] - box[2]), max(box[1] - p[1], 0, p[1] - box[3]))


def boxes_touch(a, b, air):
    return a[0] - air < b[2] and b[0] - air < a[2] and a[1] - air < b[3] and b[1] - air < a[3]


def art(page):
    words, lines, inside = [], [], [False]
    draw, scene = L.draw, F.scene

    def word(pr, cx, cy, h, text, fill, weight=None, anchor="m", note=True, seed=None):
        inside[0] = True
        w = draw(pr, cx, cy, h, text, fill, weight=weight, anchor=anchor, note=note, seed=seed)
        inside[0] = False
        x = cx - w / 2 if anchor == "m" else cx
        words.append((text, (x - 2, cy - h / 2 - 2, x + w + 2, cy + h / 2 + 2)))
        return w

    def spy_scene(*a, **kw):
        sc = scene(*a, **kw)
        line = sc.print.d.line

        def spy(pts, *la, **lk):
            if not inside[0]:
                lines.append(list(pts))
            return line(pts, *la, **lk)
        sc.print.d.line = spy
        return sc

    L.draw, F.scene = word, spy_scene
    wg = M.page_widgets(page)
    F.build(page, wg)
    L.draw, F.scene = draw, scene

    jacks, screws, parts = [], [], []
    if page == "panel":
        jacks = [(F.at(x, .142), F.SOCK_R + 3) for x in F.TOP_JACKS] + [(F.at(x, .860), F.SOCK_R + 3) for x in F.LOW_JACKS]
        screws = [(p, 13) for p in F.screws(F.BOX, ys=(.052, .945))]
        parts += [(p, F.at(x, y), d / 2) for p, x, y, d, _ in F.OBJ]
        parts += [(p, F.at(x, y), d / 2 + 4) for p, (x, y, d, _) in F.PLATES_PANEL.items()]
    else:
        screws = [(p, 13) for p in ((28, 28), (1252, 26), (28, 600), (1252, 600))]
    for i, (t, b) in enumerate(words):
        for pts in lines:
            if any(seg_box(p, q, b) for p, q in zip(pts, pts[1:])):
                BAD.append("%s: a line crosses '%s' near %d,%d" % (page, t, pts[0][0], pts[0][1]))
        BAD.extend("%s: '%s' on a jack or screw" % (page, t) for c, r in jacks + screws if box_dist(b, c) < r)
        BAD.extend("%s: '%s' on %s" % (page, t, n) for n, c, r in parts if box_dist(b, c) < r)
        BAD.extend("%s: '%s' on '%s'" % (page, t, u) for u, c in words[i + 1:] if boxes_touch(b, c, 0))
    for pts in lines:
        for c, r in screws + [(c, r - 4) for c, r in jacks]:
            own = all(abs(seg_point(p, p, c) - (r + 4)) < 4 for p in pts)          # the jack's own ring
            stub = any(math.hypot(e[0] - c[0], e[1] - c[1]) < r + 9 for e in (pts[0], pts[-1]))  # plugged into it
            if not own and not stub and any(seg_point(p, q, c) < r for p, q in zip(pts, pts[1:])):
                BAD.append("%s: a line near %d,%d runs into a jack or screw at %d,%d" % (page, pts[0][0], pts[0][1], c[0], c[1]))


def skin_checks():
    skins = ROOT / "skins"
    worst = 99.0
    near = {}
    for p in M.PAGES:
        ch = stomp3d.Chassis(str(ROOT / "tools" / M.CHASSIS[p]))
        face = M.place(ch, M.page_widgets(p))
        M.even(ch, p, face)
        rects = [tuple(map(int, r.split())) for r in M.rects_of(ch, p, [dict(w) for w in face])]
        texts = ch.a["texts"]
        for w in face:
            if w["kind"] != "knob":
                continue
            strip = Image.open(skins / ("ptr_%s_%s_%d.png" % (p, w["style"], w["size"]))).getchannel("A").point(lambda v: 255 if v > 60 else 0)
            fw = strip.width
            x, y = w["cell"][0] + w["knob"][0], w["cell"][1] + w["knob"][1]
            for k in range(strip.height // fw):
                bb = strip.crop((0, k * fw, fw, (k + 1) * fw))
                px = bb.load()
                box = bb.getbbox()
                if not box:
                    continue
                pts = [(x + i, y + j) for j in range(box[1], box[3]) for i in range(box[0], box[2]) if px[i, j]]
                for t in texts:
                    cx, cy = x + fw / 2, y + fw / 2
                    if box_dist(t, (cx, cy)) > fw:
                        continue
                    d = min(box_dist(t, q) for q in pts)
                    worst = min(worst, d)
                    if d < 6:
                        near[(p, w["id"], int(t[0]), int(t[1]))] = min(d, near.get((p, w["id"], int(t[0]), int(t[1])), 99))
        for i, names in enumerate(M.COLUMNS[p]):
            x0, y0, rw, rh = rects[i]
            for t in texts:                                                  # every word the frame meets is whole inside it
                if boxes_touch(t, (x0, y0, x0 + rw, y0 + rh), 0) and not (t[0] >= x0 + 2 and t[1] >= y0 + 2 and t[2] <= x0 + rw - 2 and t[3] <= y0 + rh - 2):
                    BAD.append("%s: frame %d %s cuts a word %s" % (p, i + 1, rects[i], [int(v) for v in t[:4]]))
            if x0 < 16 or x0 + rw > 1264:
                BAD.append("%s: frame %d outside the plate margin" % (p, i + 1))
    BAD.extend("%s: %s pointer %.0f px from a word at %d,%d" % (k[0], k[1], d, k[2], k[3]) for k, d in near.items())
    print("pointer to word, closest: %.0f px" % worst)


for page in M.PAGES:
    art(page)
if "--art" not in sys.argv:
    skin_checks()
for b in sorted(set(BAD)):
    print("  " + b)
print("artcheck: %d problems" % len(set(BAD)))
sys.exit(1 if BAD else 0)
