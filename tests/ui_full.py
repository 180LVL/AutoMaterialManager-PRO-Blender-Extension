"""Full GUI test: opens Blender with a real window and
  * draws every section of the N-panel and of the F5 manager (screenshots),
  * checks the live preview of the Material Creator,
  * presses the real F5 key (and checks it does nothing outside the 3D View),
  * runs EVERY add-on operator the way a button click does (INVOKE_DEFAULT),
    confirming dialogs with Enter, cancelling with Esc and driving the file
    browser for import / export / relink,
  * tests undo / redo.

    set BLENDER_USER_RESOURCES=<temp folder>
    blender --factory-startup --enable-event-simulate --python tests/ui_full.py -- <addon parent dir> <out dir>
"""

import json
import os
import shutil
import sys
import traceback

import addon_utils
import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC_PARENT = os.path.abspath(ARGS[0])
OUT = os.path.abspath(ARGS[1])
SHOTS = os.path.join(OUT, "shots")
FILES = os.path.join(OUT, "files")
MODULE = "auto_material_manager_pro"
for d in (SHOTS, FILES):
    os.makedirs(d, exist_ok=True)

CHECKS = []
CALLED = {}


def log(msg):
    print("[UI] " + msg, flush=True)


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond), str(detail)))
    log(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


def amm():
    return sys.modules[MODULE]


# ---------------------------------------------------------------------------
# Window helpers
# ---------------------------------------------------------------------------

def main_window():
    return bpy.context.window_manager.windows[0]


def view3d():
    win = main_window()
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            region = next(r for r in area.regions if r.type == 'WINDOW')
            return win, area, region
    return win, None, None


def area_of(type_):
    win = main_window()
    for area in win.screen.areas:
        if area.type == type_:
            return area
    return None


def ctx():
    win, area, region = view3d()
    return bpy.context.temp_override(window=win, area=area, region=region)


def shot(name):
    with bpy.context.temp_override(window=main_window()):
        bpy.ops.screen.screenshot(filepath=os.path.join(SHOTS, name + ".png"))


MOUSE = {}


def mouse_to(win, x, y):
    MOUSE[win.as_pointer()] = (int(x), int(y))
    win.event_simulate(type='MOUSEMOVE', value='NOTHING', x=int(x), y=int(y))


def mouse_to_viewport():
    win, area, region = view3d()
    mouse_to(win, region.x + region.width * 0.4, region.y + region.height * 0.55)


def key(win, type_, **mods):
    # simulated key events are located at the given x/y (default 0,0): use the mouse position
    x, y = MOUSE.get(win.as_pointer(), (win.width // 2, win.height // 2))
    win.event_simulate(type=type_, value='PRESS', x=x, y=y, **mods)
    win.event_simulate(type=type_, value='RELEASE', x=x, y=y, **mods)


def settings():
    return bpy.context.scene.amm_props


def mats():
    return set(bpy.data.materials.keys())


# ---------------------------------------------------------------------------
# Operator tracking (re-register with wrappers that count execute / invoke)
# ---------------------------------------------------------------------------

def _wrap(attr, orig, idname):
    if attr == "execute":
        def wrapper(self, context):
            CALLED.setdefault(idname, set()).add("execute")
            return orig(self, context)
    else:
        def wrapper(self, context, event):
            CALLED.setdefault(idname, set()).add("invoke")
            return orig(self, context, event)
    return wrapper


def operator_classes():
    found = {}
    for name, module in list(sys.modules.items()):
        if not name.startswith(MODULE + ".") or module is None:
            continue
        for obj in vars(module).values():
            if isinstance(obj, type) and issubclass(obj, bpy.types.Operator) and \
                    getattr(obj, "bl_idname", "").startswith("amm."):
                found[obj.bl_idname] = obj
    return found


def track_operators():
    for idname, cls in operator_classes().items():
        bpy.utils.unregister_class(cls)
        for attr in ("execute", "invoke"):
            orig = getattr(cls, attr, None)
            if orig is not None:
                setattr(cls, attr, _wrap(attr, orig, idname))
        bpy.utils.register_class(cls)


def invoke(opname, **kw):
    """Same call a button makes: INVOKE_DEFAULT in the 3D View context, undo pushed."""
    try:
        with ctx():
            res = getattr(bpy.ops.amm, opname)('INVOKE_DEFAULT', True, **kw)
        return res
    except Exception as exc:  # RuntimeError for poll failures / ERROR reports
        text = str(exc).strip().splitlines()[-1] if str(exc).strip() else repr(exc)
        log(f"    amm.{opname} -> {text}")
        return f"EXC: {text}"


def dialog(opname, answer='RET', shot_name=None, **kw):
    """Open a dialog operator, then press Enter (confirm) or Esc (cancel)."""
    mouse_to_viewport()
    before = mats()
    res = invoke(opname, **kw)
    if res == {'RUNNING_MODAL'}:
        yield 0.6
        if shot_name:
            shot(shot_name)
        key(main_window(), answer)
        yield 0.6
    else:
        yield 0.2
    gone, new = sorted(before - mats()), sorted(mats() - before)
    if gone or new:
        log(f"    {opname} [{answer}]: removed {gone[:12]} added {new[:12]}")
    return res


def browse(opname, answer='RET', shot_name=None, **kw):
    """Operators with a file browser: a new window opens, Enter runs it, Esc cancels."""
    before = len(bpy.context.window_manager.windows)
    mouse_to_viewport()
    res = invoke(opname, **kw)
    yield 1.2
    windows = list(bpy.context.window_manager.windows)
    if len(windows) <= before:
        check(f"{opname}: file browser opened", False, res)
        return res
    fwin = windows[-1]
    check(f"{opname}: file browser opened", True)
    # keep every file inside the test folder (a save dialog otherwise starts in Documents)
    farea = next((a for a in fwin.screen.areas if a.type == 'FILE_BROWSER'), None)
    params = farea.spaces.active.params if farea else None
    if params is not None:
        target_dir = kw.get("directory") or (os.path.dirname(kw["filepath"]) if kw.get("filepath") else FILES)
        params.directory = target_dir.encode() if isinstance(params.directory, bytes) else target_dir
        check(f"{opname}: browser points to the test folder", os.path.normcase(os.path.normpath(
            params.directory.decode() if isinstance(params.directory, bytes) else params.directory)) ==
            os.path.normcase(os.path.normpath(target_dir)))
    if shot_name:
        with bpy.context.temp_override(window=fwin):
            bpy.ops.screen.screenshot(filepath=os.path.join(SHOTS, shot_name + ".png"))
    mouse_to(fwin, fwin.width * 0.5, fwin.height * 0.5)
    key(fwin, answer)
    yield 1.2
    if len(bpy.context.window_manager.windows) > before:
        # Keyboard did not reach the browser: press its Accept/Cancel button through its operator,
        # exactly what clicking the button does.
        area = next((a for a in fwin.screen.areas if a.type == 'FILE_BROWSER'), None)
        region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
        with bpy.context.temp_override(window=fwin, area=area, region=region):
            if answer == 'RET':
                bpy.ops.file.execute()
            else:
                bpy.ops.file.cancel()
        log(f"    {opname}: browser closed through its button operator")
        yield 1.0
    check(f"{opname}: file browser closed", len(bpy.context.window_manager.windows) == before)
    return res


# ---------------------------------------------------------------------------
# Scenario
# ---------------------------------------------------------------------------

STATES = [
    ("01_dashboard", {"section": 'DASHBOARD'}, False),
    ("02_library", {"section": 'LIBRARY', "library_tab": 'PROJECT', "show_filters": True}, False),
    ("03_library_grid", {"view_mode": 'GRID', "show_filters": False}, False),
    ("04_library_external", {"view_mode": 'LIST', "library_tab": 'EXTERNAL'}, False),
    ("05_library_collections", {"library_tab": 'COLLECTIONS'}, False),
    ("06_creator", {"section": 'CREATOR', "creator.creator_tab": 'PRESETS'}, False),
    ("06b_creator_gems", {"creator.preset_group": 'GEMS'}, False),
    ("06c_creator_stylized", {"creator.preset_group": 'STYLIZED'}, False),
    ("06d_creator_search_anime", {"creator.preset_search": "anime"}, False),
    ("06e_creator_custom_preview", {"creator.preset_search": "", "creator.creator_tab": 'CUSTOM'}, False),
    ("06f_creator_my_presets", {"creator.creator_tab": 'USER'}, False),
    ("06g_creator_textures", {"creator.creator_tab": 'TEXTURES'}, False),
    ("06h_creator_favorites", {"creator.creator_tab": 'PRESETS', "creator.preset_group": 'FAVORITES'}, False),
    ("06i_creator_recent", {"creator.preset_group": 'RECENT'}, False),
    ("06j_creator_preview_cube", {"creator.creator_tab": 'CUSTOM', "creator.preview_shape": 'CUBE'}, False),
    ("07_editor", {"section": 'EDITOR', "editor_tab": 'EDIT'}, False),
    ("08_editor_compare", {"editor_tab": 'COMPARE', "compare_a": "Gold", "compare_b": "Wood"}, False),
    ("08b_editor_wear", {"editor_tab": 'WEAR'}, False),
    ("08c_editor_variations", {"editor_tab": 'VARIATIONS'}, False),
    ("08d_editor_bake", {"editor_tab": 'BAKE'}, False),
    ("09_inspector", {"section": 'INSPECTOR', "inspector_tab": 'OVERVIEW'}, False),
    ("10_inspector_nodes", {"inspector_tab": 'NODES'}, False),
    ("11_inspector_textures", {"inspector_tab": 'TEXTURES'}, False),
    ("12_pbr", {"section": 'PBR'}, False),
    ("13_assign", {"section": 'ASSIGN'}, False),
    ("14_batch", {"section": 'BATCH'}, False),
    ("15_cleanup", {"section": 'CLEANUP'}, False),
    ("16_settings", {"section": 'SETTINGS'}, False),
    ("17_popup_library", {"section": 'LIBRARY', "library_tab": 'PROJECT'}, True),
    ("18_popup_dashboard", {"section": 'DASHBOARD'}, True),
    ("19_popup_creator", {"section": 'CREATOR', "creator.creator_tab": 'PRESETS',
                          "creator.preset_group": 'STYLIZED'}, True),
    ("19b_popup_creator_custom", {"creator.creator_tab": 'CUSTOM'}, True),
    ("20_popup_editor_compare", {"section": 'EDITOR'}, True),
    ("21_popup_pbr", {"section": 'PBR'}, True),
    ("22_popup_cleanup", {"section": 'CLEANUP'}, True),
]


def set_values(values):
    s = settings()
    for k, v in values.items():
        target = s
        if k.startswith("creator."):
            target, k = s.creator, k.split(".", 1)[1]
        setattr(target, k, v)


def setup():
    bpy.context.preferences.filepaths.temporary_directory = OUT  # keep quit.blend out of the system temp
    scripts = bpy.utils.user_resource('SCRIPTS', path="addons", create=True)
    dst = os.path.join(scripts, MODULE)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(SRC_PARENT, MODULE), dst, ignore=shutil.ignore_patterns("__pycache__"))
    if scripts not in sys.path:
        sys.path.append(scripts)
    addon_utils.modules_refresh()
    addon_utils.enable(MODULE, default_set=True)
    m = amm()
    track_operators()
    # never open the real file explorer from a test
    m.preferences.open_folder = lambda path: CALLED.setdefault("open_folder", set()).add(path)
    for key_ in ('GOLD', 'WOOD', 'GLASS', 'MARBLE', 'EMISSION'):
        bpy.ops.amm.create_from_preset(preset=key_)
    win, area, region = view3d()
    cube = bpy.data.objects.get("Cube")
    bpy.ops.mesh.primitive_uv_sphere_add(location=(3, 0, 0))
    sphere = bpy.context.active_object
    sphere.name = "Sphere"
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    cube.select_set(True)
    bpy.context.view_layer.objects.active = cube
    png = os.path.join(FILES, "albedo_test.png")
    img = bpy.data.images.new("albedo_test", 8, 8)
    img.filepath_raw, img.file_format = png, 'PNG'
    img.save()
    bpy.data.images.remove(img)
    c = settings().creator
    c.name, c.base_color_map = "Textured", png
    bpy.ops.amm.create_custom()
    c.base_color_map = ""
    tex = bpy.data.materials["Textured"]
    tex.use_fake_user = True  # also checks that cleanup protects fake-user materials
    node = tex.node_tree.nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(png, check_existing=False)
    node.image.name = "lost_roughness"
    node.image.filepath = os.path.join(FILES, "does_not_exist.png")
    tex.node_tree.links.new(node.outputs[0], m.utils.find_principled(tex)[0].inputs["Roughness"])
    m.core.CACHE.invalidate()
    bpy.ops.amm.collection_add(name="Interior")
    bpy.ops.amm.collection_add_material(material="Gold")
    m.core.set_active_material(bpy.context, tex)
    area.spaces.active.show_region_ui = True
    # Test-only: Python cannot switch the sidebar tab, so the panels are moved
    # into the default "Item" tab to make Blender draw them.
    names = ("AMM_PT_Main", "AMM_PT_Details", "AMM_PT_Actions", "AMM_PT_History")
    for name in reversed(names):
        bpy.utils.unregister_class(getattr(m.ui, name))
    for name in names:
        cls = getattr(m.ui, name)
        cls.bl_category = "Item"
        cls.bl_order = -10
        bpy.utils.register_class(cls)
    key(win, 'ESC')  # close the splash screen
    area.tag_redraw()


def scenario():
    setup()
    yield 1.5
    m = amm()
    utils = m.utils
    s = settings()
    win = main_window()
    rt = bpy.context.window_manager.amm_runtime

    # 1. Every section, panel + F5 window --------------------------------------
    for name, values, popup in STATES:
        set_values(values)
        sec = values.get("section")
        if sec == 'PBR':
            bpy.ops.amm.pbr_analyze(material="Textured")
        elif sec == 'CLEANUP':
            bpy.ops.amm.cleanup_scan()
        elif sec == 'BATCH':
            bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='ANALYZE')
        if popup:
            mouse_to_viewport()
            with ctx():
                bpy.ops.amm.open_manager('INVOKE_DEFAULT')
        view3d()[1].tag_redraw()
        yield 1.0
        shot(name)
        if popup:
            key(win, 'ESC')
            yield 0.5

    # 2. Live preview of the creator ---------------------------------------------
    set_values({"section": 'CREATOR', "creator.creator_tab": 'CUSTOM'})
    c = s.creator

    def rendered_color():
        """Average colour of the preview image Blender rendered for the material."""
        prev_mat = m.material_creator.preview_material()
        pv = prev_mat.preview if prev_mat else None
        if pv is None or not pv.image_size[0]:
            return None
        px = list(pv.image_pixels_float)
        r = g = b = n = 0.0
        for i in range(0, len(px), 4 * 7):
            if px[i + 3] > 0.5:
                r, g, b, n = r + px[i], g + px[i + 1], b + px[i + 2], n + 1
        return (r / n, g / n, b / n) if n else None

    tests = (("30_preview_red", dict(base_color=(0.9, 0.05, 0.05, 1), metallic=0.0, roughness=0.5),
              lambda col: col[0] > col[1] * 2 and col[0] > col[2] * 2),
             ("31_preview_blue_metal", dict(base_color=(0.1, 0.3, 1.0, 1), metallic=1.0, roughness=0.15),
              lambda col: col[2] > col[0] * 1.5),
             ("32_preview_green", dict(base_color=(0.05, 0.8, 0.1, 1), metallic=0.0, roughness=0.4),
              lambda col: col[1] > col[0] * 1.5 and col[1] > col[2] * 1.5),
             ("33_preview_emission", dict(base_color=(0.05, 0.05, 0.05, 1), emission_color=(1, 0.5, 0, 1),
                                          emission_strength=5.0),
              lambda col: col[0] > 0.8 and col[0] > col[2] * 1.2))  # bright, tone-mapped orange
    for name, changes, color_ok in tests:
        for k, v in changes.items():
            setattr(c, k, v)
        view3d()[1].tag_redraw()
        col = None
        for _ in range(16):  # the preview renders in the background: wait until it shows the change
            yield 0.5
            col = rendered_color()
            if col is not None and color_ok(col):
                break
        shot(name)
        check(f"rendered preview shows the change ({name})", col is not None and color_ok(col), col)
        prev = m.material_creator.preview_material()
        p = utils.find_principled(prev)[0] if prev else None
        ok = p is not None and all(
            (tuple(round(x, 3) for x in utils.find_socket(p, k).default_value) == tuple(round(x, 3) for x in v))
            if isinstance(v, tuple) else abs(utils.find_socket(p, k).default_value - v) < 1e-4
            for k, v in changes.items())
        check(f"live preview follows changes ({name})", ok)
    check("preview material hidden from library list",
          not any(m.core.ref_display(r) == m.material_creator.PREVIEW_NAME for r in m.core.filtered_refs(s)))
    invoke("creator_reset")
    yield 0.3

    # 3. Real F5 key ------------------------------------------------------------
    for sec in ('DASHBOARD', 'CREATOR'):
        s.section = sec
        CALLED.pop("amm.open_manager", None)
        mouse_to_viewport()
        yield 0.3
        key(win, 'F5')
        yield 1.5
        shot(f"34_f5_{sec.lower()}")
        check(f"F5 over 3D View opens the manager ({sec})",
              "invoke" in CALLED.get("amm.open_manager", set()), CALLED.get("amm.open_manager"))
        key(win, 'ESC')
        yield 0.6
    props = area_of('PROPERTIES')
    if props is not None:
        CALLED.pop("amm.open_manager", None)
        mouse_to(win, props.x + props.width * 0.5, props.y + props.height * 0.5)
        yield 0.3
        key(win, 'F5')
        yield 1.0
        check("F5 outside the 3D View does nothing", "amm.open_manager" not in CALLED)
        key(win, 'ESC')
        yield 0.4
    CALLED.pop("amm.open_manager", None)
    mouse_to_viewport()
    with ctx():
        bpy.ops.amm.open_manager('INVOKE_DEFAULT')
    yield 0.8
    key(win, 'RET')  # the "Close" button
    yield 0.6
    check("manager Close button (Enter) runs execute", "execute" in CALLED.get("amm.open_manager", set()))
    s.section = 'LIBRARY'

    # 4. Every operator the way buttons call them --------------------------------
    def ok(res):
        return res in ({'FINISHED'}, {'RUNNING_MODAL'}, {'CANCELLED'}, {'PASS_THROUGH'}) or res == {'INTERFACE'}

    def simple(opname, expect=None, **kw):
        res = invoke(opname, **kw)
        check(f"button amm.{opname} {kw if kw else ''}".strip(), (res == expect) if expect else ok(res), res)
        return res

    # Creator
    simple("set_section", {'FINISHED'}, section='CREATOR')
    simple("creator_preview_refresh", {'FINISHED'})
    s.creator.creator_tab = 'PRESETS'
    simple("creator_from_preset", {'FINISHED'}, preset='SAPPHIRE')
    check("creator got preset values", abs(s.creator.ior - 1.77) < 1e-4)
    check("pencil button opens the Custom tab", s.creator.creator_tab == 'CUSTOM')
    simple("creator_reset", {'FINISHED'})
    simple("select_material", {'FINISHED'}, material="Gold")
    simple("creator_from_material", {'FINISHED'})
    s.creator.name = "GUI Custom"
    before = mats()
    simple("create_custom", {'FINISHED'})
    check("Create Material made a material", "GUI Custom" in mats() - before)
    for key_ in ('RUBY', 'ANIME_CEL', 'NOIR', 'CLAY', 'COMIC_HALFTONE', 'HOLOGRAM'):
        before = mats()
        simple("create_from_preset", {'FINISHED'}, preset=key_)
        check(f"preset button {key_} created a material", len(mats() - before) == 1)
    yield 0.3
    s.creator.name = "GUI Preset"  # the dialog pre-fills the creator name
    res = yield from dialog("preset_save", 'RET', "40_dialog_preset_save")
    check("Save Preset dialog -> Enter saves", "GUI Preset" in m.material_creator.user_preset_names()
          or "GUI_Preset" in m.material_creator.user_preset_names(), m.material_creator.user_preset_names())
    s.creator.user_preset = m.material_creator.user_preset_names()[0]
    simple("preset_load", {'FINISHED'})
    simple("preset_duplicate", {'FINISHED'})
    n_presets = len(m.material_creator.user_preset_names())
    CALLED.pop("amm.preset_rename", None)
    res = yield from dialog("preset_rename", 'RET', "41_dialog_preset_rename")
    check("Rename Preset dialog opens with the current name and Enter runs it",
          CALLED.get("amm.preset_rename") == {"invoke", "execute"} and
          len(m.material_creator.user_preset_names()) == n_presets, CALLED.get("amm.preset_rename"))
    current = m.material_creator.current_user_preset(s.creator)
    exp = os.path.join(FILES, current + ".json")
    yield from browse("preset_export", 'RET', "42_browser_preset_export")
    check("Export Preset writes the file", os.path.isfile(exp), exp)
    yield from browse("preset_import", 'RET', None, filepath=exp)
    check("Import Preset adds a preset", len(m.material_creator.user_preset_names()) == n_presets + 1,
          m.material_creator.user_preset_names())
    n_presets = len(m.material_creator.user_preset_names())
    yield from dialog("preset_delete", 'ESC', "43_confirm_preset_delete")
    check("Delete Preset -> Esc keeps it", len(m.material_creator.user_preset_names()) == n_presets)
    yield from dialog("preset_delete", 'RET')
    check("Delete Preset -> Enter deletes", len(m.material_creator.user_preset_names()) == n_presets - 1)

    # Library
    simple("set_section", {'FINISHED'}, section='LIBRARY', library_tab='PROJECT')
    simple("refresh", {'FINISHED'})
    simple("grid_page", {'FINISHED'}, delta=1)
    simple("grid_page", {'FINISHED'}, delta=-1)
    simple("toggle_favorite", {'FINISHED'}, material="Gold")
    check("favorite button toggles", bpy.data.materials["Gold"].amm.is_favorite)
    before = mats()
    simple("duplicate_material", {'FINISHED'}, material="Gold")
    dup = sorted(mats() - before)
    check("Duplicate button", len(dup) == 1, dup)
    if dup:
        yield from dialog("delete_material", 'ESC', "44_dialog_delete", material=dup[0])
        check("Delete -> Esc keeps the material", dup[0] in bpy.data.materials)
        yield from dialog("delete_material", 'RET', None, material=dup[0])
        check("Delete -> Enter deletes the material", dup[0] not in bpy.data.materials)
    simple("mark_asset", {'FINISHED'}, material="Gold")
    check("Mark as Asset", bpy.data.materials["Gold"].asset_data is not None)
    simple("mark_asset", {'FINISHED'}, material="Gold", clear=True)
    check("Clear Asset", bpy.data.materials["Gold"].asset_data is None)

    # Export -> import round trip through the real file browser
    export_path = os.path.join(FILES, "gui_export.blend")
    yield from browse("export_materials", 'RET', "45_browser_export", filepath=export_path, scope='ALL')
    check("Export Materials wrote a .blend", os.path.isfile(export_path))
    check("Export keeps the fake user of exported materials", bpy.data.materials["Textured"].use_fake_user)
    if os.path.isfile(export_path):
        with bpy.data.libraries.load(export_path) as (src, _dst):
            exported = list(src.materials)
        check("export contains Wood and Gold", {"Wood", "Gold"} <= set(exported), exported)
    before = mats()
    yield from browse("import_material", 'RET', "46_browser_import", filepath=export_path,
                      name_filter="Wood", conflict='RENAME')
    new = mats() - before
    check("Import Material (rename on conflict) imported Wood", any(n.startswith("Wood") for n in new), new)
    before = mats()
    yield from browse("import_material", 'RET', None, filepath=export_path, name_filter="Wood",
                      conflict='SKIP')
    check("Import Material (skip on conflict) adds nothing", mats() == before)
    yield from browse("import_material", 'ESC', None, filepath=export_path)
    check("Import cancelled with Esc adds nothing", mats() == before)

    # Library folders, save to library, scanning
    libdir = os.path.join(FILES, "lib")
    os.makedirs(libdir, exist_ok=True)
    shutil.copy(export_path, os.path.join(libdir, "pack.blend"))
    prefs = utils.get_prefs()
    n_libs = len(prefs.libraries)
    yield from browse("library_path_add", 'RET', "47_browser_library_folder", directory=libdir + os.sep)
    check("Add Library Folder", len(prefs.libraries) == n_libs + 1)
    lib_id = next((sid for sid, _l, p in m.material_library.library_sources(bpy.context)
                   if os.path.normcase(os.path.normpath(p)) == os.path.normcase(os.path.normpath(libdir))), None)
    res = yield from dialog("save_to_library", 'RET', "48_dialog_save_to_library", material="Gold",
                            library=lib_id or "")
    check("Save to Library -> Enter writes Gold.blend", os.path.isfile(os.path.join(libdir, "Gold.blend")))
    s.library_tab = 'EXTERNAL'
    rt.lib_source = lib_id or rt.lib_source
    simple("library_scan", {'FINISHED'})
    for _ in range(20):
        if not rt.lib_scanning:
            break
        yield 0.3
    check("library scan found files", len(rt.lib_files) >= 2, len(rt.lib_files))
    simple("library_stop_scan", {'FINISHED'})
    pack_idx = next((i for i, f in enumerate(rt.lib_files) if f.name.startswith("pack")), -1)
    if pack_idx >= 0:
        rt.lib_file_index = pack_idx
    yield 0.5
    simple("library_select", {'FINISHED'}, action='NONE')
    simple("library_select", {'FINISHED'}, action='ALL')
    check("library lists materials of the file", len(rt.lib_items) > 0, len(rt.lib_items))
    before = mats()
    simple("library_import_selected", {'FINISHED'}, conflict='RENAME')
    check("Import Selected from library", len(mats() - before) > 0)
    view3d()[1].tag_redraw()
    yield 0.8
    shot("49_library_external_scanned")
    prefs.library_index = len(prefs.libraries) - 1
    simple("library_path_remove", {'FINISHED'})
    check("Remove Library Folder", len(prefs.libraries) == n_libs)
    simple("library_add_asset_libraries", {'FINISHED'})
    s.library_tab = 'PROJECT'

    # Collections
    n_coll = len(s.collections)
    yield from dialog("collection_add", 'RET', "50_dialog_collection_add", name="GUI Collection")
    check("New Collection dialog", len(s.collections) == n_coll + 1)
    CALLED.pop("amm.collection_rename", None)
    yield from dialog("collection_rename", 'RET', None)
    check("Rename Collection dialog opens and Enter runs it",
          CALLED.get("amm.collection_rename") == {"invoke", "execute"}, CALLED.get("amm.collection_rename"))
    simple("collection_add_material", {'FINISHED'}, material="Gold")
    simple("collection_remove_material", {'FINISHED'}, material="Gold")
    simple("collection_purge", {'FINISHED'})
    yield from dialog("collection_remove", 'RET', None)
    check("Remove Collection confirm", len(s.collections) == n_coll)

    # Assignment (Cube active, Sphere selected too)
    cube, sphere = bpy.data.objects["Cube"], bpy.data.objects["Sphere"]
    for o in bpy.context.view_layer.objects:
        o.select_set(o in (cube, sphere))
    bpy.context.view_layer.objects.active = cube
    s.section = 'ASSIGN'
    for mode in ('SELECTED_REPLACE', 'SELECTED_ASSIGN', 'ACTIVE_NEW_SLOT'):
        simple("assign_material", {'FINISHED'}, material="Gold", mode=mode)
    check("Assign puts Gold on the Sphere", any(sl.material and sl.material.name == "Gold"
                                                for sl in sphere.material_slots))
    simple("copy_from_active", {'FINISHED'})
    simple("copy_to_selected", {'FINISHED'})
    simple("clipboard_copy", {'FINISHED'}, what='MATERIAL')
    simple("clipboard_paste", {'FINISHED'})
    simple("clipboard_copy", {'FINISHED'}, what='SLOTS')
    simple("clipboard_paste_slots", {'FINISHED'})
    simple("transfer_slots", {'FINISHED'})
    check("Transfer Slots matches slot count", len(sphere.material_slots) >= len(cube.material_slots))
    simple("select_users", {'FINISHED'}, material="Gold")
    for o in bpy.context.view_layer.objects:
        o.select_set(o in (cube, sphere))
    bpy.context.view_layer.objects.active = cube

    # Inspector
    s.section = 'INSPECTOR'
    simple("select_material", {'FINISHED'}, material="Textured")
    simple("pack_image", {'FINISHED'}, image="albedo_test.png" if "albedo_test.png" in bpy.data.images
           else next(i.name for i in bpy.data.images if i.name.startswith("albedo")))
    yield from browse("relink_image", 'RET', "51_browser_relink", image="lost_roughness",
                      filepath=os.path.join(FILES, "albedo_test.png"))
    check("Relink Image fixes the missing file", not utils.image_file_missing(bpy.data.images["lost_roughness"]))
    yield from browse("relink_missing", 'ESC', None, directory=FILES + os.sep)

    # PBR analyzer
    s.section = 'PBR'
    tex = bpy.data.materials["Textured"]
    out = utils.get_output_node(tex.node_tree)
    for link in list(out.inputs["Surface"].links):
        tex.node_tree.links.remove(link)
    simple("pbr_analyze", {'FINISHED'}, material="Textured")
    fixes = [(i.fix_id, i.target) for i in rt.pbr_report if i.fix_id]
    check("analyzer offers a fix", bool(fixes), fixes)
    if fixes:
        yield from dialog("pbr_fix", 'ESC', "52_dialog_pbr_fix", material=m.core.mat_ref(tex),
                          fix_id=fixes[0][0], target=fixes[0][1])
        check("Apply Fix -> Esc changes nothing", not out.inputs["Surface"].is_linked)
        yield from dialog("pbr_fix", 'RET', None, material=m.core.mat_ref(tex),
                          fix_id=fixes[0][0], target=fixes[0][1])
        check("Apply Fix -> Enter connects the shader", out.inputs["Surface"].is_linked)
    for link in list(out.inputs["Surface"].links):
        tex.node_tree.links.remove(link)
    simple("pbr_analyze", {'FINISHED'}, material="Textured")
    yield from dialog("pbr_fix_all", 'RET', "53_dialog_pbr_fix_all")
    check("Fix All Safe -> Enter", out.inputs["Surface"].is_linked)

    # Batch
    s.section = 'BATCH'
    simple("check_materials", {'FINISHED'}, action='FILTERED')
    simple("check_materials", {'FINISHED'}, action='INVERT')
    simple("check_materials", {'FINISHED'}, action='NONE')
    s.batch_scope = 'ALL'
    yield from dialog("batch_run", 'RET', "54_dialog_batch", operation='ANALYZE')
    check("Batch Analyze -> Enter fills the report", len(rt.report) > 0)
    simple("report_clear", {'FINISHED'})

    # Cleanup
    s.section = 'CLEANUP'
    orphan = m.material_presets.create_preset_material('PEWTER', "GUI Orphan")
    m.core.CACHE.invalidate()
    simple("cleanup_scan", {'FINISHED'})
    simple("cleanup_select", {'FINISHED'}, action='ALL')
    simple("cleanup_select", {'FINISHED'}, action='NONE')
    for item in rt.cleanup_items:
        item.selected = item.name == "GUI Orphan"
    yield from dialog("cleanup_remove_selected", 'ESC', "55_dialog_cleanup_selected")
    check("Remove Selected -> Esc keeps it", "GUI Orphan" in bpy.data.materials)
    yield from dialog("cleanup_remove_selected", 'RET', None)
    check("Remove Selected -> Enter removes it", "GUI Orphan" not in bpy.data.materials)
    def filled_slots():
        return {(o.name, i) for o in bpy.data.objects for i, sl in enumerate(o.material_slots) if sl.material}
    used_before = filled_slots()
    simple("cleanup_scan", {'FINISHED'})
    for opname in ("cleanup_pack", "cleanup_fix_names", "cleanup_merge_duplicates", "cleanup_organize"):
        res = yield from dialog(opname, 'RET', None)
        check(f"button amm.{opname}", res in ({'RUNNING_MODAL'}, {'CANCELLED'}), res)
    yield from dialog("cleanup_remove_unused", 'RET', "56_dialog_cleanup_unused")
    check("cleanup never empties a used material slot", used_before <= filled_slots(),
          used_before - filled_slots())
    check("unused materials removed", all(mm.users > 0 or mm.use_fake_user or utils.is_internal(mm)
                                          for mm in bpy.data.materials))

    # Editor compare + history
    s.section = 'EDITOR'
    simple("select_material", {'FINISHED'}, material="Gold")
    simple("compare_use_active", {'FINISHED'}, slot='A')
    simple("select_material", {'FINISHED'}, material="Textured")
    simple("compare_use_active", {'FINISHED'}, slot='B')
    simple("compare_swap", {'FINISHED'})
    check("Compare swap", s.compare_a == "Textured" and s.compare_b == "Gold")
    n_hist = len(s.history)
    yield from dialog("history_clear", 'ESC', "57_confirm_history_clear", what='HISTORY')
    check("Clear History -> Esc keeps it", len(s.history) == n_hist and n_hist > 0)
    yield from dialog("history_clear", 'RET', None, what='HISTORY')
    check("Clear History -> Enter clears", len(s.history) == 0)
    yield from dialog("history_clear", 'RET', None, what='RECENT')
    check("Clear Recent -> Enter clears", len(s.recent) == 0)

    # New material tools -------------------------------------------------------------
    mt = m.material_tools
    s.section = 'CREATOR'
    s.creator.creator_tab = 'PRESETS'
    simple("preset_favorite_toggle", {'FINISHED'}, preset='RUBY')
    simple("preset_favorite_toggle", {'FINISHED'}, preset='NOIR')
    check("star button marks favorites", mt.preset_favorites()[-2:] == ['RUBY', 'NOIR'], mt.preset_favorites())
    s.creator.preset_group = 'FAVORITES'
    view3d()[1].tag_redraw()
    yield 0.6
    shot("61_favorite_presets")
    check("recent presets recorded by preset buttons", mt.preset_recent()[:2] == ['HOLOGRAM', 'COMIC_HALFTONE'],
          mt.preset_recent())
    s.creator.preset_group = 'RECENT'
    view3d()[1].tag_redraw()
    yield 0.6
    shot("62_recent_presets")
    simple("preset_recent_clear", {'FINISHED'})
    check("Clear recent presets", mt.preset_recent() == [])
    s.creator.preset_group = 'ALL'
    s.creator.creator_tab = 'CUSTOM'
    s.creator.preview_shape = 'CUBE'
    s.creator.preview_light = 'WORLD'
    yield 1.0
    pm = m.material_creator.preview_material()
    check("preview shape/light buttons", pm is not None and pm.preview_render_type == 'CUBE' and pm.use_preview_world)
    shot("63_preview_cube_world")
    s.creator.preview_shape = 'SPHERE'
    s.creator.preview_light = 'STUDIO'

    # Texture set import (folder browser -> Enter)
    texdir = os.path.join(FILES, "brick_wall_04")
    os.makedirs(texdir, exist_ok=True)
    for fname, col in (("brick_wall_04_diff_1k.png", (0.5, 0.2, 0.1, 1)), ("brick_wall_04_rough_1k.png", (0.8,) * 3 + (1,)),
                       ("brick_wall_04_nor_gl_1k.png", (0.5, 0.5, 1, 1))):
        im = bpy.data.images.new(fname, 8, 8)
        im.pixels = list(col) * 64
        im.filepath_raw, im.file_format = os.path.join(texdir, fname), 'PNG'
        im.save()
        bpy.data.images.remove(im)
    s.creator.creator_tab = 'TEXTURES'
    before = mats()
    yield from browse("import_texture_set", 'RET', "64_texture_set_browser", directory=texdir)
    new = mats() - before
    check("Import Texture Set built a material", "brick_wall_04" in new, new)
    bw = bpy.data.materials.get("brick_wall_04")
    if bw is not None:
        bp = utils.find_principled(bw)[0]
        check("texture set connected", all(utils.find_socket(bp, k_).is_linked for k_ in
                                           ('base_color', 'roughness', 'normal')))
    view3d()[1].tag_redraw()
    yield 0.6
    shot("65_creator_textures_after")
    before = mats()
    yield from browse("import_texture_set", 'ESC', None, directory=texdir)
    check("Import Texture Set -> Esc creates nothing", mats() == before)

    # Wear & grime on the active material
    s.section = 'EDITOR'
    s.editor_tab = 'WEAR'
    simple("select_material", {'FINISHED'}, material="Gold")
    s.tools.wear_scope = 'ACTIVE'
    simple("wear_add", {'FINISHED'})
    gold = bpy.data.materials["Gold"]
    check("Add Wear & Grime button", mt.has_wear(gold))
    view3d()[1].tag_redraw()
    yield 0.8
    shot("66_wear_live_controls")
    gold.node_tree.nodes["AMM_WEAR_GRIME"].outputs[0].default_value = 0.9
    simple("wear_remove", {'FINISHED'})
    check("Remove Wear & Grime button", not mt.has_wear(gold))

    # Variations
    s.editor_tab = 'VARIATIONS'
    s.tools.var_count = 3
    before = mats()
    simple("create_variations", {'FINISHED'})
    check("Create Variations made 3 materials", len(mats() - before) == 3, mats() - before)
    yield 0.4
    shot("67_variations")

    # Bake (Cube, small)
    s.editor_tab = 'BAKE'
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    cube = bpy.data.objects["Cube"]
    cube.select_set(True)
    bpy.context.view_layer.objects.active = cube
    s.tools.bake_directory = os.path.join(FILES, "baked")
    s.tools.bake_resolution = '256'
    s.tools.bake_samples = 1
    s.tools.bake_maps = {'BASE_COLOR', 'NORMAL'}
    view3d()[1].tag_redraw()
    yield 0.6
    shot("68_bake_panel")
    simple("bake_material", {'FINISHED'})
    baked = sorted(os.listdir(s.tools.bake_directory)) if os.path.isdir(s.tools.bake_directory) else []
    check("Bake button wrote textures", baked == ["Cube_BaseColor.png", "Cube_Normal.png"], baked)
    check("baked material created", "Cube_Baked" in mats())
    s.editor_tab = 'EDIT'

    # Settings
    s.section = 'SETTINGS'
    n_cat = len(prefs.user_categories)
    yield from dialog("category_add", 'RET', "58_dialog_category_add", name="GUI Category")
    check("Add Category dialog", len(prefs.user_categories) == n_cat + 1)
    prefs.category_index = len(prefs.user_categories) - 1
    yield from dialog("category_remove", 'RET', None)
    check("Remove Category confirm", len(prefs.user_categories) == n_cat)
    prefs.recent_limit = 4
    yield from dialog("prefs_reset", 'ESC', None)
    check("Reset Preferences -> Esc keeps values", prefs.recent_limit == 4)
    yield from dialog("prefs_reset", 'RET', None)
    check("Reset Preferences -> Enter resets", prefs.recent_limit != 4)
    simple("cache_clear", {'FINISHED'})
    simple("open_user_dir", {'FINISHED'})
    check("Open Data Folder targets the user folder", utils.user_dir() in CALLED.get("open_folder", set()))
    view3d()[1].tag_redraw()
    yield 0.8
    shot("59_settings_after")

    # 5. Undo / redo --------------------------------------------------------------
    def slots():
        return [sl.material.name if sl.material else None for sl in bpy.data.objects["Cube"].material_slots]
    before = slots()
    with ctx():
        bpy.ops.ed.undo_push(message="test start")
    invoke("assign_material", material="Wood" if "Wood" in bpy.data.materials else "Gold", mode='ACTIVE_NEW_SLOT')
    after = slots()
    yield 0.6
    with ctx():
        bpy.ops.ed.undo()
    yield 0.6
    check("Ctrl+Z undoes an assignment", slots() == before and len(after) == len(before) + 1,
          (before, after, slots()))
    with ctx():
        bpy.ops.ed.redo()
    yield 0.6
    check("Ctrl+Shift+Z redoes it", slots() == after, slots())
    amm().core.CACHE.get_stats()

    # 6. Coverage: every operator reached through a button-style call --------------
    all_ops = set(operator_classes())
    missing = sorted(all_ops - set(CALLED))
    check(f"all {len(all_ops)} operators were triggered from the UI test", not missing, missing)
    dialogs = sorted(k for k, v in CALLED.items() if "invoke" in v)
    log(f"operators opened via invoke (dialogs/browsers): {len(dialogs)}")


GEN = None


def tick():
    global GEN
    try:
        if GEN is None:
            GEN = scenario()
        return next(GEN)
    except StopIteration:
        finish()
        return None
    except Exception:
        traceback.print_exc()
        check("scenario finished without exception", False, traceback.format_exc().splitlines()[-1])
        finish()
        return None


def finish():
    failed = [c for c in CHECKS if not c[1]]
    log(f"UI RESULT: {len(CHECKS) - len(failed)}/{len(CHECKS)} passed")
    for name, _ok, detail in failed:
        log(f"  FAILED: {name} {detail}")
    with open(os.path.join(OUT, "ui_result.json"), "w", encoding="utf-8") as fh:
        json.dump({"version": bpy.app.version_string, "checks": CHECKS}, fh, indent=1)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=1.0)
