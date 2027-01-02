#include "plaza_pair.hpp"
#include "../simulation/core/PlazaDialogue.hpp"
#include <cassert>
#include <fstream>
#include <iostream>
using namespace UrbanX;

static void concurrentDetours() {
    using namespace UrbanX;
    PlazaRoutes routes;
    assert(PilotPair::build(routes));
    PlazaCrowd crowd;
    int simultaneous=0;
    bool finished=false;
    for (int t=0;t<=400;++t) {
        const auto f=crowd.sample(routes,t,0,PilotPair::visitor);
        if (f.actors.empty()) break;
        auto a=f.get(3),b=f.get(4);
        assert(a && b);
        for (auto p:{a,b}) assert(std::hypot(p->east+1590,p->north+500)>=75);
        assert(std::hypot(a->east-b->east,a->north-b->north)>=60);
        if (a->north<-550 && b->north>-450) ++simultaneous;
        if (a->east==-1100 && b->east==-1100) finished=true;
    }
    std::cout<<simultaneous<<" concurrent detour ticks"<<std::endl;
    assert(simultaneous>10 && finished);
    PlazaDetour::Progress time{};
    time.fill(90*4);
    assert(PlazaDetour::plan(routes,3,time,PilotPair::visitor));
    PlazaDetour obstacle;
    obstacle.start={-1650,-640};
    obstacle.path={{-1650,-615}};
    PlazaDetour::Reservations active{};
    active[4]=&obstacle;
    assert(!PlazaDetour::plan(routes,3,time,PilotPair::visitor,active));
}

static void companionTurns() {
    PlazaRoutes routes;
    assert(PilotPair::build(routes));
    PlazaCrowd crowd;
    const PlazaVisitor delayed{-1590,-550,true};
    Pose last[2]{};
    int waiting=0,turns=0;
    Snapshot mid,after;
    for (int n=0;n<=240*4;++n) {
        const int t=n/4;
        auto f=crowd.sample(routes,t,(n%4)*.25,delayed);
        assert(f.get(3) && f.get(4));
        const auto& a=*f.get(3);
        const auto& b=*f.get(4);
        assert(std::hypot(a.east-b.east,a.north-b.north)>=60);
        if (n==160*4) mid=f;
        if (n==220*4) after=f;
        for (int i=0;i<2;++i) {
            auto p=*f.get(3+i);
            if (n) {
                const double change=std::abs(shortTurn(last[i].yaw,p.yaw));
                assert(change<=3.000001);
                turns+=change>0;
                if (i==1 && t>=145 && t<200 && last[i].east==p.east) ++waiting;
            }
            last[i]=p;
        }
    }
    assert(turns>40 && waiting>200);
    assert(after.get(4)->east>mid.get(4)->east+50);
    auto seek=crowd.sample(routes,160,0,delayed);
    assert(seek.get(3)->yaw==mid.get(3)->yaw);
    auto replay=crowd.sample(routes,220,0,delayed);
    for (int id:{3,4}) {
        assert(replay.get(id)->east==after.get(id)->east);
        assert(replay.get(id)->yaw==after.get(id)->yaw);
    }
    // Block the detour itself. The companion eventually leaves rather
    // than waiting forever for someone who cannot approach.
    crowd.sample(routes,160,0,delayed);
    const PlazaVisitor blocked{mid.get(3)->east+75,mid.get(3)->north,true};
    auto timeout=crowd.sample(routes,225,0,blocked);
    assert(timeout.get(3)->distance==mid.get(3)->distance);
    assert(timeout.get(4)->east>mid.get(4)->east);
    std::cout<<"Companion wait, timeout, turn rate and replay passed\n";
}

