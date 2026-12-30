#include "../simulation/core/Shop.hpp"
#include "../simulation/core/SimulationClock.hpp"
#include <cassert>

int main() {
    using namespace UrbanX;
    Shops shops;
    constexpr auto cafe=Counter::Cafe, books=Counter::Books;
    assert(!shops.use(cafe,0,419,false));
    assert(!shops.use(books,0,539,false));
    assert(!shops.use(cafe,0,1200,false));
    assert(!shops.use(cafe,0,420,true));
    assert(shops.use(cafe,0,420,false));
    assert(!shops.use(cafe,0,420,false));
    assert(shops.use(books,1,540,false));
    assert(shops.status(books,40,540)==Service::Preparing);
    assert(shops.use(books,41,540,false));
    assert(!shops.use(books,41,540,false));
    SimulationClock clock;
    assert(clock.update(5.95));
    assert(shops.status(cafe,clock.tick(),450)==Service::Preparing);
    clock.toggle();
    assert(clock.update(15) && clock.tick()==119);
    assert(clock.step() && clock.tick()==120);
    assert(shops.status(cafe,clock.tick(),450)==Service::Ready);
    assert(!shops.use(cafe,120,450,clock.paused()));
    assert(!shops.use(cafe,120,1200,false));
    assert(shops.use(cafe,120,450,false));
    assert(shops.status(cafe,500,450)==Service::Collected);
    shops.rewind(41);
    assert(shops.status(books,41,540)==Service::Collected);
    assert(shops.status(cafe,120,450)==Service::Ready);
    shops.rewind(0);
    assert(shops.status(books,500,540)==Service::Available);
    assert(shops.status(cafe,0,450)==Service::Preparing);
    Shops multiple;
    assert(multiple.use(cafe,0,520,false));
    assert(multiple.use(cafe,120,520,false));
    assert(multiple.completed(cafe,120)==1);
    assert(!multiple.use(cafe,719,520,false));
    assert(multiple.status(cafe,720,520)==Service::Available);
    assert(multiple.use(cafe,720,520,false));
    assert(multiple.use(cafe,840,520,false));
    assert(multiple.completed(cafe,840)==2);
    assert(!multiple.use(cafe,700,520,false));
    multiple.rewind(750);
    assert(multiple.completed(cafe,840)==1 && multiple.status(cafe,750,520)==Service::Preparing);
    multiple.rewind(600);
    assert(multiple.status(cafe,600,520)==Service::Collected);
    assert(multiple.status(cafe,720,1200)==Service::Closed);
    assert(multiple.use(cafe,900,520,false));
    assert(multiple.use(cafe,1020,520,false));
    assert(multiple.completed(cafe,1020)==2);
    Shops bounded;
    for (unsigned i=0;i<Shops::maxOrders;++i) {
        const auto tick=std::int64_t(i)*640;
        assert(bounded.use(books,tick,600,false));
        assert(bounded.use(books,tick+40,600,false));
    }
    assert(bounded.completed(books,100000)==Shops::maxOrders);
    assert(!bounded.use(books,100000,600,false));
    assert(bounded.status(books,640,600)==Service::Preparing);
    bounded.rewind(20);
    assert(bounded.completed(books,100000)==0);
    assert(bounded.use(books,40,600,false));
    shops=Shops{};
    assert(shops.status(cafe,0,450)==Service::Available);
}
