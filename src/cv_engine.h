// cv_engine.h - the Covenz voice and its dirty delay, on its own so that an effect twin could be built on it.
//
// Signal flow, one mono path:
//   tone oscillator (triangle core, shaped, 4x) --> wake VCA --+
//   outside noise (hiss / hum / cable) --> Strength --> External-+--> [delay memory read at its own clock] --> filter --+
//                                                                ^                                                   |
//                                                                +------ Decay (soft limited, DC blocked) <----------+
//   filter output --> Absorb (low-pass and level together) --> Blend with the dry sum --> Level
// The delay memory is a fixed number of cells: Time sets the clock that walks it, so long times are dark and noisy and
// the pitch bends when Time moves. The loop signal can bend the pitch (Warp), shake the wake VCA (Interfere) and move
// the clock (Time CV). Sources reach destinations through the patch matrix (smoothed) and the touch plates.
//
// Written for this plugin; no code from anyone else. SPDX-License-Identifier: MIT
#pragma once
#include "cv_params.h"

#include <cmath>
#include <cstdint>
#include <cstring>

namespace cv {

static constexpr int kCells = 16384;
static constexpr int kFir = 48;
static constexpr float kPi = 3.14159265f;

inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
inline float fastExp2(float x)                      // good to about 0.01 cent, for audio-rate modulation
{
    x = clampf(x, -60.f, 60.f);
    const float f = std::floor(x), r = x - f;
    const float p = 1.f + r * (0.69314718f + r * (0.24022651f + r * (0.05550411f + r * (0.00961813f + r * (0.00133336f + r * 0.00015403f)))));
    union { int32_t i; float f; } u;
    u.i = ((int32_t)f + 127) << 23;
    return u.f * p;
}
inline float softClip(float x)                       // slope 1 at zero, flat at +-1 from +-1.5
{
    x = clampf(x, -1.5f, 1.5f);
    return x - x * x * x * (1.f / 6.75f);
}
inline float ceiling(float x)                        // clean below 0.7, never above 0.88 (-1.1 dBFS)
{
    const float a = std::fabs(x);
    if (a <= .7f) return x;
    const float t = (a - .7f) / .18f;
    return std::copysign(.7f + .18f * (t / (1.f + t)), x);
}

inline float tonicHz(float k) { return 20.f * std::pow(500.f, k); }
inline float timeSec(float k) { return .02f * std::pow(125.f, k); }
inline float cutHz(float k) { return 30.f * std::pow(600.f, k); }
inline float stirHz(float k) { return (1.f / 60.f) * std::pow(60000.f, k); }
inline float attackSec(float k) { return .002f * std::pow(2000.f, k); }
inline float releaseSec(float k) { return .02f * std::pow(400.f, k); }
inline float glideSec(float k) { return .01f * std::pow(200.f, k); }
inline float touchSec(float k) { return .2f * std::pow(20.f, k); }

struct Svf {                                         // TPT state variable low-pass
    float s1 = 0.f, s2 = 0.f, g = .5f, k = 1.414f, a1 = .5f;
    void set(float hz, float sr, float q)
    {
        g = std::tan(kPi * clampf(hz / sr, .0002f, .45f));
        k = 1.f / q;
        a1 = 1.f / (1.f + g * (g + k));
    }
    float lp(float x)
    {
        const float v1 = a1 * (s1 + g * (x - s2)), v2 = s2 + g * v1;
        s1 = 2.f * v1 - s1;
        s2 = 2.f * v2 - s2;
        return v2;
    }
    void clear() { s1 = s2 = 0.f; }
};

struct Ramp {                                        // a gain that moves to its target in about 5 ms
    float v = 0.f, to = 0.f;
    float next(float c) { v += (to - v) * c; return v; }
};

// A small look-ahead limiter that watches the peaks between samples too (4x, 24 taps), so that a hot, noisy patch
// cannot go over -1 dBFS true peak. It does nothing to anything quieter. 27 samples late.
class TruePeak {
public:
    void init(float sr)
    {
        for (int p = 0; p < 3; ++p)
            for (int k = 0; k < kTaps; ++k) {
                const double t = (kTaps / 2 - 1) - k + (p + 1) / 4.0, s = std::sin(3.14159265358979 * t) / (3.14159265358979 * t);
                h[p][k] = (float)(s * (.5 + .5 * std::cos(3.14159265358979 * t / (kTaps / 2 + .5))));
            }
        rel = 1.f - std::exp(-1.f / (.06f * sr));
        std::memset(x, 0, sizeof x);
        for (int i = 0; i < 16; ++i) need[i] = box[i] = 1.f;
        sum = 16.f;
        e = 1.f;
        n = 0;
    }
    float run(float in)
    {
        x[n & 63] = in;
        float tp = std::fabs(x[(n - kTaps / 2) & 63]);
        for (int p = 0; p < 3; ++p) {
            float a = 0.f;
            for (int k = 0; k < kTaps; ++k) a += h[p][k] * x[(n - k) & 63];
            const float m = std::fabs(a);
            if (m > tp) tp = m;
        }
        need[n & 15] = tp > .84f ? .84f / tp : 1.f;
        float low = 1.f;
        for (int i = 0; i < 16; ++i) low = need[i] < low ? need[i] : low;
        e = low < e ? low : e + (low - e) * rel;
        sum += e - box[n & 15];
        box[n & 15] = e;
        const float out = x[(n - (kTaps / 2 + 15)) & 63] * (sum * .0625f);
        ++n;
        if ((n & 4095) == 0) { sum = 0.f; for (int i = 0; i < 16; ++i) sum += box[i]; }
        return out;
    }

private:
    static constexpr int kTaps = 24;
    float h[3][kTaps] = {}, x[64] = {}, need[16] = {}, box[16] = {};
    float sum = 16.f, e = 1.f, rel = .001f;
    unsigned n = 0;
};

class Engine {
public:
    float v[kNumParams] = {};                        // plain values, written by the plugin before each process
    float press = 0.f;                               // aftertouch and mod wheel, added to the touch pressure

