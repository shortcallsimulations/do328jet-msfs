# offline check of gsx_handler.py: stub executeCalculatorCode for our L:var reads / writes, exec the script as GSX does (top-level names
# applied on a handler instance), then walk the documented call sequences.
import re, types
V = {}
def executeCalculatorCode(code):
    m = re.fullmatch(r"\((L:[A-Z0-9_]+), (?:number|bool)\)", code)
    if m: return V.get(m.group(1), 0)
    m = re.fullmatch(r"(-?\d+) \(>(L:[A-Z0-9_]+), number\)", code)
    if m: V[m.group(2)] = int(m.group(1)); return None
    raise ValueError(code)
class Stock:
    extPowerTest = "(A:EXTERNAL POWER ON, bool)"; extPowerAvailTest = "(A:EXTERNAL POWER AVAILABLE, bool)"
    def operateGpu(self): pass
    def setExtPowerAvail(self): pass
    def onVehicleMaterialized(self, t, i, h): pass
    def onVehicleDematerialized(self, t, i): pass
    def onJetwayDisconnected(self): pass
h = Stock(); g = {'executeCalculatorCode': executeCalculatorCode}
exec(open('gsx_handler.py').read(), g)
for k, v in list(g.items()):
    if k.startswith('__') or k in ('executeCalculatorCode',): continue
    if callable(v) and k[0] != '_' and v.__code__.co_varnames[:1] == ('self',):
        if hasattr(h, k): setattr(h, '_super_' + k, getattr(h, k))
        setattr(h, k, types.MethodType(v, h))
    elif not callable(v): setattr(h, k, v)
gpu = lambda: V.get('L:DO328_GSX_GPU', 0)
fails = 0
def check(c, m):
    global fails
    print(('ok   ' if c else 'FAIL ') + m); fails += (not c)
check(h.extPowerTest == "(L:DO328_GSX_GPU, bool)", 'extPowerTest points at our L:var')
# GSX setGpu(): test reads 0 -> operateGpu -> 1
h.onVehicleMaterialized("GroundPowerUnit", -1, None)
if not executeCalculatorCode("(L:DO328_GSX_GPU, number)"): h.operateGpu()
check(gpu() == 1, 'GPU connect: L:DO328_GSX_GPU 1')
# setExtPowerAvail on top: stays 1, and a following setGpu() check sees 1 -> no toggle
h.setExtPowerAvail(); check(gpu() == 1, 'setExtPowerAvail keeps 1')
# removeGpu(): test reads 1 -> operateGpu -> 0
if executeCalculatorCode("(L:DO328_GSX_GPU, number)"): h.operateGpu()
check(gpu() == 0, 'GPU remove: 0')
h.onVehicleDematerialized("GroundPowerUnit", -1); check(gpu() == 0 and not h.do328GpuTruck, 'truck gone: 0')
# jetway power only
h.setExtPowerAvail(); check(gpu() == 1, 'jetway power: 1')
h.onJetwayDisconnected(); check(gpu() == 0, 'jetway gone, no truck: 0')
# jetway gone while a GPU truck is still connected: stays 1
h.onVehicleMaterialized("GroundPowerUnit", -1, None); h.setExtPowerAvail(); h.onJetwayDisconnected(); check(gpu() == 1, 'jetway gone, GPU truck still there: stays 1')
h.onVehicleDematerialized("FuelTruck", -1); check(gpu() == 1, 'other vehicles leaving: no change')
print('ALL PASS' if not fails else '%d FAIL' % fails)
