<div align="center">

# Auto Material Manager PRO

**A complete material workflow for Blender, with 559 ready-to-use procedural materials.**

Library · Creator · Editor · Inspector · PBR Analyzer · Smart Assignment · Batch Tools · Cleanup

**English** | [Türkçe](README.tr.md)

![Blender](https://img.shields.io/badge/Blender-4.2%20%E2%86%92%205.1-orange?logo=blender&logoColor=white)
![Version](https://img.shields.io/badge/version-2.3.0-blue)
![Presets](https://img.shields.io/badge/presets-559-brightgreen)
![License](https://img.shields.io/badge/license-GPL--3.0--or--later-lightgrey)
![Tests](https://img.shields.io/badge/tests-937%20passed-success)

![Auto Material Manager PRO in the 3D Viewport](docs/images/hero_sidebar.png)

</div>

---

## Overview

Auto Material Manager PRO puts everything you do with materials into one panel. Browse and filter
the materials in your project, drop in a ready-made material from a library of **559 presets**,
tweak it with a live preview, check it against PBR rules, assign it to many objects at once and
clean up the file when you are done.

It runs entirely inside Blender. It needs no internet connection, no account, no external
service and no third-party Python packages.

- **Open it anywhere in the 3D Viewport with `F5`.** The shortcut can be changed in the add-on settings.
- It is also in the sidebar: press `N` and open the **Material PRO** tab.

## Screenshots

### Press `F5`: the manager window

![F5 manager: preset library](docs/images/f5_manager_presets.png)

| Dashboard | Creator with live preview |
|---|---|
| ![Dashboard](docs/images/f5_manager_dashboard.png) | ![Creator](docs/images/f5_manager_creator.png) |

| Game Dev & Utility presets | New presets in 2.3 |
|---|---|
| ![Game Dev presets](docs/images/f5_manager_gamedev.png) | ![Preset showcase](docs/images/preset_showcase.png) |

## Installation

1. Download `auto_material_manager_pro-2.3.0.zip` from the **[Releases](../../releases/latest)** page.
2. In Blender, open **Edit → Preferences → Get Extensions** (or **Add-ons**). Click the **⌄** menu
   in the top-right corner and choose **Install from Disk…**.
3. Select the ZIP. The add-on enables itself.
4. In the 3D Viewport, press **`F5`**, or press `N` and open the **Material PRO** tab.

**Requirements:** Blender **4.2 LTS or newer**. It has been tested on 4.2, 4.3, 4.4, 4.5 LTS, 5.0
and 5.1.

## Ready-to-use presets: 559 materials in 13 groups

| Group | Count | Highlights |
|---|---:|---|
| **Metals** | 74 | Gold, chrome, copper and others with measured F0 colours. Brushed, scratched and hammered metals, Damascus, blued steel, heat-tinted titanium, rust, patina. Car paints, diamond tread plate, knurled steel, chipped industrial and military paint, Corten, oxidized copper roof. |
| **Plastic & Rubber** | 36 | ABS, PLA and resin 3D prints, epoxy, polycarbonate, silicone, latex, tire rubber, studded rubber floor, Styrofoam, tinted visor, glow-in-the-dark plastic. |
| **Wood** | 44 | Over 20 wood species, lacquered and burnt wood, bark. **Floorboards:** oak, walnut, ash, rustic pine, barn planks, decking, parquet, laminate, ship deck, crate/pallet. Plywood, OSB, MDF. |
| **Stone & Concrete** | 56 | Marble, granite, slate, terrazzo, concrete, asphalt. **Terrain:** mossy and snowy rock, forest floor, dirt path, gravel, riverbed pebbles, mud, sand dunes, cliff strata, lava rock. **Walls:** brick, stone block, cinder block, paving slabs, roof tiles. |
| **Gemstones** | 46 | Diamond, ruby, sapphire, emerald, opal, labradorite, tiger's eye, pearls and more, each with its real index of refraction. |
| **Glass & Ice** | 27 | Clear, frosted, tinted, stained, reeded, crackle, dirty and wet glass. Headlight lens, glass block, mirror, soap bubble, ice. |
| **Liquids** | 29 | Water, ocean, pool, river and swamp water, milk, honey, coffee, wine, beer, oil, blood, ink, toxic sludge, gasoline. |
| **Fabric & Leather** | 40 | Cotton, denim, velvet, silk, wool knit, tartan, flannel, gingham, woodland, desert, digital and snow camouflage. Leathers: saddle, crocodile, suede, perforated car seat. Faux fur. |
| **Organic & Food** | 46 | Skin tones, zombie skin, reptile and dragon scales, bone, moss, grass, bread, chocolate, cheese, fruit peels, embers. |
| **Ceramic & Paint** | 43 | Porcelain, glazes, terracotta, subway, checkerboard and pool tiles, wall paints, powder coat, hammertone paint, epoxy floor, road markings, hazard stripes. |
| **Light & Sci-Fi** | 43 | Neon in 10 colours, LEDs at real colour temperatures, lava and magma, plasma, holograms, force fields, sci-fi panels, Tron grids, portal energy, warning beacons. |
| **Stylized / NPR** | 60 | Cartoon and anime cel shading (skin, hair, eyes, cloth), film noir, comic halftone, sketch hatching, ink wash, pop art, blueprint, clay and look-dev materials. |
| **Game Dev & Utility** | 15 | Real-scale prototype grids (1 m and 25 cm lines) in 7 colours, UV checker, vertex colour, normal debug, invisible collider, holdout, collision and trigger volumes. |

👉 **The complete list of all 559 presets is in [docs/PRESETS.md](docs/PRESETS.md).**

### How the presets are built

- **100% procedural.** Every preset is built from Blender's own shader nodes. No image textures to
  download or relink, and most presets need no UV unwrap.
- **Physically based values.** Metal colours come from measured reflectance (F0) data. Glass,
  gemstones and liquids use real indices of refraction. Gold, copper and brass use Blender's
  *Specular Tint* edge colour.
- **Surface Finish layer.** Real surfaces are never perfectly uniform. PBR presets get subtle
  roughness breakup, smudges, micro-surface detail and colour variation, with separate profiles for
  metal, plastic, wood, stone, glass, fabric and ceramic. Delete the "Surface Finish" frame to remove it.
- **Box projection.** Bricks, tiles, floorboards and tread plate line up on floors and walls without
  stretching.
- **Layered terrain.** Moss, snow and sand settle on surfaces that face up, like they do in nature.
- **Works in EEVEE and Cycles.** The only exceptions are listed under *Known limitations*.

## Features

| Section | What it does |
|---|---|
| **Dashboard** | Totals for used, unused and favourite materials, libraries, missing textures, linked materials and assets. Quick actions, recent materials, and the material slots of the selected object. |
| **Library** | List or paged thumbnail grid. Search with filters such as `cat:metal`, `tag:floor`, `type:glass`, `fav:yes` or `used:no`; filter by source, category or shader type; sort. Scans material libraries on disk in the background, then appends or links the materials you pick. Lets you build your own material collections. |
| **Creator → Presets** | 559 presets in 13 groups, with search. ⭐ marks a favourite. **Favorite Presets** and **Recently Used** are kept across projects. The pencil button loads a preset into the Custom tab. |
| **Creator → Custom** | Build a PBR material with a **live preview** that redraws on every change. The preview shape (sphere, cube, shader ball, cloth, plane, liquid) and the lighting (studio or the scene's World) can be changed. |
| **Creator → Textures** | **Imports a PBR texture set from a folder.** Maps are recognised by file name (Poly Haven, ambientCG, Quixel and most packs): albedo, roughness/gloss, metallic, normal (OpenGL or DirectX), height, AO, packed ARM/ORM, opacity, emission. |
| **Creator → My Presets** | Save your own presets and use them in every project. Duplicate, rename, export and import them. |
| **Editor** | Edit Principled values directly. **Compare** shows the differences between two materials. **Wear & Grime** adds edge wear and dirt in cavities, and can be removed again. **Variations** makes N colour and roughness variants from a seed. **Bake** bakes to Base Color, Roughness, Metallic, Normal and Emission PNGs for Unity, Unreal or Godot. |
| **Inspector** | Shader node and texture inspector: path, resolution, colour space, packed state, linked socket. Relinks missing textures. |
| **PBR Analyzer** | Error, warning and info report with explanations. One-click fixes ask for confirmation and can be undone with Ctrl+Z. |
| **Assignment** | Six assignment modes, assignment to selected faces, copy to selected objects, slot transfer. Existing slots and link modes are kept. |
| **Batch Tools** | Assign, replace, rename, duplicate, categorise, pack or analyse many materials at once. Shows a preview first and a report after. |
| **Cleanup** | Finds unused, empty and broken materials, missing textures and duplicates. Merges identical copies and fixes `.001` names. Materials in use are never deleted. |
| **Settings** | All preferences, the `F5` shortcut, cache and history. |

Personal settings, user presets and global favourites are saved in Blender's user extension data
folder, never inside the add-on folder. The **Open Data Folder** button in Settings opens it.

## Tests

The add-on is covered by automated tests that run inside real Blender builds:

| Test | What it covers |
|---|---|
| `tests/run_tests.py` | 937 background tests. Every one of the 559 presets is built and its node links are checked. All 78 operators are run. Also covers the live preview, texture-set import, wear & grime, variations, a real Cycles bake, and undo. |
| `tests/ui_full.py` | Opens Blender with a real window. Draws every panel and tab, presses the real `F5`, `Enter` and `Esc` keys, and drives dialogs and file browsers. 193 checks. |
| `tests/zip_install_check.py` | Installs the built ZIP as an extension and checks that it works. |
| `tests/run_matrix.py` | Runs all of the above on several Blender versions and writes `tests/TEST_REPORT.md`. |

Last results, from [tests/TEST_REPORT.md](tests/TEST_REPORT.md):

| Blender | Background | GUI (real window) | ZIP install | Python errors |
|---|---|---|---|---|
| 4.2 LTS | 937 / 937 | 193 / 193 | ✅ | 0 |
| 4.3 | 937 / 937 | 193 / 193 | ✅ | 0 |
| 4.4 | 937 / 937 | 193 / 193 | ✅ | 0 |
| 4.5 LTS | 937 / 937 | 193 / 193 | ✅ | 0 |
| 5.0 | 937 / 937 | 193 / 193 | ✅ | 0 |
| 5.1 | 937 / 937 | 193 / 193 | ✅ | 0 |

Run the tests yourself. Set `BLENDER_USER_RESOURCES` to an empty folder first, so your own Blender
settings are not touched:

```bash
blender -b --factory-startup --python tests/run_tests.py -- <repo folder> <work folder>
```

## Building the ZIP

```bash
blender --factory-startup --command extension validate auto_material_manager_pro
blender --factory-startup --command extension build --source-dir auto_material_manager_pro --output-dir dist
```

## Known limitations

- Toon, anime, noir, halftone and hatching presets use *Shader to RGB*, which only works in **EEVEE**.
- Edge wear only shows in **Cycles**, because it uses the Bevel node. Grime works in both engines.
- Patterns use object coordinates. Floorboards run along the object's X axis; rotate the object to
  turn them. The prototype grid is in real metres, so apply the scale (`Ctrl+A → Scale`) after
  resizing an object.
- *Vertex Color* renders black if the mesh has no colour attribute. *Holdout* and *Invisible* are
  meant to look empty.
- Baking always uses Cycles. A relative output folder (`//textures/`) needs a saved .blend file.

## License

[GPL-3.0-or-later](LICENSE), like all Blender add-ons.
