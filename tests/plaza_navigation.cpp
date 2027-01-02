#include "../simulation/core/PlazaCrowd.hpp"
#include "../simulation/core/PlazaGait.hpp"
#include "../simulation/core/WalkerRig.hpp"
#include <cassert>
#include <fstream>
#include <iostream>

using namespace UrbanX;

static void checkGait() {
    for (int side=0;side<2;++side) {
        for (int i=0;i<240;++i) {
            const double d=i*.25;
            const auto gait=PlazaGait::sample(d,side,1);
            assert(std::abs(gait.feet[side].forward+d-30)<1e-8);
            assert(gait.feet[side].lift==0);
            const auto rest=PlazaGait::sample(d,side,0);
            assert(rest.pelvis(0,0)==96);
            for (const auto& foot:rest.feet) assert(foot.forward==0 && foot.lift==0);
            for (int z:{-12,0,12}) {
                double hip=gait.pelvis(z,-z);
                for (int j=0;j<2;++j) {
                    const auto& foot=gait.feet[j];
                    double dz=hip-7-foot.lift-(j ? -z : z);
                    assert(dz*dz+1+foot.forward*foot.forward<=8100.00001);
                }
            }
        }
    }
    for (double d:{60.,120.}) {
        const auto a=PlazaGait::sample(d-.001,0,1).feet[0];
        const auto b=PlazaGait::sample(d+.001,0,1).feet[0];
        assert(std::abs((b.forward-a.forward)/.002+1)<.001);
        assert(a.lift+b.lift<.00001);
    }
    assert(PlazaGait::ground(NAN)==0 && PlazaGait::ground(13)==0 && PlazaGait::ground(-8)==-8);
}

static void checkRig() {
    auto length=[](const RigLink& b) {
        return std::hypot(b.head.x-b.tail.x,b.head.y-b.tail.y,b.head.z-b.tail.z);
    };
    for (int id=0;id<3;++id) {
        const auto bind=WalkerRig::solve(id,{},0,0,true);
        for (int frame=0;frame<480;++frame) for (int z:{-12,0,12}) {
            auto gait=PlazaGait::sample(frame*.25,id,1.);
            const auto rig=WalkerRig::solve(id,gait,z,-z);
            for (int j=0;j<WalkerRig::count;++j) {
                assert(rig.bones[j].parent<j);
                assert(std::abs(length(bind.bones[j])-length(rig.bones[j]))<1e-6);
                for (int k=0;k<j;++k)
                    assert(std::string(rig.bones[j].name)!=rig.bones[k].name);
            }
            for (int i=0;i<2;++i) {
                const auto& foot=rig.bones[7+i*6];
                assert(foot.head.x==gait.feet[i].forward);
                assert(std::abs(foot.head.z-7*rig.scale(id)-gait.feet[i].lift-(i ? -z : z))<1e-7);
            }
        }
    }
    std::cout<<"4320 retargeted poses with invariant limb lengths passed\n";
}

static void checkMotion() {
    for (int id=0;id<12;++id) {
        const auto gait=PlazaGait::sample(0,id,0);
        const auto rest=WalkerRig::solve(id,gait,0,0);
        auto prev=WalkerMotion::sample(id,0,0,0);
        for (int t=0;t<1200;++t) {
            const auto motion=WalkerMotion::sample(id,t,0,0);
            const auto replay=WalkerMotion::sample(id,t,0,0);
            const auto walk=WalkerMotion::sample(id,t,0,1);
            assert(motion.yaw==replay.yaw && motion.lean==replay.lean);
            assert(std::abs(motion.yaw-prev.yaw)<.031 && std::abs(motion.yaw)<=.34);
            assert(walk.lean==0 && walk.relax==0 && std::abs(walk.yaw)<=.085);
            const auto pose=WalkerRig::solve(id,gait,0,0,false,motion);
            for (int i:{5,6,7,11,12,13}) {
                assert(pose.bones[i].head.x==rest.bones[i].head.x);
                assert(pose.bones[i].head.z==rest.bones[i].head.z);
            }
            for (int i=0;i<WalkerRig::count;++i) {
                auto length=[](const RigLink& b) {
                    return std::hypot(b.tail.x-b.head.x,b.tail.y-b.head.y,b.tail.z-b.head.z);
                };
                assert(std::abs(length(pose.bones[i])-length(rest.bones[i]))<1e-6);
            }
            prev=motion;
        }
    }
    assert(WalkerMotion::sample(0,28,0,0).yaw!=WalkerMotion::sample(3,28,0,0).yaw);
    assert(WalkerMotion::sample(0,-1,0,0).yaw==0);
    assert(WalkerMotion::sample(0,0,NAN,0).lean==0);
    std::cout<<"14400 idle poses, head rate, replay and planted feet passed\n";
}

