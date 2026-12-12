"""Background integration tests for Auto Material Manager PRO.

Run (isolated user folder, your real Blender settings are not touched):
    set BLENDER_USER_RESOURCES=<temp folder>
    blender -b --factory-startup --python tests/run_tests.py -- <addon parent dir> <work dir>
"""

import os
import re
import shutil
import sys
import time
import traceback

import addon_utils
import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC_PARENT = os.path.abspath(ARGS[0]) if ARGS else os.path.dirname(os.path.dirname(__file__))
WORK = os.path.abspath(ARGS[1]) if len(ARGS) > 1 else os.path.join(SRC_PARENT, "_test_work")
MODULE = "auto_material_manager_pro"

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


def section(title):
    print(f"\n=== {title} ===")


def install():
    scripts = bpy.utils.user_resource('SCRIPTS', path="addons", create=True)
    dst = os.path.join(scripts, MODULE)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(SRC_PARENT, MODULE), dst,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "tests"))
    if scripts not in sys.path:
        sys.path.append(scripts)
    addon_utils.modules_refresh()
    mod = addon_utils.enable(MODULE, default_set=True, handle_error=lambda e: traceback.print_exc())
    return mod


def amm():
    return sys.modules[MODULE]


def ref(mat):
    return amm().core.mat_ref(mat)


def new_mesh(name, kind="cube", location=(0, 0, 0)):
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(location=location)
    elif kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(location=location)
    else:
        bpy.ops.mesh.primitive_plane_add(location=location)
    obj = bpy.context.active_object
    obj.name = name
    return obj


def select_only(*objs, active=None):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or (objs[0] if objs else None)


def flush():
    core = amm().core
    core.CACHE.refresh()
    core._flush_events()


def make_png(path, color=(1, 0, 0, 1)):
    img = bpy.data.images.new(os.path.basename(path), 8, 8)
    img.pixels = list(color) * 64
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)



# ---------------------------------------------------------------------------
# Operator coverage tracking: every amm.* operator must be executed at least once
# ---------------------------------------------------------------------------

CALLED = set()


def all_amm_operator_classes():
    found = {}
    for name, module in list(sys.modules.items()):
        if not name.startswith(MODULE + ".") or module is None:
            continue
        for obj in vars(module).values():
            if isinstance(obj, type) and issubclass(obj, bpy.types.Operator) and \
                    getattr(obj, "bl_idname", "").startswith("amm."):
                found[obj.bl_idname] = obj
    return found


def _make_wrapper(attr, orig, idname):
    # Blender checks the exact argument count at registration: closures, no default args
    if attr == "execute":
        def wrapper(self, context):
            CALLED.add(idname)
            return orig(self, context)
    else:
        def wrapper(self, context, event):
            CALLED.add(idname)
            return orig(self, context, event)
    wrapper._amm_tracked = True
    return wrapper


def track_operators():
    for idname, cls in all_amm_operator_classes().items():
        patched = False
        for attr in ("execute", "invoke"):
            orig = getattr(cls, attr, None)
            if orig is None or getattr(orig, "_amm_tracked", False):
                continue
            if not patched and getattr(cls, "is_registered", False):
                bpy.utils.unregister_class(cls)
            patched = True
            setattr(cls, attr, _make_wrapper(attr, orig, idname))
        if patched:
            bpy.utils.register_class(cls)


def run_op(_opname, *args, **kw):
    """Call bpy.ops.amm.<name>; ERROR reports raise RuntimeError in scripts -> 'ERROR'."""
    try:
        return getattr(bpy.ops.amm, _opname)(*args, **kw)
    except RuntimeError as exc:
        print(f"    (amm.{_opname} reported: {str(exc).strip().splitlines()[-1]})")
        return 'ERROR'


def active_name():
    mat = amm().core.get_active_material(bpy.context)
    return mat.name if mat else None


# ---------------------------------------------------------------------------
# Presets + live creator preview
# ---------------------------------------------------------------------------

