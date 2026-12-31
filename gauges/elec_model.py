# DO328JET - electrical network (systems pass 1, 2026-10-07): single source for
#   * the MSFS 2024 modular electrical system ([ELECTRICAL] Major 2 / Minor 3 in systems.cfg)
#   * ts/src/shared/ElecTopology.ts (component indices for the TypeScript BPCU / GCU / ACU logic)
#   * the ref.md table.
# Usage: python3 elec_model.py <out_cfg_txt> <out_ts>
# Source: Fairchild Dornier 328-300 Training Manual ATA 24 Electrical Power (TMJ, Jun 02) - Fig. 31 DC Distribution, Fig. 48 AC
# Distribution, sections 3-12; figures in brackets are the TMJ equipment designations.  INFERRED / ESTIMATED where marked.
# Every contactor of the real aircraft is a line whose connection the TypeScript logic sets (ELECTRICAL_LINE_CONNECTION_TOGGLE);
# fixed links (fuses) are plain lines.  Only buses may carry more than one line (SDK rule).
import sys, json

SUPPLIERS = [
    ('SupBattNiCd',    'SType:Battery #BatteryType:NiCd'),                       # 2 x 24 V / 40 Ah NiCd (TMJ 5.2.1)
    ('SupBattLead',    'SType:Battery #BatteryType:LeadAcid'),                   # back-up power supply: 12 lead-acid cells (TMJ 7.3)
    ('SupGenDcL',      'SType:DC #Voltage:[curve.GenDcV([data.simvar(TURB ENG N2:1, percent)])]'),   # 30 V / 400 A S/G, regulated 28.5 V
    ('SupGenDcR',      'SType:DC #Voltage:[curve.GenDcV([data.simvar(TURB ENG N2:2, percent)])]'),
    ('SupGenDcApu',    'SType:DC #Voltage:28.5'),     # APU S/G 30 V / 400 A; v1.1: the DO328 APU model (ApuLogic.ts) gates it with the GLR at 94.5 %
    ('SupAltL',        'SType:AC #Vrms:115 #Phase:Three #PowerRating:30 #PowerFactor:0.95 '
                       '#GovernedRPM:[data.simvar(TURB ENG N2:1, percent)] #TensionDropRPM:44'),       # 30 kVA 115/200 V wild frequency; v0.18: 62 -> 52 (full voltage at ground idle 57.5 %, ACU switch-in 55 %); v0.26: 44 (ACU band 50 / 44 %, the sim's idle N2 falls with altitude)
    ('SupAltR',        'SType:AC #Vrms:115 #Phase:Three #PowerRating:30 #PowerFactor:0.95 '
                       '#GovernedRPM:[data.simvar(TURB ENG N2:2, percent)] #TensionDropRPM:44'),
    ('SupExtDc',       'SType:DC #Voltage:28'),                                  # DC GPU (plug 1PD, nose)
    ('SupExtAc',       'SType:AC #Vrms:115 #Phase:Three #PowerRating:90 #GovernedRPM:100 #TensionDropRPM:50'),   # AC GPU (plug 1XD)
]
CONSUMERS = [
    ('ConBatt40',      'CType:Battery #Capacity:40 #Voltage:24 #Amperage:4 #ChargeCRate:0.1'),
    ('ConBattEmer',    'CType:Battery #Capacity:5 #Voltage:24 #Amperage:0.5 #ChargeCRate:0.1'),     # emergency power supply 2FM - ESTIMATED
    ('ConBattBackup',  'CType:Battery #Capacity:2.5 #Voltage:24 #Amperage:0.3 #ChargeCRate:0.1'),   # back-up power supply 35FR - ESTIMATED
]
CURVES = [
    ('GenDcV',  'Points:0:0, 40:0, 43:22, 46:28.5, 130:28.5'),     # GLR closes at 56 % N2 (TMJ 3.3); field builds just below; v0.26: regulated from 46 % (GCU band 50 / 44 %)
]
TRANSFORMERS = [('XfTru28', 28), ('XfInv115', 115), ('XfInv26', 26)]
DIODES = [('Dio', 'ForwardVoltage:0.7'), ('DioIdeal', 'ForwardVoltage:0')]
CONNECTIONS = [
    ('ConTru',    'XfTru28,Dio'),       # TRU 1XB: 3-phase 115/200 VAC -> unregulated 28 VDC, 150 A
    ('ConInv115', 'XfInv115'),          # static inverters 1XE / 2XE: 28 VDC -> 115 VAC 400 Hz (150 VA)
    ('ConInv26',  'XfInv26'),           #                                     -> 26 VAC 400 Hz
    ('ConDiode',  'DioIdeal'),          # one-way feeds
    ('ConDiodeD', 'Dio'),
]
BATTERIES = [
    ('BATT_1',      'SupBattNiCd', 'ConBatt40',     'battery 1PA (LH MLG fairing)'),
    ('BATT_2',      'SupBattNiCd', 'ConBatt40',     'battery 11PA (RH MLG fairing)'),
    ('BATT_EMER',   'SupBattNiCd', 'ConBattEmer',   'emergency power supply 2FM (EM PWR BUS) - type/capacity ESTIMATED'),
    ('BATT_BACKUP', 'SupBattLead', 'ConBattBackup', 'back-up power supply 35FR (BPCU / IRS aux) - capacity ESTIMATED'),
]
GENERATORS = [
    ('GEN_L',   'SupGenDcL',   'DC starter-generator 1PC-1, GCU 2PC'),
    ('GEN_R',   'SupGenDcR',   'DC starter-generator 1PC-2, GCU 12PC'),
    ('GEN_APU', 'SupGenDcApu', 'APU starter/generator 20MA, GCU 12MA'),
    ('ALT_L',   'SupAltL',     'AC alternator 1XA-1, ACU 2XA'),
    ('ALT_R',   'SupAltR',     'AC alternator 1XA-2, ACU 12XA'),
    # v1.99G (the author 2026-11-21: "it should show avail for ours"): our own GPU model (EFB Ground > GPU, L:DO328_GSE_GPU) is a 28 V DC
    # source of its own, so EXT DC works with it whether or not the sim offers external power at this spot.  Appended: no index moves.
    ('GPU_DC',  'SupExtDc',    'v1.99G our ground power unit (EFB GPU) - on EXT_BUS through L_GPU while it is parked'),
    # v1.99GA (the author 2026-11-21: "You can do the ac power"): the same GPU's 115 / 200 V 400 Hz AC output (the reference unit is 90 kVA AC +
    # 28 V DC; TMJ 11.2: AC GPU on plug 1XD, switched in only with the DC GPU connected and on).  Also GSX's GPU through the handler.
    ('GPU_AC',  'SupExtAc',    'v1.99GA our ground power unit AC output - on EXT_AC_BUS through L_GPU_AC while it is parked'),
]
EXTPOWER = [('EXT_DC', 'SupExtDc', 'DC external power 1PD / EPR 5PD'), ('EXT_AC', 'SupExtAc', 'AC external power 1XD / AC EPR 2XD')]
BUSES = [
    ('HOT_BUS_1',   '6PP  battery bus LH'),            ('HOT_BUS_2',   '7PP  battery bus RH'),
    ('HOT_BUS_DISP', '7PP/1 hot bus (displays), fuse 64FG from HOT BUS 2'),
    ('MAIN_BUS_1',  '28 VDC MAIN BUS 1 (1VE)'),        ('MAIN_BUS_2',  '28 VDC MAIN BUS 2 (1VE)'),
    ('NON_ESS_1',   '1PP  DC NON ESS BUS 1 (C/B side panel LH 11VE)'), ('NON_ESS_2', '5PP  DC NON ESS BUS 2 (C/B side panel RH 10VE)'),
    ('DC_BUS_1',    '2PP  DC BUS 1 (overhead C/B 12VE)'), ('DC_BUS_2', '4PP  DC BUS 2 (overhead C/B 12VE)'),
    ('ESS_BUS',     '3PP  DC ESSENTIAL BUS (overhead C/B 12VE)'),
    ('EM_PWR_BUS',  '2PP/1 + 2PP/2 DC EMERG PWR BUS - one bus here (INFERRED)'),
    ('HYD_SUB_BUS', '28 VDC HYD SUB BUS'),
    ('BACKUP_BUS',  'back-up power supply output (BPCU / IRS aux)'),
    ('AC_BUS_1',    '1XP 115/200 VAC wild-frequency AC BUS 1 (35VE)'), ('AC_BUS_2', '2XP 115/200 VAC AC BUS 2 (35VE)'),
    ('TRU_IN',      'TRU supply (relay 3XB, selected by 6XB / 7XB)'),
    ('INV_1_OUT',   'inverter 1XE output'),            ('INV_2_OUT',   'inverter 2XE output'),
    ('AC115_BUS_1', '3XP 115 VAC 400 Hz (18VE)'),      ('AC26_BUS_1',  '4XP 26 VAC 400 Hz'),
    ('AC115_BUS_2', '5XP 115 VAC 400 Hz'),             ('AC26_BUS_2',  '6XP 26 VAC 400 Hz'),
    # systems pass 3: hydraulic AC main pump power (TMJ 29: power-seeking relays 19DA / 49DA, main pump power relays 3DA / 45DA)
    ('HYD_A_PWR',   'AC main pump 1 (system A) supply - AC BUS 1, auto change-over to AC BUS 2 (19DA / 3DA)'),
    ('HYD_B_PWR',   'AC main pump 2 (system B) supply - AC BUS 2, auto change-over to AC BUS 1 (49DA / 45DA)'),
    ('EXT_BUS',     'v1.99G DC external power receptacle 1PD: the sim external power source or our GPU, to the EPR'),
    ('EXT_AC_BUS',  'v1.99GA AC external power plug 1XD: the sim AC source or our GPU, to the AC EPR 2XD'),
]
# lines: (name, from, to, connection or None, controlled?, note)
LINES = [
    ('L_BATT_1',     'BATT_1',      'HOT_BUS_1',   None,        False, 'battery 1PA on HOT BUS 1 (fuse 2PA)'),
    ('L_BATT_2',     'BATT_2',      'HOT_BUS_2',   None,        False, 'battery 11PA on HOT BUS 2 (fuse 12PA)'),
    ('L_HOT_DISP',   'HOT_BUS_2',   'HOT_BUS_DISP', None,       False, 'fuse 64FG'),
    ('L_BATRLY_1',   'HOT_BUS_1',   'MAIN_BUS_1',  None,        True,  'battery relay 3PA'),
    ('L_BATRLY_2',   'HOT_BUS_2',   'MAIN_BUS_2',  None,        True,  'battery relay 13PA'),
    ('L_GLR_L',      'GEN_L',       'MAIN_BUS_1',  None,        True,  'generator line relay 5PC'),
    ('L_GLR_R',      'GEN_R',       'MAIN_BUS_2',  None,        True,  'generator line relay 15PC'),
    ('L_GLR_APU',    'GEN_APU',     'MAIN_BUS_2',  None,        True,  'APU generator line relay 15MA (to MAIN BUS 2)'),
    ('L_EPR',        'EXT_BUS',     'MAIN_BUS_1',  None,        True,  'DC external power relay 5PD (fuse 2PD 600 A); v1.99G from EXT_BUS (was EXT_DC)'),
    ('L_BTR',        'MAIN_BUS_1',  'MAIN_BUS_2',  None,        True,  'bus tie relay 9PP'),
    ('L_NEBR_1',     'MAIN_BUS_1',  'NON_ESS_1',   None,        True,  'non-ess bus relay 4PR (fuse 11PP 150 A)'),
    ('L_NEBR_2',     'MAIN_BUS_2',  'NON_ESS_2',   None,        True,  'non-ess bus relay 7PR (fuse 15PP 150 A)'),
    ('L_DC_BUS_1',   'MAIN_BUS_1',  'DC_BUS_1',    None,        False, 'fuse 12PP 150 A'),
    ('L_DC_BUS_2',   'MAIN_BUS_2',  'DC_BUS_2',    None,        False, 'fuse 14PP 150 A'),
    ('L_CHOR_A',     'MAIN_BUS_1',  'ESS_BUS',     'ConDiode',  True,  'change-over relay 10PP-A (fuse 13PP)'),
    ('L_CHOR_B',     'MAIN_BUS_2',  'ESS_BUS',     'ConDiode',  True,  'change-over relay 10PP-B (fuse 16PP)'),
    ('L_TRU',        'TRU_IN',      'ESS_BUS',     'ConTru',    True,  'TRU 1XB via 10XB; supply relay 3XB'),
    ('L_TRU_SEL_1',  'AC_BUS_1',    'TRU_IN',      None,        True,  'relay 6XB (TRU switch 5XB pos 1)'),
    ('L_TRU_SEL_2',  'AC_BUS_2',    'TRU_IN',      None,        True,  'relay 7XB (TRU switch 5XB pos 2)'),
    ('L_EMER_DC1',   'DC_BUS_1',    'EM_PWR_BUS',  'ConDiode',  False, 'EM PWR BUS from DC BUS 1 (INFERRED)'),
    ('L_EMER_ESS',   'ESS_BUS',     'EM_PWR_BUS',  'ConDiode',  False, 'EM PWR BUS from ESS BUS (INFERRED)'),
    ('L_EMER_BATT',  'BATT_EMER',   'EM_PWR_BUS',  None,        True,  'emergency power supply 2FM (charged from DC BUS 1); v0.21: a contactor - armed only while a battery is switched on (INFERRED: TMJ 9.3.3 "during emergency operation (when the aircraft\'s DC voltage supply fails)"; with a fixed link the EM PWR BUS stayed live cold & dark)'),
    ('L_HYD_NORM',   'ESS_BUS',     'HYD_SUB_BUS', None,        True,  'HYD SUB BUS normal (relay 24DA de-energised)'),
    ('L_HYD_ALT',    'DC_BUS_1',    'HYD_SUB_BUS', None,        True,  'HYD SUB BUS alternate from BUS 1 (relay 24DA)'),
    ('L_BACKUP_IN',  'ESS_BUS',     'BACKUP_BUS',  'ConDiodeD', False, 'back-up PSU input, diode isolated (CB 33FR)'),
    ('L_BACKUP_BATT', 'BATT_BACKUP', 'BACKUP_BUS', None,        False, 'back-up PSU battery (relay 34FR)'),
    ('L_ALR_L',      'ALT_L',       'AC_BUS_1',    None,        True,  'alternator line relay 3XA coil A'),
    ('L_ALR_R',      'ALT_R',       'AC_BUS_2',    None,        True,  'alternator line relay 13XA coil A'),
    ('L_AC_TIE',     'AC_BUS_1',    'AC_BUS_2',    None,        True,  'AC tie = ALR coil B (dead bus to the live alternator) / AC EPR aux contacts'),
    ('L_EXT_AC',     'EXT_AC_BUS',  'AC_BUS_1',    None,        True,  'AC external power relay 2XD; v1.99GA from EXT_AC_BUS (was EXT_AC)'),
    ('L_INV_1',      'ESS_BUS',     'INV_1_OUT',   'ConInv115', True,  'inverter 1XE (CB 20XR, ESS BUS)'),
    ('L_INV_2',      'NON_ESS_2',   'INV_2_OUT',   'ConInv115', True,  'inverter 2XE (CB on NON ESS BUS 2)'),
    ('L_3XP_A',      'INV_1_OUT',   'AC115_BUS_1', None,        True,  'relay 23XR energised: INV 1 -> 3XP'),
    ('L_3XP_B',      'INV_2_OUT',   'AC115_BUS_1', None,        True,  'relay 23XR de-energised: INV 2 -> 3XP'),
    ('L_4XP_A',      'INV_1_OUT',   'AC26_BUS_1',  'ConInv26',  True,  '23XR: INV 1 -> 4XP (26 V)'),
    ('L_4XP_B',      'INV_2_OUT',   'AC26_BUS_1',  'ConInv26',  True,  '23XR: INV 2 -> 4XP'),
    ('L_5XP_A',      'INV_2_OUT',   'AC115_BUS_2', None,        True,  'relay 28XR energised: INV 2 -> 5XP'),
    ('L_5XP_B',      'INV_1_OUT',   'AC115_BUS_2', None,        True,  '28XR de-energised: INV 1 -> 5XP'),
    ('L_6XP_A',      'INV_2_OUT',   'AC26_BUS_2',  'ConInv26',  True,  '28XR: INV 2 -> 6XP (26 V)'),
    ('L_6XP_B',      'INV_1_OUT',   'AC26_BUS_2',  'ConInv26',  True,  '28XR: INV 1 -> 6XP'),
    ('L_HYDA_AC1',   'AC_BUS_1',    'HYD_A_PWR',   None,        True,  'ACMP 1 power from AC BUS 1 (CB AC PUMP 1 POWER 1)'),
    ('L_HYDA_AC2',   'AC_BUS_2',    'HYD_A_PWR',   None,        True,  'ACMP 1 power change-over to AC BUS 2 (CB AC PUMP 1 POWER 2 21DA)'),
    ('L_HYDB_AC2',   'AC_BUS_2',    'HYD_B_PWR',   None,        True,  'ACMP 2 power from AC BUS 2'),
    ('L_HYDB_AC1',   'AC_BUS_1',    'HYD_B_PWR',   None,        True,  'ACMP 2 power change-over to AC BUS 1 (CB AC PUMP 2 POWER 2 43DA)'),
]
# v1.99G: lines written AFTER the bus -> circuit lines, so no existing line index moves (L_EPR keeps line.9, now from EXT_BUS)
LATE_LINES = [
    ('L_EXT_IN',     'EXT_DC',      'EXT_BUS',     None,        False, 'v1.99G the sim external power source (GSX / sim GPU) on the receptacle'),
    ('L_GPU',        'GPU_DC',      'EXT_BUS',     None,        True,  'v1.99G our GPU cable on the receptacle (closed while it is parked)'),
    ('L_EXT_AC_IN',  'EXT_AC',      'EXT_AC_BUS',  None,        False, 'v1.99GA the sim AC external power source on the AC plug'),
    ('L_GPU_AC',     'GPU_AC',      'EXT_AC_BUS',  None,        True,  'v1.99GA our GPU AC cable on the AC plug (closed while it is parked)'),
]
# circuits: (name, type, bus, consumer inline, note).  Bus assignment is PROVISIONAL (INFERRED) until the circuit-breaker pass reads the
# C/B panel lists; loads are typical values (ESTIMATED).
CIRCUITS = [
    ('BPCU_1',        'CIRCUIT_XML',              'HOT_BUS_1',   'Voltage:28 #Wattage:10',  'BPCU 20PC supply, CB 23PC 10 A'),
    ('BPCU_2',        'CIRCUIT_XML',              'HOT_BUS_2',   'Voltage:28 #Wattage:10',  'BPCU 20PC supply, CB 24PC 10 A'),
    ('BPCU_BACKUP',   'CIRCUIT_XML',              'BACKUP_BUS',  'Voltage:28 #Wattage:5',   'BPCU back-up supply (relay 34FR)'),
    ('DISP_HOT',      'CIRCUIT_XML',              'HOT_BUS_DISP', 'Voltage:28 #Wattage:5',  'display hot bus 7PP/1'),
    ('ANNUN_1',       'CIRCUIT_XML',              'DC_BUS_1',    'Voltage:28 #Wattage:15',  'annunciators / OHP lamps (INFERRED)'),
    ('ANNUN_2',       'CIRCUIT_XML',              'DC_BUS_2',    'Voltage:28 #Wattage:15',  'annunciators / OHP lamps (INFERRED)'),
    ('GEN_PANEL',     'CIRCUIT_GENERAL_PANEL',    'ESS_BUS',     'Voltage:28 #Wattage:20',  'general panel power'),
    ('PFD_L',         'CIRCUIT_PFD',              'ESS_BUS',     'Voltage:28 #Wattage:110', 'DU-870 PFD 1'),
    ('MFD_L',         'CIRCUIT_MFD',              'DC_BUS_1',    'Voltage:28 #Wattage:110', 'DU-870 MFD 1'),
    ('EICAS',         'CIRCUIT_XML',              'ESS_BUS',     'Voltage:28 #Wattage:110', 'DU-870 EICAS'),
    ('MFD_R',         'CIRCUIT_MFD',              'DC_BUS_2',    'Voltage:28 #Wattage:110', 'DU-870 MFD 2'),
    ('PFD_R',         'CIRCUIT_PFD',              'DC_BUS_2',    'Voltage:28 #Wattage:110', 'DU-870 PFD 2'),
    ('AVIONICS_1',    'CIRCUIT_AVIONICS',         'ESS_BUS',     'Voltage:28 #Wattage:60',  'avionics 1'),
    ('AVIONICS_2',    'CIRCUIT_AVIONICS',         'DC_BUS_2',    'Voltage:28 #Wattage:60',  'avionics 2'),
    ('ADC_AHRS',      'CIRCUIT_ADC_AHRS',         'ESS_BUS',     'Voltage:28 #Wattage:45',  'ADC / AHRS 1'),
    ('AUTOPILOT',     'CIRCUIT_AUTOPILOT',        'DC_BUS_1',    'Voltage:28 #Wattage:40',  'FGC'),
    ('COM_1',         'CIRCUIT_COM',              'EM_PWR_BUS',  'Voltage:28 #Wattage:15',  'VHF COM 1'),
    ('NAV_1',         'CIRCUIT_NAV',              'EM_PWR_BUS',  'Voltage:28 #Wattage:10',  'VHF NAV 1'),
    ('COM_2',         'CIRCUIT_COM',              'DC_BUS_2',    'Voltage:28 #Wattage:15',  'VHF COM 2'),
    ('NAV_2',         'CIRCUIT_NAV',              'DC_BUS_2',    'Voltage:28 #Wattage:10',  'VHF NAV 2'),
    ('XPNDR',         'CIRCUIT_XPNDR',            'ESS_BUS',     'Voltage:28 #Wattage:25',  'transponder'),
    ('AUDIO',         'CIRCUIT_AUDIO',            'ESS_BUS',     'Voltage:28 #Wattage:15',  'audio'),
    ('MARKER',        'CIRCUIT_MARKER_BEACON',    'DC_BUS_1',    'Voltage:28 #Wattage:5',   'marker'),
    ('ADF_DME',       'CIRCUIT_ADF_DME',          'DC_BUS_2',    'Voltage:28 #Wattage:35',  'ADF / DME'),
    ('STBY_ATT',      'CIRCUIT_ATTITUDE_INDICATOR', 'EM_PWR_BUS', 'Voltage:28 #Wattage:20', 'standby attitude'),
    ('STALL_WARN',    'CIRCUIT_STALL_WARNING',    'ESS_BUS',     'Voltage:28 #Wattage:10',  'SPS'),
    ('GEAR_WARN',     'CIRCUIT_GEAR_WARNING',     'DC_BUS_1',    'Voltage:28 #Wattage:5',   'gear warning'),
    # EICAS-pass sim test 2026-10-07: the RH engine would not crank - both un-indexed CIRCUIT_STARTERs belonged to engine 1, so engine 2's
    # electric sim starter had no power.  The 328JET start is pneumatic (ATS valve, gated in EngLogic.ts), so engines.cfg now uses
    # starter_type = 1 (no electrical dependency) and these two stay as plain start-control loads.
    # v0.16 (sim tests 7-9): in our modular network a CIRCUIT_STARTER:n circuit is powered and draws current but the sim starter never
    # goes ACTIVE (it does with the template's legacy electrics) - so the sim starter is the 'manual' type (engines.cfg) and these two stay
    # plain start-control loads.
    ('STARTER_1',     'CIRCUIT_XML',              'DC_BUS_1',    'Voltage:28 #Wattage:150',  'engine 1 start control / ATS valve (pneumatic start)'),
    ('STARTER_2',     'CIRCUIT_XML',              'DC_BUS_2',    'Voltage:28 #Wattage:150',  'engine 2 start control / ATS valve'),
    ('APU_STARTER',   'CIRCUIT_XML',              'DC_BUS_2',    'Voltage:28 #Wattage:9000', 'APU starter/generator 20MA in start mode, 28 V DC BUS 2 (TMJ 49 3.1); circuit switch set by ApuLogic (0-50 %)'),
    ('PITOT_HEAT',    'CIRCUIT_PITOT_HEAT',       'ESS_BUS',     'Voltage:28 #Wattage:350', 'PROBES 1: LH pitot + LH AOA heaters, 28 VDC ESS BUS 3PP (TMJ 30 CB PITOT HEAT LH 1HG / AOA HEAT LH 1HJ); switch set by IceLogic'),
    ('LT_NAV',        'CIRCUIT_LIGHT_NAV',        'DC_BUS_2',    'Voltage:28 #Wattage:60',  'position lights'),
    ('LT_BEACON',     'CIRCUIT_LIGHT_BEACON',     'DC_BUS_1',    'Voltage:28 #Wattage:40',  'anti-collision'),
    ('LT_STROBE',     'CIRCUIT_LIGHT_STROBE',     'NON_ESS_2',   'Voltage:28 #Wattage:120', 'strobes'),
    ('LT_LANDING_L',  'CIRCUIT_LIGHT_LANDING',    'DC_BUS_1',    'Voltage:28 #Wattage:250', 'landing light LH'),
    ('LT_LANDING_R',  'CIRCUIT_LIGHT_LANDING',    'DC_BUS_2',    'Voltage:28 #Wattage:250', 'landing light RH'),
    ('LT_TAXI',       'CIRCUIT_LIGHT_TAXI',       'NON_ESS_1',   'Voltage:28 #Wattage:150', 'taxi light'),
    ('LT_LOGO',       'CIRCUIT_LIGHT_LOGO',       'NON_ESS_2',   'Voltage:28 #Wattage:100', 'logo lights'),
    ('LT_WING',       'CIRCUIT_LIGHT_WING',       'NON_ESS_1',   'Voltage:28 #Wattage:100', 'wing inspection'),
    ('LT_RECOG',      'CIRCUIT_LIGHT_RECOGNITION', 'NON_ESS_1',  'Voltage:28 #Wattage:100', 'recognition'),
    ('LT_PANEL',      'CIRCUIT_LIGHT_PANEL',      'ESS_BUS',     'Voltage:28 #Wattage:40',  'panel lighting'),
    ('LT_GLARE',      'CIRCUIT_LIGHT_GLARESHIELD', 'DC_BUS_1',   'Voltage:28 #Wattage:20',  'glareshield flood'),
    ('LT_PEDESTAL',   'CIRCUIT_LIGHT_PEDESTAL',   'DC_BUS_2',    'Voltage:28 #Wattage:20',  'pedestal flood'),
    ('LT_CABIN_1',    'CIRCUIT_LIGHT_CABIN:1',    'NON_ESS_1',   'Voltage:28 #Wattage:150', 'cabin lights (v0.43: indexed - the cabin lightdefs are Type 10 Index 1; switch set by LightLogic)'),
    ('LT_CABIN_2',    'CIRCUIT_LIGHT_CABIN',      'NON_ESS_2',   'Voltage:28 #Wattage:150', 'cabin lights 2'),
    ('INV1_LOAD_115', 'CIRCUIT_XML',              'AC115_BUS_1', 'Voltage:115 #Wattage:60', 'instrument 115 VAC loads (3XP)'),
    ('INV1_LOAD_26',  'CIRCUIT_XML',              'AC26_BUS_1',  'Voltage:26 #Wattage:20',  'instrument 26 VAC loads (4XP)'),
    ('INV2_LOAD_115', 'CIRCUIT_XML',              'AC115_BUS_2', 'Voltage:115 #Wattage:60', 'instrument 115 VAC loads (5XP)'),
    ('INV2_LOAD_26',  'CIRCUIT_XML',              'AC26_BUS_2',  'Voltage:26 #Wattage:20',  'instrument 26 VAC loads (6XP)'),
    # ---- systems pass 3 (ICE-PROTECTION / FUEL / HYD PWR).  Switches set by IceLogic / FuelLogic / HydLogic.  Loads ESTIMATED.
    ('HYD_PMP_A',     'CIRCUIT_HYDRAULIC_PUMP',   'HYD_A_PWR',   'Voltage:115 #Wattage:4500', 'hydraulic AC main pump system A (9.5 l/min at 3000 psi, FCOM 12-29)'),
    ('HYD_PMP_B',     'CIRCUIT_HYDRAULIC_PUMP',   'HYD_B_PWR',   'Voltage:115 #Wattage:4500', 'hydraulic AC main pump system B'),
    ('HYD_PMP_STBY',  'CIRCUIT_HYDRAULIC_PUMP',   'HYD_SUB_BUS', 'Voltage:28 #Wattage:600',  'DC standby pump 17DA (system B, 1.0 l/min): HYD SUB BUS = ESS BUS, DC BUS 1 alternate (FCOM: "DC BUS 1 and the ESS BUS")'),
    ('ELPMP_L',       'CIRCUIT_XML',              'DC_BUS_1',    'Voltage:28 #Wattage:250',  'LH electrical fuel booster pump - bus INFERRED (not in the training manual)'),
    ('ELPMP_R',       'CIRCUIT_XML',              'DC_BUS_2',    'Voltage:28 #Wattage:250',  'RH electrical fuel booster pump - bus INFERRED'),
    ('WSHLD_HEAT_1',  'CIRCUIT_XML',              'AC_BUS_1',    'Voltage:115 #Wattage:1500', 'WSHLD 1 heating: LH front windshield + RH side window, 115/200 VAC BUS 1 1XP (TMJ 30)'),
    ('WSHLD_HEAT_2',  'CIRCUIT_XML',              'AC_BUS_2',    'Voltage:115 #Wattage:1500', 'WSHLD 2 heating: RH front windshield + LH side window, 115/200 VAC BUS 2 2XP'),
    ('PROBE_HEAT_2',  'CIRCUIT_XML',              'NON_ESS_2',   'Voltage:28 #Wattage:350',  'PROBES 2: RH pitot + RH AOA, 28 VDC NON ESS BUS 2 5PP (TMJ 30)'),
    ('PROBE_HEAT_STBY', 'CIRCUIT_XML',            'DC_BUS_2',    'Voltage:28 #Wattage:250',  'PROBES STBY: standby pitot + TAT, 28 VDC BUS 2 4PP (TMJ 30)'),
    ('HORN_HEAT_L',   'CIRCUIT_XML',              'AC_BUS_1',    'Voltage:115 #Wattage:600', 'LH elevator horn + rudder horn heater mats, 115 VAC BUS 1 (control ESS BUS)'),
    ('HORN_HEAT_R',   'CIRCUIT_XML',              'AC_BUS_2',    'Voltage:115 #Wattage:400', 'RH elevator horn heater mat, 115 VAC BUS 2 (control DC BUS 2)'),
    ('ICE_DETECTOR',  'CIRCUIT_XML',              'AC_BUS_1',    'Voltage:115 #Wattage:60',  'ice detector 6WE, 115 VAC BUS 1 (TMJ 30)'),
    # ---- sim test 2026-10-07: the sim's legacy [FUEL] feed (electric_pump = 1, as the CJ4 the template came from) needs a powered
    # CIRCUIT_FUEL_PUMP per engine - the template had them, our network did not, so no fuel reached the engines.  Appended at the end
    # so no other circuit index moves; the real booster pumps stay ELPMP_L / R (FuelLogic).  EngLogic keeps the sim pump switches on.
    ('SIM_FUELPMP_1', 'CIRCUIT_FUEL_PUMP:1',      'DC_BUS_1',    'Voltage:28 #Wattage:10',   'sim fuel feed engine 1 (no real equivalent - see ELPMP_L)'),
    ('SIM_FUELPMP_2', 'CIRCUIT_FUEL_PUMP:2',      'DC_BUS_2',    'Voltage:28 #Wattage:10',   'sim fuel feed engine 2 (no real equivalent - see ELPMP_R)'),
    # ---- v0.43 cockpit lighting (TMJ Lights 2-4): one indexed panel-light circuit per group of lightdefs (Type 4, Index n); the switch is
    # set by LightLogic (on while the group's potentiometer is above zero) and the brightness rides on the light potentiometer.
    ('LT_CKP_FLOOD',  'CIRCUIT_LIGHT_PANEL:1',    'DC_BUS_1',    'Voltage:28 #Wattage:20',   'floodlight 7LF under the glareshield (dimmer 2LF, BUS 1 2PP); potentiometer 5'),
    ('LT_CKP_PED',    'CIRCUIT_LIGHT_PANEL:2',    'NON_ESS_1',   'Voltage:28 #Wattage:10',   'pedestal light 4LR in the overhead (NON ESS 1, CB COCKPIT READ LTS); potentiometer 6'),
    ('LT_CKP_READ',   'CIRCUIT_LIGHT_PANEL:3',    'NON_ESS_1',   'Voltage:28 #Wattage:20',   'reading lights 2LR / 3LR (NON ESS 1, CB COCKPIT READ LTS); potentiometers 7 / 8'),
    ('LT_CKP_CONS',   'CIRCUIT_LIGHT_PANEL:4',    'NON_ESS_2',   'Voltage:28 #Wattage:20',   'console lights 7LR / 8LR (NON ESS 2, CB CKPT CONS LTS); potentiometers 9 / 10'),
    ('LT_CKP_DOME',   'CIRCUIT_LIGHT_PANEL:5',    'HOT_BUS_1',   'Voltage:28 #Wattage:15',   'dome light 12LJ (boarding system: DC BUS 2 / time relay 3LJ on HOT BUS 1); potentiometer 11'),
]
# a circuit has exactly one line: bus -> circuit
def build():
    names = set()
    for lst in (SUPPLIERS, CONSUMERS, CURVES, TRANSFORMERS, DIODES, CONNECTIONS, BATTERIES, GENERATORS, EXTPOWER, BUSES, LINES, CIRCUITS, LATE_LINES):
        for item in lst:
            assert item[0] not in names, item[0]; names.add(item[0])
    comp = {n for n, *_ in BATTERIES} | {n for n, *_ in GENERATORS} | {n for n, *_ in EXTPOWER} | {n for n, _ in BUSES}
    bus = {n for n, _ in BUSES}
    count = {}
    for n, a, b, c, ctl, note in LINES + LATE_LINES:
        assert a in comp and b in comp, n
        for x in (a, b):
            if x not in bus: count[x] = count.get(x, 0)+1
    for n, *_ in CIRCUITS: count[n] = count.get(n, 0)+1
    assert all(v == 1 for v in count.values()), {k: v for k, v in count.items() if v != 1}
    for n, *_ in BATTERIES+GENERATORS+EXTPOWER: assert count.get(n) == 1, ('unconnected', n)
    L = ["Major = 2", "Minor = 3",
         "; DO328JET electrical network, systems pass 1 (2026-10-07) - generated by sys/elec_model.py; DO NOT EDIT BY HAND.",
         "; TMJ ATA 24 (Fig. 31 DC distribution, Fig. 48 AC distribution). Contactors are lines switched by the DO328 systems host",
         "; (html_ui/Pages/VCockpit/Instruments/DO328/Systems) with ELECTRICAL_LINE_CONNECTION_TOGGLE.  Circuit bus assignments are",
         "; PROVISIONAL until the circuit-breaker pass.", ""]
    def sec(title): L.extend(["", "; ---- %s" % title])
    sec("suppliers / consumers / curves")
    for i, (n, s) in enumerate(SUPPLIERS, 1): L.append("supplier.%d = Name:%s #%s" % (i, n, s))
    for i, (n, s) in enumerate(CONSUMERS, 1): L.append("consumer.%d = Name:%s #%s" % (i, n, s))
    for i, (n, s) in enumerate(CURVES, 1): L.append("curve.%d = Name:%s #%s" % (i, n, s))
    sec("line components")
    for i, (n, v) in enumerate(TRANSFORMERS, 1): L.append("transformer.%d = Name:%s #TargetVoltage:%g" % (i, n, v))
    for i, (n, s) in enumerate(DIODES, 1): L.append("diode.%d = Name:%s #%s" % (i, n, s))
    for i, (n, s) in enumerate(CONNECTIONS, 1): L.append("connection.%d = Name:%s #Components:%s" % (i, n, s))
    sec("sources")
    for i, (n, sup, con, note) in enumerate(BATTERIES, 1): L.append("battery.%d = Name:%s #SupplierCfg:%s #ConsumerCfg:%s ; %s" % (i, n, sup, con, note))
    for i, (n, sup, note) in enumerate(GENERATORS, 1): L.append("generator.%d = Name:%s #SupplierCfg:%s ; %s" % (i, n, sup, note))
    for i, (n, sup, note) in enumerate(EXTPOWER, 1): L.append("externalpower.%d = Name:%s #SupplierCfg:%s ; %s" % (i, n, sup, note))
    sec("buses")
    for i, (n, note) in enumerate(BUSES, 1): L.append("bus.%d = Name:%s ; %s" % (i, n, note))
    sec("circuits (PROVISIONAL bus assignment)")
    for i, (n, t, b, inl, note) in enumerate(CIRCUITS, 1): L.append("circuit.%d = Name:%s #Type:%s #%s ; %s" % (i, n, t, inl, note))
    sec("lines: sources, contactors and feeders")
    nl = 0
    for n, a, b, c, ctl, note in LINES:
        nl += 1
        con = "#Connection:%s(%s,%s)" % (c, a, b) if c else "#Connection:%s,%s" % (a, b)
        L.append("line.%d = Name:%s %s ; %s%s" % (nl, n, con, note, " [CONTACTOR]" if ctl else ""))
    sec("lines: bus -> circuit")
    for n, t, b, inl, note in CIRCUITS:
        nl += 1; L.append("line.%d = Name:LC_%s #Connection:%s,%s" % (nl, n, b, n))
    sec("lines: v1.99G external power receptacle (after the circuit lines - no index moved)")
    late = {}
    for n, a, b, c, ctl, note in LATE_LINES:
        nl += 1; late[n] = nl
        con = "#Connection:%s(%s,%s)" % (c, a, b) if c else "#Connection:%s,%s" % (a, b)
        L.append("line.%d = Name:%s %s ; %s%s" % (nl, n, con, note, " [CONTACTOR]" if ctl else ""))
    idx = lambda lst: {x[0]: i for i, x in enumerate(lst, 1)}
    line = {n: i for i, (n, *_) in enumerate(LINES, 1)}; line.update(late)
    topo = dict(bus=idx(BUSES), battery=idx(BATTERIES), generator=idx(GENERATORS), extpower=idx(EXTPOWER), circuit=idx(CIRCUITS),
                line=line, contactors=[n for n, a, b, c, ctl, note in LINES + LATE_LINES if ctl],
                line_notes={n: note for n, a, b, c, ctl, note in LINES + LATE_LINES}, bus_notes=dict(BUSES))
    return L, topo
