# Third-party material

Everything in this repository that is the DO328JET's own work (code, data, model, textures, generated sounds, documents) is under the
MIT License in `LICENSE`.  The parts below come from others and keep their own licences or rights.

- **D-DIN** font family (`fonts/`, and copies in the instrument folders under `msfs/`) - (c) 2017 Datto Inc., SIL Open Font License 1.1
  (`fonts/COPYING.txt`, `fonts/OFL-1.1.txt`; also `gauges/ts/src/html/fonts/OFL-D-DIN.txt`).
- **Inter** typeface, subset and renamed `D328-*.ttf` (`gauges/ts/src/html/fonts/`, EFB fonts under `msfs/`) - (c) The Inter Project
  Authors, SIL Open Font License 1.1 (`gauges/ts/src/html/fonts/OFL.txt`).
- **msfs-avionics-mirror** (the MSFS avionics framework) - MIT License.  Its source is not in this repository (it is checked out
  separately to `gauges/ext/msfs-avionics-mirror`), but it is compiled into the instrument bundles in
  `msfs/DO328-Jet/PackageSources/html_ui/Pages/VCockpit/Instruments/DO328/`.
- **Piper** text-to-speech (MIT License, (c) Michael Hansen) and its `en-us-libritts-high` voice model, trained on the LibriTTS corpus
  (CC BY 4.0) - used to generate the EGPWS / TCAS voice callouts in `gauges/aural/out` and the package `sound` folder; details in
  `gauges/aural/AURAL_CREDITS.txt`.
- **QRH data** (`qrh/src`, compiled into `gauges/ts/src/efb/qrh/qrhData.ts` and the EFB bundle) - from an openly published QRH of another
  open-source project; its source and terms: TODO (to be added).
- **MSFS SDK** - `cfg/template/` began as the MSFS 2024 SDK DevMode aircraft template; the package uses Microsoft / Asobo sim effects,
  materials and the SDK file formats by name.  The MSFS SDK and the simulator are Microsoft's and are not part of this repository.

Real-world names, trademarks, logos and airline liveries (for example the DELTA and MEMPHIS liveries under
`msfs/DO328-Jet/PackageSources/SimObjects/Airplanes/Dornier328Jet/`) belong to their owners and are not licensed by `LICENSE`.  Dornier and
328JET are names of their respective owners, used here only to describe the aircraft that is simulated.  This project is not affiliated
with or endorsed by the aircraft's manufacturer or type certificate holder, any airline, or Microsoft.
