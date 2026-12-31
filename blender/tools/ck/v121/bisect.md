# v1.21 - why Build All stopped at 50 % (2026-10-25)

Symptom: DevMode Build All of the v1.20 project sat at 50 % for 53 min (FlightSimulator2024.exe one core busy, "not responding",
HangDetector report 0xC0000194). The textures, Interior / LOD glTFs and XMLs were written; the exterior glTF and manifest.json never were.
It was the first build since Oct 22, so it was also the first one to include the v1.10 / v1.11 exterior (wing flex and de-ice boots,
the first skinned meshes).

Tool: SDK fspackagetool (C:\MSFS 2024 SDK\Tools\bin), started from a detached .bat:
`fspackagetool.exe <project.xml> -nopause -outputdir <project dir> -tempdir <project dir>`.
- The tool appends the project's FolderName and TemporaryOutputDirectory, so pass the project folder itself.
- Kill a stuck run with its gamelaunchhelper.exe as well, or the next start fails at once with 0x87E5002B.
- 0x87E5003A means the sim was still shutting down.
- With -nopause the sim exits when it finishes, but fspackagetool.exe and gamelaunchhelper.exe stay alive. The finished signal is
  manifest.json in the output plus an empty _RPTErrors.xml.

Full project, v1.20 sources: everything was built within about 1 min except the exterior glTF (no exterior after 5 min).

Bisect project C:\dev\msfs\DO328-Jet_bisect (later moved to D:): the aircraft group only, exterior model only.
Variants in D:\do328_work\build\variants.

| exterior variant | result |
|---|---|
| v1.19 export as deployed (8 skins) | hangs (no glTF after 4 min) |
| all skins removed | builds in < 2 min, no RPT errors |
| boots skin removed (7 wing-flex skins kept) | builds |
| boots folded into WFX_Skin (boot_skin_fix.py) | builds, no RPT errors |

Cause: the skin WFX_Skin_Boots (127 joints; meshes tboot_00, wboot_00).
Fix: tools/ck/v121/boot_skin_fix.py. Every boot joint is replaced by its nearest WFX_Skin ancestor. The tail boots end up on WFX_Root
(static) and the wing boots on 23 wing-flex bones.
- Effect: the boots still follow the wing flex, but no longer inflate.
- Its output is byte-identical to the tested variant: .gltf 911ba521, .bin 66a9102f.
- Run it on every new exterior export until the boot rig is changed in the .blend.
