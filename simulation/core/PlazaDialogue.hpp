#pragma once
#include <array>
#include <cmath>
#include <algorithm>

namespace UrbanX {

// Authored turns in the pilot route ID space, with 50 ms ticks.
// Text has static lifetime, so a snapshot needs only a pointer to its line.
struct PlazaLine {
    int actor,duration;
    const char* text;
};
struct DialoguePlan {
    int first,second;
    const PlazaLine* lines;
    int count;
};

inline constexpr PlazaLine bookshop[]={
    {4,32,"Vols entrar a la llibreria?"},
    {3,43,"Sí, quiero buscar un cómic."},
    {4,35,"Mira, és aquí al costat."},
    {3,33,"Perfecto, vamos."}
};
inline constexpr PlazaLine passing[]={
    {7,35,"Perdona, ¿me dejas pasar?"},
    {2,32,"Sí, claro. Adelante."},
    {7,24,"¡Gracias!"}
};
inline constexpr std::array<DialoguePlan,2> plazaDialogues{{
    {3,4,bookshop,4}, {7,2,passing,3}
}};

struct SocialCue {
    int partner=-1;
    const PlazaLine* line=nullptr;
    double beat=0,nod=0;
};

struct PlazaDialogue {
    static constexpr int approach=12,grace=30,breakTicks=7;
    int nearTicks=0,awayTicks=0,turn=0,elapsed=0;
    bool started=false,ended=false;

    // Separate entry and exit radii keep a pair from chattering at the
    // boundary. Only query the scene after a sustained encounter.
    template<class Visible>
    const PlazaLine* advance(const DialoguePlan& plan,double distance,bool interrupted,Visible visible) {
        if (ended) return nullptr;
        const bool near=distance>=60 && distance<=(started ? 210 : 165);
        if (!started && near && !interrupted && ++nearTicks<approach) return nullptr;
        if (!near || interrupted || !visible()) {
            nearTicks=0;
            if (started && ++awayTicks>=grace) ended=true;
            return nullptr;
        }
        started=true;
        awayTicks=0;
        const auto& line=plan.lines[turn];
        if (elapsed==line.duration+breakTicks) {
            if (++turn==plan.count) {
                ended=true;
                return nullptr;
            }
            elapsed=0;
        }
        const auto& current=plan.lines[turn];
        return elapsed++<current.duration ? &current : nullptr;
    }

    SocialCue cue(const DialoguePlan& plan,int actor,const PlazaLine* line) const {
        if (!started || ended || awayTicks || (actor!=plan.first && actor!=plan.second)) return {};
        SocialCue out;
        out.partner=actor==plan.first ? plan.second : plan.first;
        if (!line) return out;
        const double t=double(elapsed-1)/line->duration;
        auto pulse=[&](double start,double length) {
            const double u=std::clamp((t-start)/length,0.,1.);
            const double v=std::sin(3.141592653589793*u);
            return v*v;
        };
        if (line->actor==actor) {
            out.line=line;
            out.beat=pulse(.04,.64)+.38*pulse(.68,.30);
        } else out.nod=pulse(.54,.42);
        return out;
    }
};
}