static void checkExpressions() {
    for (int id=0;id<12;++id) {
        int blinks=0;
        double previous=0;
        for (int f=0;f<4800;++f) {
            const auto a=WalkerMotion::sample(id,f/4,(f%4)*.25,0.);
            const auto b=WalkerMotion::sample(id,f/4,(f%4)*.25,1.);
            assert(a.blink>=0 && a.blink<=1 && a.blink==b.blink);
            assert(std::abs(a.blink-previous)<.19);
            if (a.blink==1 && previous<1) ++blinks;
            previous=a.blink;
        }
        assert(blinks>=10 && blinks<=16);
        const auto gait=PlazaGait::sample(0,id,0);
        auto motion=WalkerMotion::sample(id,18,0,0,{.52,1,1,0});
        assert(motion.yaw==.52 && motion.smile==1 && motion.brow==0);
        motion.blink=0;
        const auto open=WalkerRig::solve(id,gait,0,0,false,motion);
        motion.blink=1;
        motion.brow=1;
        motion.smile=0;
        const auto closed=WalkerRig::solve(id,gait,0,0,false,motion);
        for (int i=0;i<WalkerRig::bodyCount;++i) {
            assert(open.bones[i].head.x==closed.bones[i].head.x);
            assert(open.bones[i].head.y==closed.bones[i].head.y);
            assert(open.bones[i].head.z==closed.bones[i].head.z);
        }
        for (int i:{17,21}) {
            auto gap=[&](const WalkerRig& rig) {
                const auto& a=rig.bones[i].head;
                const auto& b=rig.bones[i+1].head;
                return std::hypot(a.x-b.x,a.y-b.y,a.z-b.z)/rig.scale(id);
            };
            assert(std::abs(gap(open)-1.5)<1e-6 && std::abs(gap(closed)-.06)<1e-6);
            assert(closed.bones[i+2].head.z>open.bones[i+2].head.z+.75);
            assert(closed.bones[i+3].head.z<open.bones[i+3].head.z-.9);
        }
        // A mirrored FBX basis reverses yaw and exchanges anatomical sides.
        motion.yaw=-motion.yaw;
        const auto reflected=WalkerRig::solve(id,gait,0,0,false,motion);
        for (int i=17;i<21;++i) {
            const auto a=closed.bones[i].head,b=reflected.bones[i+4].head;
            assert(std::abs(a.x-b.x)+std::abs(a.y+b.y)+std::abs(a.z-b.z)<1e-8);
        }
    }
    assert(WalkerMotion::sample(0,18,0,0).blink==1);
    assert(WalkerMotion::sample(1,18,0,0).blink==0);
    std::cout<<"57600 blink samples, expression isolation and reflected head turns passed\n";
}

