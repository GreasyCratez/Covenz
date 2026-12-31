// Covenz - a drone voice dripping into a dirty delay that talks back, by GreasyCratez. An instrument.
//
// Signal flow and the delay: cv_engine.h. Parameters (permanent order): cv_params.h, written by tools/spec.py.
// Programs: tools/programs.py (writes cv_programs.h).
//
// Playing: keys (or pads) give pitch and gate, last key wins, C3 (note 60) is the Tonic knob as it stands. DRONE holds
// the voice without keys and is off on load. Transport stop, all-notes-off and state loads let the keys go; DRONE stays
// until it is switched off. Without a key or DRONE the loop dies away in about 8 s
// unless Decay is above 96 %, so every howl ends.
// Plates: tap a bridge and a gateway to join them. LATCH on: a plate stays until tapped again. LATCH off: a tap is a
// touch that lets go by itself after Touch Time. CLEAR lets every plate go; UNPATCH pulls every patch cord.
//
// SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "gc_levels.h"
#include "gc_preset_report.h"
#include "cv_engine.h"
#include "cv_programs.h"

#include <cstdio>
#include <memory>

namespace {

using namespace cv;

constexpr int kPlates = 11;

class Covenz : public mpc::Plugin {
public:
    Covenz() : mpc::Plugin(makeInfo()), eng_(new Engine())
    {
        for (int i = 0; i < kNumParams; ++i) {
            const Def& d = kDefs[i];
            if (i == p_level) addParam(mpc::floatParam(d.id, d.name, -48.f, 12.f, d.def, "dB", 1));
            else if (d.kind == 0) addParam(mpc::floatParam(d.id, d.name, 0.f, 1.f, d.def, "", 3));
            else if (d.kind == 2) addParam(mpc::choiceParam(d.id, d.name, std::vector<std::string>(d.choice, d.choice + d.choices), (int)d.def));
            else addParam(mpc::boolParam(d.id, d.name, d.def >= .5f));
        }
        for (int k = 0; k < kNumPrograms; ++k)
            addProgram(kProgramNames[k], gclev::level(kProgramNames[k], std::vector<float>(kPrograms[k], kPrograms[k] + kNumParams)));
    }

    void prepare(double sampleRate, int) override
    {
        pull();
        eng_->init(sampleRate);
        rate_ = (float)sampleRate;
        was_ = false;
    }
    // Called after a state load, a program pick and on resume: let the keys go; nothing is cut.
    void reset() override { drop_.store(true); }

    void parameterChanged(int i, float) override
    {
        if (i >= p_bridge1 && i <= p_gate6) touched_[i - p_bridge1].store(true);
    }