    void init(double sampleRate)
    {
        sr = (float)sampleRate;
        smooth = 1.f - std::exp(-1.f / (.005f * sr));
        std::memset(mem, 0, sizeof mem);
        std::memset(fir, 0, sizeof fir);
        double sum = 0;                              // windowed sinc decimator for the 4x oscillator
        for (int i = 0; i < kFir; ++i) {
            const double t = i - (kFir - 1) / 2.0, fc = .112;
            const double s = t == 0 ? 2 * fc : std::sin(2 * 3.14159265358979 * fc * t) / (3.14159265358979 * t);
            const double w = .42 - .5 * std::cos(2 * 3.14159265358979 * i / (kFir - 1)) + .08 * std::cos(4 * 3.14159265358979 * i / (kFir - 1));
            coef[i] = (float)(s * w);
            sum += s * w;
        }
        for (float& c : coef) c = (float)(c / sum);
        wr = 0; firAt = 0; acc = 0.f; xPrev = 0.f; hold = 0.f; env = 0.f; follow = 0.f; loopEnv = 0.f; act = 0.f;
        preLp.clear(); postLp.clear(); loopLp.clear(); abs1 = abs2 = 0.f; dcX = dcY = 0.f; odcX = odcY = 0.f;
        std::memset(src, 0, sizeof src);
        nHeld = 0; sustain = false; stopped = false; kill = 0; mute = 1.f; first = true;
        rng = 0x5eed1234u;
        limit.init(sr);
        outLp.clear(); outLp.set(13000.f, sr, .6f);
    }

    void noteOn(int note, int vel)
    {
        remove(note);
        if (nHeld == 16) { std::memmove(held, held + 1, sizeof(held) - sizeof(held[0])); --nHeld; }
        held[nHeld++] = {note, false};
        lastVel = vel / 127.f;
        lastNote = note;
        stopped = false;
        if (v[p_key_sync] >= .5f) stirPh = 0.f;
    }
    void noteOff(int note)
    {
        for (int i = 0; i < nHeld; ++i)
            if (held[i].note == note) {
                if (sustain) held[i].pedal = true;
                else remove(note);
                return;
            }
    }
    void setSustain(bool on)
    {
        sustain = on;
        if (!on)
            for (int i = nHeld - 1; i >= 0; --i)
                if (held[i].pedal) remove(held[i].note);
    }
    void bend(float x) { bendIn = clampf(x, -1.f, 1.f); }
    // Stop, CC123 and state loads let the keys go; CC120 also empties the delay (after a short fade).
    void allOff(bool hard)
    {
        nHeld = 0;
        sustain = false;
        stopped = true;
        press = 0.f;
        bendIn = 0.f;
        if (hard) kill = 1;
    }
    bool keysDown() const { return nHeld > 0; }
    float stirValue() const { return src[5]; }

