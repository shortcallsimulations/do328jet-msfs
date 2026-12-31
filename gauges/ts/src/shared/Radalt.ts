// DO328JET v1.13 - radio altimeter zero (the author 2026-10-24: 'in the sim the plane was missing the 50 40 30 20 and 10 ft call out').
// The sim's RADIO HEIGHT is the height of the aircraft's reference point, not a calibrated radio altimeter: it reads 6-7 ft with the
// main wheels on the runway (flight logs 2026-10-14 .. 10-20, on the ground and at every touchdown), so the EGPWS callouts came ~7 ft
// late (TEN at 3 ft wheel height) and the PFD showed 5 on the ground.  A radio altimeter installation is set to read 0 at main-gear
// touchdown, so the RA readout, the EGPWS and the TCAS take RA_ZERO_FT off.  (ESTIMATED from the logged values: 7 at touchdown.)
export const RA_ZERO_FT = 7;