    void process(mpc::ProcessContext& ctx) override
    {
        if (drop_.exchange(false)) eng_->allOff(false);
        const bool playing = ctx.transport.valid && ctx.transport.playing;
        if (was_ && !playing) eng_->allOff(false);          // transport stop
        was_ = playing;
        keysFor(ctx.numFrames);
        pull();
        float* left = ctx.outputs[0];
        float* right = ctx.outputs[1];
        int at = 0;
        for (int m = 0; m <= ctx.numMidiEvents; ++m) {
            const int until = m < ctx.numMidiEvents ? mpc::clamp(ctx.midi[m].sampleOffset, at, ctx.numFrames) : ctx.numFrames;
            if (until > at) eng_->process(left + at, right + at, until - at);
            at = until;
            if (m < ctx.numMidiEvents) handle(ctx.midi[m]);
        }
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char b[32];
        auto secs = [&](float s) {
            if (s < .9995f) std::snprintf(b, sizeof b, "%.0f ms", (double)(s * 1000.f));
            else std::snprintf(b, sizeof b, "%.1f s", (double)s);
        };
        auto hertz = [&](float f) {
            if (f < 1.f) std::snprintf(b, sizeof b, "%.2f Hz", (double)f);
            else if (f < 100.f) std::snprintf(b, sizeof b, "%.1f Hz", (double)f);
            else if (f < 999.5f) std::snprintf(b, sizeof b, "%.0f Hz", (double)f);
            else std::snprintf(b, sizeof b, "%.1f kHz", (double)(f / 1000.f));
        };
        auto pc = [&](float x) { std::snprintf(b, sizeof b, "%.0f %%", (double)(x * 100.f)); };
        auto signedPc = [&](float x) { std::snprintf(b, sizeof b, "%+.0f %%", (double)(x * 200.f - 100.f)); };
        switch (index) {
        case p_tonic: hertz(tonicHz(v)); break;
        case p_fine: std::snprintf(b, sizeof b, "%+.0f ct", (double)((v - .5f) * 200.f)); break;
        case p_time: secs(timeSec(v)); break;
        case p_time_fine: std::snprintf(b, sizeof b, "%+.1f %%", (double)((std::pow(2.f, (v - .5f) * .2f) - 1.f) * 100.f)); break;
        case p_filter: hertz(cutHz(v)); break;
        case p_speed: {
            const float f = stirHz(v);
            if (f < .1f) std::snprintf(b, sizeof b, "%.0f s", (double)(1.f / f));
            else hertz(f);
            break;
        }
        case p_attack: secs(attackSec(v)); break;
        case p_release: secs(releaseSec(v)); break;
        case p_glide: if (v <= .001f) std::snprintf(b, sizeof b, "Off"); else secs(glideSec(v)); break;
        case p_touch_time: secs(touchSec(v)); break;
        case p_bend: std::snprintf(b, sizeof b, "%.0f st", (double)std::floor(v * 12.f + .5f)); break;
        case p_wake_cv: case p_tones_cv: case p_time_cv: case p_decay_cv: case p_filter_cv: signedPc(v); break;
        case p_tones: case p_activation: case p_interfere: case p_warp: case p_flutter: case p_decay: case p_absorb: case p_blend:
        case p_angle: case p_strength: case p_external: case p_velocity: case p_grit: case p_drift: case p_pressure: pc(v); break;
        default: return false;
        }
        out = b;
        return true;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Covenz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('C', 'o', 'v', 'z');
        i.version = 1010;
        i.isInstrument = true;
        i.numInputs = 0;
        i.numOutputs = 2;
        return i;
    }
    void release(int i)                                    // the plugin lets a key go and tells the screen
    {
        if (!getBool(i)) return;
        set(i, 0.f);
        notifyHostParameterChanged(i);
    }
    // CLEAR, UNPATCH, and the plates that let go by themselves while LATCH is off.
    void keysFor(int frames)
    {
        if (getBool(p_clear)) {
            for (int i = 0; i < kPlates; ++i) release(p_bridge1 + i);
            release(p_clear);
        }
        if (getBool(p_clear_patch)) {
            for (int i = p_patch_1_1; i < kNumParams; ++i) release(i);
            release(p_clear_patch);
        }
        const bool latch = getBool(p_latch);
        for (int i = 0; i < kPlates; ++i) {
            const bool on = getBool(p_bridge1 + i);
            if (touched_[i].exchange(false) && on) left_[i] = (int)(touchSec(get(p_touch_time)) * rate_);
            if (on && !latch) {
                left_[i] -= frames;
                if (left_[i] <= 0) release(p_bridge1 + i);
            }
        }
    }
    void pull()
    {
        for (int i = 0; i < kNumParams; ++i) eng_->v[i] = get(i);
    }
    void handle(const mpc::MidiEvent& e)
    {
        if (e.isNoteOn()) eng_->noteOn(e.note(), e.velocity());
        else if (e.isNoteOff()) eng_->noteOff(e.note());
        else if (e.isPitchBend()) eng_->bend((float)e.pitchBend() / 8192.f);
        else if (e.status() == 0xD0) eng_->press = (float)e.data[1] / 127.f;
        else if (e.isController()) {
            if (e.controller() == 1) eng_->press = (float)e.controllerValue() / 127.f;
            else if (e.controller() == 64) eng_->setSustain(e.controllerValue() >= 64);
            else if (e.isAllNotesOff()) eng_->allOff(e.controller() == 120);
        }
    }

    std::unique_ptr<Engine> eng_;
    std::atomic<bool> drop_{false};
    std::atomic<bool> touched_[kPlates] = {};
    int left_[kPlates] = {};
    float rate_ = 44100.f;
    bool was_ = false;
};

} // namespace

GC_PLUGIN_ENTRY(Covenz)
