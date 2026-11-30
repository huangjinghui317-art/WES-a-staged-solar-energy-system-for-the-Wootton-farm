# Blender model and screenshot guide

The four editable scenes are original procedural WES assets, licensed under CC BY 4.0; the generating Python is MIT. No purchased asset library or external texture collection is required. Release checks use Blender 5.1.2. Opening a scene in an older version may require material or renderer changes.

## Models

| Scene | Contents | Cameras / scenes |
|---|---|---|
| `WES_A3A_Farm_Scene.blend` | Furnished rural context, detailed roofs, PV cell patterns, electrical cabinets, tanks, heat pump, conduits, procedural vegetation/materials | `01 Site overview`; `02 Array and inverter`; `03 Service yard` |
| `WES_A3A_Detailed_Concept.blend` | Monochrome engineering assembly with accessible named collections | `01 Axonometric`; `02 Front elevation`; `03 Right elevation`; `04 Roof plan` |
| `WES_Roof_Detail.blend` | Roof array and exploded roof-sheet/feet/rail/clamp/module study | `01 Roof and PV Strings`; `02 Mounting Cutaway` |
| `WES_Eight_Time_Scenes.blend` | Eight linked time scenes; matched roof and fisheye survey views | Select the time in the scene menu; choose `Roof overview` or `P2 horizon | 180 deg` |

Press Numpad 0 for the active camera. Use Solid/Material Preview for fast framing and Rendered/F12 for the landscape scene. Camera changes and viewport adjustments can be saved in your own copy. To replace report images, keep the three named farm cameras and use consistent resolution.

The engineering assembly keeps DC, AC, Hydraulic, Signal and Standby routes in separate collections. The dressed farm scene hides those engineering route collections in rendering to keep the architectural view readable. Re-enable them in the Outliner when inspecting technical relationships.

## Coordinates and dimensions

- Units: metres. In the conceptual datum, +Z is up and +Y is north.
- PV array: 2 rows × 6 modules, named A01–A06 and B01–B06; 500 W design rating per module.
- Candidate module envelope: 1.18 × 1.90 m; roof study: 30° pitch.
- Ratings, enclosure locations, roof details, setbacks and service routes are conceptual design parameters, to be adapted to a surveyed site and selected equipment.
- Engineering drawings use the same `geometry.py` vertices as the detailed concept. Landscape objects and procedural dressing are additional illustrative geometry.
- A/B string names are design identifiers; confirm the final electrical string arrangement independently of a screenshot.

## Rebuild the engineering and landscape scenes

From the repository root, with `blender` on PATH:

```bash
blender -b --python blender/scripts/build_blender.py -- blender/WES_A3A_Detailed_Concept.blend
blender -b --python blender/scripts/build_farm_scene.py -- blender/WES_A3A_Farm_Scene.blend

# Check geometry, collections and camera names.
blender -b blender/WES_A3A_Detailed_Concept.blend --python blender/scripts/verify_model.py
blender -b blender/WES_A3A_Farm_Scene.blend --python blender/scripts/verify_farm_scene.py

# Draw black-and-white vector illustrations without running Blender.
python blender/scripts/draw_model.py generated/drawings

# Render the three report views (Cycles CPU; can take several minutes).
blender -b blender/WES_A3A_Farm_Scene.blend --python blender/scripts/render_report_views.py -- generated/renders
```

On macOS, replace `blender` with `/Applications/Blender.app/Contents/MacOS/Blender` if it is not on PATH. The farm builder opens the detailed concept from `blender/`; keep the repository structure intact.

## Rebuild the roof and daylight studies

```bash
blender -b --python blender/scripts/build_roof_detail.py -- blender/WES_Roof_Detail.blend
blender -b blender/WES_Roof_Detail.blend --python blender/scripts/build_daylight_scenes.py -- blender/WES_Eight_Time_Scenes.blend
blender -b blender/WES_Eight_Time_Scenes.blend --python blender/scripts/finalize_daylight.py
python blender/scripts/solar_cases.py
```

The eight cases are 05:30, 06:45, 09:00, 12:00, 15:00, 17:15, 18:30 and 21:00 in local apparent solar time. They use a simplified equinox at 32.32° S with a synthetic horizon. They illustrate geometry, visibility and acquisition planning; they do not provide calibrated irradiance, module temperatures or actual clock-time weather. The CNN uses independent real infrared data, not rendered Blender images.

The source does not embed NLR's SPA code. That reference is provided for readers who need a precise solar-position model; the release's simplified equations are documented in `docs/formulas.md`.

## Output drawings

`draw_model.py` generates `model_iso.pdf`, `model_views.pdf`, `system_elevation.pdf`, `system_plan.pdf` and `dispatch_states.pdf`. Local enlargements and service routes are physical explanatory diagrams. They should remain consistent with the revised geometry when reused.
