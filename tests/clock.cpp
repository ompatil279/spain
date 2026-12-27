#include "../simulation/core/SimulationClock.hpp"
#include <cassert>

int main() {
    UrbanX::SimulationClock sim;
    assert(!sim.step() && sim.tick()==0);
    for (int i=0; i<120; ++i) assert(sim.update(.0000005));
    assert(sim.update(.04994) && sim.tick()==1);
    assert(sim.update(.010) && sim.tick()==1);
    sim.toggle();
    assert(sim.update(300) && sim.tick()==1 && sim.paused());
    assert(sim.step() && sim.tick()==2 && sim.paused());
    sim.toggle();
    assert(sim.update(.04) && sim.tick()==2);
    assert(!sim.update(-1) && !sim.update(NAN) && !sim.update(1e30));
    sim.toggle();
    sim.reset();
    assert(sim.tick()==0 && !sim.paused());
    for (int i=0; i<600; ++i) assert(sim.update(.1));
    assert(sim.tick()==1200);
    assert(sim.setSpeed(.5) && sim.update(.05) && sim.blend()==.5);
    assert(!sim.setSpeed(NAN) && !sim.setSpeed(0) && sim.speed()==.5);
    sim.toggle();
    assert(sim.seek(8) && sim.paused() && sim.blend()==0);
    assert(!sim.seek(-1) && sim.tick()==8);
    sim.toggle();
    assert(sim.setSpeed(4) && sim.update(.05) && sim.tick()==12);
}