    void process(float* left, float* right, int n)
    {
        for (int at = 0; at < n; at += 16) {
            const int m = n - at < 16 ? n - at : 16;
            control(m);
            for (int i = 0; i < m; ++i) left[at + i] = right[at + i] = sample();
        }
    }

private:
    struct Held { int note; bool pedal; };
    void remove(int note)
    {
        for (int i = 0; i < nHeld; ++i)
            if (held[i].note == note) {
                std::memmove(held + i, held + i + 1, sizeof(held[0]) * (size_t)(nHeld - i - 1));
                --nHeld;
                if (nHeld) lastNote = held[nHeld - 1].note;
                return;
            }
    }
    float noise()
    {
        rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
        return (float)(int32_t)rng * (1.f / 2147483648.f);
    }

    void control(int m)
    {
        const bool drone = v[p_drone] >= .5f;
        if (drone && !wasDrone) stopped = false;
        wasDrone = drone;
        gate = (nHeld > 0 || drone) ? 1.f : 0.f;
        const float ta = attackSec(v[p_attack]), tr = releaseSec(v[p_release]);
        attC = 1.f - std::exp(-1.f / (ta * .4f * sr));
        relC = 1.f - std::exp(-1.f / (tr * .2f * sr));

        // pitch: the Tonic knob, moved by the key (C3 = the knob as it is), octave, fine and bend
        const float want = v[p_key_track] >= .5f ? (float)(lastNote - 60) / 12.f : 0.f;
        const float gl = v[p_glide];
        const float gc = gl <= .001f ? 1.f : 1.f - std::exp(-(float)m / (glideSec(gl) * .3f * sr));
        if (first) keyOct = want;
        keyOct += (want - keyOct) * gc;
        const float base = std::log2(tonicHz(v[p_tonic]));
        const float target = base + (float)((int)(v[p_octave] + .5f) - 2) + (v[p_fine] - .5f) / 6.f
                             + bendIn * std::floor(v[p_bend] * 12.f + .5f) / 12.f;
        if (first) pitchBase = target;
        pitchBase += (target - pitchBase) * (1.f - std::exp(-(float)m / (.006f * sr)));

        // seeded drift: two slow random walks
        const float dk = (float)m / sr;
        driftTimer -= dk;
        if (driftTimer <= 0.f) { driftTimer = .35f; driftTo[0] = noise(); driftTo[1] = noise(); }
        for (int i = 0; i < 2; ++i) driftNow[i] += (driftTo[i] - driftNow[i]) * clampf(dk * 2.f, 0.f, 1.f);

        // patch cords: list the live ones; each amount fades in about 5 ms
        const float pc = 1.f - std::exp(-(float)m / (.008f * sr));
        nCon = 0;
        float have[kDests] = {};
        for (int s = 0; s < kSources; ++s)
            for (int d = 0; d < kDests; ++d) {
                float& a = con[s][d];
                const float to = v[p_patch_1_1 + s * kDests + d] >= .5f ? 1.f : 0.f;
                a += (to - a) * pc;
                if (to == 0.f && a < .0005f) a = 0.f;
                if (a > 0.f) { cons[nCon++] = {(uint8_t)s, (uint8_t)d, a}; have[d] += a; }
            }
        for (int d = 0; d < kDests; ++d) patched[d] = clampf(have[d], 0.f, 1.f);

        // touch: any held bridge to any held gateway, through the body
        const float prs = clampf(v[p_pressure] + press * .6f, 0.f, 1.f);
        for (int i = 0; i < 5; ++i) br[i].to = v[p_bridge1 + i] >= .5f ? 1.f : 0.f;
        for (int i = 0; i < 6; ++i) gw[i].to = v[p_gate1 + i] >= .5f ? prs : 0.f;
        const float tc = 1.f - std::exp(-(float)m / (.02f * sr));
        for (int i = 0; i < 5; ++i) br[i].next(tc);
        for (int i = 0; i < 6; ++i) gw[i].next(tc);

        // targets for the per-sample ramps
        tones.to = v[p_tones] * 4.f;
        actK.to = v[p_activation] * 1.15f;
        warp.to = v[p_warp] * v[p_warp];
        interf.to = v[p_interfere];
        flutter.to = v[p_flutter] * v[p_flutter];
        float fb = std::pow(v[p_decay], .75f) * 1.1f;
        if (!gate) fb = fb > .93f ? .93f : fb;       // without a key or Drone a howl must die away
        if (stopped && !drone) fb = fb > .5f ? .5f : fb;
        decay.to = fb;
        ext.to = v[p_external];
        strength.to = 1.f + v[p_strength] * v[p_strength] * 30.f;
        blend.to = v[p_blend];
        velG.to = 1.f - v[p_velocity] * (1.f - lastVel);
        level.to = std::pow(10.f, v[p_level] / 20.f);
        if (first) {
            Ramp* all[] = {&tones, &actK, &warp, &interf, &flutter, &decay, &ext, &strength, &blend, &velG, &level};
            for (Ramp* r : all) r->v = r->to;
            first = false;
        }

        // the clock: Time, fine, and the slow modulators (the fast Sub flutter is added per sample)
        float t = std::log2(timeSec(v[p_time])) + (v[p_time_fine] - .5f) * .2f + v[p_drift] * driftNow[1] * .03f;
        timeOct += (t - timeOct) * (1.f - std::exp(-(float)m / (.04f * sr)));
        if (wasFirstTime) { timeOct = t; wasFirstTime = false; }

        // filters that follow the clock and the Filter knob (with its patch and touch)
        const float timeNow = fastExp2(timeOct + timeModSm);
        modAtSet = timeModSm;
        const float clk = (float)kCells / clampf(timeNow, .012f, 4.f);
        preLp.set(clampf(.42f * clk, 300.f, .42f * sr), sr, .72f);
        postLp.set(clampf(.40f * clk, 300.f, .42f * sr), sr, .72f);
        clockNorm = clk / sr;
        const float fcv = (v[p_filter_cv] - .5f) * 2.f;
        const float stirNorm = src[5];
        float cv = dest[12] + (1.f - patched[12]) * stirNorm;
        float fo = std::log2(cutHz(v[p_filter])) + fcv * cv * 3.f + gw[3].v * touch * 3.f;
        cutOct += (fo - cutOct) * (1.f - std::exp(-(float)m / (.008f * sr)));
        loopLp.set(clampf(fastExp2(cutOct), 25.f, 18000.f), sr, .8f);
        const float ab = clampf(v[p_absorb] + dest[6], 0.f, 1.f), open = 1.f - ab;
        absC += (1.f - std::exp(-2.f * kPi * (180.f + 16000.f * open * open * std::sqrt(open)) / sr) - absC) * .5f;
        absG = 1.f - .7f * ab;

        // the agitation generator
        float rate = stirHz(v[p_speed]) * fastExp2(dest[10] * 3.f);
        stirInc = clampf(rate / sr, 0.f, .2f);
        stirRise = .03f + .94f * v[p_angle];
        outsideKind = (int)(v[p_outside] + .5f);
        grit = v[p_grit];
        // noise level of the chip: more at long times, silent until there is something in the loop
        // with no key and no Drone the loop loses 60 dB in about 8 s, however long one pass is (not at the very top of Decay)
        tailTo = 1.2f;
        if (gate == 0.f && v[p_decay] < .96f) {
            const float pass = (float)kCells / (clockNorm * sr) * fastExp2(timeModSm - modAtSet);
            tailTo = std::exp(-6.9078f * pass / 8.f);
        }
        hiss = grit * grit * (.004f + .018f * clampf(timeNow / 2.5f, 0.f, 1.f)) * clampf(loopEnv * 40.f + env * env * .7f, 0.f, 1.f);
    }

