#include "../simulation/core/QueueClearance.hpp"
#include <cassert>
#include <iostream>

using namespace UrbanX;
int main() {
    const std::vector<Bystander> fixed={{-55,162}};
    for (auto shop:{Counter::Cafe,Counter::Books}) {
        int start=shop==Counter::Books ? 210 : 0;
        for (bool leaving:{false,true}) {
            QueueClearance q,batched;
            const auto obstacle=leaving ? Bystander{-43,55} : fixed.front();
            Customer prev[2]{};
            int orders=0,collections=0;
            for (int step=0;step<4*(start+650);++step) {
                int tick=step/4;
                const bool present=leaving || tick<start+155;
                const auto crowd=present ? std::vector<Bystander>{obstacle} : std::vector<Bystander>{};
                auto f=q.sample(shop,tick,(step%4)*.25,600,crowd);
                if (step%20==0) {
                    auto batch=batched.sample(shop,tick,0,600,crowd);
                    for (int i=0;i<2;++i) {
                        assert(batch.people[i].x==f.people[i].x && batch.people[i].y==f.people[i].y);
                    }
                }
                for (int i=0;i<2;++i) {
                    auto p=f.people[i],old=prev[i];
                    if (p.action==Visit::Order && old.action!=p.action) assert(orders++==i);
                    if (p.action==Visit::Collect && old.action!=p.action) assert(collections++==i);
                    if (p.action!=Visit::Away) {
                        if (present) assert(std::hypot(p.x-obstacle.x,p.y-obstacle.y)>=75-1e-8);
                        if (old.action!=Visit::Away) {
                            double distance=std::hypot(p.x-old.x,p.y-old.y);
                            assert(distance<1.6 && std::abs(distance-(p.travel-old.travel))<1e-7);
                        }
                    }
                    prev[i]=p;
                }
            }
            assert(orders==2 && collections==2 && q.waited()==20);
        }
    }
    QueueClearance q;
    auto sample=[&](int tick) {return q.sample(Counter::Cafe,tick,0,600,fixed).people[0];};
    assert(sample(48).y==218 && sample(52).y==238);
    auto mid=sample(64);
    assert(mid.y==238 && mid.x>-55);
    q.seek(50);
    assert(sample(50).y==228 && sample(64).x==mid.x);
    q.seek(42);
    assert(q.sample(Counter::Cafe,64,0,600,{}).people[0].y==218);
    q.seek(0);
    sample(52);
    const auto stop=q.sample(Counter::Cafe,75,0,600,{{-55,162},{-30,238}});
    assert(stop.people[0].x==-108 && q.waited()==33);
    assert(sample(76).x>-108);
    assert(q.sample(Counter::Cafe,77,0,1200,fixed).staff==Service::Closed);
    q.seek(0);
    assert(q.sample(Counter::Cafe,75,0,600,{{-55,162},{-40,270}}).people[0].x==-108);
    std::cout<<"Both shops, entry, departure, FIFO, gait, batching, seeks and interruption passed\n";
}