if __name__ == '__main__':
    L, topo = build()
    open(sys.argv[1], 'w').write("\n".join(L)+"\n")
    ts = ["// GENERATED by sys/elec_model.py - do not edit. Component indices of the [ELECTRICAL] Major 2 network in systems.cfg.",
          "/* eslint-disable */"]
    for k in ('bus', 'battery', 'generator', 'extpower', 'circuit', 'line'):
        ts.append("export const %s = %s as const;" % ({'bus': 'BUS', 'battery': 'BATT', 'generator': 'GEN', 'extpower': 'EXT',
                                                         'circuit': 'CIRC', 'line': 'LINE'}[k], json.dumps(topo[k], indent=2)))
    ts.append("export const CONTACTORS = %s as const;" % json.dumps(topo['contactors']))
    ts.append("export const LINE_NOTES: Record<string, string> = %s;" % json.dumps(topo['line_notes'], indent=2))
    ts.append("export const BUS_NOTES: Record<string, string> = %s;" % json.dumps(topo['bus_notes'], indent=2))
    open(sys.argv[2], 'w').write("\n".join(ts)+"\n")
    if len(sys.argv) > 3:      # full graph for the offline logic test (sys/test)
        json.dump(dict(lines=[dict(name=n, a=a, b=b, con=c, ctl=ctl) for n, a, b, c, ctl, note in LINES] +
                       [dict(name='LC_'+n, a=bb, b=n, con=None, ctl=False) for n, t, bb, inl, note in CIRCUITS] +
                       [dict(name=n, a=a, b=b, con=c, ctl=ctl) for n, a, b, c, ctl, note in LATE_LINES],
                       connections=dict(CONNECTIONS), transformers=dict(TRANSFORMERS), topo=topo), open(sys.argv[3], 'w'), indent=1)
    print(len(L), 'cfg lines;', len(topo['line']), 'power lines,', len(topo['contactors']), 'contactors,', len(topo['circuit']), 'circuits,',
          len(topo['bus']), 'buses')