    static float blep(float t, float dt)
    {
        if (t < dt) { t /= dt; return t + t - t * t - 1.f; }
        if (t > 1.f - dt) { t = (t - 1.f) / dt; return t * t + t + t + 1.f; }
        return 0.f;
    }
    float shape(int i, float p, float dt)
    {
        const float tri = 4.f * std::fabs(p - .5f) - 1.f;
        switch (i) {
        case 0: return tri;
        case 1: return (2.f * p - 1.f) - blep(p, dt);
        case 2: {                                    // folded: the triangle pushed round a sine
            float x = tri * 1.15f;
            x = x - std::floor(x * .5f + .5f) * 2.f;  // -1..1 parabola sine of x*pi
            const float s = 4.f * x * (1.f - std::fabs(x));
            return .775f * s + .225f * s * std::fabs(s);
        }
        case 3: {                                    // pulse with its sub
            float q = p + .68f; q -= std::floor(q);
            const float pulse = (p < .32f ? 1.f : -1.f) + blep(p, dt) - blep(q, dt);
            return .62f * pulse + .38f * sq2;
        }
        default: {                                   // fat jagged square
            float q = p + .5f; q -= std::floor(q);
            const float s = (p < .5f ? 1.f : -1.f) + blep(p, dt) - blep(q, dt);
            const float saw = (2.f * p - 1.f) - blep(p, dt);
            const float x = .85f * s + .5f * saw;
            return x - x * x * x * .16f;
        }
        }
    }

