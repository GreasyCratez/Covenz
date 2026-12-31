#!/usr/bin/env python3
"""Writes src/cv_programs.h, the factory programs. Every value here is ours. tools/gains.json holds each program's
Level (dB) as tools/level.py measured it. MIT, (c) 2026 GreasyCratez."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import spec  # noqa: E402


def hz(f):
    return math.log(f / 20.0) / math.log(500.0)


def ms(t):
    return math.log(t / 20.0) / math.log(125.0)


def cut(f):
    return math.log(f / 30.0) / math.log(600.0)


def lfo(f):
    return math.log(f * 60.0) / math.log(60000.0)


def att(x):
    return .5 + .5 * x


C1, C2, C3, C4, C5 = (hz(32.703 * 2 ** k) for k in range(5))
TRI, SAW, FOLD, PULSE, FAT = 0.0, .25, .5, .75, 1.0

BASE = {p[0]: float(p[3]) for p in spec.P}
BASE.update(tonic=C2, filter_cv=.5, time_cv=.5, grit=.25, drift=.08)


def pt(src, dst):
    return "patch_%d_%d" % (spec.SOURCES.index(src) + 1, spec.DESTS.index(dst) + 1)


def prog(name, patch=(), plates=(), **kw):
    d = dict(BASE, **kw)
    for s, t in patch:
        d[pt(s, t)] = 1.0
    for p in plates:
        kind, n = p.split(":")
        d[("bridge%d" % (spec.BRIDGES.index(n) + 1)) if kind == "b" else ("gate%d" % (spec.GATES.index(n) + 1))] = 1.0
    return name, d


# The first block tracks the keys in tune: Warp and Flutter at 0, no patch into pitch.
PROGRAMS = [
    prog("First Drip", tones=.12, time=ms(380), decay=.55, filter=cut(2600), blend=.42, attack=.12, release=.4),
    prog("Harbour Organ", tonic=C3, tones=.0, activation=.8, time=ms(900), decay=.7, filter=cut(1500), absorb=.25, blend=.55, attack=.5, release=.62),
    prog("Salt Bass", tonic=C1, tones=1.0, time=ms(120), decay=.3, filter=cut(700), blend=.25, absorb=.1, attack=.02, release=.2, strength=.2),
    prog("Deep Keel", tonic=C1, tones=.5, time=ms(520), decay=.5, filter=cut(520), blend=.35, attack=.08, release=.45),
    prog("Reed Tide", tonic=C3, tones=.75, time=ms(260), decay=.5, filter=cut(2200), blend=.4, attack=.22, release=.35, glide=.25),
    prog("Glass Pluck", tonic=C4, tones=.0, time=ms(330), decay=.66, filter=cut(5200), absorb=.12, blend=.45, attack=.0, release=.06),
    prog("Wet Stones", tonic=C3, tones=.5, time=ms(170), decay=.72, filter=cut(3200), blend=.5, attack=.0, release=.04, grit=.3),
    prog("Bell Well", tonic=C4, tones=.5, time=ms(75), decay=.84, filter=cut(4200), blend=.5, attack=.0, release=.05),
    prog("Lantern Lead", tonic=C3, tones=.25, time=ms(410), decay=.5, filter=cut(3600), blend=.32, attack=.04, release=.2, glide=.4),
    prog("Choir Below", tonic=C2, tones=.55, activation=.62, time=ms(1400), decay=.74, filter=cut(1100), absorb=.3, blend=.62, attack=.68, release=.75),
    prog("Night Ferry", tonic=C2, tones=.25, time=ms(1900), decay=.68, filter=cut(900), absorb=.35, blend=.55, attack=.55, release=.7, drift=.12),
    prog("Comb Harp", tonic=C3, tones=.75, time=ms(34), decay=.88, filter=cut(6500), blend=.55, attack=.0, release=.02, activation=.65),
    prog("Cellar Hum", tonic=C1, tones=.0, time=ms(700), decay=.62, filter=cut(420), blend=.4, outside=2, external=.3, strength=.2, attack=.3, release=.5),
    prog("Slow Lamps", tonic=C3, tones=.1, time=ms(1100), decay=.64, filter=cut(1700), blend=.5, attack=.4, release=.6, speed=lfo(.12),
         filter_cv=att(.45)),
    prog("Octave Vigil", tonic=C2, tones=1.0, time=ms(600), decay=.58, filter=cut(1300), blend=.45, speed=lfo(.4), filter_cv=att(.25),
         attack=.2, release=.5),
    prog("Soft Echo Keys", tonic=C3, tones=.3, time=ms(300), decay=.6, filter=cut(2400), absorb=.28, blend=.38, attack=.02, release=.25),
    prog("Pulse Prayer", tonic=C2, tones=.75, time=ms(250), decay=.62, filter=cut(2000), blend=.4, attack=.0, release=.1, speed=lfo(3.2),
         patch=(("Stir", "Wake CV"),), wake_cv=att(.7), activation=.35),
    prog("Tonic Drone", tonic=C2, tones=.5, time=ms(820), decay=.68, filter=cut(1400), blend=.5, attack=.45, release=.65, speed=lfo(.06),
         filter_cv=att(.3)),
    # the living ones
    prog("Sea Witch", tonic=C2, tones=.5, time=ms(640), decay=.74, filter=cut(1600), warp=.16, interfere=.35, drift=.3, speed=lfo(.09),
         filter_cv=att(.35), attack=.4, release=.65),
    prog("Wow and Weed", tonic=C2, tones=.2, time=ms(520), decay=.72, filter=cut(2100), time_cv=att(.2), speed=lfo(.7), drift=.3,
         patch=(("Stir", "Time CV"),), attack=.15, release=.5),
    prog("Crackle Saint", tonic=C2, tones=.75, time=ms(290), decay=.76, filter=cut(2800), interfere=.85, activation=.5, grit=.5),
    prog("Bent Mooring", tonic=C2, tones=.5, time=ms(150), decay=.8, filter=cut(2300), warp=.5, attack=.1, release=.4),
    prog("Sub Gargle", tonic=C1, tones=1.0, time=ms(210), decay=.7, filter=cut(1100), flutter=.55, grit=.35),
    prog("Clock Rain", tonic=C4, tones=.75, time=ms(1500), decay=.82, filter=cut(3800), flutter=.3, activation=.55, grit=.6, attack=.0, release=.02),
    prog("Ghost Cable", tonic=C3, tones=.3, time=ms(720), decay=.78, filter=cut(2600), outside=3, external=.55, strength=.45, interfere=.3,
         patch=(("Follow", "Filter CV"),), filter_cv=att(.5)),
    prog("Hiss Parlour", tonic=C2, tones=.0, time=ms(95), decay=.86, filter=cut(1900), outside=1, external=.35, strength=.3, warp=.1,
         attack=.4, release=.6),
    prog("Endless Well", tonic=C2, tones=.5, time=ms(1750), decay=.9, filter=cut(1800), absorb=.15, blend=.6, attack=.3, release=.5,
         interfere=.15),
    prog("Ring Around", tonic=C3, tones=.25, time=ms(55), decay=.9, filter=cut(3000), warp=.3, speed=lfo(35.0), patch=(("Stir", "Wake CV"),),
         wake_cv=att(.8), activation=.3),
    prog("Self Feeder", tonic=C2, tones=.5, time=ms(460), decay=.7, filter=cut(2000), patch=(("Loop", "Tones CV"), ("Loop", "Decay CV")),
         tones_cv=att(.7), decay_cv=att(-.3)),
    prog("Touched Plates", tonic=C2, tones=.25, time=ms(350), decay=.66, filter=cut(1800), plates=("b:stir", "g:tonic", "g:filter"),
         speed=lfo(1.5), pressure=.55),
    prog("Skin Current", tonic=C1, tones=.75, time=ms(560), decay=.76, filter=cut(900), plates=("b:sub", "b:echo", "g:time", "g:mouth"),
         pressure=.5, grit=.4),
    prog("Storm Lantern", tonic=C2, tones=1.0, time=ms(980), decay=.92, filter=cut(2400), warp=.35, interfere=.55, flutter=.25, drift=.55,
         speed=lfo(.25), filter_cv=att(.5), drone=0, attack=.25, release=.7),
]


def rows():
    path = ROOT / "tools" / "gains.json"
    gains = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for name, d in PROGRAMS:
        yield name, [gains.get(name, d["level"]) if i == "level" else d[i] for i in spec.IDS]


def main():
    spec.write()
    lines = ["// cv_programs.h - written by tools/programs.py; do not edit.", "#pragma once", "",
             "static constexpr int kNumPrograms = %d;" % len(PROGRAMS),
             "static const char* const kProgramNames[kNumPrograms] = {" + ", ".join('"%s"' % n for n, _ in PROGRAMS) + "};",
             "static const float kPrograms[kNumPrograms][%d] = {" % len(spec.IDS)]
    for _, r in rows():
        lines.append("    {" + ", ".join("%.5ff" % v for v in r) + "},")
    lines.append("};")
    (ROOT / "src" / "cv_programs.h").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
    print("%d programs" % len(PROGRAMS))
