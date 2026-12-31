#include "../simulation/core/QueueClearance.hpp"
#include <cassert>
#include <iostream>

int main() {
    using namespace UrbanX;
    constexpr auto cafe=Counter::Cafe;
    const std::vector<Bystander> door={{-108,315}};
    QueueClearance q;
    for (int i=0;i<=20;++i)
        assert(q.sample(cafe,i,0,600,{{-108,440}}).people[0].action==Visit::Away);
    q.seek(0);
    for (int i=0;i<=100;++i) {
        auto p=q.sample(cafe,i,.75,600,door).people[0];
        assert(p.y>=390);
    }
    assert(q.waited()==92);
    assert(q.sample(cafe,100,0,600,{}).people[0].y==shopQueue(cafe,8,0,600).people[0].y);
    assert(q.sample(cafe,101,0,600,{}).people[0].y<391);
    q.seek(40);
    assert(q.waited()==32);
    q.sample(cafe,60,0,600,door);
    assert(q.waited()==52);
    q.seek(7);
    assert(q.waited()==0);
    // A person following from behind must not trap a customer.
    q.sample(cafe,7,0,600,{});
    q.sample(cafe,8,0,600,{{-108,425}});
    assert(q.waited()==0);
    // A near miss at the exact threshold is permitted.
    q.seek(0);
    q.sample(cafe,30,0,600,{{-33,315}});
    assert(q.waited()==0);
    q.seek(0);
    q.sample(cafe,30,0,600,{{-34,315}});
    assert(q.waited()>0);
    QueueClearance smooth,batched;
    for (int i=0;i<3000;++i) {
        auto a=smooth.sample(cafe,i,.25,600,door);
        if (i%5==0) {
            auto b=batched.sample(cafe,i,.25,600,door);
            assert(a.people[0].y==b.people[0].y && smooth.waited()==batched.waited());
        }
    }
    assert(smooth.sample(cafe,3000,0,1200,door).staff==Service::Closed);
    smooth.seek(0);
    assert(smooth.waited()==0);
    QueueClearance exit;
    for (int i=0;i<360;++i)
        exit.sample(cafe,i,0,600,i>235 ? door : std::vector<Bystander>{});
    assert(exit.waited()>0);
    auto back=exit.sample(cafe,361,0,600,{});
    assert(back.people[0].action==Visit::Leave);
    QueueClearance longRun;
    for (int i=0;i<1300000;++i)
        longRun.sample(cafe,i,0,600,i%2 ? door : std::vector<Bystander>{});
    assert(longRun.waited()>1024);
    longRun.seek(1);
    assert(longRun.waited()==0);
    std::cout<<"Door, exit, threshold, seek, batching and bounded history passed\n";
}
