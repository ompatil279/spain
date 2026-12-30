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
    shops=Shops{};
    assert(shops.status(cafe,0,450)==Service::Available);
}