static void checkAttention() {
    WalkerFocus focus;
    focus.consider(0,-140,0,true);
    focus.consider(0,301,0,true);
    focus.consider(0,176,0,false);
    focus.consider(0,0,0,true);
    focus.consider(NAN,10,0,true);
    focus.consider(0,10,INFINITY,true);
    assert(focus.distance==0);
    focus.consider(80,100,0,false);
    assert(focus.angle==.62 && !focus.player);
    focus.consider(-30,100,0,false);
    focus.consider(30,100,0,false);
    assert(focus.angle<0);
    focus.consider(60,240,0,true);
    focus.consider(-10,40,0,false);
    assert(focus.player && focus.angle>0);
    WalkerAttention a;
    for (int i=0;i<12;++i) a=a.advance(focus);
    assert(a.smile==1 && a.alert==0 && a.interest==1 && a.gaze==focus.angle);
    WalkerFocus near;
    near.consider(1,-80,-179,true);
    assert(near.angle<0 && near.angle>-.04);
    for (int i=0;i<12;++i) a=a.advance(near);
    assert(a.smile==0 && a.alert==1);
    for (int i=0;i<12;++i) a=a.advance({});
    assert(a.alert==0 && a.interest==0 && a.gaze==0);

    PlazaRoutes routes;
    assert(PilotPair::build(routes));
    PlazaCrowd crowd;
    const PlazaVisitor player{-1900,-500,true};
    crowd.sample(routes,0,0,player);
    int queries=0;
    auto blocked=[&](double e,double n,double toE,double toN) {
        ++queries;
        assert(e<toE && (n==-550 || n==-450));
        assert(toE==player.east && toN==player.north);
        return false;
    };
    auto hidden=crowd.sample(routes,8,.5,player,blocked);
    assert(queries==16 && hidden.get(3)->attention.interest==0);
    assert(crowd.sample(routes,8,.5,player).get(3)->attention.interest==0);
    crowd.sample(routes,0,0,player);
    auto half=crowd.sample(routes,1,.5,player);
    assert(half.get(3)->attention.interest==.0625);
    assert(crowd.sample(routes,1,.5,{},blocked).get(3)->attention.interest==.0625);
    assert(queries==16);
    assert(crowd.sample(routes,1,0,player).get(3)->attention.interest==0);
    auto early=crowd.sample(routes,11,0,player);
    assert(early.get(3)->attention.gaze<0 && early.get(4)->attention.gaze>0);
    assert(early.get(3)->attention.smile>.99);
    auto close=crowd.sample(routes,40,0,player);
    assert(close.get(3)->attention.alert>.8);
    auto paused=crowd.sample(routes,40,0);
    assert(paused.get(3)->attention.alert==close.get(3)->attention.alert);
    assert(crowd.sample(routes,52,0).get(3)->attention.interest==0);
    auto rewind=crowd.sample(routes,11,0);
    assert(early.get(3)->attention.gaze==rewind.get(3)->attention.gaze);
    for (int i=12;i<40;++i) crowd.sample(routes,i,.75,player);
    auto replay=crowd.sample(routes,40,0,player);
    for (int id:{3,4}) {
        const auto& b=close.get(id)->attention;
        const auto& c=replay.get(id)->attention;
        assert(b.gaze==c.gaze && b.smile==c.smile && b.alert==c.alert);
    }
    std::cout<<"Attention cone, priorities, proximity, release and rewind passed\n";
}

