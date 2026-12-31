# 35 • Shop doorway clearance

At 20 Hz each shop checks the next customer movement segment against nearby grounded player and visible pedestrian positions. The horizontal threshold is 75 cm between centres with a 90 cm vertical tolerance. This is a tuning choice for the pilot. Staff, queue actors and the duplicate player visual are excluded. A customer can move away from an existing overlap. A blocked step pauses the pair's shared schedule, preserving order. Other shops and player controls and pickup remain independent.

History belongs to the world session. Each shop retains up to 1024 delay runs. Seeking within history rewinds delays. Seeking before retained history resets them. Gaps over 80 ticks skip unobserved interactions. This model cannot prevent a moving player or pedestrian from entering a customer's space. Customers still follow authored routes and cannot detour around a persistent obstruction.

## Reproduce from repository root

```sh
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=undefined -fno-exceptions tests/clearance.cpp -o ../clear35 && ../clear35
g++ -std=c++17 art/clearance_probe.cpp -o ../door35 && ../door35 > ../door35.csv
python -m art.clearance_review ../door35.csv ../door35.html
```

[Offline diagnostic](../evidence/URBANX-Doorway-35.png) samples the C++ trace at 0, 3 and 6.6 seconds. The stationary pedestrian leaves after 3 seconds. Closest centres measured 78.3 cm while present. The customer waited 52 ticks (2.60 seconds) and continued inside.

## Native acceptance pending

On Windows with UE 5.6 run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` and the pilot automation tests. In both shops block entry and exit on foot, move away and verify service resumes in order. Check the other shop keeps running and pickup still works. Repeat with a passing pedestrian, check floor separation and measure frame costs before accepting the change.