static void checkGestures() {
    for (int id=20;id<32;++id) {
        for (int t=0;t<120;++t) {
            auto gait=PlazaGait::sample(t,id,1.);
            auto rest=WalkerMotion::sample(id,t,0,1.);
            WalkerAttention speaker,listener;
            speaker.beat=listener.nod=1.;
            auto say=WalkerMotion::sample(id,t,0,1.,speaker);
            auto hear=WalkerMotion::sample(id,t,0,1.,listener);
            assert(std::abs(hear.pitch-rest.pitch-.16)<1e-7 && hear.gesture==0);
            auto before=WalkerRig::solve(id,gait,4,-5,false,rest);
            auto after=WalkerRig::solve(id,gait,4,-5,false,say);
            const int arm=8+(id%2)*6;
            for (int i=0;i<WalkerRig::count;++i) {
                const auto& b=before.bones[i];
                const auto& a=after.bones[i];
                auto length=[](const RigLink& x){
                    return std::hypot(x.head.x-x.tail.x,x.head.y-x.tail.y,x.head.z-x.tail.z);
                };
                assert(std::abs(length(a)-length(b))<1e-6);
                if (i>=arm && i<=arm+2) continue;
                assert(a.head.x==b.head.x && a.head.y==b.head.y && a.head.z==b.head.z);
                assert(a.tail.x==b.tail.x && a.tail.y==b.tail.y && a.tail.z==b.tail.z);
            }
            const auto hand=after.bones[arm+2].tail;
            assert(hand.z>before.bones[arm+2].tail.z+40 && hand.x>38 && hand.x<49);
        }
    }
    std::cout<<"1440 walking gestures, nods, grip side and foot isolation passed\n";
}

int main() {
    checkGestures();
    checkExpressions();
    checkGait();
    checkRig();
    checkMotion();
    Plaza plaza;
    PlazaRoutes routes;
    PlazaCrowd crowd,batched;
    std::ifstream input("simulation/UrbanX/Content/UrbanXData/Plaza.uxpeople",std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(input)),{});
    assert(plaza.load(bytes) && routes.build(plaza));
    const PlazaVisitor fixed{-1700,-900,true};
    Pose prev,mid;
    bool left=false,arrived=false;
    for (int frame=0;frame<=1200;++frame) {
        const int t=frame/4;
        auto f=crowd.sample(routes,t,(frame%4)*.25,fixed);
        assert(f.get(6));
        const Pose p=*f.get(6);
        assert(std::hypot(p.east+1700,p.north+900)>=75);
        if (frame>0) {
            assert(std::abs(p.gaitWeight-prev.gaitWeight)<=.031251);
            const double d=std::hypot(p.east-prev.east,p.north-prev.north);
            assert(d<=1.7 && std::abs(p.distance-prev.distance-d)<1e-7);
            assert(p.east<=prev.east);
        }
        for (const auto& q:f.actors) if (q.id!=6)
            assert(std::hypot(p.east-q.east,p.north-q.north)>=60);
        if (frame%40==0) {
            auto b=batched.sample(routes,t,0,fixed);
            assert(b.get(6) && b.get(6)->north==p.north && b.get(6)->east==p.east);
        }
        if (frame==100 || frame==600) assert(p.gaitWeight==1);
        if (frame==400 || frame==1200) assert(p.gaitWeight==0);
        if (frame==600) mid=p;
        left|=std::abs(p.north+900)>=75;
        arrived|=p.flags && p.east==-2350 && p.north==-900;
        prev=p;
    }
    assert(left && arrived);
    auto rewind=crowd.sample(routes,150,0,fixed);
    assert(rewind.get(6)->gaitWeight==mid.gaitWeight);
    assert(rewind.get(6)->distance==mid.distance && rewind.get(6)->north==mid.north);
    const PlazaVisitor second{mid.east-75,mid.north,true};
    auto pause=crowd.sample(routes,175,0,second);
    assert(pause.get(6)->distance==mid.distance);
    auto resumed=crowd.sample(routes,176,0,fixed);
    assert(resumed.get(6)->distance>mid.distance);
    crowd.reset();
    for (int t=0;t<=300;++t) {
        auto f=crowd.sample(routes,t,0,{-2350,-900,true});
        assert(f.get(6) && f.get(6)->east>=-2275 && f.get(6)->north==-900);
    }
    auto end=crowd.sample(routes,340,0);
    assert(end.get(6) && end.get(6)->flags);
    std::cout<<"Plaza detour, stride, peer clearance, seek, interruption and blocked goal passed\n";
}
