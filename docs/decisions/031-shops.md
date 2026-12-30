# 31 · Walk-up service in the existing Girona pilot

This is a continuation after the 30-prompt book. Keep the Step 18 and 29 holds. No district activation. The café, bookshop, fittings and opening hours are authored examples on the Step 07 corner. They do not identify real operators.

## Player behaviour to verify on Windows

Run `./simulation/UrbanX/Tools/Pilot.ps1 -CreateMap -Package` from the repository root in a fresh worktree with UE 5.6. Check UrbanX.Pilot.SpawnAndClock in the build log. The grey pilot must find two distinct tagged, visible counters. The legacy line-only layout skips the counter check.

1. From spawn walk west toward the signed corner near local east −25 m. Enter the café near north −9 m. Approach the wooden counter and face it in first or third person. The 1.45 m visibility ray starts 20 cm below the grounded pawn centre. Verify no service through glass, from the street, in drone mode or during a timed take.
2. Press Enter or the bottom gamepad face button to order. Walk away, then return after six simulation seconds. Press again to collect. A repeated press must leave the collected state unchanged. Switch to the planner and check that Enter still places a measurement pin.
3. The morning preset starts at 07:30 local in the June pilot. The café opens at 07:00 and the bookshop at 09:00. Both close at 20:00. Use T for midday, walk to the bookshop near north +3 m and reserve a book. Pickup takes two simulation seconds. Change to dusk and verify closed service on any uncollected order.
4. P freezes service. Single stepping can advance preparation. Seeking back discards subsequent events, including pickups. R resets both orders. Test a detour and return with no camera or path assistance.

State lives in the world for one order per shop per session. No real sales, payments, animated handoffs, staff dialogue or persistent inventory. The pilot uses UTC+2 for its fixed June scenario. Other seasons require a timezone-aware clock. A closed counter retains pending orders. The shops do not alter pedestrian routes.

## Reproduction

```sh
python -m simulation.preflight --create
python -m unittest discover -s tests
g++ -std=c++17 -Wall -Wextra -Werror -fno-exceptions -fsanitize=undefined tests/shops.cpp -o ../shops
../shops
blender -b -t 8 -P art/shop_review.py -- ../shop-review
python -m release.audit
```

The migration accepts only the exact previous generated pair alongside a verified base. Modified data fails closed. The two new JSON files total 207,756 bytes, up 7,551 bytes. The offline test sweeps a 34 cm radius through the authored solid boxes at each shop and verifies the counter is the only solid intersecting the waist ray. The test excludes terrain steps and Unreal physics.

[Coffee counter](../evidence/URBANX-Cafe-31.jpg) and [bookshop](../evidence/URBANX-Books-31.jpg) are Blender 4.3.2 Cycles previews from the shared metre-scale kit with review lighting, glass and bevels. At 960 × 640 and 96 samples the renders took 64.58 and 74.02 seconds. No UE frame cost was measured. Live lighting, input, collision, performance, shop prompts and the two uninterrupted visual takes remain unverified.