    float tone(float hz, float pos)
    {
        const float dt = clampf(hz / (4.f * sr), 0.f, .2f);
        const int lo = pos >= 3.999f ? 3 : (int)pos;
        const float f = pos - (float)lo;
        for (int k = 0; k < 4; ++k) {
            ph += dt;
            if (ph >= 1.f) { ph -= 1.f; ++cycle; }
            // half-rate square for the pulse shape, edge smoothed
            float h = ph * .5f + (float)(cycle & 1) * .5f, h2 = h + .5f; h2 -= std::floor(h2);
            sq2 = (h < .5f ? 1.f : -1.f) + blep(h, dt * .5f) - blep(h2, dt * .5f);
            float a = shape(lo, ph, dt);
            if (f > .0005f) a += (shape(lo + 1, ph, dt) - a) * f;
            fir[firAt] = fir[firAt + kFir] = a;
            if (++firAt == kFir) firAt = 0;
        }
        float o = 0.f;
        const float* z = fir + firAt;
        for (int i = 0; i < kFir; ++i) o += z[i] * coef[i];
        // core triangle and sub-harmonics for the patch points
        coreOut = 4.f * std::fabs(ph - .5f) - 1.f;
        const float half = (cycle & 1) ? 1.f : -1.f, deep = (cycle & 8) ? 1.f : -1.f;
        subOut = .6f * half + .4f * deep;
        return o;
    }

