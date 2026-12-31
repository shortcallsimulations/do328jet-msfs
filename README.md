# DO328JET for Microsoft Flight Simulator 2024

A freeware, open-source Dornier 328JET for MSFS 2024 by shortcallsimulations.  This repository holds everything: the flyable MSFS
project, the Blender model, the TypeScript instruments and aircraft systems, the cfg generator, the sound generators, the QRH data and
the flight-test tools.  It is a work in progress.

## Fly it

- **Ready-built package:** download the zip from the latest [release](../../releases), unzip it and put the
  `shortcallsimulations-do-328-jet` folder into your MSFS 2024 Community folder.
- **Build it yourself:** in MSFS 2024 Developer Mode open the Project Editor, open `msfs/DO328-Jet/DO328-Jet.xml` and click Build All.

## Layout

| Folder | What it holds | How it runs |
| --- | --- | --- |
| `msfs/DO328-Jet/` | The MSFS 2024 project: `PackageSources` (aircraft cfgs, exported model glTF / bin, textures, liveries, sounds, built instrument bundles), `PackageDefinitions`, `DO328-Jet.xml` | Project Editor > Build All -> `Packages/shortcallsimulations-do-328-jet` |
| `model/` | `DO328JET_Exterior.blend` - the Blender model (exterior, cockpit, cabin) | Blender 5.2.  Textures load from `blender/tex` (relative paths).  Export with `blender/msfs_export.py`. |
| `gauges/` | TypeScript instruments (PFD, MFD, EICAS, RMU, CD-850, chronometers, standby, EFB) and the systems host (electrical, fuel, hydraulic, APU, engines, ice, air, fire, gear, CAS, autopilot), electrical / hydraulic network models, offline test benches (`gauges/test`) | `node gauges/ts/build.mjs` (esbuild).  Needs the msfs-avionics-mirror source checked out to `gauges/ext/msfs-avionics-mirror` (commit 366be50).  Built bundles go to `msfs/DO328-Jet/PackageSources/html_ui/Pages/VCockpit/Instruments/DO328/`. |
| `gauges/aural/` | Sound generators: `make_aural.py` (alert tones, EGPWS / TCAS voice via Piper), `make_env_sounds.py` (engines, APU, wind, ground roll, gear, flaps), `make_stall_sound.py`; `out/` holds the generated WAVs and `sound.xml` | Python 3 + NumPy / SciPy, e.g. `python3 make_env_sounds.py out` then `python3 make_aural.py --xml-only out` |
| `cfg/` | `make_cfg.py` (aircraft, flight model, engines, systems, panel cfg and the model behaviour XML), `positions.json`, the electrical / hydraulic cfg sections, `template/` (the starting cfg set) | `python3 cfg/make_cfg.py cfg/template <out dir> cfg/positions.json` |
| `blender/` | Blender pipeline scripts (build steps, glTF exporter `msfs_export.py`, step runner `_steps.py`), geometry data, cockpit textures (`tex/`), `tools/` (one script set per build step) | Run inside Blender.  The scripts use absolute paths (`SCR` = the repo's `blender` folder) - point them at your checkout. |
| `qrh/` | QRH source text and its parser (generates `gauges/ts/src/efb/qrh/qrhData.ts`) | Python 3 |
| `flighttest/` | Test cards for every build, sim flight-test logs and the drag / thrust / flap-lift fitting | Python 3 + NumPy |
| `tools/` | One-off build and check tools by version | - |
| `fonts/` | D-DIN font family (SIL OFL) | - |

## Notes for developers

- The interior export chain is: export -> `gltf_sanitize` -> unweld -> `blender/tools/ck/cb1/column_boot_bend.py` (skins the control-column
  boots; run it on every interior export).
- `flighttest/` has a test card per build; the newest describe what was changed last.
- Not included: the Substance Painter projects the exterior textures were painted in (the exported textures are in `PackageSources`),
  reference drawings and photos.

## Licence

MIT - see `LICENSE`.  Fonts, the avionics framework, the voice model and the QRH data keep their own licences, and real-world names,
logos and liveries are not covered by it: see `THIRD_PARTY_NOTICES.md`.  Not affiliated with or endorsed by the aircraft's manufacturer
or by Microsoft.
