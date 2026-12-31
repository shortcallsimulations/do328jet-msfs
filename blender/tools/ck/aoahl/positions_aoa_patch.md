# AOA vane wiring for the deploy (cfg/positions.py, exterior components list next to the wing-flex / boot entries)

```python
    # AOA vanes (tools/ck/aoahl): free vanes on the forward fuselage; clip 0-100 = vane angle -40 .. +40 deg (50 = as modelled, + = tail
    #   up). Local flow angle = INCIDENCE ALPHA x 1.3 (fuselage upwash, ESTIMATED); below 40 KTAS the vane rests at -15 deg (ESTIMATED).
    ('PROBE_AOA_L_Anim', 'aoa_l', '(A:AIRSPEED TRUE, knots) 40 &lt; if{ 31.25 } els{ (A:INCIDENCE ALPHA, degrees) 1.3 * -40 max 40 min 1.25 * 50 + }',
     'AOA vane LH 2WH: local flow angle (alpha x 1.3 upwash, ESTIMATED), parked -15 deg below 40 KTAS', {'ANIM_LAG': 120}),
    ('PROBE_AOA_R_Anim', 'aoa_r', '(A:AIRSPEED TRUE, knots) 40 &lt; if{ 31.25 } els{ (A:INCIDENCE ALPHA, degrees) 1.3 * -40 max 40 min 1.25 * 50 + }',
     'AOA vane RH 12WH (clip mirrored in the model)', {'ANIM_LAG': 120}),
```

The clip (aoa_l / aoa_r) comes from the model export once the vane actions are in the main file; make_cfg then writes the Exterior XML.
The LH Type III hatch keeps its clip name (hatch_typeiii_l) and XML wiring - only the action changes.