    float sample()
    {
        // destinations from last sample's sources
        std::memset(dest, 0, sizeof dest);
        for (int i = 0; i < nCon; ++i) dest[cons[i].d] += cons[i].a * src[cons[i].s];

        env += (gate - env) * (gate > env ? attC : relC);
        if (env < 1e-5f && gate == 0.f) env = 0.f;

        // touch: the held bridges' signals (your skin adds a little of its own) reach the held gateways
        float t = 0.f, bs = 0.f;
        const float bridgeSig[5] = {subOut * .7f, coreOut, loopCv, smear * 2.f, src[5] * 2.f - 1.f};
        for (int i = 0; i < 5; ++i) { t += br[i].v * (bridgeSig[i] + .3f); bs += br[i].v; }
        touch = clampf(t, -1.6f, 1.6f) * (bs > 0.f ? 1.f : 0.f);

        // pitch, with the loop's interference (or a patched Tonic Mod) and the Tonic plate
        const float warpSig = dest[1] + (1.f - patched[1]) * loopCv;
        float oct = pitchBase + keyOct + v[p_drift] * driftNow[0] * .025f + warp.next(smooth) * 1.6f * warpSig + gw[0].v * touch * .9f;
        const float hz = clampf(fastExp2(oct), 1.f, 12000.f);
        float pos = tones.next(smooth) + (v[p_tones_cv] - .5f) * 8.f * dest[9];
        pos = clampf(pos, 0.f, 4.f);
        const float osc = tone(hz, pos);

        // wake: how much of the tones reach the delay
        const float inter = interf.next(smooth);
        float a = actK.next(smooth) + (v[p_wake_cv] - .5f) * 2.f * dest[8] + inter * (loopCv * 1.4f - loopEnv * 1.2f) + gw[5].v * touch * .7f;
        a = clampf(a, 0.f, 1.2f);
        act += (a - act) * .02f;                      // about 1 ms: crackle stays, hard steps do not
        const float tones_ = osc * act * act * env * velG.next(smooth) * .5f;

        // the outside input
        float o = 0.f;
        if (outsideKind == 1) o = noise() * .25f;
        else if (outsideKind == 2) {
            humPh += 60.f / sr; if (humPh >= 1.f) humPh -= 1.f;
            const float tri = 4.f * std::fabs(humPh - .5f) - 1.f;
            o = .14f * (tri + .7f * tri * tri * tri) + .02f * (2.f * humPh - 1.f);
        } else if (outsideKind == 3) {
            humPh += 100.f / sr; if (humPh >= 1.f) { humPh -= 1.f; cable = noise() > .1f ? (noise() + 1.f) * .5f : 0.f; }
            cableSm += (cable - cableSm) * .01f;
            o = cableSm * (.16f * (humPh < .12f ? 1.f : -.14f) + .03f * noise());
        }
        o = (o + dest[0] * .5f) * env;
        const float strong = softClip(o * strength.next(smooth));
        follow += (std::fabs(strong) - follow) * (std::fabs(strong) > follow ? .01f : .0008f);
        const float extSig = strong * ext.next(smooth) * .6f;
        const float dry = tones_ + extSig;

        // the delay clock, with audio-rate flutter from Sub (or a patched Time Mod) and the loop through Time CV
        const float fm = dest[2] + (1.f - patched[2]) * subOut;
        const float tcv = dest[3] + (1.f - patched[3]) * loopCv;
        float mod = -flutter.next(smooth) * .55f * fm + (v[p_time_cv] - .5f) * 2.4f * tcv - dest[4]
                    + gw[1].v * touch * .7f - gw[2].v * touch * .45f;
        timeModSm += (mod - timeModSm) * .5f;
        const float ticks = clampf(clockNorm * fastExp2(-(timeModSm - modAtSet)), .02f, 32.f);

        const float decayG = clampf(decay.next(smooth) + (v[p_decay_cv] - .5f) * 1.6f * dest[5], 0.f, gate > 0.f ? 1.1f : .93f);
        tail += (tailTo - tail) * smooth;
        const float loopG = decayG < tail ? decayG : tail;
        float in = dry + gw[4].v * touch * .25f * env + fbSig;
        in = preLp.lp(in);
        in += noise() * hiss;

        acc += ticks;
        const int nT = (int)acc;
        acc -= (float)nT;
        if (nT > 0) {
            float sum = 0.f;
            const float step = (in - xPrev) / (float)nT;
            float x = xPrev;
            for (int k = 0; k < nT; ++k) {
                x += step;
                sum += mem[wr];
                mem[wr] = x;
                wr = (wr + 1) & (kCells - 1);
            }
            hold = sum / (float)nT;
            xPrev = in;
        }
        const float out = postLp.lp(hold);
        float f = loopLp.lp(out) * .95f;
        const float dc = f - dcX + .998f * dcY + 1e-20f;
        dcX = f; dcY = dc;
        fbSig = softClip(dc * loopG);
        loopCv = clampf(dc * 2.2f, -1.f, 1.f);
        smear += (loopCv - smear) * .025f;
        loopEnv += (std::fabs(dc) - loopEnv) * (std::fabs(dc) > loopEnv ? .004f : .00015f);
        if (loopEnv < 1e-6f) loopEnv = 0.f;

        // Absorb, Blend, Level
        abs1 += (dc - abs1) * absC + 1e-20f;
        abs2 += (abs1 - abs2) * absC;
        absGs += (absG - absGs) * smooth;
        const float wet = abs2 * absGs;
        blSm += (clampf(blend.next(smooth) + dest[7], 0.f, 1.f) - blSm) * smooth;
        const float bl = blSm;
        const float dg = bl < .5f ? 1.f : 2.f * (1.f - bl), wg = bl < .5f ? 2.f * bl : 1.f;
        float y = dry * dg * 1.1f + wet * wg * 1.25f;
        const float hp = y - odcX + .9975f * odcY + 1e-20f;
        odcX = y; odcY = hp;
        const float result = hp;

        // stir: rises and falls for ever, or follows its gate
        if (patched[11] > .5f) {
            const bool hi = dest[11] > .2f;
            if (hi) stirLin = clampf(stirLin + stirInc / stirRise, 0.f, 1.f);
            else stirLin = clampf(stirLin - stirInc / (1.f - stirRise), 0.f, 1.f);
            stirPh = stirLin * stirRise;
        } else {
            stirPh += stirInc;
            if (stirPh >= 1.f) stirPh -= 1.f;
            stirLin = stirPh < stirRise ? stirPh / stirRise : 1.f - (stirPh - stirRise) / (1.f - stirRise);
        }
        src[0] = strong; src[1] = clampf(follow * 2.f, 0.f, 1.f); src[2] = loopCv; src[3] = coreOut; src[4] = subOut;
        src[5] = stirLin; src[6] = clampf(result * 1.5f, -1.f, 1.f);

        if (kill == 1) {                             // CC120: fade, empty, come back
            mute -= 1.f / (.006f * sr);
            if (mute <= 0.f) {
                mute = 0.f; kill = 2;
                std::memset(mem, 0, sizeof mem);
                preLp.clear(); postLp.clear(); loopLp.clear(); fbSig = 0.f; hold = 0.f; xPrev = 0.f; abs1 = abs2 = 0.f;
                dcX = dcY = 0.f; loopCv = 0.f; smear = 0.f; loopEnv = 0.f; env = 0.f;
            }
        } else if (mute < 1.f) {
            mute = clampf(mute + 1.f / (.006f * sr), 0.f, 1.f);
            kill = 0;
        }
        return limit.run(ceiling(outLp.lp(result * level.next(smooth))) * mute);
    }

