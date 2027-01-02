#pragma once
#include "PlazaGait.hpp"
#include "WalkerMotion.hpp"

namespace UrbanX {
// Component-space coordinates, centimetres. X forward, Y right, Z up.
struct RigPoint { double x,y,z; };
struct RigLink { const char* name; int parent; RigPoint head,tail; };
struct WalkerRig {
    static constexpr int bodyCount=17, count=bodyCount+8;
    std::array<RigLink,count> bones{};
    static constexpr double scale(int id) {
        return id%3==1 ? .94 : id%3==2 ? 1.04 : 1.;
    }
    static constexpr double breadth(int id) {
        return id%3==1 ? .95 : id%3==2 ? 1.10 : 1.;
    }

    static WalkerRig solve(int id,const PlazaGait& gait,double left,double right,bool bind=false,
                           WalkerMotion motion={}) {
        WalkerRig result;
        auto& b=result.bones;
        const double s=scale(id),w=breadth(id);
        const double leg=44*s,ankle=7*s;
        double hip=90*s;
        if (bind) hip=ankle+2*leg;
        else {
            hip=(gait.hips-2)*s;
            for (int i=0;i<2;++i) {
                const auto& f=gait.feet[i];
                const double z=ankle+f.lift+PlazaGait::ground(i ? right : left);
                hip=std::min(hip,z+std::sqrt(4*leg*leg-f.forward*f.forward));
            }
        }
        b[0]={"root",-1,{0,0,0},{0,0,5}};
        b[1]={"pelvis",0,{0,0,hip},{0,0,hip+12*s}};
        b[2]={"spine",1,b[1].tail,{0,0,hip+50*s}};
        b[3]={"neck",2,b[2].tail,{0,0,hip+59*s}};
        b[4]={"head",3,{2*s,0,hip+59*s},{2*s,0,hip+82*s}};
        for (int i=0;i<2;++i) {
            const int k=5+6*i;
            const double sign=i ? 1. : -1.;
            const double y=10*sign;
            const double x=bind ? 0. : gait.feet[i].forward;
            const double z=ankle+(bind ? 0. : gait.feet[i].lift+PlazaGait::ground(i ? right : left));
            const double dz=hip-z,d=std::hypot(x,dz);
            const double bend=std::sqrt(std::max(0.,leg*leg-d*d*.25))/d;
            RigPoint knee{x*.5+dz*bend,y,(hip+z)*.5+x*bend};
            b[k]={i?"thigh_r":"thigh_l",1,{0,y,hip},knee};
            b[k+1]={i?"calf_r":"calf_l",k,knee,{x,y,z}};
            b[k+2]={i?"foot_r":"foot_l",k+1,b[k+1].tail,{x+17*s,y,z}};
            // Ease from the normal arm swing into a bent-elbow speaking beat.
            // Angles drive fixed length segments, leaving both feet untouched.
            const double beat=bind ? 0. : std::clamp(sign*motion.gesture,0.,1.);
            const double swing=-x*.012+sign*motion.relax;
            const double arm=bind ? 0. : swing+beat*(.28-swing);
            const double fore=bind ? 0. : arm+.24+1.57*beat;
            const double hand=fore-.32*beat;
            const double sy=sign*20*w;
            const double shoulder=hip+46*s;
            RigPoint elbow{30*s*std::sin(arm),sy,shoulder-30*s*std::cos(arm)};
            b[k+3]={i?"upperarm_r":"upperarm_l",2,{0,sy,shoulder},elbow};
            b[k+4]={i?"lowerarm_r":"lowerarm_l",k+3,elbow,
                    {elbow.x+25*s*std::sin(fore),sy,elbow.z-25*s*std::cos(fore)}};
            const auto wrist=b[k+4].tail;
            b[k+5]={i?"hand_r":"hand_l",k+4,wrist,
                    {wrist.x+15*s*std::sin(hand),sy,wrist.z-15*s*std::cos(hand)}};
        }
        if (!bind) {
            // Rotate the upper chain about the spine base. World foot
            // contacts and the solved leg lengths must stay unchanged.
            const double z0=b[2].head.z;
            auto lean=[&](RigPoint p) {
                const double c=std::cos(motion.lean),d=std::sin(motion.lean);
                return RigPoint{p.x*c+(p.z-z0)*d,p.y,z0+(p.z-z0)*c-p.x*d};
            };
            for (int j:{2,3,4,8,9,10,14,15,16}) {
                b[j].head=lean(b[j].head);
                b[j].tail=lean(b[j].tail);
            }
            const auto h=b[4].head;
            b[4].tail={h.x+23*s*std::sin(motion.pitch),h.y,h.z+23*s*std::cos(motion.pitch)};
        }
        // Child translations are head-local. Pitch before yaw, matching
        // the component rotations applied in the runtime and FBX preview.
        if (bind) motion={};
        const auto origin=b[4].head;
        const double cp=std::cos(motion.pitch),sp=std::sin(motion.pitch);
        const double cy=std::cos(motion.yaw),sy=std::sin(motion.yaw);
        auto face=[&](double x,double y,double z) {
            const double forward=s*(cp*x+sp*z);
            return RigPoint{origin.x+cy*forward-sy*y,origin.y+sy*forward+cy*y,
                            origin.z+s*(cp*z-sp*x)};
        };
        for (int side=0;side<2;++side) {
            const double sign=side ? 1. : -1.;
            const int j=bodyCount+4*side;
            auto link=[&](int offset,const char* name,double x,double y,double z) {
                b[j+offset]={name,4,face(x,sign*y,z),face(x,sign*y,z+1.)};
            };
            link(0,side?"lid_upper_r":"lid_upper_l",7.,3.07,9.59-.72*motion.blink);
            link(1,side?"lid_lower_r":"lid_lower_l",7.,3.07,8.09+.72*motion.blink);
            link(2,side?"brow_r":"brow_l",7.1,3.1,10.9+.82*motion.brow);
            link(3,side?"lip_r":"lip_l",7.7,2.25,3.2+.78*motion.smile-.22*motion.brow);
        }
        return result;
    }
};
}
