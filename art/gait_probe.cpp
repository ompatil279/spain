#include "../simulation/core/PlazaGait.hpp"
#include <iostream>

int main() {
    // Three controlled poses. The 8 cm raised contact is an authored input.
    std::cout<<"travel,weight,ground,hips,leftX,leftZ,rightX,rightZ\n";
    for (int i=0;i<3;++i) {
        const double travel=i==2 ? 0 : 24;
        const double weight=i==0 ? 0 : 1;
        const double ground=i==2 ? 8 : 0;
        const auto g=UrbanX::PlazaGait::sample(travel,0,weight);
        std::cout<<travel<<','<<weight<<','<<ground<<','<<g.pelvis(ground,0);
        for (int j=0;j<2;++j)
            std::cout<<','<<g.feet[j].forward<<','<<7+g.feet[j].lift+(j==0 ? ground : 0);
        std::cout<<'\n';
    }
}
