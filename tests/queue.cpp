#include "../simulation/core/ShopQueue.hpp"
#include <cassert>
#include <iostream>

int main() {
    using namespace UrbanX;
    for (auto shop:{Counter::Cafe,Counter::Books}) {
        const int period=shop==Counter::Cafe ? 800 : 940;
        int orders=0,pickups=0,wait=0;
        QueueFrame prev;
        for (int i=0;i<period*4;++i) {
            auto frame=shopQueue(shop,i/4,(i%4)*.25,600);
            auto repeat=shopQueue(shop,i/4+period,(i%4)*.25,600);
            assert(employeePhase(Service::Preparing,frame)==Service::Preparing);
            assert(employeePhase(Service::Ready,frame)==Service::Ready);
            assert(employeePhase(Service::Available,frame)==frame.staff);
            auto a=frame.people[0],b=frame.people[1];
            if (a.action!=Visit::Away && b.action!=Visit::Away)
                assert(std::hypot(a.x-b.x,a.y-b.y)>=65);
            if (b.action==Visit::Wait) ++wait;
            for (int j=0;j<2;++j) {
                auto p=frame.people[j],q=prev.people[j];
                assert(p.x==repeat.people[j].x && p.y==repeat.people[j].y);
                if (p.action==Visit::Order && q.action!=Visit::Order) assert(orders++==j);
                if (p.action==Visit::Collect && q.action!=Visit::Collect) assert(pickups++==j);
                if (p.action!=Visit::Away && q.action!=Visit::Away)
                {
                    assert(std::hypot(p.x-q.x,p.y-q.y)<1.6);
                    assert(p.travel>=q.travel && p.travel-q.travel<1.6);
                }
            }
            prev=frame;
        }
        assert(orders==2 && pickups==2 && wait>0);
        for (int m:{-1,0,419,1200,1439}) {
            auto frame=shopQueue(shop,96,0,m);
            assert(frame.staff==Service::Closed && frame.people[0].action==Visit::Away);
        }
    }
    assert(shopQueue(Counter::Books,306,0,450).staff==Service::Closed);
    std::cout<<"Queue timing, spacing, FIFO and replay passed\n";
}