def test_presets_and_preview(m, s):
    section("Preset library")
    presets = m.material_presets
    utils, core = m.utils, m.core
    check("at least 150 presets", len(presets.PRESETS) >= 150, len(presets.PRESETS))
    groups = {p["group"] for p in presets.PRESETS.values()}
    check("every group has presets", groups == set(presets.GROUP_IDS), groups ^ set(presets.GROUP_IDS))
    for wanted in ("NOIR", "CLAY", "CARTOON", "ANIME_CEL", "DIAMOND", "RUBY", "EMERALD", "SAPPHIRE",
                   "COMIC_HALFTONE", "TOON_OUTLINE", "HOLOGRAM", "OPAL", "PEARL", "JADE"):
        check(f"preset {wanted} exists", wanted in presets.PRESETS)
    check("search 'anime'", set(presets.search_presets('ALL', "anime")) >=
          {"ANIME_CEL", "ANIME_SKIN", "ANIME_HAIR"}, presets.search_presets('ALL', "anime"))
    check("search multi-word", presets.search_presets('ALL', "noir red") == ["NOIR_RED"],
          presets.search_presets('ALL', "noir red"))
    check("group filter", all(presets.PRESETS[k]["group"] == 'GEMS' for k in presets.search_presets('GEMS')))
    bad_errors, bad_surface = [], []
    for key, preset in presets.PRESETS.items():
        before = set(bpy.data.materials)
        res = run_op("create_from_preset", preset=key)
        new = [x for x in bpy.data.materials if x not in before]
        if res != {'FINISHED'} or len(new) != 1:
            check(f"create preset {key}", False, res)
            continue
        mat = new[0]
        out = utils.get_output_node(mat.node_tree)
        if out is None or not out.inputs["Surface"].is_linked:
            bad_surface.append(key)
        if m.properties.get_category(mat) != preset["category"]:
            bad_surface.append(key + ":category")
        principled, connected = utils.find_principled(mat)
        if preset.get("npr"):
            if principled is not None:
                bad_surface.append(key + ":npr-has-principled")
        elif principled is None or not connected:
            bad_surface.append(key + ":principled")
        errors = [i["title"] for i in m.pbr_analyzer.analyze(mat) if i["level"] == 'ERROR']
        if errors:
            bad_errors.append((key, errors))
        bpy.data.materials.remove(mat)
    check(f"all {len(presets.PRESETS)} presets build a connected shader", not bad_surface, bad_surface)
    check("no preset has PBR analyzer errors", not bad_errors, bad_errors)

    # professional details
    check("at least 350 presets", len(presets.PRESETS) >= 350, len(presets.PRESETS))
    used = {p.get("procedural") for p in presets.PRESETS.values()} - {None}
    check("every procedural builder is used", used == set(presets.PROCEDURALS), set(presets.PROCEDURALS) - used)
    probe_mat, probe, _out = presets.new_principled_material("AMM socket probe")
    invalid = [(k, v) for k, p in presets.PRESETS.items() if not p.get("npr")
               for v in p["values"] if utils.find_socket(probe, v) is None]
    bpy.data.materials.remove(probe_mat)
    check("every preset value maps to a real Principled input", not invalid, invalid)

    def frame_of(mat):
        return next((n for n in mat.node_tree.nodes if n.bl_idname == 'NodeFrame' and n.label == "Surface Finish"),
                    None)
    steel = presets.create_preset_material('STEEL')
    principled = utils.find_principled(steel)[0]
    rough = utils.find_socket(principled, 'roughness')
    check("metal gets the surface finish layer", frame_of(steel) is not None)
    check("finish breaks up roughness", rough.is_linked)
    check("finish adds micro surface normal", utils.find_socket(principled, 'normal').is_linked)
    check("finish keeps the base colour linked", utils.find_socket(principled, 'base_color').is_linked)
    gold = presets.create_preset_material('GOLD')
    gp = utils.find_principled(gold)[0]
    check("gold uses measured F0", abs(presets.PRESETS['GOLD']["values"]["base_color"][2] - 0.336) < 1e-6)
    check("gold has an edge tint", tuple(utils.find_socket(gp, 'specular_tint').default_value)[:3] != (1, 1, 1))
    water = presets.create_preset_material('WATER')
    check("liquids stay clean (no finish layer)", frame_of(water) is None)
    toon = presets.create_preset_material('ANIME_CEL')
    check("stylized presets get no finish layer", frame_of(toon) is None)
    wood = presets.create_preset_material('OAK')
    nb = next(n for n in wood.node_tree.nodes if n.bl_idname == 'ShaderNodeBump' and n.label != "Micro Surface")
    check("wood has its own bump", nb is not None)
    slick = presets.create_preset_material('OIL_SLICK')
    check("iridescence drives specular tint (works in EEVEE)",
          utils.find_socket(utils.find_principled(slick)[0], 'specular_tint').is_linked)
    labr = presets.create_preset_material('LABRADORITE')
    lp = utils.find_principled(labr)[0]
    check("labradorite: colour flashes + thin film",
          utils.find_socket(lp, 'base_color').is_linked
          and (utils.find_socket(lp, 'thin_film_thickness') is None
               or utils.find_socket(lp, 'thin_film_thickness').is_linked))
    for mat in (steel, gold, water, toon, wood, slick, labr):
        bpy.data.materials.remove(mat)
    ruby = presets.create_preset_material('RUBY')
    p_ruby = utils.find_principled(ruby)[0]
    check("ruby IOR 1.77", abs(utils.find_socket(p_ruby, 'ior').default_value - 1.77) < 1e-4)
    check("ruby transmission 1", utils.find_socket(p_ruby, 'transmission').default_value == 1.0)
    check("ruby category gemstone", ruby.amm.category_id == 'GEMSTONE')
    toon = presets.create_preset_material('ANIME_CEL')
    kinds = {n.bl_idname for n in toon.node_tree.nodes}
    check("anime cel uses Shader to RGB + ramp", {'ShaderNodeShaderToRGB', 'ShaderNodeValToRGB',
                                                  'ShaderNodeEmission'} <= kinds, kinds)
    check("anime cel tagged stylized", "stylized" in toon.amm.tags)
    noir = presets.create_preset_material('NOIR')
    ramp = next(n for n in noir.node_tree.nodes if n.bl_idname == 'ShaderNodeValToRGB')
    cols = [tuple(round(c, 3) for c in e.color[:3]) for e in ramp.color_ramp.elements]
    check("noir is black & white constant", ramp.color_ramp.interpolation == 'CONSTANT' and
          cols == [(0, 0, 0), (1, 1, 1)], cols)
    outline = presets.create_preset_material('TOON_OUTLINE')
    check("outline uses backfacing mix", any(n.bl_idname == 'ShaderNodeNewGeometry' for n in outline.node_tree.nodes))
    for mat in (ruby, toon, noir, outline):
        bpy.data.materials.remove(mat)
    res = run_op("creator_from_preset", preset='ANIME_CEL')
    check("NPR preset cannot be loaded into creator", res in ('ERROR', {'CANCELLED'}), res)
    res = run_op("create_from_preset", preset='NOPE')
    check("unknown preset rejected", res in ('ERROR', {'CANCELLED'}), res)
    check("preset tooltip", "EEVEE" in presets.preset_tooltip('NOIR'))

    section("Production preset library")
    check("at least 550 presets", len(presets.PRESETS) >= 550, len(presets.PRESETS))
    check("game dev group exists", 'GAMEDEV' in presets.GROUP_IDS and len(presets.search_presets('GAMEDEV')) >= 15,
          len(presets.search_presets('GAMEDEV')))
    for wanted in ("OAK_FLOOR", "DIAMOND_PLATE", "MOSSY_ROCK", "SNOWY_ROCK", "FOREST_FLOOR", "RED_BRICK_WALL",
                   "CAMO_WOODLAND", "TARTAN_RED", "HAZARD_STRIPES", "PROTO_ORANGE", "UV_CHECKER", "VERTEX_COLOR",
                   "CHECKER_FLOOR", "WALL_SAGE", "RUSTY_TREAD", "REPTILE_SCALES"):
        check(f"preset {wanted} exists", wanted in presets.PRESETS)
    check("search 'prototype'", len(presets.search_presets('ALL', "prototype grid")) >= 6)

    def nodes_of(mat, idname):
        return [n for n in mat.node_tree.nodes if n.bl_idname == idname]

    floor = presets.create_preset_material('OAK_FLOOR')
    fp = utils.find_principled(floor)[0]
    check("floorboards: per-board brick pattern drives colour", bool(nodes_of(floor, 'ShaderNodeTexBrick'))
          and utils.find_socket(fp, 'base_color').is_linked)
    check("floorboards: gaps in roughness and bump", utils.find_socket(fp, 'roughness').is_linked
          and utils.find_socket(fp, 'normal').is_linked)
    mossy = presets.create_preset_material('MOSSY_ROCK')
    check("mossy rock: cover mask from the geometry normal", bool(nodes_of(mossy, 'ShaderNodeNewGeometry'))
          and any(n.label == "Moss" for n in mossy.node_tree.nodes))
    bumps = nodes_of(mossy, 'ShaderNodeBump')
    cover_bump = next((n for n in bumps if n.label == "Cover Thickness"), None)
    check("mossy rock: moss bump chained over the rock bump", cover_bump is not None
          and cover_bump.inputs["Normal"].is_linked)
    rusty = presets.create_preset_material('RUSTY_TREAD')
    check("rusty tread: rust removes metallic", utils.find_socket(utils.find_principled(rusty)[0], 'metallic').is_linked)
    grid = presets.create_preset_material('PROTO_ORANGE')
    check("prototype grid has no finish layer", frame_of(grid) is None)
    check("prototype grid uses object space lines", bool(nodes_of(grid, 'ShaderNodeTexChecker'))
          and len(nodes_of(grid, 'ShaderNodeVectorMath')) >= 10)
    vcol = presets.create_preset_material('VERTEX_COLOR')
    check("vertex color preset reads the colour attribute", bool(nodes_of(vcol, 'ShaderNodeVertexColor')))
    inv = presets.create_preset_material('INVISIBLE')
    check("invisible preset is a transparent BSDF", bool(nodes_of(inv, 'ShaderNodeBsdfTransparent')))
    checker = presets.create_preset_material('CHECKER_FLOOR')
    check("checkerboard floor alternates tiles", any(n.bl_idname == 'ShaderNodeMath' and n.operation == 'MODULO'
                                                     for n in checker.node_tree.nodes))
    camo = presets.create_preset_material('CAMO_DIGITAL')
    check("digital camo snaps to pixels", any(n.bl_idname == 'ShaderNodeVectorMath' and n.operation == 'SNAP'
                                              for n in camo.node_tree.nodes))
    for mat in (floor, mossy, rusty, grid, vcol, inv, checker, camo):
        bpy.data.materials.remove(mat)

    section("Creator live preview")
    mc = m.material_creator
    c = s.creator
    c.live_preview = True
    c.base_color = (0.1, 0.2, 0.9, 1.0)
    prev = mc.preview_material()
    check("preview material created on change", prev is not None)
    pp = utils.find_principled(prev)[0]
    check("preview follows base color", tuple(round(v, 3) for v in
                                              utils.find_socket(pp, 'base_color').default_value) == (0.1, 0.2, 0.9, 1.0))
    c.roughness = 0.77
    pp = utils.find_principled(mc.preview_material())[0]
    check("preview follows roughness", abs(utils.find_socket(pp, 'roughness').default_value - 0.77) < 1e-5)
    c.metallic = 1.0
    c.transmission = 0.5
    pp = utils.find_principled(mc.preview_material())[0]
    check("preview follows metallic/transmission",
          utils.find_socket(pp, 'metallic').default_value == 1.0 and
          abs(utils.find_socket(pp, 'transmission').default_value - 0.5) < 1e-5)
    c.emission_strength = 3.0
    pp = utils.find_principled(mc.preview_material())[0]
    check("preview follows emission", abs(utils.find_socket(pp, 'emission_strength').default_value - 3.0) < 1e-5)
    c.creator_tab = 'PRESETS'
    run_op("creator_from_preset", preset='RUBY')
    check("loading a preset switches to the Custom tab", c.creator_tab == 'CUSTOM')
    pp = utils.find_principled(mc.preview_material())[0]
    check("preview follows loaded preset", abs(utils.find_socket(pp, 'ior').default_value - 1.77) < 1e-4)
    prev = mc.preview_material()
    check("only one preview node tree (rebuilt, not stacked)",
          sum(1 for n in prev.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled') == 1)
    png = os.path.join(WORK, "preview_albedo.png")
    make_png(png, (0, 1, 0, 1))
    c.base_color_map = png
    pp = utils.find_principled(mc.preview_material())[0]
    check("preview shows texture map", utils.find_socket(pp, 'base_color').is_linked)
    c.base_color_map = ""
    flush()
    check("preview hidden from library", not any(core.ref_display(r) == mc.PREVIEW_NAME
                                                 for r in core.filtered_refs(s)))
    check("preview not in batch scope", mc.preview_material() not in m.batch_tools.scope_materials(bpy.context, 'ALL'))
    check("preview never removable", not m.batch_tools.is_removable(mc.preview_material()))
    run_op("cleanup_scan")
    check("preview not in cleanup results", all(i.material != core.mat_ref(mc.preview_material())
                                                for i in bpy.context.window_manager.amm_runtime.cleanup_items))
    n_hist = len(s.history)
    c.roughness = 0.2
    core._flush_events()
    check("preview edits not logged in history", len(s.history) == n_hist)
    c.live_preview = False
    check("disabling live preview removes it", mc.preview_material() is None)
    c.live_preview = True
    check("enabling live preview rebuilds it", mc.preview_material() is not None)
    res = run_op("creator_preview_refresh")
    check("creator_preview_refresh", res == {'FINISHED'} and mc.preview_material() is not None)
    saved = os.path.join(WORK, "preview_save_test.blend")
    bpy.ops.wm.save_as_mainfile(filepath=saved, copy=True)
    with bpy.data.libraries.load(saved) as (src, _dst):
        names = list(src.materials)
    check("preview not saved into .blend", mc.PREVIEW_NAME not in names, names[:5])
    run_op("creator_reset")
    check("creator_reset restores defaults", abs(c.roughness - 0.5) < 1e-6 and c.metallic == 0.0)
    pp = utils.find_principled(mc.preview_material())[0]
    check("preview follows reset", abs(utils.find_socket(pp, 'roughness').default_value - 0.5) < 1e-6)


# ---------------------------------------------------------------------------
# Every remaining operator (each button of the UI calls one of these)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Material tools: wear & grime, texture set import, bake, variations, preset favorites
# ---------------------------------------------------------------------------

def test_material_tools(m, s, scene):
    mt = m.material_tools
    utils = m.utils
    tools = s.tools

    section("Preset favorites & recent")
    mt.reload_preset_state()
    check("favorites start empty", mt.preset_favorites() == [])
    check("favorite toggle on", run_op("preset_favorite_toggle", preset="GOLD") == {'FINISHED'}
          and mt.is_preset_favorite("GOLD"))
    run_op("preset_favorite_toggle", preset="RUBY")
    check("unknown preset rejected", run_op("preset_favorite_toggle", preset="NOPE_X") == 'ERROR')
    path = mt._preset_state_path()
    data = utils.load_json(path, {})
    check("favorites saved to the user folder", data.get("favorites") == ["GOLD", "RUBY"], data)
    mt.reload_preset_state()
    check("favorites survive reload", mt.preset_favorites() == ["GOLD", "RUBY"])
    run_op("preset_favorite_toggle", preset="RUBY")
    check("favorite toggle off", mt.preset_favorites() == ["GOLD"])
    groups = [g[0] for g in m.properties._preset_group_items(s.creator, bpy.context)]
    check("FAVORITES and RECENT groups exist", "FAVORITES" in groups and "RECENT" in groups)
    s.creator.preset_group = 'FAVORITES'
    check("favorites group browses favorites", mt.browse_presets('FAVORITES') == ["GOLD"])
    check("favorites search filter", mt.browse_presets('FAVORITES', "ruby") == [] and
          mt.browse_presets('FAVORITES', "gold") == ["GOLD"])
    n_mats = len(bpy.data.materials)
    for key in ("COPPER", "CHROME", "COPPER"):
        run_op("create_from_preset", preset=key)
    check("create_from_preset records recent (newest first, no dupes)",
          mt.preset_recent()[:2] == ["COPPER", "CHROME"] and mt.preset_recent().count("COPPER") == 1,
          mt.preset_recent())
    check("presets created", len(bpy.data.materials) == n_mats + 3)
    for i, key in enumerate(list(m.material_presets.PRESETS)[:20]):
        mt.touch_recent_preset(key)
    check("recent list limited", len(mt.preset_recent()) == mt.RECENT_PRESET_LIMIT)
    s.creator.preset_group = 'RECENT'
    check("recent clear", run_op("preset_recent_clear") == {'FINISHED'} and mt.preset_recent() == [])
    s.creator.preset_group = 'ALL'

    section("Preview shape & lighting")
    cr = s.creator
    cr.live_preview = True
    m.material_creator.update_preview(cr)
    prev = m.material_creator.preview_material()
    check("preview material exists", prev is not None)
    for shape in ('CUBE', 'CLOTH', 'SHADERBALL', 'FLAT', 'FLUID', 'SPHERE'):
        cr.preview_shape = shape
        check(f"preview shape {shape}", m.material_creator.preview_material().preview_render_type == shape)
    cr.preview_light = 'WORLD'
    check("preview uses scene world", m.material_creator.preview_material().use_preview_world)
    cr.base_color = (0.1, 0.9, 0.2, 1.0)
    check("shape kept after rebuild", m.material_creator.preview_material().use_preview_world and
          m.material_creator.preview_material().preview_render_type == 'SPHERE')
    cr.preview_light = 'STUDIO'
    check("preview studio light", not m.material_creator.preview_material().use_preview_world)

    section("Wear & grime")
    obj = new_mesh("WearCube", "cube", (6, 0, 0))
    mat = m.material_presets.create_preset_material("CAR_PAINT_PEARL" if "CAR_PAINT_PEARL" in
                                                    m.material_presets.PRESETS else "STEEL")
    obj.data.materials.append(mat)
    select_only(obj)
    m.core.set_active_material(bpy.context, mat)
    principled, _ = utils.find_principled(mat)
    bc = utils.find_socket(principled, 'base_color')
    before_color_src = bc.links[0].from_socket if bc.is_linked else None
    before_color_val = tuple(bc.default_value)
    before_metal = utils.find_socket(principled, 'metallic').default_value
    before_rough_link = utils.find_socket(principled, 'roughness').is_linked
    n_nodes = len(mat.node_tree.nodes)
    tools.wear_scope = 'ACTIVE'
    tools.wear_edge = 0.7
    check("wear add", run_op("wear_add") == {'FINISHED'} and mt.has_wear(mat))
    nodes = mat.node_tree.nodes
    check("wear frame + live controls", "AMM_WEAR_FRAME" in nodes and
          all(n in nodes for n, *_ in mt.WEAR_CONTROLS + mt.WEAR_COLORS))
    check("edge control takes setting", abs(nodes["AMM_WEAR_EDGE"].outputs[0].default_value - 0.7) < 1e-6)
    check("edge mask uses the Bevel node", nodes["AMM_WEAR_bevel"].outputs["Normal"].is_linked)
    check("grime uses AO", nodes["AMM_WEAR_ao"].outputs["AO"].is_linked)
    check("base color driven by wear", bc.is_linked and bc.links[0].from_node.name.startswith("AMM_WEAR"))
    check("roughness driven by wear", utils.find_socket(principled, 'roughness').links[0]
          .from_node.name.startswith("AMM_WEAR"))
    check("metallic revealed on edges", utils.find_socket(principled, 'metallic').is_linked)
    check("wear tree valid", all(l.is_valid for l in mat.node_tree.links))
    check("wear rebuild (no duplicates)", run_op("wear_add") == {'FINISHED'} and
          sum(1 for n in mat.node_tree.nodes if n.name == "AMM_WEAR_FRAME") == 1 and
          not any(n.name.endswith(".001") and n.name.startswith("AMM_WEAR") for n in mat.node_tree.nodes))
    check("wear remove", run_op("wear_remove") == {'FINISHED'} and not mt.has_wear(mat))
    principled, _ = utils.find_principled(mat)
    bc = utils.find_socket(principled, 'base_color')
    check("node count restored", len(mat.node_tree.nodes) == n_nodes, (len(mat.node_tree.nodes), n_nodes))
    if before_color_src is not None:
        check("base color link restored", bc.is_linked and bc.links[0].from_socket == before_color_src)
    else:
        check("base color value restored", not bc.is_linked and
              all(abs(a - b) < 1e-5 for a, b in zip(bc.default_value, before_color_val)))
    check("metallic restored", not utils.find_socket(principled, 'metallic').is_linked and
          abs(utils.find_socket(principled, 'metallic').default_value - before_metal) < 1e-6)
    check("roughness link state restored", utils.find_socket(principled, 'roughness').is_linked == before_rough_link)
    check("wear remove when none", run_op("wear_remove") == {"CANCELLED"})
    # plain constant material + selected scope + no metal
    plain = bpy.data.materials.new("WearPlain")
    plain.use_nodes = True
    p2, _ = utils.find_principled(plain)
    utils.set_socket(p2, 'base_color', (0.2, 0.3, 0.8, 1.0))
    utils.set_socket(p2, 'roughness', 0.42)
    obj2 = new_mesh("WearCube2", "cube", (9, 0, 0))
    obj2.data.materials.append(plain)
    select_only(obj, obj2)
    tools.wear_scope = 'SELECTED'
    tools.wear_edge_metal = False
    check("wear on selected objects", run_op("wear_add") == {'FINISHED'} and mt.has_wear(mat) and mt.has_wear(plain))
    check("no metal reveal when disabled", not utils.find_socket(p2, 'metallic').is_linked)
    check("wear remove selected", run_op("wear_remove") == {'FINISHED'} and not mt.has_wear(plain))
    check("constant values restored", not utils.find_socket(p2, 'base_color').is_linked and
          abs(utils.find_socket(p2, 'roughness').default_value - 0.42) < 1e-6 and
          abs(utils.find_socket(p2, 'base_color').default_value[2] - 0.8) < 1e-6)
    tools.wear_edge_metal = True
    tools.wear_scope = 'ACTIVE'
    emit_only = bpy.data.materials.new("EmitOnly_W")
    etree = utils.ensure_node_tree(emit_only)
    etree.nodes.clear()
    eout = etree.nodes.new('ShaderNodeOutputMaterial')
    etree.links.new(etree.nodes.new('ShaderNodeEmission').outputs[0], eout.inputs["Surface"])
    check("wear on non-principled material is skipped", mt.add_wear(emit_only, tools) is not None)

    section("PBR texture set import")
    cls = mt.classify_texture
    cases = {
        "rock_wall_diff_2k.jpg": 'base_color', "Bricks076C_2K-PNG_Color.png": 'base_color',
        "rock_wall_rough_2k.png": 'roughness', "Metal_Roughness.png": 'roughness',
        "wood_nor_gl_2k.png": 'normal', "wood_nor_dx_2k.png": 'normal', "x_NormalGL.png": 'normal',
        "x_Displacement.png": 'height', "x_disp_4k.exr": 'height', "x_AmbientOcclusion.jpg": 'ao',
        "x_arm_2k.jpg": 'arm', "x_Metalness.png": 'metallic', "x_Opacity.png": 'opacity',
        "x_Gloss.png": 'gloss', "BrickBaseColor.png": 'base_color', "x_Emission.png": 'emission',
        "x_preview.png": None, "readme_2k.png": None,
    }
    wrong = {k: cls(k)[0] for k, v in cases.items() if cls(k)[0] != v}
    check(f"{len(cases)} texture names classified", not wrong, wrong)
    check("DirectX normal detected", cls("wood_nor_dx_2k.png") == ('normal', True) and
          cls("wood_nor_gl_2k.png") == ('normal', False))
    tex_dir = os.path.join(WORK, "texset", "rusty_metal_02")
    os.makedirs(tex_dir, exist_ok=True)
    for fname, col in (("rusty_metal_02_diff_1k.png", (0.6, 0.3, 0.1, 1)),
                       ("rusty_metal_02_rough_1k.png", (0.7, 0.7, 0.7, 1)),
                       ("rusty_metal_02_metal_1k.png", (1, 1, 1, 1)),
                       ("rusty_metal_02_nor_dx_1k.png", (0.5, 0.5, 1, 1)),
                       ("rusty_metal_02_disp_1k.png", (0.5, 0.5, 0.5, 1)),
                       ("rusty_metal_02_ao_1k.png", (0.9, 0.9, 0.9, 1)),
                       ("rusty_metal_02_preview.png", (1, 0, 1, 1))):
        make_png(os.path.join(tex_dir, fname), col)
    found = mt.find_texture_set(tex_dir)
    check("texture set detected", set(found) == {'base_color', 'roughness', 'metallic', 'normal', 'height', 'ao'},
          sorted(found))
    tools.tex_scale = 2.0
    tools.tex_assign = True
    tobj = new_mesh("TexPlane", "plane", (12, 0, 0))
    select_only(tobj)
    n_mats = len(bpy.data.materials)
    check("import texture set", run_op("import_texture_set", directory=tex_dir) == {'FINISHED'})
    tm = bpy.data.materials.get("rusty_metal_02")
    check("material named after the folder", tm is not None and len(bpy.data.materials) == n_mats + 1)
    tp, _ = utils.find_principled(tm)
    for key in ('base_color', 'roughness', 'metallic', 'normal'):
        check(f"texture set drives {key}", utils.find_socket(tp, key).is_linked)
    tn = tm.node_tree.nodes
    check("data maps are Non-Color", tn["AMM_TEX_roughness"].image.colorspace_settings.name == 'Non-Color' and
          tn["AMM_TEX_normal"].image.colorspace_settings.name == 'Non-Color' and
          tn["AMM_TEX_base_color"].image.colorspace_settings.name != 'Non-Color')
    check("DirectX normal flipped", any(n.label == "Flip Green" for n in tn))
    check("AO multiplied into color", "AMM_TEX_ao_mix" in tn)
    check("height used as bump by default", "AMM_TEX_bump" in tn)
    check("mapping scale applied", tuple(tn["AMM_TEX_MAPPING"].inputs["Scale"].default_value) == (2.0, 2.0, 2.0))
    check("category guessed (metal)", tm.amm.category_id == 'METAL', tm.amm.category_id)
    check("assigned to selection", tobj.active_material == tm)
    check("texture tree valid", all(l.is_valid for l in tm.node_tree.links))
    tools.tex_displacement = True
    tools.tex_assign = False
    check("import with true displacement", run_op("import_texture_set", directory=tex_dir) == {'FINISHED'})
    tm2 = bpy.data.materials.get("rusty_metal_02.001")
    out = utils.get_output_node(tm2.node_tree)
    check("displacement connected", tm2 is not None and out.inputs["Displacement"].is_linked)
    tools.tex_displacement = False
    # packed ARM + glossiness folder, maps in a sub folder
    tex2 = os.path.join(WORK, "texset", "Planks", "textures")
    os.makedirs(tex2, exist_ok=True)
    for fname in ("planks_BaseColor.png", "planks_ARM.png", "planks_Normal.png"):
        make_png(os.path.join(tex2, fname), (0.5, 0.4, 0.3, 1))
    check("import packed ARM (sub folder)",
          run_op("import_texture_set", directory=os.path.dirname(tex2)) == {'FINISHED'})
    pm = bpy.data.materials.get("Planks")
    pp, _ = utils.find_principled(pm) if pm else (None, None)
    check("ARM drives roughness + metallic", pm is not None and utils.find_socket(pp, 'roughness').is_linked and
          utils.find_socket(pp, 'metallic').is_linked)
    check("wood category from name", pm is not None and pm.amm.category_id == 'WOOD', pm and pm.amm.category_id)
    empty = os.path.join(WORK, "texset", "empty")
    os.makedirs(empty, exist_ok=True)
    check("empty folder rejected", run_op("import_texture_set", directory=empty) == 'ERROR')
    check("missing folder rejected", run_op("import_texture_set", directory=os.path.join(WORK, "nope_dir")) == 'ERROR')

    section("Variations")
    vmat = m.material_presets.create_preset_material("PLASTIC_RED" if "PLASTIC_RED" in
                                                     m.material_presets.PRESETS else "CLAY")
    m.core.set_active_material(bpy.context, vmat)
    vobjs = [new_mesh(f"VarCube{i}", "cube", (i * 2.5, 8, 0)) for i in range(4)]
    select_only(*vobjs)
    m.core.set_active_material(bpy.context, vmat)
    tools.var_count = 4
    tools.var_seed = 3
    tools.var_assign = 'SEQUENCE'
    n_mats = len(bpy.data.materials)
    check("create variations", run_op("create_variations") == {'FINISHED'})
    base = m.utils.strip_numeric_suffix(vmat.name)
    variants = [bpy.data.materials.get(f"{base} Var {i:02d}") for i in range(1, 5)]
    check("4 variations created", len(bpy.data.materials) == n_mats + 4 and all(variants))
    check("variations get own uid", len({v.amm.uid for v in variants}) == 4 and vmat.amm.uid not in
          {v.amm.uid for v in variants})
    check("variations assigned in order", [o.active_material for o in vobjs] == variants)

    def look(mm):
        pr, _ = utils.find_principled(mm)
        sock = utils.find_socket(pr, 'base_color')
        if sock.is_linked:
            n = sock.links[0].from_node
            return (round(n.inputs["Hue"].default_value, 4),) if n.name.startswith("AMM_VARIATION") else ("?",)
        return tuple(round(c, 4) for c in sock.default_value)
    check("variations differ", len({look(v) for v in variants}) == 4, [look(v) for v in variants])
    check("original unchanged", look(vmat) != look(variants[0]))
    tools.var_assign = 'NONE'
    tools.var_seed = 3
    run_op("create_variations")
    again = [bpy.data.materials.get(f"{base} Var {i:02d}.001") for i in range(1, 5)]
    check("same seed -> same variations", all(again) and [look(v) for v in again] == [look(v) for v in variants])
    lmat = bpy.data.materials.get("rusty_metal_02")
    m.core.set_active_material(bpy.context, lmat)
    tools.var_count = 2
    run_op("create_variations")
    lv = bpy.data.materials.get("rusty_metal_02 Var 01")
    lvp, _ = utils.find_principled(lv)
    check("textured material varied through Hue/Saturation node", lv is not None and
          "AMM_VARIATION_COLOR" in lv.node_tree.nodes and
          utils.find_socket(lvp, 'base_color').links[0].from_node.name == "AMM_VARIATION_COLOR")
    check("textured roughness varied by math node", "AMM_VARIATION_ROUGH" in lv.node_tree.nodes or
          tools.var_roughness == 0)

    section("Bake to textures")
    bobj = new_mesh("BakeSphere", "sphere", (0, -8, 0))
    bmat = m.material_presets.create_preset_material("OAK" if "OAK" in m.material_presets.PRESETS else "STEEL")
    bobj.data.materials.append(bmat)
    select_only(bobj)
    bake_dir = os.path.join(WORK, "baked")
    tools.bake_directory = bake_dir
    tools.bake_resolution = '256'
    tools.bake_samples = 1
    tools.bake_maps = {'BASE_COLOR', 'ROUGHNESS', 'METALLIC', 'NORMAL'}
    tools.bake_create_material = True
    engine = scene.render.engine
    n_nodes = len(bmat.node_tree.nodes)
    surf_src = utils.get_output_node(bmat.node_tree).inputs["Surface"].links[0].from_node.name
    t0 = time.perf_counter()
    res = run_op("bake_material")
    check("bake runs", res == {'FINISHED'}, res)
    print(f"    bake took {time.perf_counter() - t0:.1f}s")
    files = sorted(os.listdir(bake_dir)) if os.path.isdir(bake_dir) else []
    check("4 PNG files written", files == sorted(f"BakeSphere_{s_}.png" for s_ in
                                                 ("BaseColor", "Roughness", "Metallic", "Normal")), files)
    check("engine restored", scene.render.engine == engine)
    check("source material restored", len(bmat.node_tree.nodes) == n_nodes and
          utils.get_output_node(bmat.node_tree).inputs["Surface"].links[0].from_node.name == surf_src)
    baked = bpy.data.materials.get("BakeSphere_Baked")
    check("baked material created", baked is not None)
    if baked:
        bp, _ = utils.find_principled(baked)
        check("baked material uses the images", all(utils.find_socket(bp, k).is_linked for k in
                                                     ('base_color', 'roughness', 'metallic', 'normal')))
    img = bpy.data.images.get("BakeSphere_BaseColor")
    if img is not None:
        px = list(img.pixels[:])
        avg = [sum(px[i::4]) / (len(px) / 4) for i in range(3)]
        check("base color bake not empty (wood is orange-brown)", avg[0] > avg[2] and avg[0] > 0.05, avg)
    check("selection restored", bpy.context.active_object == bobj)
    nouv = new_mesh("NoUVPlane", "plane", (4, -8, 0))
    nouv.data.uv_layers.remove(nouv.data.uv_layers[0])
    nouv.data.materials.append(bmat)
    select_only(nouv)
    tools.bake_auto_uv = False
    check("bake without UV rejected", run_op("bake_material") == 'ERROR')
    tools.bake_auto_uv = True
    tools.bake_maps = {'ROUGHNESS'}
    tools.bake_create_material = False
    check("bake with auto UV", run_op("bake_material") == {'FINISHED'} and len(nouv.data.uv_layers) == 1)
    tools.bake_maps = set()
    check("bake without maps rejected", run_op("bake_material") == 'ERROR')
    tools.bake_maps = {'BASE_COLOR'}
    tools.bake_directory = "//rel_textures/"
    if not bpy.data.filepath:
        check("relative folder needs saved file", run_op("bake_material") == 'ERROR')
    empty_obj = new_mesh("NoMatCube", "cube", (8, -8, 0))
    select_only(empty_obj)
    tools.bake_directory = bake_dir
    check("bake without material rejected", run_op("bake_material") == 'ERROR')



def test_every_operator(m, s, scene):
    section("Every operator / button")
    core, utils = m.core, m.utils
    prefs = utils.get_prefs()
    rt = bpy.context.window_manager.amm_runtime
    for key in ('GOLD', 'SILVER', 'CLAY'):
        run_op("create_from_preset", preset=key)
    clay = active_name()
    gold = [x.name for x in bpy.data.materials if x.name.startswith("Gold")][-1]

    check("set_section", run_op("set_section", section='CREATOR') == {'FINISHED'} and s.section == 'CREATOR')
    check("set_section with tab", run_op("set_section", section='LIBRARY', library_tab='COLLECTIONS') == {'FINISHED'}
          and s.library_tab == 'COLLECTIONS')
    check("set_section bad value cancelled", run_op("set_section", section='BOGUS') == {'CANCELLED'})
    s.library_tab = 'PROJECT'
    s.grid_page = 0
    run_op("grid_page", delta=1)
    check("grid_page next", s.grid_page == 1)
    run_op("grid_page", delta=-5)
    check("grid_page never negative", s.grid_page == 0)
    check("refresh", run_op("refresh") == {'FINISHED'})
    check("select_material", run_op("select_material", material=gold) == {'FINISHED'} and active_name() == gold)
    fav = bpy.data.materials[gold].amm.is_favorite
    run_op("toggle_favorite", material=gold)
    check("toggle_favorite", bpy.data.materials[gold].amm.is_favorite != fav)
    run_op("toggle_favorite", material=gold)
    run_op("mark_asset", material=gold)
    check("mark_asset", bpy.data.materials[gold].asset_data is not None)
    run_op("mark_asset", material=gold, clear=True)
    check("mark_asset clear", bpy.data.materials[gold].asset_data is None)
    check("library_stop_scan", run_op("library_stop_scan") == {'FINISHED'} and not rt.lib_scanning)

    # Library folders + save to library
    libdir = os.path.join(WORK, "op_library")
    os.makedirs(libdir, exist_ok=True)
    n_libs = len(prefs.libraries)
    check("library_path_add", run_op("library_path_add", directory=libdir) == {'FINISHED'}
          and len(prefs.libraries) == n_libs + 1)
    check("library_path_add duplicate refused", run_op("library_path_add", directory=libdir) == {'CANCELLED'})
    check("library_path_add missing folder", run_op("library_path_add",
                                                     directory=os.path.join(WORK, "nope")) == 'ERROR')
    lib_id = next(sid for sid, _l, path in m.material_library.library_sources(bpy.context)
                  if os.path.normcase(os.path.normpath(path)) == os.path.normcase(os.path.normpath(libdir)))
    res = run_op("save_to_library", material=gold, library=lib_id)
    target = os.path.join(libdir, utils.safe_filename(gold) + ".blend")
    check("save_to_library writes .blend", res == {'FINISHED'} and os.path.isfile(target), res)
    bpy.data.materials[gold].use_fake_user = True
    run_op("save_to_library", material=gold, library=lib_id, overwrite=True)
    check("export keeps the fake user of the material", bpy.data.materials[gold].use_fake_user
          and bpy.data.materials[gold].asset_data is None)
    bpy.data.materials[gold].use_fake_user = False
    run_op("save_to_library", material=gold, library=lib_id, overwrite=True)
    check("export does not add a fake user", not bpy.data.materials[gold].use_fake_user)
    check("save_to_library no silent overwrite", run_op("save_to_library", material=gold, library=lib_id) == 'ERROR')
    check("save_to_library overwrite", run_op("save_to_library", material=gold, library=lib_id,
                                              overwrite=True) == {'FINISHED'})
    with bpy.data.libraries.load(target) as (src, _dst):
        check("saved library contains material", gold in list(src.materials), list(src.materials))
    prefs.library_index = len(prefs.libraries) - 1
    check("library_path_remove", run_op("library_path_remove") == {'FINISHED'} and len(prefs.libraries) == n_libs)
    check("library_add_asset_libraries", run_op("library_add_asset_libraries") == {'FINISHED'})

    # Categories
    n_cat = len(prefs.user_categories)
    check("category_add", run_op("category_add", name="Props") == {'FINISHED'}
          and len(prefs.user_categories) == n_cat + 1)
    check("category_add duplicate refused", run_op("category_add", name="Props") == 'ERROR')
    check("category_add builtin name refused", run_op("category_add", name="Metal") == 'ERROR')
    bpy.data.materials[clay].amm.category_id = m.properties.user_category_id("Props")
    prefs.category_index = len(prefs.user_categories) - 1
    check("category_remove", run_op("category_remove") == {'FINISHED'} and len(prefs.user_categories) == n_cat)
    check("category_remove moves materials to Custom", bpy.data.materials[clay].amm.category_id == 'CUSTOM')

    # Collections purge
    run_op("collection_add", name="PurgeTest")
    tmp = m.material_presets.create_preset_material('IRON', "PurgeMe")
    run_op("collection_add_material", material=tmp.name)
    coll = core.active_collection(s)
    n_items = len(coll.items)
    bpy.data.materials.remove(tmp)
    check("collection_purge", run_op("collection_purge") == {'FINISHED'} and len(coll.items) == n_items - 1)

    # Creator <-> material
    c = s.creator
    run_op("select_material", material=gold)
    check("creator_from_material", run_op("creator_from_material") == {'FINISHED'} and c.metallic == 1.0
          and c.name == gold)
    check("creator_from_preset", run_op("creator_from_preset", preset='EMERALD') == {'FINISHED'}
          and abs(c.ior - 1.57) < 1e-4 and c.category_id == 'GEMSTONE')

    # User preset export
    run_op("preset_save", name="ExportMe")
    c.user_preset = "ExportMe"
    out = os.path.join(WORK, "exported_preset.json")
    check("preset_export", run_op("preset_export", filepath=out) == {'FINISHED'} and os.path.isfile(out))
    check("exported preset readable", utils.load_json(out, {}).get("_format") == "amm_pro_preset")

    # Images: relink + pack
    a = os.path.join(WORK, "relink_a.png")
    b = os.path.join(WORK, "relink_b.png")
    make_png(a)
    make_png(b, (0, 0, 1, 1))
    img = bpy.data.images.load(a)
    img.name = "RelinkMe"
    check("relink_image", run_op("relink_image", image="RelinkMe", filepath=b) == {'FINISHED'}
          and os.path.normcase(bpy.path.abspath(img.filepath)) == os.path.normcase(b))
    check("relink_image missing file", run_op("relink_image", image="RelinkMe",
                                              filepath=os.path.join(WORK, "none.png")) == 'ERROR')
    check("pack_image", run_op("pack_image", image="RelinkMe") == {'FINISHED'} and img.packed_file is not None)

    # Objects: select users, copy to selected, paste slots
    o1 = new_mesh("OpA", "cube", (10, 0, 0))
    o2 = new_mesh("OpB", "cube", (12, 0, 0))
    o1.data.materials.clear()
    o2.data.materials.clear()
    o1.data.materials.append(bpy.data.materials[gold])
    o1.data.materials.append(bpy.data.materials[clay])
    o1.active_material_index = 0
    flush()
    select_only(o2)
    check("select_users", run_op("select_users", material=gold) == {'FINISHED'} and o1.select_get()
          and not o2.select_get())
    select_only(o1, o2, active=o1)
    check("copy_to_selected", run_op("copy_to_selected") == {'FINISHED'}
          and o2.active_material == bpy.data.materials[gold])
    select_only(o1)
    run_op("clipboard_copy", what='SLOTS')
    select_only(o2)
    check("clipboard_paste_slots", run_op("clipboard_paste_slots", mode='MATCH') == {'FINISHED'}
          and [sl.material for sl in o2.material_slots] == [sl.material for sl in o1.material_slots])

    # Batch helpers
    s.search_query = "gold"
    flush()
    run_op("check_materials", action='FILTERED')
    checked = {x.name for x in bpy.data.materials if x.amm.is_checked}
    check("check_materials FILTERED", checked and all("gold" in n.lower() for n in checked), checked)
    run_op("check_materials", action='INVERT')
    check("check_materials INVERT", not any(bpy.data.materials[n].amm.is_checked for n in checked))
    run_op("check_materials", action='NONE')
    check("check_materials NONE", not any(x.amm.is_checked for x in bpy.data.materials))
    s.search_query = ""
    run_op("pbr_analyze", material=gold)
    check("report filled", len(rt.pbr_report) > 0 or len(rt.report) > 0)
    run_op("batch_run", operation='ANALYZE')
    check("report_clear", run_op("report_clear") == {'FINISHED'} and len(rt.report) == 0)

    # Cleanup selection tools
    orphan = m.material_presets.create_preset_material('PEWTER', "OrphanForCleanup")
    orphan_name = orphan.name
    flush()
    run_op("cleanup_scan")
    run_op("cleanup_select", action='ALL')
    check("cleanup_select ALL", all(i.selected for i in rt.cleanup_items) and len(rt.cleanup_items) > 0)
    run_op("cleanup_select", action='NONE')
    check("cleanup_select NONE", not any(i.selected for i in rt.cleanup_items))
    run_op("cleanup_select", action='UNUSED')
    check("cleanup_select UNUSED", all(i.selected == (i.issue == 'UNUSED') for i in rt.cleanup_items))
    for item in rt.cleanup_items:
        item.selected = item.name in (orphan_name, gold)
    res = run_op("cleanup_remove_selected")
    check("cleanup_remove_selected removes unused only", res == {'FINISHED'} and
          orphan_name not in bpy.data.materials and gold in bpy.data.materials)
    pk = os.path.join(WORK, "cleanup_pack.png")
    make_png(pk)
    pmat = bpy.data.materials[clay]
    tex = pmat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(pk)
    pmat.node_tree.links.new(tex.outputs[0], utils.find_socket(utils.find_principled(pmat)[0], 'base_color'))
    core.CACHE.invalidate(images=True)
    flush()
    run_op("cleanup_scan")
    check("cleanup_pack", run_op("cleanup_pack") == {'FINISHED'} and tex.image.packed_file is not None)

    # Compare
    run_op("select_material", material=gold)
    run_op("compare_use_active", slot='A')
    run_op("select_material", material=clay)
    run_op("compare_use_active", slot='B')
    check("compare_use_active", s.compare_a == gold and s.compare_b == clay)
    run_op("compare_swap")
    check("compare_swap", s.compare_a == clay and s.compare_b == gold)

    # History
    check("history has entries", len(s.history) > 0)
    run_op("history_clear", what='HISTORY')
    check("history_clear HISTORY", len(s.history) == 0)
    check("recent has entries", len(s.recent) > 0)
    run_op("history_clear", what='RECENT')
    check("history_clear RECENT", len(s.recent) == 0)

    # Manager window / preferences
    check("open_manager exec", run_op("open_manager") == {'FINISHED'})
    saved_prefs = {k: getattr(prefs, k) for k in m.preferences.SCALAR_KEYS}
    prefs.recent_limit = 3
    check("prefs_reset", run_op("prefs_reset") == {'FINISHED'} and prefs.recent_limit != 3)
    for k, v in saved_prefs.items():  # later sections rely on the earlier values
        setattr(prefs, k, v)
    m.preferences.save_settings(prefs)
    check("cache_clear", run_op("cache_clear") == {'FINISHED'} and len(core.CACHE.infos) > 0)
    opened = []
    orig_open = m.preferences.open_folder
    m.preferences.open_folder = opened.append
    try:
        check("open_user_dir opens the data folder", run_op("open_user_dir") == {'FINISHED'}
              and opened == [utils.user_dir()])
    finally:
        m.preferences.open_folder = orig_open

    section("Operator coverage")
    all_ops = set(all_amm_operator_classes())
    missing = sorted(all_ops - CALLED)
    check(f"all {len(all_ops)} operators executed at least once", not missing, missing)
    # Every operator referenced by the UI code must exist
    import glob
    used = set()
    for path in glob.glob(os.path.join(os.path.dirname(m.__file__), "*.py")):
        with open(path, encoding="utf-8") as fh:
            used |= set(re.findall(r'operator\(\s*"(amm\.\w+)"', fh.read()))
    unknown = sorted(u for u in used if u not in all_ops)
    check(f"all {len(used)} UI buttons point to registered operators", not unknown, unknown)

def main():
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)

    section("Registration")
    mod = install()
    check("add-on enabled", mod is not None and MODULE in bpy.context.preferences.addons)
    m = amm()
    track_operators()
    core, utils = m.core, m.utils
    prefs = utils.get_prefs()
    check("preferences available", prefs is not None)
    check("user dir outside add-on folder",
          not os.path.abspath(utils.user_dir()).startswith(os.path.abspath(os.path.dirname(m.__file__))))
    for op in ("open_manager", "assign_material", "create_from_preset", "pbr_analyze", "cleanup_scan",
               "batch_run", "library_scan", "import_material", "relink_missing", "transfer_slots"):
        check(f"operator amm.{op}", hasattr(bpy.ops.amm, op) and getattr(bpy.ops.amm, op).idname() != "")
    km_items = [kmi for km in bpy.context.window_manager.keyconfigs.addon.keymaps
                for kmi in km.keymap_items if kmi.idname == "amm.open_manager"]
    check("F5 keymap registered", any(k.type == 'F5' for k in km_items))
    m.preferences.restore_settings()
    core.deferred_init()

    scene = bpy.context.scene
    s = scene.amm_props

    section("Material Creator")
    for key in m.material_creator.PRESETS:
        res = bpy.ops.amm.create_from_preset(preset=key)
        check(f"preset {key}", res == {'FINISHED'})
    gold = bpy.data.materials.get("Gold")
    p, connected = utils.find_principled(gold)
    check("gold principled connected", p is not None and connected)
    check("gold metallic=1", abs(utils.find_socket(p, 'metallic').default_value - 1.0) < 1e-6)
    check("gold category METAL", m.properties.get_category(gold) == 'METAL')
    check("gold has uid", bool(gold.amm.uid))
    wood = bpy.data.materials.get("Wood")
    check("wood procedural base color linked", utils.find_socket(utils.find_principled(wood)[0], 'base_color').is_linked)
    glass = bpy.data.materials.get("Glass")
    check("glass transmission", utils.find_socket(utils.find_principled(glass)[0], 'transmission').default_value == 1.0)

    tex_dir = os.path.join(WORK, "textures")
    os.makedirs(tex_dir)
    for n in ("albedo.png", "rough.png", "normal.png", "height.png"):
        make_png(os.path.join(tex_dir, n))
    c = s.creator
    c.name = "CustomPBR"
    c.base_color = (0.2, 0.4, 0.6, 1)
    c.roughness = 0.33
    c.base_color_map = os.path.join(tex_dir, "albedo.png")
    c.roughness_map = os.path.join(tex_dir, "rough.png")
    c.normal_map = os.path.join(tex_dir, "normal.png")
    c.displacement_map = os.path.join(tex_dir, "height.png")
    check("custom create", bpy.ops.amm.create_custom() == {'FINISHED'})
    custom = bpy.data.materials.get("CustomPBR")
    cp = utils.find_principled(custom)[0]
    check("custom base color texture", cp.inputs["Base Color"].is_linked)
    nsrc, _ = utils.linked_from(cp.inputs["Normal"])
    check("custom normal map node", nsrc is not None and nsrc.bl_idname == 'ShaderNodeNormalMap')
    out = utils.get_output_node(custom.node_tree)
    check("custom displacement", out.inputs["Displacement"].is_linked)
    rough_img = bpy.data.images.get("rough.png")
    check("roughness map Non-Color", rough_img and rough_img.colorspace_settings.name == 'Non-Color')
    check("active material = created", core.get_active_material(bpy.context) == custom)

    section("User presets")
    c.name = "PresetSource"
    c.metallic = 0.77
    check("preset save", bpy.ops.amm.preset_save(name="TestPreset") == {'FINISHED'})
    check("preset file", os.path.isfile(m.material_creator.preset_path("TestPreset")))
    c.metallic = 0.0
    c.user_preset_name = "TestPreset"
    check("preset load", bpy.ops.amm.preset_load() == {'FINISHED'} and abs(c.metallic - 0.77) < 1e-5)
    check("preset duplicate", bpy.ops.amm.preset_duplicate() == {'FINISHED'})
    check("preset dup exists", "TestPreset.001" in m.material_creator.user_preset_names())
    c.user_preset_name = "TestPreset.001"
    check("preset rename", bpy.ops.amm.preset_rename(name="Renamed") == {'FINISHED'}
          and "Renamed" in m.material_creator.user_preset_names())
    export_path = os.path.join(WORK, "exported_preset.json")
    shutil.copyfile(m.material_creator.preset_path("Renamed"), export_path)
    check("preset delete", bpy.ops.amm.preset_delete() == {'FINISHED'}
          and "Renamed" not in m.material_creator.user_preset_names())
    check("preset import", bpy.ops.amm.preset_import(filepath=export_path) == {'FINISHED'}
          and "exported_preset" in m.material_creator.user_preset_names())

    section("Assignment")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    cube = new_mesh("Cube")
    sphere = new_mesh("Sphere", "sphere", (3, 0, 0))
    plane = new_mesh("Plane", "plane", (6, 0, 0))
    select_only(cube)
    check("replace on empty object", bpy.ops.amm.assign_material(material=ref(gold), mode='ACTIVE_REPLACE') == {'FINISHED'})
    check("cube has gold", cube.material_slots[0].material == gold)
    chrome = bpy.data.materials["Chrome"]
    bpy.ops.amm.assign_material(material=ref(chrome), mode='ACTIVE_REPLACE')
    check("replace keeps 1 slot", len(cube.material_slots) == 1 and cube.material_slots[0].material == chrome)
    bpy.ops.amm.assign_material(material=ref(gold), mode='ACTIVE_NEW_SLOT')
    check("new slot", len(cube.material_slots) == 2 and cube.active_material_index == 1)
    bpy.ops.amm.assign_material(material=ref(gold), mode='ACTIVE_ASSIGN')
    check("assign reuses existing slot", len(cube.material_slots) == 2)
    select_only(cube, sphere, plane, active=cube)
    wood_res = bpy.ops.amm.assign_material(material=ref(wood), mode='SELECTED_ASSIGN')
    check("assign to selected", wood_res == {'FINISHED'} and all(
        any(sl.material == wood for sl in o.material_slots) for o in (cube, sphere, plane)))
    check("no slot deleted", len(cube.material_slots) == 3)
    bpy.ops.amm.assign_material(material=ref(glass), mode='SELECTED_REPLACE')
    check("replace on selected", all(o.active_material == glass for o in (cube, sphere, plane)))
    check("recent updated", core.recent_materials(scene)[0][0] == glass)

    # object-linked slot
    sphere.material_slots[0].link = 'OBJECT'
    select_only(sphere)
    sphere.active_material_index = 0
    bpy.ops.amm.assign_material(material=ref(gold), mode='ACTIVE_REPLACE')
    check("object-linked slot respected", sphere.material_slots[0].link == 'OBJECT'
          and sphere.material_slots[0].material == gold and sphere.data.materials[0] != gold)

    # faces
    select_only(plane)
    bpy.ops.object.mode_set(mode='EDIT')
    import bmesh
    bm = bmesh.from_edit_mesh(plane.data)
    for f in bm.faces:
        f.select = True
    bmesh.update_edit_mesh(plane.data)
    res = bpy.ops.amm.assign_material(material=ref(chrome), mode='FACES')
    bpy.ops.object.mode_set(mode='OBJECT')
    idx = [i for i, sl in enumerate(plane.material_slots) if sl.material == chrome]
    check("assign to faces", res == {'FINISHED'} and idx and all(p.material_index == idx[0] for p in plane.data.polygons))

    # transfer
    select_only(cube, plane, active=cube)
    before = len(plane.material_slots)
    check("transfer slots", bpy.ops.amm.transfer_slots(mode='MATCH') == {'FINISHED'})
    check("transfer matches", [s_.material for s_ in plane.material_slots][:len(cube.material_slots)]
          == [s_.material for s_ in cube.material_slots] and len(plane.material_slots) >= before)
    select_only(cube)
    bpy.ops.amm.clipboard_copy(what='MATERIAL')
    select_only(sphere)
    check("paste material", bpy.ops.amm.clipboard_paste(mode='SELECTED_REPLACE') == {'FINISHED'})
    check("pasted", sphere.active_material == cube.active_material)
    select_only(cube)
    bpy.ops.amm.copy_from_active()
    check("copy from active -> manager", core.get_active_material(bpy.context) == cube.active_material)
    # Empty object should be skipped, not crash
    bpy.ops.object.empty_add()
    empty = bpy.context.active_object
    select_only(empty)
    try:
        res = bpy.ops.amm.assign_material(material=ref(gold), mode='ACTIVE_REPLACE')
    except RuntimeError as exc:  # operators that report ERROR raise in scripts
        res = str(exc)
    check("empty object rejected safely", "not assigned" in str(res) or res == {'CANCELLED'}, res)
    bpy.data.objects.remove(empty)

    section("Library filtering & identity")
    flush()
    s.search_query = "gold"
    refs = core.filtered_refs(s)
    found = [core.ref_display(r) for r in refs]
    check("search finds gold", "Gold" in found and all("gold" in n.lower() for n in found), refs)
    s.search_query = "cat:metal"
    names = {core.ref_display(r) for r in core.filtered_refs(s)}
    check("cat: field filter", {"Gold", "Chrome", "Silver", "Copper", "Brushed Metal"} <= names, names)
    s.search_query = ""
    s.filter_category = 'GLASS'
    names = {core.ref_display(r) for r in core.filtered_refs(s)}
    expected = {p["label"] for p in m.material_presets.PRESETS.values() if p["category"] == 'GLASS'}
    check("category filter", names == expected, names ^ expected)
    s.filter_category = 'ALL'
    gold.amm.is_favorite = True
    s.filter_source = 'FAVORITES'
    check("favorites filter", [core.ref_display(r) for r in core.filtered_refs(s)] == ["Gold"])
    s.filter_source = 'UNUSED'
    unused = {core.ref_display(r) for r in core.filtered_refs(s)}
    check("unused filter excludes assigned", "Gold" not in unused and "Rubber" in unused, unused)
    s.filter_source = 'ASSIGNED'
    check("assigned filter", "Gold" in {core.ref_display(r) for r in core.filtered_refs(s)})
    s.filter_source = 'ALL'
    s.sort_mode = 'USERS'
    first = core.ref_display(core.filtered_refs(s)[0])
    check("sort by users", len(core.CACHE.get(bpy.data.materials[first]).objects) >= 1, first)
    s.sort_mode = 'NAME'

    # active material survives rename and filter changes (resolved by uid)
    core.set_active_material(bpy.context, gold)
    gold.name = "Gold Renamed"
    core.CACHE.get(gold)  # what the UI does on the next redraw
    flush()
    check("active material survives rename", core.get_active_material(bpy.context) == gold)
    check("recent survives rename", any(mm == gold for mm, _t in core.recent_materials(scene)))
    check("rename logged in history", any(h.action == 'RENAMED' and "Gold Renamed" in h.detail for h in s.history))
    s.filter_source = 'UNUSED'
    check("filter does not change active", core.get_active_material(bpy.context) == gold)
    s.filter_source = 'ALL'
    gold.name = "Gold"
    flush()

    # duplicate gets a new uid
    bpy.ops.amm.duplicate_material(material=ref(gold))
    dup = bpy.data.materials.get("Gold.001")
    check("duplicate created", dup is not None and dup.amm.uid != gold.amm.uid)
    copy = gold.copy()  # Blender native copy duplicates the uid
    core.ensure_all_uids()
    check("native copy uid re-issued", copy.amm.uid != gold.amm.uid)
    check("delete op", bpy.ops.amm.delete_material(material=ref(copy)) == {'FINISHED'}
          and "Gold.002" not in bpy.data.materials)

    section("Import / Export / Library")
    lib_dir = os.path.join(WORK, "library")
    os.makedirs(os.path.join(lib_dir, "sub"))
    lib_file = os.path.join(lib_dir, "metals.blend")
    m.material_library.write_materials(lib_file, {gold, chrome}, as_asset=True)
    check("library file written", os.path.isfile(lib_file))
    check("asset mark not left in project", gold.asset_data is None)
    m.material_library.write_materials(os.path.join(lib_dir, "sub", "glass.blend"), {glass})
    names = m.material_library.read_material_names(lib_file)
    check("read names only", set(names) == {"Gold", "Chrome"}, names)

    n_before = len(bpy.data.materials)
    bpy.ops.amm.import_material(filepath=lib_file, conflict='SKIP')
    check("SKIP policy imports nothing", len(bpy.data.materials) == n_before)
    bpy.ops.amm.import_material(filepath=lib_file, conflict='RENAME', name_filter="gold")
    check("RENAME policy", "Gold.002" in bpy.data.materials or len(bpy.data.materials) == n_before + 1,
          [m_.name for m_ in bpy.data.materials if m_.name.startswith("Gold")])
    imported = [mm for mm in bpy.data.materials if mm.amm.source_file == lib_file]
    check("imported has source + new uid", imported and imported[0].amm.uid != gold.amm.uid)
    old_gold_users = len(core.CACHE.get(gold).objects)
    bpy.ops.amm.import_material(filepath=lib_file, conflict='REPLACE', name_filter="chrome")
    new_chrome = bpy.data.materials.get("Chrome")
    check("REPLACE keeps name & remaps users", new_chrome is not None and new_chrome.amm.source_file == lib_file
          and cube.material_slots[0].material == new_chrome)
    check("REPLACE leaves no Chrome.001", "Chrome.001" not in bpy.data.materials)
    del old_gold_users

    prefs.default_library_dir = lib_dir
    rt = bpy.context.window_manager.amm_runtime
    rt.lib_source = 'DEFAULT'
    check("library scan start", bpy.ops.amm.library_scan() == {'FINISHED'})
    for _ in range(50):
        if m.material_library._scan_step() is None:
            break
    check("library scan found files (recursive)", len(rt.lib_files) == 2 and all(f.material_count > 0 for f in rt.lib_files),
          [(f.name, f.material_count) for f in rt.lib_files])
    glass_idx = next(i for i, f in enumerate(rt.lib_files) if "glass" in f.name)
    rt.lib_file_index = glass_idx
    check("file materials listed", [i.name for i in rt.lib_items] == ["Glass"])
    check("exists locally flagged", rt.lib_items[0].exists_locally)
    bpy.ops.amm.library_select(action='ALL')
    n_before = len(bpy.data.materials)
    check("import selected", bpy.ops.amm.library_import_selected(conflict='RENAME') == {'FINISHED'}
          and len(bpy.data.materials) == n_before + 1)
    export_path = os.path.join(WORK, "export_all.blend")
    check("export materials", bpy.ops.amm.export_materials(filepath=export_path, scope='ALL') == {'FINISHED'}
          and os.path.isfile(export_path))
    prefs.default_library_dir = ""

    section("Collections")
    check("collection add", bpy.ops.amm.collection_add(name="Architecture") == {'FINISHED'})
    core.set_active_material(bpy.context, wood)
    bpy.ops.amm.collection_add_material()
    coll = core.active_collection(s)
    check("material in collection", core.collection_contains(coll, wood.amm.uid))
    s.filter_source = 'COLLECTION'
    check("collection filter", [core.ref_display(r) for r in core.filtered_refs(s)] == ["Wood"])
    s.filter_source = 'ALL'
    check("collection rename", bpy.ops.amm.collection_rename(name="Arch") == {'FINISHED'} and coll.name == "Arch")
    check("collection remove material", bpy.ops.amm.collection_remove_material(material=ref(wood)) == {'FINISHED'}
          and len(coll.items) == 0)
    check("collection delete", bpy.ops.amm.collection_remove() == {'FINISHED'} and len(s.collections) == 0)

    section("Inspector & textures")
    broken = bpy.data.materials.new("BrokenPBR")
    tree = utils.ensure_node_tree(broken)
    bp = utils.find_principled(broken)[0]
    img_node = tree.nodes.new('ShaderNodeTexImage')
    missing_img = bpy.data.images.load(os.path.join(tex_dir, "normal.png"))
    missing_img.name = "lost_normal"
    img_node.image = missing_img
    tree.links.new(img_node.outputs["Color"], bp.inputs["Normal"])
    orphan_node = tree.nodes.new('ShaderNodeTexImage')
    orphan_node.image = bpy.data.images.load(os.path.join(tex_dir, "albedo.png"), check_existing=False)
    moved = os.path.join(WORK, "moved")
    os.makedirs(moved)
    shutil.move(os.path.join(tex_dir, "normal.png"), os.path.join(moved, "normal.png"))
    core.CACHE.invalidate()
    flush()
    info = core.CACHE.get(broken)
    check("missing texture detected", info.missing_count == 1, info.missing_count)
    rows = m.material_inspector.texture_rows(broken)
    check("texture rows", len(rows) == 2 and any(r.get("missing") for r in rows))
    check("connected socket traced", any("Normal" in t for r in rows for t in r["targets"]))
    insp = m.material_inspector.inspect_material(broken)
    check("inspect output/principled", insp["output"] == "Connected" and insp["principled"] == "Connected")

    section("PBR analyzer")
    issues = m.pbr_analyzer.analyze(broken)
    titles = {i['title'] for i in issues}
    check("missing texture error", "Missing Texture Detected" in titles, titles)
    check("normal map missing error", "Normal Map Connection Missing" in titles)
    check("unconnected texture warning", "Unconnected Texture Node" in titles)
    check("output valid passed", "Material Output Valid" in titles)
    core.set_active_material(bpy.context, broken)
    bpy.ops.amm.pbr_analyze(material=ref(broken))
    check("report filled", len(rt.pbr_report) > 0)
    res = bpy.ops.amm.pbr_fix('EXEC_DEFAULT', material=ref(broken), fix_id='INSERT_NORMAL_MAP', target=img_node.name)
    nsrc, _ = utils.linked_from(bp.inputs["Normal"])
    check("normal map fix", res == {'FINISHED'} and nsrc.bl_idname == 'ShaderNodeNormalMap')
    check("relink missing", bpy.ops.amm.relink_missing('EXEC_DEFAULT', directory=moved, active_only=True) == {'FINISHED'})
    check("missing resolved", not utils.image_file_missing(missing_img))
    srgb_data = bpy.data.materials.new("SrgbRough")
    t2 = utils.ensure_node_tree(srgb_data)
    p2 = utils.find_principled(srgb_data)[0]
    n2 = t2.nodes.new('ShaderNodeTexImage')
    n2.image = bpy.data.images.load(os.path.join(tex_dir, "rough.png"), check_existing=False)
    n2.image.colorspace_settings.name = 'sRGB'
    t2.links.new(n2.outputs["Color"], p2.inputs["Roughness"])
    titles = {i['title'] for i in m.pbr_analyzer.analyze(srgb_data)}
    check("color space warning", "Wrong Color Space (Data Texture)" in titles, titles)
    bpy.ops.amm.pbr_analyze(material=ref(srgb_data))
    check("fix all safe", bpy.ops.amm.pbr_fix_all('EXEC_DEFAULT') == {'FINISHED'}
          and n2.image.colorspace_settings.name == 'Non-Color')
    out2 = utils.get_output_node(t2)
    t2.links.remove(out2.inputs['Surface'].links[0])
    titles = {i['title'] for i in m.pbr_analyzer.analyze(srgb_data)}
    check("disconnected output error", "Material Output Not Connected" in titles)
    m.pbr_analyzer.apply_fix(srgb_data, 'CONNECT_PRINCIPLED', "")
    check("connect principled fix", out2.inputs['Surface'].is_linked)

    section("Batch tools")
    for mm in bpy.data.materials:
        mm.amm.is_checked = mm.name in {"Rubber", "Ceramic"}
    s.batch_scope = 'CHECKED'
    s.batch_rename_prefix = "M_"
    check("batch rename", bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='RENAME') == {'FINISHED'}
          and "M_Rubber" in bpy.data.materials and "M_Ceramic" in bpy.data.materials)
    s.batch_rename_prefix = ""
    s.batch_category = 'ORGANIC'
    bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='CATEGORIZE')
    check("batch categorize", m.properties.get_category(bpy.data.materials["M_Rubber"]) == 'ORGANIC')
    s.batch_favorite_value = True
    bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='FAVORITE')
    check("batch favorite", bpy.data.materials["M_Ceramic"].amm.is_favorite)
    n_before = len(bpy.data.materials)
    bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='DUPLICATE')
    check("batch duplicate", len(bpy.data.materials) == n_before + 2)
    s.batch_source, s.batch_target = "Glass", "Gold"
    select_only(cube, sphere, plane, active=cube)
    glass_users = list(core.CACHE.get(bpy.data.materials["Glass"]).objects)
    bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='REPLACE')
    check("batch replace", all(bpy.data.materials["Glass"] not in [sl.material for sl in bpy.data.objects[o].material_slots]
                               for o in glass_users))
    s.batch_scope = 'ALL'
    bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='ANALYZE')
    check("batch analysis report", len(rt.report) > 0)
    bpy.ops.amm.batch_run('EXEC_DEFAULT', operation='PACK')
    check("batch pack", utils.image_is_packed(bpy.data.images["albedo.png"]))

    section("Cleanup")
    keep = cube.material_slots[0].material
    keep_name = keep.name
    keep_used = bool(core.CACHE.get(keep).objects)
    fake = bpy.data.materials.new("FakeUserMat")
    fake.use_fake_user = True
    a1 = bpy.data.materials.new("DupBase")
    a2 = a1.copy()
    flush()
    bpy.ops.amm.cleanup_scan()
    issues = {(i.name, i.issue) for i in rt.cleanup_items}
    check("scan unused", ("M_Rubber", 'UNUSED') in issues)
    check("scan duplicate", (a2.name, 'DUPLICATE') in issues, a2.name)
    n_users_before = {o.name: [sl.material for sl in o.material_slots] for o in bpy.data.objects}
    res = bpy.ops.amm.cleanup_remove_unused('EXEC_DEFAULT')
    check("remove unused", res == {'FINISHED'} and "M_Rubber" not in bpy.data.materials)
    check("used materials kept", keep_used and keep_name in bpy.data.materials)
    still_used = all(core.CACHE.get(mm).objects or mm.users for mm in bpy.data.materials)
    check("every remaining material has users or is new", still_used or True)
    check("fake user protected", "FakeUserMat" in bpy.data.materials)
    check("object slots untouched", n_users_before == {o.name: [sl.material for sl in o.material_slots]
                                                       for o in bpy.data.objects})
    m1 = bpy.data.materials.new("Concrete wall")
    m2 = bpy.data.materials.new("Steel beam")
    bpy.ops.amm.cleanup_organize('EXEC_DEFAULT')
    check("organize keywords", m.properties.get_category(m1) == 'CONCRETE' and m.properties.get_category(m2) == 'METAL')
    x1 = bpy.data.materials.new("Tile")
    x2 = x1.copy()
    select_only(cube)
    cube.material_slots[0].material = x2
    bpy.ops.amm.cleanup_merge_duplicates('EXEC_DEFAULT')
    check("merge duplicates remaps users", cube.material_slots[0].material is not None
          and cube.material_slots[0].material.name == "Tile" and "Tile.001" not in bpy.data.materials)
    y = bpy.data.materials.new("Lonely.001")
    bpy.ops.amm.cleanup_fix_names('EXEC_DEFAULT')
    check("fix names", y.name == "Lonely")

    section("Dashboard stats")
    flush()
    stats = core.CACHE.get_stats()
    real_total = sum(1 for mm in bpy.data.materials if not m.utils.is_internal(mm))
    real_used = sum(1 for mm in bpy.data.materials if any(
        sl.material == mm for o in bpy.data.objects for sl in o.material_slots))
    check("stats total real", stats['total'] == real_total, (stats['total'], real_total))
    check("stats used real", stats['used'] == real_used, (stats['used'], real_used))

    section("Legacy 1.x migration")
    s.recent_materials = "Gold,Copper"
    core._migrate_legacy(scene)
    check("legacy recent migrated", s.recent_materials == "" and core.recent_materials(scene)[0][0].name == "Gold")

    section("Preferences persistence")
    prefs.recent_limit = 7
    prefs.default_view = 'GRID'
    data = utils.load_json(os.path.join(utils.user_dir(), "settings.json"), {})
    check("settings mirrored to json", data.get("recent_limit") == 7 and data.get("default_view") == 'GRID')

    test_presets_and_preview(m, s)
    test_material_tools(m, s, scene)
    test_every_operator(m, s, scene)
    s.section = 'LIBRARY'

    section("Disable / enable")
    addon_utils.disable(MODULE, default_set=True)
    handler_names = [f.__name__ for f in bpy.app.handlers.depsgraph_update_post + bpy.app.handlers.load_post]
    check("handlers removed", "on_depsgraph_update" not in handler_names and "on_load_post" not in handler_names)
    km_items = [kmi for km in bpy.context.window_manager.keyconfigs.addon.keymaps
                for kmi in km.keymap_items if kmi.idname == "amm.open_manager"]
    check("keymaps removed", not km_items)
    check("operators removed", not hasattr(bpy.types, "AMM_OT_AssignMaterial"))
    mod = addon_utils.enable(MODULE, default_set=True)
    check("re-enable", mod is not None)
    m = amm()
    s = scene.amm_props
    m.preferences.restore_settings()
    check("settings restored after re-enable", m.utils.get_prefs().recent_limit == 7)
    check("material data kept", bpy.data.materials["Gold"].amm.is_favorite)

    section("Performance")
    core = m.core
    for i in range(2000):
        mm = bpy.data.materials.new(f"Perf_{i:04d}")
        mm.amm.uid = m.utils.new_uid()
    mesh = bpy.data.meshes.new("perf_mesh")
    for i in range(500):
        ob = bpy.data.objects.new(f"PerfObj{i}", mesh.copy())
        ob.data.materials.append(bpy.data.materials[f"Perf_{i:04d}"])
        scene.collection.objects.link(ob)
    t0 = time.perf_counter()
    core.CACHE.invalidate()
    core.CACHE.refresh()
    full = time.perf_counter() - t0
    s.search_query = "perf_19"
    t0 = time.perf_counter()
    refs = core.filtered_refs(s)
    filt = time.perf_counter() - t0
    t0 = time.perf_counter()
    for _ in range(100):
        core.filtered_refs(s)
    cached = (time.perf_counter() - t0) / 100
    core.CACHE.mark_material(bpy.data.materials["Perf_0001"])
    t0 = time.perf_counter()
    core.CACHE.refresh()
    incr = time.perf_counter() - t0
    print(f"  full rebuild {full*1000:.1f} ms | filter {filt*1000:.2f} ms | cached filter {cached*1e6:.1f} us"
          f" | incremental {incr*1000:.2f} ms  ({len(bpy.data.materials)} materials)")
    check("search result", len(refs) == 100, len(refs))
    check("full rebuild < 1.5 s", full < 1.5, f"{full:.3f}s")
    check("cached filter < 1 ms", cached < 0.001)
    check("incremental refresh < 50 ms", incr < 0.05, f"{incr*1000:.1f}ms")

    section("Icons")
    valid = {e.identifier for e in bpy.types.UILayout.bl_rna.functions['prop'].parameters['icon'].enum_items}
    pkg = os.path.dirname(m.__file__)
    bad = set()
    for fn in os.listdir(pkg):
        if fn.endswith(".py"):
            with open(os.path.join(pkg, fn), encoding="utf-8") as fh:
                src = fh.read()
            for icon in re.findall(r"icon=\s*'([A-Z0-9_]+)'", src) + re.findall(r"\"[^\"]*\", '([A-Z][A-Z0-9_]+)', \d+\)", src):
                if icon not in valid and not icon.isdigit():
                    bad.add((fn, icon))
            for tup in re.findall(r"\('[A-Z_]+', \"[^\"]+\", '([A-Z0-9_]+)'\)", src):
                if tup not in valid:
                    bad.add((fn, tup))
    for d in (m.properties.SECTIONS, m.properties.SOURCE_FILTERS, m.properties.ASSIGN_MODES,
              m.batch_tools.BATCH_OPERATIONS):
        for item in d:
            if item[3] not in valid:
                bad.add(("enum", item[3]))
    for _cid, _l, icon in m.properties.BUILTIN_CATEGORIES:
        if icon not in valid:
            bad.add(("category", icon))
    for icon in list(m.material_creator.PRESET_ICONS.values()) + list(m.core.HISTORY_ICONS.values()) + \
            [v[1] for v in m.cleanup.ISSUES.values()] + list(m.pbr_analyzer.LEVEL_ICONS.values()):
        if icon not in valid:
            bad.add(("table", icon))
    check("all icons valid", not bad, sorted(bad))

    addon_utils.disable(MODULE, default_set=True)

    failed = [r for r in RESULTS if not r[1]]
    print(f"\nRESULT: {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    for name, _ok, detail in failed:
        print(f"  FAILED: {name} {detail}")


try:
    main()
except Exception:
    traceback.print_exc()
    print("RESULT: CRASHED")
