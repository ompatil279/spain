#include "../simulation/core/City.hpp"
#include "../simulation/core/World.hpp"
#include <cassert>
#include <fstream>
#include <iterator>
#include <set>
#include <string>

int main() {
    using namespace UrbanX;
    std::ifstream input("simulation/UrbanX/Content/UrbanXData/Eixample.uxcity",std::ios::binary);
    std::string file((std::istreambuf_iterator<char>(input)),{});
    std::vector<Segment> result;
    assert(loadCity(file,result) && result.size()==6547);
    std::set<Cell> cells;
    bool origin=false;
    for (auto s : result) {
        cells.emplace(s.eastCell,s.northCell);
        if (s.layer=='R' && ((!s.e0 && !s.n0) || (!s.e1 && !s.n1))) origin=true;
    }
    assert(origin && cells.size()==36);
    assert(!loadCity("",result) && !loadCity(file.substr(0,file.size()-1),result));
    file.back()='X';
    assert(!loadCity(file,result));
    std::string bad="R 0 0 osm:way:9 0 0 0 8100\nB 0 0 osm:way:1 0 0 100 0\n";
    assert(!loadCity(std::string(Revision)+"2 "+std::to_string(checksum(bad))+"\n"+bad,result));
    assert(result.size()==6547);
}
