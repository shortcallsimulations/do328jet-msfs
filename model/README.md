# Blender model

`DO328JET_Exterior.blend` is the DO328JET's Blender model (Blender 5.2): exterior, cockpit and cabin, with the boolean cutter collections
(`CUT_*`) and the MSFS exporter properties the export uses.

- Textures load from `../blender/tex/` (relative paths) - open the file from a full checkout of this repository.
- Export with `blender/msfs_export.py` (see the scripts in `blender/` and the per-step tools in `blender/tools/`); the interior chain
  ends with `blender/tools/ck/cb1/column_boot_bend.py`.
- The reference drawings and photo planes the model was built against are not included.
- Exterior textures (fuselage, wings, engines, liveries) are the exported PNGs in
  `msfs/DO328-Jet/PackageSources/SimObjects/Airplanes/Dornier328Jet/texture*`; the Substance Painter projects they came from are not
  included.
