#!/usr/bin/env python3
"""Levels the programs: plays each with C3 held, then writes the Level that brings it to the target into tools/gains.json
and src/cv_programs.h (build the native library first, and again afterwards). --check only measures."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))
import host as H  # noqa: E402
import programs  # noqa: E402

TARGET = -15.0


def measure(i):
    s = H.Plug()
    s.program(i)
    s.on(60)
    L = s.run(8.0)
    s.close()
    x = L[int(.8 * H.SR):]
    return H.rms(x), float(np.abs(L).max())


def main():
    check = "--check" in sys.argv
    path = ROOT / "tools" / "gains.json"
    gains = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    out = []
    for i, (name, d) in enumerate(programs.PROGRAMS):
        r, pk = measure(i)
        vol = gains.get(name, 0.0)
        if not check:
            # the soft ceiling bends loud programs, so ask for a little more cut than the RMS says
            step = (TARGET - r) * (1.35 if r > TARGET and pk > .7 else 1.0)
            gains[name] = round(float(np.clip(vol + step, -30.0, 12.0)), 1)
        out.append(r)
        print("%2d %-15s rms %6.1f dB  peak %.2f%s" % (i, name, r, pk, "" if check else "  level %+.1f" % gains[name]))
    print("spread %.1f dB (%.1f .. %.1f)" % (max(out) - min(out), min(out), max(out)))
    if not check:
        path.write_text(json.dumps(gains, indent=1), encoding="utf-8")
        programs.main()


if __name__ == "__main__":
    main()
