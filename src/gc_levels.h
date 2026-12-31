// The Volume (parameter 0, in its own units) of every program, measured on the finished plugin so that this
// plugin matches the other GreasyCratez instruments. Applied last: it replaces the Volume the bank gives, so after a
// sound change measure again and write this file again; the bank's own level step no longer decides the Volume.
// Saved projects keep their own Volume. Programs that are not listed keep the bank's. MIT, (c) 2026 GreasyCratez.
#pragma once
#include <cstring>
#include <vector>

namespace gclev
{
struct Level { const char* name; float volume; };
static const Level kLevels[] = {
    {"First Drip", -3.6f},
    {"Harbour Organ", -5.2f},
    {"Salt Bass", -6.4f},
    {"Deep Keel", -11.1f},
    {"Reed Tide", -14.7f},
    {"Glass Pluck", -6.3f},
    {"Wet Stones", -10.6f},
    {"Bell Well", -15.5f},
    {"Lantern Lead", -4.6f},
    {"Choir Below", -2.3f},
    {"Night Ferry", -4.9f},
    {"Comb Harp", -5.6f},
    {"Cellar Hum", -6.1f},
    {"Slow Lamps", -9.2f},
    {"Octave Vigil", -5.2f},
    {"Soft Echo Keys", -3.5f},
    {"Pulse Prayer", -6.4f},
    {"Tonic Drone", -12.7f},
    {"Sea Witch", -7.9f},
    {"Wow and Weed", -7.4f},
    {"Crackle Saint", -6.6f},
    {"Bent Mooring", -15.0f},
    {"Sub Gargle", -5.2f},
    {"Clock Rain", -3.7f},
    {"Ghost Cable", -5.4f},
    {"Hiss Parlour", -5.4f},
    {"Endless Well", -4.8f},
    {"Ring Around", -7.9f},
    {"Self Feeder", -10.9f},
    {"Touched Plates", -8.9f},
    {"Skin Current", -9.6f},
    {"Storm Lantern", -7.8f},
};

inline std::vector<float> level(const char* name, std::vector<float> v)
{
    for (const Level& l : kLevels)
        if (!v.empty() && std::strcmp(l.name, name) == 0) { v[0] = l.volume; break; }
    return v;
}
}