    struct Con { uint8_t s, d; float a; };

    float sr = 44100.f, smooth = .005f;
    float mem[kCells];
    float coef[kFir];
    float fir[kFir * 2];
    int wr = 0, firAt = 0;
    float acc = 0.f, xPrev = 0.f, hold = 0.f;
    float ph = 0.f, sq2 = 0.f, coreOut = 0.f, subOut = 0.f, humPh = 0.f, cable = 0.f, cableSm = 0.f;
    uint32_t cycle = 0, rng = 1;
    Svf preLp, postLp, loopLp;
    float dcX = 0.f, dcY = 0.f, odcX = 0.f, odcY = 0.f, abs1 = 0.f, abs2 = 0.f, fbSig = 0.f;
    float loopCv = 0.f, smear = 0.f, loopEnv = 0.f, follow = 0.f, touch = 0.f, act = 0.f;
    float env = 0.f, gate = 0.f, attC = .01f, relC = .001f;
    float pitchBase = 6.f, keyOct = 0.f, bendIn = 0.f, lastVel = .8f;
    float timeOct = 0.f, timeModSm = 0.f, modAtSet = 0.f, clockNorm = 1.f, cutOct = 10.f;
    float tail = 1.2f, tailTo = 1.2f, blSm = .45f, absGs = 1.f, absC = 1.f, absG = 1.f, stirInc = 0.f, stirRise = .5f, stirPh = 0.f, stirLin = 0.f, grit = 0.f, hiss = 0.f;
    float driftTimer = 0.f, driftTo[2] = {}, driftNow[2] = {};
    float src[kSources] = {}, dest[kDests] = {}, patched[kDests] = {};
    float con[kSources][kDests] = {};
    Con cons[kSources * kDests];
    int nCon = 0, outsideKind = 0;
    Ramp br[5], gw[6], tones, actK, warp, interf, flutter, decay, ext, strength, blend, velG, level;
    Held held[16] = {};
    int nHeld = 0, lastNote = 60, kill = 0;
    bool sustain = false, stopped = false, wasDrone = false, first = true, wasFirstTime = true;
    float mute = 1.f;
    TruePeak limit;
    Svf outLp;
};

} // namespace cv
