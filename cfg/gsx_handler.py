# DO328JET (Dornier 328JET) - GSX Pro handler script, v1.99GA (2026-11-21, the author: "You can do the ac power and the gsx config").
# Per-aircraft tier: %APPDATA%\Virtuali\Airplanes\dornier328jet\gsx_handler.py (next to our gsx.cfg).  Only the names below are
# overridden; everything else stays GSX's stock handler (GSX Pro manual: Handler Scripts pp. 181-185, handler properties p. 217,
# ground equipment operations pp. 224-225, vehicle callbacks pp. 203-205).
#
# GSX's ground power feeds the aircraft through our own GPU source in the electrical network (systems.cfg GPU_DC 28 V / GPU_AC 115 V),
# so EXT DC / EXT AC AVAIL and ON on the overhead, the EFB and the ELEC pages work exactly as with our EFB GPU - whether or not the sim
# itself offers external power at that stand.  GSX's truck is the model; our own GPU cart stays hidden.
#   L:DO328_GSX_GPU   1 = GSX ground power connected (GPU truck or jetway power), 0 = none.  Read by the systems host (ElecLogic), the
#                     EFB and Exterior.xml (receptacle door); the systems host clears it if the aircraft moves (> 2 kt).
# GSX decides "GPU on / off" with extPowerTest (stock: the sim's EXTERNAL POWER ON) and calls operateGpu to toggle - pointing the test
# at our L:var keeps the two in step whatever the pilot does with the EXT pushbuttons.

GPU_LVAR = "L:DO328_GSX_GPU"

extPowerTest = "(L:DO328_GSX_GPU, bool)"
extPowerAvailTest = "(L:DO328_GSX_GPU, bool) (L:DO328_GSE_GPU, bool) or (A:EXTERNAL POWER AVAILABLE:1, bool) or"


def _do328_set_gpu(value):
    executeCalculatorCode("%d (>L:DO328_GSX_GPU, number)" % (1 if value else 0))


def operateGpu(self):
    # GSX: connect / remove its GPU (after its own automation and state checks) - toggle ours
    current = executeCalculatorCode("(L:DO328_GSX_GPU, number)")
    _do328_set_gpu(0 if current else 1)


def setExtPowerAvail(self):
    # GSX: external power should now be available (GPU or jetway connected)
    _do328_set_gpu(1)


def onVehicleMaterialized(self, vehicleType, exitIndex, handle):
    if vehicleType == "GroundPowerUnit":
        self.do328GpuTruck = True
    if hasattr(self, "_super_onVehicleMaterialized"):
        self._super_onVehicleMaterialized(vehicleType, exitIndex, handle)


def onVehicleDematerialized(self, vehicleType, exitIndex):
    if vehicleType == "GroundPowerUnit":
        self.do328GpuTruck = False
        _do328_set_gpu(0)                      # the GPU truck has gone: no GSX ground power
    if hasattr(self, "_super_onVehicleDematerialized"):
        self._super_onVehicleDematerialized(vehicleType, exitIndex)


def onJetwayDisconnected(self):
    if hasattr(self, "_super_onJetwayDisconnected"):
        self._super_onJetwayDisconnected()
    if not getattr(self, "do328GpuTruck", False):
        _do328_set_gpu(0)                      # jetway power gone and no GPU truck at the aircraft
