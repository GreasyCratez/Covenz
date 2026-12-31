"""briefs/panel-check/instrument_qlinks.py for Covenz: that script has no SET entry for a new name, so give it one here
(what each control needs before it can be heard)."""
import runpy
import sys
from pathlib import Path

src = (Path(__file__).resolve().parents[3] / "briefs/panel-check/instrument_qlinks.py")
code = src.read_text(encoding="utf8").replace("}[name]\n", '}.get(name) or {}\n')
extra = {
    "Speed": {"Filter CV": 1}, "Angle": {"Filter CV": 1, "Speed": .5}, "Drift": {"Drift": 0},
    "Pressure": {"Bridge Sub": 1, "Gate Tonic": 1}, "Latch": {"Bridge Sub": 1, "Gate Tonic": 1, "Touch Time": 0},
    "Clear": {"Bridge Sub": 1, "Gate Tonic": 1},
    "Wake CV": {"Stir > Wake CV": 1, "Speed": .5}, "Tones CV": {"Stir > Tones CV": 1, "Speed": .5},
    "Time CV": {}, "Filter CV": {"Speed": .5},
    "Strength": {"Outside": .66, "External": .8}, "Outside": {"External": .8}, "External": {"Outside": .66},
    "Grit": {"Time": .5, "Decay": .8, "Blend": 1}, "Touch Time": {"Latch": 0, "Bridge Sub": 1, "Gate Tonic": 1}, "Unpatch": {"Sub > Tonic Mod": 1, "Warp": 1}, "Decay CV": {"Stir > Decay CV": 1, "Speed": .5},
}
code = code.replace("NEED = {", "NEED = dict(%r, **{" % extra).replace('"Spark Length": dict(LONG=3)}', '"Spark Length": dict(LONG=3)})')
sys.argv = [str(src), "Covenz"] + sys.argv[1:]
exec(compile(code, str(src), "exec"), {"__name__": "__main__", "__file__": str(src)})