static void dialogueTiming() {
    for (const auto& plan:plazaDialogues) {
        PlazaDialogue d;
        int visible=0;
        auto clear=[&](){ ++visible; return true; };
        for (int i=0;i<100;++i) assert(!d.advance(plan,166,false,clear));
        for (int i=1;i<d.approach;++i) assert(!d.advance(plan,164,false,clear));
        assert(!visible);
        assert(d.advance(plan,164,false,clear)==plan.lines);
        assert(d.advance(plan,209,false,clear)==plan.lines);
        const int saved=d.elapsed;
        for (int i=0;i<d.grace-1;++i) {
            assert(!d.advance(plan,100,false,[](){return false;}));
            assert(d.cue(plan,plan.first,nullptr).partner<0);
        }
        assert(d.elapsed==saved && !d.ended);
        assert(d.advance(plan,110,false,clear)==plan.lines && d.elapsed==saved+1);
        for (int i=0;i<d.grace;++i) assert(!d.advance(plan,211,false,clear));
        assert(d.ended && !d.advance(plan,140,false,clear));
        d={};
        int spoken=0,beats=0,nods=0;
        for (int i=0;i<400;++i) {
            const auto* line=d.advance(plan,120,false,clear);
            const auto a=d.cue(plan,plan.first,line),b=d.cue(plan,plan.second,line);
            assert(!a.line || !b.line);
            assert(a.beat>=0 && a.beat<=1 && b.beat>=0 && b.beat<=1);
            if (line) {
                ++spoken;
                assert(line->text[0] && (a.line==line || b.line==line));
                auto speaker=a.line ? a : b,listener=a.line ? b : a;
                assert(speaker.partner!=line->actor && listener.partner==line->actor);
                assert(listener.beat==0 && speaker.nod==0);
                beats+=speaker.beat>.9;
                nods+=listener.nod>.9;
            }
        }
        int expected=0;
        for (int i=0;i<plan.count;++i) expected+=plan.lines[i].duration;
        assert(spoken==expected && d.ended && beats>=plan.count && nods>=plan.count);
    }
    std::cout<<"Seven authored turns, speaker exclusivity, gesture beats and interrupted dialogue passed\n";
}

static void plazaConversations(const PlazaRoutes& routes) {
    PlazaCrowd crowd;
    std::array<int,2> lines{},ticks{};
    int gestures=0,nods=0;
    Snapshot reference;
    for (int t=0;t<1200;++t) {
        const auto f=crowd.sample(routes,t,0);
        if (t==112) reference=f;
        for (int k=0;k<2;++k) {
            const auto& plan=plazaDialogues[k];
            int speakers=0;
            for (int id:{plan.first,plan.second}) {
                auto* p=f.get(id);
                if (!p) continue;
                gestures+=p->attention.beat>.6;
                nods+=p->attention.nod>.6;
                if (!p->line) continue;
                ++speakers;
                if (p->lineTick==0) ++lines[k];
                assert(lines[k]>0 && lines[k]<=plan.count);
                assert(p->line==&plan.lines[lines[k]-1] && p->line->actor==id);
                assert(p->lineTick>=0 && p->lineTick<p->line->duration);
                ++ticks[k];
            }
            assert(speakers<=1);
        }
    }
    std::cout<<"Pilot turns "<<lines[0]<<" + "<<lines[1]<<", active ticks "<<ticks[0]<<" + "<<ticks[1]<<std::endl;
    assert(lines[0]==4 && lines[1]==3 && ticks[0]==143 && ticks[1]==91);
    assert(gestures>50 && nods>20);
    assert(reference.get(3)->line);
    // Rewind into the second turn, batch forward, then obstruct sight.
    crowd.sample(routes,80,0);
    auto again=crowd.sample(routes,112,0);
    assert(again.get(3)->line==reference.get(3)->line);
    assert(again.get(3)->lineTick==reference.get(3)->lineTick);
    assert(again.get(3)->attention.beat==reference.get(3)->attention.beat);
    auto blocked=[](double,double,double,double){return false;};
    auto pause=crowd.sample(routes,112,0,{},blocked);
    assert(pause.get(3)->lineTick==again.get(3)->lineTick);
    auto quiet=crowd.sample(routes,118,0,{},blocked);
    assert(!quiet.get(3)->line && !quiet.get(4)->line);
    auto resume=crowd.sample(routes,119,0);
    assert(resume.get(3)->lineTick==again.get(3)->lineTick+1);
    auto at=resume.get(3);
    auto interrupted=crowd.sample(routes,120,0,{at->east,at->north,true});
    assert(!interrupted.get(3)->line && !interrupted.get(4)->line);
    crowd.sample(routes,155,0,{},blocked);
    assert(!crowd.sample(routes,176,0).get(4)->line);
}

