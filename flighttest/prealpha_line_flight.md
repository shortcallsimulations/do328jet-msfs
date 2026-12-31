# Pre-alpha line flight - cold and dark to shutdown + flight-model sign-off data (card for v1.19)

One flight that closes the pre-alpha gate: a full normal line flight with the checklists and no workarounds, which also captures
everything the flight-model sign-off still needs (claude/fm_signoff_homework.md). Fly v1.19, which adds the recorder columns this card
needs (rudder, sideslip, yaw rate, YD, wheel / pedal input, 4 Hz, last 2.5 h). On v1.18 the recorder keeps only 2 h at 2 Hz and the
early part (the heavy climb) would be lost on a long flight.

After shutdown: leave the sim running at the gate and tell me - I pull the recording through the debugger, then run
flighttest/fm_signoff.py on it (approach attitude, balloon, roll, climb, stalls, drag) and the usual systems analysis.

## 0. Set-up
- [ ] Build All, full sim restart.
- [ ] Weather: custom, ISA+10 at the departure field, wind calm, no turbulence or thermals (needed for clean numbers).
- [ ] Load for a take-off weight of 15,000 kg or more (MTOW 15,660): fuel + passengers / cargo in the EFB W&B app.
- [ ] Route about 1.5-2 h with an ILS at the destination and room for a manoeuvre block at 15,000-16,000 ft on the way (or an
      out-and-back with the block over the field).
- [ ] Spawn at a gate, cold and dark: within ~3 s the park brake goes to PARK and the gust lock ON (v0.90i S1).

## 1. Ground: walk-around, cabin, cockpit (anything that looks off - screenshot it)
- [ ] Walk-around: white paint, rivets RAISED in low sun, wings / tail / nacelles painted, de-ice boots black, the service and
      baggage doors' outlines and arms (v1.07-v1.13). RH overwing exit: REMOVE COVER AND PULL HANDLE on its inner cover (v1.18).
- [ ] Cabin walk (v1.12-v1.18): bi-fold bins, galley, lavatory, the forward partition / EXIT box / door placard, RH exit markings,
      OPEN placard at the main door. EFB Settings > Aircraft > CABIN LAYOUT 30 / 31 / 32: seats and PSUs switch (v1.17), back to 31.
- [ ] Cockpit (v0.91-v1.06): lettering reads clean and steady, visors drag, nothing flickers.
- [ ] Full normal checklist from the EFB QRH, Cockpit Preparation onwards, every item done on the real switch / page. Note
      anything you had to work around - that is a pre-alpha blocker.

## 2. Start, taxi, take-off
- [ ] TOLD app: V-speeds and T/O N1 for the actual weight / ISA+10; note them.
- [ ] Normal start, taxi, before-take-off checklist; take-off with the T/O detent; note rotation / lift-off speed.

## 3. Climb (sign-off: heavy ISA+10 climb)
- [ ] MAX CLIMB detent, continuous climb on a fixed schedule: 240 KIAS to FL240, then M0.60 (AP in FLCH is fine). No level-offs,
      wings level through FL225, FL275, FL325. If ATC / the route forces a level-off, note the time.
- [ ] Optional: a climbing hold (v0.84 fix) - enter a hold and climb 2,000 ft in it; the racetrack should not overshoot.

## 4. Cruise (sign-off: Mach drag)
- [ ] Level at the highest cruise level reached (FL325-FL350). Stable points of 60 s each at M0.60, M0.63, M0.66 (note the N1).
- [ ] Optional: FL350 ISA+10 at 97.6 % N1 for 2 min (flight test: M0.69 - above our MMO 0.66, so the clacker will sound; skip if you
      prefer).
- [ ] Idle descent FL350 -> FL200 at M0.61 (flight test: average 4,000 fpm, max > 5,000).

## 5. Manoeuvre block, 15,000-16,000 ft, AP OFF, clear of traffic (sign-off: balloon, roll, stalls)
Trim before each run; note the clock time at the start of each.
- [ ] Balloon: hands off the yoke for 20 s after each flap selection: 0 -> 12 at 200 kt; 12 -> 20 at 180 kt; 20 -> 32 at 145 kt.
      Once with the gear up, once with the gear down. Then the same three in AP ALT hold.
- [ ] Roll: 200 kt clean - from 30 deg bank one way, full wheel held to 30 deg the other way, then back; then the same with half wheel.
      Repeat at 145 kt flaps 20 and at Vref+10 flaps 32 + gear.
- [ ] Optional Dutch roll: 200 kt, YD OFF, a rudder doublet, hands off 20 s; then YD ON, same doublet.
- [ ] Stall clean: flight idle, slow ~1 kt/s from 135 kt - note shaker and pusher speed (flight test 107 / 103 kt at 11,200 kg); recover.
- [ ] Stall landing config: flaps 32 + gear, flight idle, slow ~1 kt/s from 100 kt (flight test 82 / 80.5 kt); recover.
- [ ] Optional single-engine climb: 117 kt, flaps 12, gear up, one engine at idle (EFB failures or lever), the other at T/O - 60 s
      (flight test 1,100 fpm at 11,250 kg).

## 6. Approach and landing (sign-off: approach attitude; v0.90i ILS check)
- [ ] ILS from HDG with the AP: LOC + GS arm white; LOC capture with a modest cut - no pitch jolt at capture (v0.90i I1); GS capture
      smooth (I2).
- [ ] AP OFF by 2,500 ft. Flaps 32, gear down, hand-flown, stabilized on the glidepath:
      Vref+10 from ~2,000 to 1,700 ft, Vref+5 from 1,700 to 1,400 ft, then Vref +-2 kt from 1,400 to 500 ft. Land.
- [ ] Note what the attitude looked like at Vref (expected: slight nose-down; the recordings so far say the model is ~1 deg NOSE-UP
      at Vref - this run decides it).
- [ ] If fuel / time allow: a second ILS coupled to minimums (I3), then TOGA -> GA / GA (I4).

## 7. Shutdown and night items
- [ ] Taxi in, shutdown and securing checklists.
- [ ] At the gate set the time to night: EFB Settings > Aircraft > Night cockpit fill Off / Low / Medium / Sim - the posts and ceiling
      go from dark to the old look at once (v0.91n N1); cabin lights on, cockpit door closed vs open (N2).
- [ ] Leave the sim running and tell me (recorder pull).

Report: anything you had to work around, any squawk, and your impression of the approach attitude, the roll response and the
climb rate.
