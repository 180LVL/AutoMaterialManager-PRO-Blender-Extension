"""Run after `blender --command extension install-file -r user_default -e <zip>`:
checks that the installed extension (not the source folder) works.

    blender -b --factory-startup --python tests/zip_install_check.py
"""

import sys

import addon_utils
import bpy

PKG = "bl_ext.user_default.auto_material_manager_pro"
ok = True


def check(name, cond):
    global ok
    ok &= bool(cond)
    print(("ZIP PASS " if cond else "ZIP FAIL ") + name, flush=True)


try:
    addon_utils.enable(PKG, default_set=True)
    check("extension enabled", PKG in bpy.context.preferences.addons)
    mod = sys.modules.get(PKG)
    # extensions have no bl_info at runtime: read the installed manifest
    import os
    manifest = open(os.path.join(os.path.dirname(mod.__file__), "blender_manifest.toml"), encoding="utf-8").read()
    check("package version 2.3.0", 'version = "2.3.0"' in manifest)
    check("user dir is the extension user folder", "auto_material_manager_pro" in mod.utils.user_dir())
    check("presets available", len(mod.material_presets.PRESETS) >= 550)
    for key in ('GOLD', 'DIAMOND', 'ANIME_CEL', 'NOIR', 'CLAY', 'CARTOON'):
        check(f"create {key}", bpy.ops.amm.create_from_preset(preset=key) == {'FINISHED'})
    cube = bpy.data.objects["Cube"]
    bpy.context.view_layer.objects.active = cube
    cube.select_set(True)
    check("assign", bpy.ops.amm.assign_material(material="Gold", mode='ACTIVE_REPLACE') == {'FINISHED'}
          and cube.active_material.name == "Gold")
    s = bpy.context.scene.amm_props
    s.creator.base_color = (1, 0, 0, 1)
    check("live preview built", mod.material_creator.preview_material() is not None)
    km = [k for km in bpy.context.window_manager.keyconfigs.addon.keymaps for k in km.keymap_items
          if k.idname == "amm.open_manager" and k.type == 'F5']
    check("F5 keymap", bool(km))
    addon_utils.disable(PKG, default_set=True)
    check("disable", PKG not in bpy.context.preferences.addons)
except Exception:
    import traceback
    traceback.print_exc()
    ok = False
print("ZIP RESULT:", "OK" if ok else "FAILED", flush=True)