int main() {
    dialogueTiming();
    checkAttention();
    concurrentDetours();
    companionTurns();
    Plaza plaza;
    PlazaRoutes routes;
    std::ifstream file("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string data((std::istreambuf_iterator<char>(file)),{});
    assert(plaza.load(data) && routes.build(plaza));
    plazaConversations(routes);
    PlazaCrowd crowd;
    int social=0;
    for (int t=0;t<1200;++t) {
        auto f=crowd.sample(routes,t,.5),base=plaza.sample(t,.5);
        assert(f.actors.size()==base.actors.size());
        for (auto& p:f.actors) {
            if (p.attention.interest>0) ++social;
            auto* q=base.get(p.id);
            assert(q && p.east==q->east && p.north==q->north);
        }
    }
    assert(social>0);
    PlazaCrowd indoors;
    int occluded=0;
    for (int t=0;t<1200;++t) {
        auto f=indoors.sample(routes,t,.5,{},[&](double,double,double,double) {
            ++occluded;
            return false;
        });
        for (const auto& p:f.actors) assert(p.attention.interest==0 && !p.line);
    }
    assert(occluded>0);
    std::cout<<social<<" actor samples reacting to peers on the pilot routes\n";
    const PlazaVisitor player{-500,-600,true};
    crowd.reset();
    auto first=crowd.sample(routes,0,0,player);
    assert(first.get(0));
    bool slower=false,stopped=false,resumed=false;
    double prev=0;
    for (int t=1;t<=160;++t) {
        auto frame=crowd.sample(routes,t,0,t<=100 ? player : PlazaVisitor{});
        const auto& p=*frame.get(0);
        double speed=p.distance-prev;
        if (t<=100) {
            assert(std::hypot(p.east-player.east,p.north-player.north)>=75);
            slower|=speed>0 && speed<4;
            stopped|=speed==0;
        } else resumed|=speed>5;
        prev=p.distance;
    }
    assert(slower && stopped && resumed);
    auto rewind=crowd.sample(routes,80,0,player);
    PlazaCrowd batch;
    batch.sample(routes,0,0,player);
    auto b=batch.sample(routes,80,0,player);
    assert(b.get(0)->north==rewind.get(0)->north);
    // A delayed family member must hold the following walker outside
    // the shared path even when the follower is clear of the player.
    crowd.reset();
    Snapshot waiting;
    for (int t=0;t<=260;++t) {
        auto f=crowd.sample(routes,t,0,{-2180,540,t<=240});
        if (t==220) waiting=f;
        if (t==240 || t==260) for (int id:{3,4}) {
            assert(f.get(id) && waiting.get(id));
            if (t==240) assert(f.get(id)->distance==waiting.get(id)->distance);
            else assert(f.get(id)->distance>waiting.get(id)->distance+50);
        }
    }
    crowd.reset();
    assert(!crowd.sample(routes,0,0,{-500,-774,true}).get(0));
    assert(!crowd.sample(routes,30,0,{-500,-774,true}).get(0));
    assert(crowd.sample(routes,31,0).get(0));
    assert(crowd.sample(routes,31,1).actors.empty());
    assert(crowd.sample(routes,-1,0).actors.empty());
    assert(crowd.sample(routes,2000,0).actors.empty());
    int checks=0;
    for (int test=0;test<36;++test) {
        crowd.reset();
        for (int t=0;t<=1500;++t) {
            PlazaVisitor person{-2200.+(test%6)*340,-800.+(test/6)*310,t<400};
            auto f=crowd.sample(routes,t,.75,person);
            if (t==1500) assert(f.actors.empty());
            for (auto& p:f.actors) for (auto& q:f.actors) if (p.id<q.id) {
                assert(std::hypot(p.east-q.east,p.north-q.north)>=60-1e-8);
                ++checks;
            }
        }
    }
    std::cout<<checks<<" pair checks, recovery, rewind and baseline passed\n";
}
