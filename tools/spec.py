#!/usr/bin/env python3
"""The one parameter list: writes src/cv_params.h; the skin, tests and programs read it too.
Order is permanent. MIT, (c) 2026 GreasyCratez."""
from pathlib import Path

SOURCES = ["Outside", "Follow", "Loop", "Core", "Sub", "Stir", "Result"]
SRC_LONG = ["Outside Out", "Follower Out", "Loop Out", "Core Out", "Sub Out", "Stir Out", "Result Out"]
DESTS = ["Outside In", "Tonic Mod", "Time Mod", "Time CV", "Time Full", "Decay CV", "Absorb CV", "Blend CV", "Wake CV", "Tones CV",
         "Stir Speed", "Stir Gate", "Filter CV"]

F, B, C, A = "float", "bool", "choice", "action"
P = []                                      # (id, name, kind, default 0..1 or index, choices)


def add(i, n, k, d=0.0, ch=None):
    P.append((i, n, k, d, ch))


add("level", "Level", F, 0.0)              # dB, -48 .. +12
add("tonic", "Tonic", F, 0.19083)          # 20 Hz .. 10 kHz; 65.41 Hz
add("fine", "Fine", F, 0.5)
add("tones", "Tones", F, 0.25)
add("activation", "Activation", F, 0.75)
add("interfere", "Interfere", F, 0.0)
add("wake_cv", "Wake CV", F, 0.5)
add("tones_cv", "Tones CV", F, 0.5)
add("warp", "Warp", F, 0.0)                # interference on pitch
add("time", "Time", F, 0.60)
add("time_fine", "Time Fine", F, 0.5)
add("flutter", "Flutter", F, 0.0)          # Sub into Time
add("time_cv", "Time CV", F, 0.5)
add("decay", "Decay", F, 0.55)
add("decay_cv", "Decay CV", F, 0.5)
add("filter", "Filter", F, 0.70)
add("filter_cv", "Filter CV", F, 0.58)
add("absorb", "Absorb", F, 0.20)
add("blend", "Blend", F, 0.45)
add("speed", "Speed", F, 0.20)
add("angle", "Angle", F, 0.5)
add("strength", "Strength", F, 0.25)
add("external", "External", F, 0.0)
add("outside", "Outside", C, 0, ["Off", "Hiss", "Hum", "Cable"])
add("drone", "Drone", B, 0)
add("attack", "Attack", F, 0.12)
add("release", "Release", F, 0.35)
add("velocity", "Velocity", F, 0.3)
add("octave", "Octave", C, 2, ["-2", "-1", "0", "+1", "+2"])
add("glide", "Glide", F, 0.0)
add("key_track", "Key Track", B, 1)
add("bend", "Bend", F, 2.0 / 12.0)
add("key_sync", "Key Sync", B, 0)
add("grit", "Grit", F, 0.3)
add("drift", "Drift", F, 0.15)
add("pressure", "Pressure", F, 0.6)
add("latch", "Latch", B, 1)
add("touch_time", "Touch Time", F, 0.3)
add("clear", "Clear", A, 0)
add("clear_patch", "Unpatch", A, 0)
BRIDGES = ["sub", "core", "echo", "smear", "stir"]
GATES = ["tonic", "time", "warble", "filter", "mouth", "wake"]
for k, n in enumerate(BRIDGES):
    add("bridge%d" % (k + 1), "Bridge %s" % n.title(), B, 0)
for k, n in enumerate(GATES):
    add("gate%d" % (k + 1), "Gate %s" % n.title(), B, 0)
for s in range(len(SOURCES)):
    for d in range(len(DESTS)):
        add("patch_%d_%d" % (s + 1, d + 1), "%s > %s" % (SOURCES[s], DESTS[d]), B, 0)

IDS = [p[0] for p in P]
INDEX = {p[0]: i for i, p in enumerate(P)}


def header():
    o = ["// cv_params.h - written by tools/spec.py; do not edit. Order is permanent.", "#pragma once", "", "namespace cv {", "",
         "enum Param {"]
    o += ["    p_%s," % i for i in IDS]
    o += ["    kNumParams", "};", "", "static constexpr int kSources = %d, kDests = %d;" % (len(SOURCES), len(DESTS)), "",
          "struct Def { const char* id; const char* name; int kind; float def; int choices; const char* choice[6]; };",
          "static const Def kDefs[kNumParams] = {"]
    for i, n, k, d, ch in P:
        ch = ch or []
        o.append('    {"%s", "%s", %d, %s, %d, {%s}},' % (i, n, [F, B, C, A].index(k), ("%.6f" % float(d)) + "f", len(ch),
                                                            ", ".join('"%s"' % c for c in ch) or "nullptr"))
    o += ["};", "", "} // namespace cv", ""]
    return "\n".join(o)


def write():
    path = Path(__file__).resolve().parents[1] / "src" / "cv_params.h"
    text = header()
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write()
