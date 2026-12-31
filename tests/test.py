"""Covenz's own checks against the built native library.   python tests/test.py [group ...]
groups: keys tune alias time plates click peak state levels cpu soak (all by default; click, peak and soak are slow)"""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import host as H  # noqa: E402

SR = H.SR
FAILS = []
# a plain, clean setting: a triangle, no noise, no drift, a steady loop
CLEAN = dict(tones=0.0, grit=0.0, drift=0.0, warp=0.0, flutter=0.0, interfere=0.0, time_cv=.5, filter_cv=.5, activation=.7,
             decay=.5, filter=.55, blend=.45, absorb=.2, attack=0.0, release=.2, velocity=0.0)
ALL = [i for i in H.IDS]
PATCHES = [i for i in ALL if i.startswith("patch_")]
PLATES = ["bridge%d" % i for i in range(1, 6)] + ["gate%d" % i for i in range(1, 7)]


def check(ok, text):
    print(("ok   " if ok else "FAIL ") + text, flush=True)
    if not ok:
        FAILS.append(text)


def peak(x):
    return float(np.abs(x).max())


def truepeak(x):
    n = 1 << 14
    best = 0.0
    for a in range(0, len(x), n - 512):
        s = x[a:a + n]
        if len(s) < 64 or np.abs(s).max() < .6:
            best = max(best, float(np.abs(s).max()) if len(s) else 0.0)
            continue
        f = np.fft.rfft(np.concatenate([s, np.zeros(n - len(s))]))
        y = np.fft.irfft(np.concatenate([f, np.zeros(3 * n // 2)]), 4 * n) * 4
        best = max(best, float(np.abs(y[256:4 * len(s) - 256]).max()) if len(s) > 200 else 0.0)
    return best


def keys():
    s = H.Plug()
    check(peak(s.run(2.0)) < 1e-9, "silent on load")
    s.on(60)
    check(H.rms(s.run(1.0)[SR // 2:]) > -30, "a held key sounds")
    s.off(60)
    s.run(20.0)
    check(peak(s.run(.3)) < 3e-3, "released key dies away (%.5f)" % peak(s.run(.3)))
    s.set(drone=1)
    check(H.rms(s.run(1.0)[SR // 2:]) > -30, "Drone sounds without keys")
    s.playing = True
    s.run(.3)
    s.playing = False
    s.midi((0xB0, 123, 0))
    check(H.rms(s.run(1.0)[SR // 2:]) > -30, "Drone stays through transport stop and all-notes-off")
    s.set(drone=0)
    s.run(20.0)
    check(peak(s.run(.3)) < 3e-3, "Drone off stops it")
    for what in ("cc123", "cc120", "stop"):
        s.set(decay=1.0)
        s.playing = what == "stop"
        s.run(.05)
        s.on(62)
        s.run(.5)
        if what == "cc123":
            s.midi((0xB0, 123, 0))
        elif what == "cc120":
            s.midi((0xB0, 120, 0))
        else:
            s.playing = False
        s.run(30.0 if what != "cc120" else .1)
        v = peak(s.run(.5))
        check(v < .01, "%s ends a held key even with Decay full (%.4f)" % (what, v))
        s.midi((0xB0, 120, 0))
        s.run(.1)
    s.set(decay=.5)
    for n in range(36, 60):
        s.on(n)
        s.run(.01)
    for n in range(36, 60):
        s.off(n)
    s.run(25.0)
    check(peak(s.run(.3)) < 3e-3, "24 keys down and up: nothing stuck")
    s.on(60)
    s.midi((0xB0, 64, 127))
    s.off(60)
    held = H.rms(s.run(3.0)[2 * SR:])
    s.midi((0xB0, 64, 0))
    s.run(20.0)
    check(held > -30 and peak(s.run(.3)) < 3e-3, "sustain pedal holds and lets go")
    s.close()


def cycles_hz(x, lo, hi):
    w = np.hanning(len(x))
    n = 1 << 20
    a = np.abs(np.fft.rfft(x * w, n))
    f0, f1 = int(lo * n / SR), int(hi * n / SR) + 2
    k = f0 + int(np.argmax(a[f0:f1]))
    y0, y1, y2 = np.log(a[k - 1:k + 2] + 1e-20)
    return (k + .5 * (y0 - y2) / (y0 - 2 * y1 + y2)) * SR / n


def tone(**kw):
    """the tone alone: blend dry"""
    return H.Plug(**dict(CLEAN, blend=0.0, decay=0.0, **kw))


def tune():
    out = []
    for note in (36, 48, 60, 72, 84):
        s = tone(tonic=float(np.log(261.626 / 20) / np.log(500)))
        s.on(note)
        want = 261.626 * 2 ** ((note - 60) / 12)
        x = s.run(6.0)[SR:]
        out.append(1200 * np.log2(cycles_hz(x, want * .95, want * 1.05) / want))
        s.close()
    check(max(map(abs, out)) < 2, "keys C1..C5 track the Tonic, errors %s cents" % " ".join("%+.2f" % v for v in out))
    import programs
    bad, n = [], 0
    for i, (name, d) in enumerate(programs.PROGRAMS):
        if d["warp"] or d["flutter"] or d["interfere"] or any(d[k] for k in PATCHES) or any(d[k] for k in PLATES):
            continue
        n += 1
        s = H.Plug()
        s.program(i)
        s.set(blend=0.0, drift=0.0, speed=0.0, filter_cv=.5)
        s.on(60)
        base = 20 * 500 ** d["tonic"]
        x = s.run(6.0)[SR:]
        f = cycles_hz(x, base * .96, base * 1.04)
        ct = 1200 * np.log2(f / base)
        cn = 1200 * np.log2(base / 32.7032)
        if abs(ct) > 3 or abs(cn - 1200 * round(cn / 1200)) > 3:
            bad.append("%s %+.1f" % (name, ct))
        s.close()
    check(not bad and n >= 16, "%d programs with nothing bending them play in tune (worst: %s)" % (n, bad or "within 3 cents"))


def alias():
    worst = []
    for tones, name in ((.25, "saw"), (.5, "folded"), (.75, "pulse"), (1.0, "square")):
        for hz in (440.0, 1318.5):
            s = tone(tonic=float(np.log(hz / 20) / np.log(500)), filter=1.0)
            s.set(tones=tones)
            s.on(60)
            x = s.run(2.0)[SR // 2:][:1 << 16]
            a = np.abs(np.fft.rfft(x * np.blackman(len(x))))
            f = np.arange(len(a)) * SR / len(x)
            f0 = hz / (2 if tones == .75 else 1)
            k = np.round(f / f0)
            mask = (f > 40) & (f < 16000) & ~((k >= 1) & (np.abs(f - k * f0) < 14 * SR / len(x) + f * .002))
            r = H.db(a[mask].max() / a.max())
            worst.append(r)
            print("     %-6s %7.1f Hz: loudest off-harmonic %.1f dB" % (name, hz, r))
            s.close()
    check(max(worst) < -48, "tone aliasing at least %.0f dB down" % -max(worst))


def timing():
    res = []
    for t in (.2, .5, .8, 1.0):
        s = H.Plug(**dict(CLEAN, time=t, decay=0.0, blend=1.0, absorb=0.0, filter=1.0, grit=0.0, outside="Hiss", external=1.0,
                          strength=.3, activation=0.0))
        s.set(drone=1)
        s.run(5.0)
        x = s.run(3.0)
        a = np.abs(np.fft.rfft(x[:1 << 16] * np.hanning(1 << 16))) ** 2
        f = np.arange(len(a)) * SR / (1 << 16)
        c = np.cumsum(a) / a.sum()
        res.append(float(f[np.searchsorted(c, .95)]))
        print("     Time %7.1f ms: 95 %% of the wet noise below %5.0f Hz" % (20 * 125 ** t, res[-1]))
        s.close()
    check(all(b < a for a, b in zip(res[1:], res[2:])) and res[-1] < res[0] * .4, "bandwidth falls as Time grows")
    s = H.Plug(**dict(CLEAN, time=float(np.log(.5 / .02) / np.log(125)), decay=0.0, blend=1.0, absorb=0.0, filter=1.0, release=0.0))
    s.on(72)
    s.run(.03)
    s.off(72)
    x = s.run(1.2)
    s.close()
    env = np.convolve(np.abs(x), np.ones(441) / 441, "same")
    half = SR // 4
    first = half + int(np.argmax(env[half:] > env[half:].max() * .5))
    check(abs((first / SR + .03) - .5) < .03, "an echo at Time 500 ms comes back after %.0f ms" % ((first / SR + .03) * 1000))


def plates():
    s = H.Plug(**CLEAN)
    s.set(drone=1)
    s.run(1.0)
    base = s.run(1.0)
    s.set(bridge3=1, gate4=1)
    s.run(.5)
    touched = s.run(1.0)
    check(float(np.abs(touched - base).max()) > .03 and s.norm("bridge3") > .5, "a latched bridge and gate change the sound and stay")
    s.set(clear=1)
    s.run(.2)
    check(all(s.norm(p) < .5 for p in PLATES) and s.norm("clear") < .5, "CLEAR lets every plate go and comes back up")
    s.set(latch=0, touch_time=0.0)
    s.set(bridge3=1, gate4=1)
    s.run(.05)
    on = s.norm("bridge3") > .5
    s.run(.5)
    check(on and s.norm("bridge3") < .5 and s.norm("gate4") < .5, "LATCH off: a touch lets go by itself")
    s.set(patch_1_1=1, patch_5_2=1)
    s.run(.1)
    s.set(clear_patch=1)
    s.run(.2)
    check(all(s.norm(p) < .5 for p in PATCHES) and s.norm("clear_patch") < .5, "UNPATCH pulls every cord")
    s.close()


def d2(x):
    return float(np.abs(np.diff(x, 2)).max()) if len(x) > 3 else 0.0


def click():
    bad = []
    skip = ("clear", "clear_patch")
    n = 0
    for key in H.IDS:
        if key in skip:
            continue
        p = H.PARAMS[H.IDS.index(key)]
        s = H.Plug(**CLEAN)
        s.set(drone=1)
        if key in ("external", "outside", "strength", "stir_dummy"):
            s.set(outside="Hum", external=.4)
        if key.startswith("patch_1_") or key.startswith("patch_2_"):
            s.set(outside="Hum", strength=.3)
        if key.startswith("bridge"):
            s.set(gate4=1)
        if key.startswith("gate"):
            s.set(bridge3=1)
        if key in ("pressure", "latch", "touch_time"):
            s.set(bridge3=1, gate4=1)
        if key.endswith("_cv"):
            s.set(patch_6_9=1, patch_6_10=1, patch_6_4=1, patch_6_6=1)
        if key in ("key_track", "octave", "glide", "bend", "key_sync", "velocity", "attack", "release"):
            s.on(55)
        if p["kind"] == "choice":
            values = list(range(len(p["choices"])))
        elif p["kind"] == "bool":
            values = [0, 1]
        else:
            lo, hi = H.RANGE.get(key, (0.0, 1.0))
            values = [lo, lo + (hi - lo) * .5, hi]
        mid = 0.0
        if key == "tones":                          # a morph goes through the sawtooth: its edge is part of the sound
            s.set(tones=.25)
            s.run(2.0)
            mid = d2(s.run(.3))
        s.set(**{key: values[0]})
        s.run(2.5)
        prev = d2(s.run(.3))
        for v in values[1:] + values[::-1][1:]:
            s.set(**{key: v})
            move = s.run(.09)
            s.run(1.6)
            now = d2(s.run(.3))
            limit = 2.2 * max(prev, now, mid) + .006
            if d2(move) > limit:
                bad.append("%s>%s %.3f/%.3f" % (key, v, d2(move), max(prev, now)))
            prev = now
            n += 1
        s.close()
    for key, sets in (("clear", {k: 1 for k in PLATES}), ("clear_patch", {k: 1 for k in PATCHES})):
        s = H.Plug(**CLEAN)
        s.set(drone=1, **sets)
        s.run(2.5)
        prev = d2(s.run(.3))
        s.set(**{key: 1})
        move = s.run(.09)
        s.run(1.6)
        now = d2(s.run(.3))
        if d2(move) > 2.2 * max(prev, now) + .006:
            bad.append("%s %.3f/%.3f" % (key, d2(move), max(prev, now)))
        n += 1
        s.close()
    print("     worst: %s" % (bad[:12] or "none"))
    check(not bad, "%d control steps with the drone ringing: %d clicks" % (n, len(bad)))


def program_click():
    s = H.Plug()
    s.on(48)
    s.run(1.0)
    worst = 0.0
    import programs
    for i in range(1, len(programs.PROGRAMS)):
        a = s.run(.25)
        s.program(i)
        b = s.run(.02)
        worst = max(worst, abs(float(b[0] - a[-1])))
    check(worst < .2, "program picks while a key sounds: largest step at the switch %.3f" % worst)
    s.close()


def peaks():
    worst = 0.0
    where = ""
    import programs

    def run(name, sr=SR, seconds=8.0, note=60, **kw):
        nonlocal worst, where
        s = H.Plug(sr=sr, block=256)
        s.set(**kw)
        s.on(note, 127)
        x, y = s.run(seconds, stereo=True)
        s.close()
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            check(False, name + ": not finite")
        p = truepeak(x)
        if p > worst:
            worst, where = p, name

    floats = [k for k, p in zip(H.IDS, H.PARAMS) if p["kind"] == "float"]
    for i, ext in enumerate((0.0, 1.0)):
        kw = {k: H.RANGE.get(k, (0.0, 1.0))[int(ext)] for k in floats}
        kw["level"] = 12.0
        run("all floats %d" % ext, **kw)
    hot = dict(level=12.0, decay=1.0, filter=.8, blend=.5, activation=1.0, strength=1.0, external=1.0, grit=1.0, drone=1)
    for o in ("Hiss", "Hum", "Cable"):
        run("hot " + o, **dict(hot, outside=o))
    for k in floats:
        for v in (0.0, 1.0):
            run("%s=%d" % (k, v), seconds=2.5, **dict(hot, **{k: H.RANGE.get(k, (0.0, 1.0))[int(v)]}))
    for k in PATCHES:
        run(k, seconds=2.0, **dict(hot, outside="Hum", wake_cv=1, tones_cv=1, time_cv=1, decay_cv=1, filter_cv=1, warp=1, flutter=1, **{k: 1}))
    allon = {k: 1 for k in PATCHES + PLATES}
    run("everything plugged and touched", seconds=20.0, **dict(hot, outside="Cable", pressure=1, warp=1, flutter=1, interfere=1,
                                                          wake_cv=1, tones_cv=1, time_cv=1, decay_cv=1, filter_cv=1, **allon))
    for i in range(len(programs.PROGRAMS)):
        s = H.Plug()
        s.program(i)
        s.set(level=12.0)
        s.on(36, 127)
        p = truepeak(s.run(6.0))
        s.close()
        if p > worst:
            worst, where = p, "program %d at Level full" % i
    check(20 * np.log10(worst) < -.5, "true peak %.2f dBFS at worst (%s)" % (20 * np.log10(worst), where))


def state():
    s = H.Plug()
    s.set(tonic=.33, time=.8, drone=1, outside="Cable", level=-7, patch_3_10=1, bridge2=1, gate5=1, octave=1)
    blob = s.state()
    a = [s.norm(k) for k in H.IDS]
    s.close()
    t = H.Plug()
    t.restore(blob)
    b = [t.norm(k) for k in H.IDS]
    check(np.allclose(a, b, atol=1e-6), "state round trip: all %d parameters" % len(H.IDS))
    check(H.rms(t.run(1.5)[SR // 2:]) > -45, "a project saved with Drone on drones again")
    t.close()


def tails():
    """Drone off: every program is gone (under -60 dBFS) 10 s after the last key lets go, plates latched or not."""
    import programs
    late, live, loud = [], [], []
    for i, (name, d) in enumerate(programs.PROGRAMS):
        if d["drone"] >= .5:
            live.append(name)
        for plates in ({}, {"bridge1": 1, "bridge3": 1, "gate1": 1, "gate2": 1, "gate4": 1}):
            s = H.Plug()
            s.program(i)
            s.set(**plates)
            s.run(.2)
            if peak(s.run(.5)) > 1e-6:
                loud.append(name)
            s.on(48)
            s.on(55)
            s.run(8.0)
            s.off(48)
            s.off(55)
            s.run(9.5)
            v = H.rms(s.run(.5))
            if d["drone"] < .5 and d["decay"] < .96 and v > -60:
                late.append((name, round(v)))
            s.close()
    check(not loud, "no program sounds before the first note (%s)" % (loud or "none"))
    check(not late, "Drone off: all %d programs under -60 dBFS 10 s after the last release (%s)" % (len(programs.PROGRAMS), late or "none late"))
    print("     programs with Drone on: %s" % (", ".join(live) or "none"))
    s = H.Plug()                                      # the very top of Decay may ring on; All Sound Off still ends it
    s.set(decay=1.0, time=.8)
    s.on(48)
    s.run(2.0)
    s.off(48)
    s.run(10.0)
    top = H.rms(s.run(.5))
    s.midi((0xB0, 123, 0))
    s.midi((0xB0, 120, 0))
    s.run(.5)
    check(top > -60 and H.rms(s.run(.3)) < -60, "Decay at the top still rings after 10 s (%.0f dBFS) and All Sound Off ends it" % top)
    s.close()


def levels():
    sys.path.insert(0, str(H.ROOT / "tools"))
    import level
    import programs
    r, p = [], []
    for i in range(len(programs.PROGRAMS)):
        a, pk = level.measure(i)
        r.append(a)
        p.append(pk)
    # src/gc_levels.h evens the loudness as heard (K-weighted), so plain RMS may differ more than it did
    check(len(r) >= 30 and max(r) - min(r) <= 8.0, "%d programs: %.1f .. %.1f dB RMS (spread %.1f)" % (len(r), min(r), max(r), max(r) - min(r)))
    check(max(p) < .94, "no program near clipping (highest peak %.2f)" % max(p))
    s = H.Plug()
    s.program(0)
    check(peak(s.run(1.0)) < 1e-9, "program 0 is silent until played")
    s.close()
    y = []
    for i in (0, 1, 3, 5, 9, 16, 18, 23, 30):
        s = H.Plug()
        s.program(i)
        s.on(48)
        y.append(s.run(2.5))
        s.on(55)
        y.append(s.run(1.5))
        s.off(48)
        s.off(55)
        y.append(s.run(2.0))
        s.close()
    H.write_wav(H.ROOT / "build/demos/programs.wav", np.concatenate(y))


def cpu():
    res = {}
    for name, kw in (("default", {}), ("every cord and plate, 20 ms", dict({k: 1 for k in PATCHES + PLATES}, time=0.0, outside="Cable", external=1))):
        s = H.Plug()
        s.set(drone=1, **kw)
        s.run(.5)
        best = 1e9
        for _ in range(7):
            t = time.perf_counter()
            s.run(4.0)
            best = min(best, time.perf_counter() - t)
        res[name] = best / 4.0 * 100
        s.close()
    print("     CPU, one core of this PC, best of 7: " + ", ".join("%s %.2f %%" % kv for kv in res.items()))
    check(res["default"] < 3.0, "default under 3 %")


def soak():
    bad = 0
    for sr in (44100, 96000):
        s = H.Plug(sr=sr, block=512)
        s.set(**{k: 1 for k in PATCHES + PLATES})
        s.set(drone=1, decay=1.0, warp=1, flutter=1, interfere=1, level=12.0, outside="Hiss", external=1, strength=1)
        x = s.run(60.0)
        bad += not np.isfinite(x).all() or peak(x) > .9
        s.close()
    check(bad == 0, "60 s with everything on at 44.1 and 96 kHz: finite and under the ceiling")


if __name__ == "__main__":
    (H.ROOT / "build/demos").mkdir(parents=True, exist_ok=True)
    groups = {"keys": keys, "tune": tune, "alias": alias, "time": timing, "plates": plates, "click": click,
              "programs": program_click, "peak": peaks, "state": state, "tails": tails, "levels": levels, "cpu": cpu, "soak": soak}
    for g in sys.argv[1:] or list(groups):
        print("== " + g)
        groups[g]()
    print("%d failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)
