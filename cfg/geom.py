# DO328JET -> MSFS: positions in the MSFS frame (ft, relative to the MSFS datum = model centre)
# MSFS datum = STA 9.887 (25 % MAC: LEMAC 9.378 + 0.25 x 2.037, TCDS), BL 0, WL 2.50 (fuselage centre line)
# z = longitudinal (+ fwd), x = lateral (+ right), y = vertical (+ up)
FT = 0.3048
STA0, WL0 = 9.887, 2.50
def pos(sta, bl, wl):
    """Dornier frame (m: STA aft +, BL left +, WL up +) -> MSFS (z, x, y) ft"""
    return ((STA0-sta)/FT, -bl/FT, (wl-WL0)/FT)
def fmt(p, n=3): return ", ".join(("%%.%df" % n) % v for v in p)
