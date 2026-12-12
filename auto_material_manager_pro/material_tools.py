# SPDX-License-Identifier: GPL-3.0-or-later
"""Material tools: edge wear & grime, PBR texture set import, baking to textures,
material variations, preset favorites / recently used presets."""

import colorsys
import os
import random
import re

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty
from bpy.types import Operator

from . import core, utils
from .material_presets import PRESETS, search_presets

# ---------------------------------------------------------------------------
# Preset favorites & recently used presets (user folder, shared between projects)
# ---------------------------------------------------------------------------

RECENT_PRESET_LIMIT = 15
_preset_state = {"loaded": False, "favorites": [], "recent": []}


def _preset_state_path():
    return os.path.join(utils.user_dir(), "preset_favorites.json")


def _state():
    if not _preset_state["loaded"]:
        data = utils.load_json(_preset_state_path(), {})
        if not isinstance(data, dict):
            data = {}
        _preset_state["favorites"] = [k for k in data.get("favorites", []) if isinstance(k, str)]
        _preset_state["recent"] = [k for k in data.get("recent", []) if isinstance(k, str)]
        _preset_state["loaded"] = True
    return _preset_state


def _save_state():
    state = _state()
    try:
        utils.save_json(_preset_state_path(), {"favorites": state["favorites"], "recent": state["recent"]})
    except OSError as exc:
        print(f"[AMM PRO] Could not save preset favorites: {exc}")


def reload_preset_state():
    _preset_state["loaded"] = False
    return _state()


def preset_favorites():
    return [k for k in _state()["favorites"] if k in PRESETS]


def preset_recent():
    return [k for k in _state()["recent"] if k in PRESETS]


def is_preset_favorite(key):
    return key in _state()["favorites"]


def toggle_preset_favorite(key):
    favs = _state()["favorites"]
    if key in favs:
        favs.remove(key)
        result = False
    else:
        favs.append(key)
        result = True
    _save_state()
    return result


def touch_recent_preset(key):
    recent = _state()["recent"]
    if key in recent:
        recent.remove(key)
    recent.insert(0, key)
    del recent[RECENT_PRESET_LIMIT:]
    _save_state()


def browse_presets(group, text=""):
    """Preset keys for the browser: a preset group, ALL, FAVORITES or RECENT, filtered by text."""
    if group in ('FAVORITES', 'RECENT'):
        keys = preset_favorites() if group == 'FAVORITES' else preset_recent()
        if text.strip():
            matches = set(search_presets('ALL', text))
            keys = [k for k in keys if k in matches]
        return keys
    return search_presets(group, text)


class AMM_OT_PresetFavoriteToggle(Operator):
    """Add the preset to your favorite presets, or remove it (shared between projects)"""
    bl_idname = "amm.preset_favorite_toggle"
    bl_label = "Favorite Preset"
    bl_options = {'INTERNAL'}

    preset: StringProperty()

    def execute(self, context):
        if self.preset not in PRESETS:
            self.report({'ERROR'}, f"Unknown preset '{self.preset}'")
            return {'CANCELLED'}
        added = toggle_preset_favorite(self.preset)
        label = PRESETS[self.preset]["label"]
        self.report({'INFO'}, f"'{label}' {'added to' if added else 'removed from'} favorite presets")
        return {'FINISHED'}


class AMM_OT_PresetRecentClear(Operator):
    """Clear the list of recently used presets"""
    bl_idname = "amm.preset_recent_clear"
    bl_label = "Clear Recent Presets"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        _state()["recent"].clear()
        _save_state()
        self.report({'INFO'}, "Recent presets cleared")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Small node helpers
# ---------------------------------------------------------------------------

def _value_default(sock):
    v = sock.default_value
    return tuple(v) if hasattr(v, "__len__") else v


def _new(nodes, created, idname, location, name=None, label=None):
    node = nodes.new(idname)
    node.location = location
    if name:
        node.name = name
    if label:
        node.label = label
    created.append(node)
    return node


def _frame(nodes, created, label, name):
    frame = nodes.new('NodeFrame')
    frame.name = name
    frame.label = label
    for node in created:
        node.parent = frame
    return frame


def _float_lerp(nodes, links, created, a, b, t, location, prefix):
    """a + (b - a) * t with sockets or constants."""
    x, y = location
    diff = _new(nodes, created, 'ShaderNodeMath', (x, y), prefix + "_diff")
    diff.operation = 'SUBTRACT'
    _feed(links, b, diff.inputs[0])
    _feed(links, a, diff.inputs[1])
    out = _new(nodes, created, 'ShaderNodeMath', (x + 180, y), prefix + "_lerp")
    out.operation = 'MULTIPLY_ADD'
    out.use_clamp = True
    _feed(links, t, out.inputs[0])
    links.new(diff.outputs[0], out.inputs[1])
    _feed(links, a, out.inputs[2])
    return out.outputs[0]


def _feed(links, value, sock):
    if isinstance(value, bpy.types.NodeSocket):
        links.new(value, sock)
    else:
        sock.default_value = value


def _color_mix(nodes, links, created, fac, a, b, location, name, blend='MIX'):
    node = _new(nodes, created, 'ShaderNodeMix', location, name)
    node.data_type = 'RGBA'
    node.blend_type = blend
    fac_in = next(s for s in node.inputs if s.type == 'VALUE' and s.name == "Factor")
    colors = [s for s in node.inputs if s.type == 'RGBA']
    _feed(links, fac, fac_in)
    _feed(links, a, colors[0])
    _feed(links, b, colors[1])
    return next(s for s in node.outputs if s.type == 'RGBA')


# ---------------------------------------------------------------------------
# Edge wear & grime
# ---------------------------------------------------------------------------

WEAR_PREFIX = "AMM_WEAR"
WEAR_FRAME = "AMM_WEAR_FRAME"
WEAR_KEYS = ('base_color', 'roughness', 'metallic')
# live controls: node name -> (label, property attribute used for the initial value)
WEAR_CONTROLS = (
    ("AMM_WEAR_EDGE", "Edge Wear", "wear_edge"),
    ("AMM_WEAR_EDGE_WIDTH", "Edge Width", "wear_edge_width"),
    ("AMM_WEAR_GRIME", "Grime", "wear_grime"),
    ("AMM_WEAR_GRIME_DIST", "Grime Distance", "wear_grime_distance"),
    ("AMM_WEAR_BREAKUP", "Breakup", "wear_breakup"),
)
WEAR_COLORS = (
    ("AMM_WEAR_EDGE_COLOR", "Worn Edge Color", "wear_edge_color"),
    ("AMM_WEAR_GRIME_COLOR", "Grime Color", "wear_grime_color"),
)


def has_wear(mat):
    return utils.has_node_tree(mat) and any(n.name.startswith(WEAR_PREFIX + "_IN_") for n in mat.node_tree.nodes)


def remove_wear(mat):
    """Remove the wear layer and reconnect exactly what drove the sockets before."""
    if not utils.has_node_tree(mat):
        return False
    tree = mat.node_tree
    principled, _ = utils.find_principled(mat)
    ours = [n for n in tree.nodes if n.name.startswith(WEAR_PREFIX)]
    if not ours:
        return False
    if principled is not None:
        for key in WEAR_KEYS:
            entry = tree.nodes.get(f"{WEAR_PREFIX}_IN_{key}")
            sock = utils.find_socket(principled, key)
            if entry is None or sock is None:
                continue
            for link in list(sock.links):
                tree.links.remove(link)
            if entry.inputs[0].is_linked:
                source = entry.inputs[0].links[0].from_socket
                if source.node.name.startswith(f"{WEAR_PREFIX}_CONST_"):
                    try:
                        sock.default_value = _value_default(source)
                    except (TypeError, ValueError):
                        pass
                else:
                    tree.links.new(source, sock)
    for node in ours:
        tree.nodes.remove(node)
    return True


def add_wear(mat, tools):
    """Insert edge wear (Bevel node, Cycles) and cavity grime (Ambient Occlusion,
    EEVEE + Cycles) in front of the Principled BSDF. Returns an error text or None."""
    principled, _ = utils.find_principled(mat)
    if principled is None:
        return "no Principled BSDF"
    if mat.library is not None:
        return "linked material (read only)"
    remove_wear(mat)
    tree = mat.node_tree
    nodes, links = tree.nodes, tree.links
    created = []
    x0, y0 = principled.location.x - 1500, principled.location.y + 300

    # what currently drives the sockets
    src = {}
    for i, key in enumerate(WEAR_KEYS):
        sock = utils.find_socket(principled, key)
        if sock is None:
            continue
        entry = _new(nodes, created, 'NodeReroute', (x0 + 1000, y0 - 120 * i), f"{WEAR_PREFIX}_IN_{key}", key)
        if sock.is_linked:
            links.new(sock.links[0].from_socket, entry.inputs[0])
        else:
            const = _new(nodes, created, 'ShaderNodeRGB' if sock.type == 'RGBA' else 'ShaderNodeValue',
                         (x0 + 800, y0 - 120 * i), f"{WEAR_PREFIX}_CONST_{key}", f"Original {key}")
            const.outputs[0].default_value = _value_default(sock)
            links.new(const.outputs[0], entry.inputs[0])
        src[key] = entry.outputs[0]

    # live controls
    ctrl = {}
    for i, (name, label, attr) in enumerate(WEAR_CONTROLS):
        node = _new(nodes, created, 'ShaderNodeValue', (x0 - 300, y0 - 100 * i), name, label)
        node.outputs[0].default_value = getattr(tools, attr)
        ctrl[name] = node.outputs[0]
    for i, (name, label, attr) in enumerate(WEAR_COLORS):
        node = _new(nodes, created, 'ShaderNodeRGB', (x0 - 300, y0 - 520 - 200 * i), name, label)
        node.outputs[0].default_value = tuple(getattr(tools, attr))
        ctrl[name] = node.outputs[0]

    coord = _new(nodes, created, 'ShaderNodeTexCoord', (x0 - 300, y0 + 350), f"{WEAR_PREFIX}_coord")
    noise = _new(nodes, created, 'ShaderNodeTexNoise', (x0, y0 + 350), f"{WEAR_PREFIX}_noise", "Breakup Noise")
    noise.inputs["Scale"].default_value = 8.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(coord.outputs["Object"], noise.inputs["Vector"])
    contrast = _new(nodes, created, 'ShaderNodeMapRange', (x0 + 200, y0 + 500), f"{WEAR_PREFIX}_noise_contrast")
    contrast.clamp = True
    contrast.inputs["From Min"].default_value = 0.38
    contrast.inputs["From Max"].default_value = 0.62
    links.new(noise.outputs["Fac"], contrast.inputs["Value"])
    breakup = _new(nodes, created, 'ShaderNodeMath', (x0 + 200, y0 + 350), f"{WEAR_PREFIX}_breakup")
    breakup.operation = 'MULTIPLY'
    links.new(contrast.outputs["Result"], breakup.inputs[0])
    links.new(ctrl["AMM_WEAR_BREAKUP"], breakup.inputs[1])

    # edges: the Bevel node rounds the shading normal over a radius; where it differs from the
    # true normal there is an edge. Independent of mesh density (Cycles only, EEVEE has no Bevel).
    geo = _new(nodes, created, 'ShaderNodeNewGeometry', (x0, y0 + 100), f"{WEAR_PREFIX}_geometry")
    width = _new(nodes, created, 'ShaderNodeMath', (x0, y0 - 100), f"{WEAR_PREFIX}_width")
    width.operation = 'MULTIPLY_ADD'  # radius = width * 0.15 + 0.005 (metres)
    links.new(ctrl["AMM_WEAR_EDGE_WIDTH"], width.inputs[0])
    width.inputs[1].default_value = 0.15
    width.inputs[2].default_value = 0.005
    bevel = _new(nodes, created, 'ShaderNodeBevel', (x0 + 200, y0 - 100), f"{WEAR_PREFIX}_bevel")
    bevel.samples = 8
    links.new(width.outputs[0], bevel.inputs["Radius"])
    dot = _new(nodes, created, 'ShaderNodeVectorMath', (x0 + 200, y0 + 100), f"{WEAR_PREFIX}_dot")
    dot.operation = 'DOT_PRODUCT'
    links.new(bevel.outputs["Normal"], dot.inputs[0])
    links.new(geo.outputs["Normal"], dot.inputs[1])
    edge_map = _new(nodes, created, 'ShaderNodeMapRange', (x0 + 400, y0 + 250), f"{WEAR_PREFIX}_edge_map")
    edge_map.clamp = True
    links.new(dot.outputs["Value"], edge_map.inputs["Value"])
    edge_map.inputs["From Min"].default_value = 0.999
    edge_map.inputs["From Max"].default_value = 0.96
    # rounded edges: occlusion measured *inside* the object is low near convex edges
    ao_in = _new(nodes, created, 'ShaderNodeAmbientOcclusion', (x0 + 200, y0 + 400), f"{WEAR_PREFIX}_ao_inside")
    ao_in.inside = True
    ao_in.only_local = True
    ao_in.samples = 8
    links.new(width.outputs[0], ao_in.inputs["Distance"])
    ao_map = _new(nodes, created, 'ShaderNodeMapRange', (x0 + 400, y0 + 400), f"{WEAR_PREFIX}_ao_inside_map")
    ao_map.clamp = True
    links.new(ao_in.outputs["AO"], ao_map.inputs["Value"])
    ao_map.inputs["From Min"].default_value = 0.85
    ao_map.inputs["From Max"].default_value = 0.45
    edge_any = _new(nodes, created, 'ShaderNodeMath', (x0 + 600, y0 + 300), f"{WEAR_PREFIX}_edge_any")
    edge_any.operation = 'MAXIMUM'
    links.new(edge_map.outputs["Result"], edge_any.inputs[0])
    links.new(ao_map.outputs["Result"], edge_any.inputs[1])
    edge_cut = _new(nodes, created, 'ShaderNodeMath', (x0 + 400, y0 + 100), f"{WEAR_PREFIX}_edge_cut")
    edge_cut.operation = 'MULTIPLY_ADD'  # edge - breakup * 1.5
    links.new(breakup.outputs[0], edge_cut.inputs[0])
    edge_cut.inputs[1].default_value = -1.5
    links.new(edge_any.outputs[0], edge_cut.inputs[2])
    edge = _new(nodes, created, 'ShaderNodeMath', (x0 + 600, y0 + 100), f"{WEAR_PREFIX}_edge", "Edge Mask")
    edge.operation = 'MULTIPLY'
    edge.use_clamp = True
    links.new(edge_cut.outputs[0], edge.inputs[0])
    amount = _new(nodes, created, 'ShaderNodeMath', (x0 + 400, y0 - 100), f"{WEAR_PREFIX}_edge_amount")
    amount.operation = 'MULTIPLY'
    links.new(ctrl["AMM_WEAR_EDGE"], amount.inputs[0])
    amount.inputs[1].default_value = 4.0
    links.new(amount.outputs[0], edge.inputs[1])

    # cavities: ambient occlusion (EEVEE + Cycles)
    ao = _new(nodes, created, 'ShaderNodeAmbientOcclusion', (x0, y0 - 300), f"{WEAR_PREFIX}_ao")
    links.new(ctrl["AMM_WEAR_GRIME_DIST"], ao.inputs["Distance"])
    occl = _new(nodes, created, 'ShaderNodeMath', (x0 + 200, y0 - 300), f"{WEAR_PREFIX}_occl")
    occl.operation = 'SUBTRACT'
    occl.inputs[0].default_value = 1.0
    links.new(ao.outputs["AO"], occl.inputs[1])
    grime_amt = _new(nodes, created, 'ShaderNodeMath', (x0 + 200, y0 - 450), f"{WEAR_PREFIX}_grime_amount")
    grime_amt.operation = 'MULTIPLY'
    links.new(ctrl["AMM_WEAR_GRIME"], grime_amt.inputs[0])
    grime_amt.inputs[1].default_value = 6.0
    grime_raw = _new(nodes, created, 'ShaderNodeMath', (x0 + 400, y0 - 300), f"{WEAR_PREFIX}_grime_raw")
    grime_raw.operation = 'MULTIPLY'
    links.new(occl.outputs[0], grime_raw.inputs[0])
    links.new(grime_amt.outputs[0], grime_raw.inputs[1])
    grime = _new(nodes, created, 'ShaderNodeMath', (x0 + 600, y0 - 300), f"{WEAR_PREFIX}_grime", "Grime Mask")
    grime.operation = 'MULTIPLY_ADD'
    grime.use_clamp = True
    links.new(breakup.outputs[0], grime.inputs[0])
    grime.inputs[1].default_value = -0.5
    links.new(grime_raw.outputs[0], grime.inputs[2])

    # outputs
    if 'base_color' in src:
        col = _color_mix(nodes, links, created, edge.outputs[0], src['base_color'], ctrl["AMM_WEAR_EDGE_COLOR"],
                         (x0 + 1200, y0 + 100), f"{WEAR_PREFIX}_color_edge")
        col = _color_mix(nodes, links, created, grime.outputs[0], col, ctrl["AMM_WEAR_GRIME_COLOR"],
                         (x0 + 1400, y0 + 100), f"{WEAR_PREFIX}_color_grime")
        links.new(col, utils.find_socket(principled, 'base_color'))
    if 'roughness' in src:
        r = _float_lerp(nodes, links, created, src['roughness'], 0.3 if tools.wear_edge_metal else 0.75,
                        edge.outputs[0], (x0 + 1000, y0 - 450), f"{WEAR_PREFIX}_rough_edge")
        r = _float_lerp(nodes, links, created, r, 0.9, grime.outputs[0], (x0 + 1000, y0 - 600),
                        f"{WEAR_PREFIX}_rough_grime")
        links.new(r, utils.find_socket(principled, 'roughness'))
    if 'metallic' in src and tools.wear_edge_metal:
        metal = _new(nodes, created, 'ShaderNodeMath', (x0 + 1200, y0 - 300), f"{WEAR_PREFIX}_metal")
        metal.operation = 'MAXIMUM'
        links.new(src['metallic'], metal.inputs[0])
        links.new(edge.outputs[0], metal.inputs[1])
        links.new(metal.outputs[0], utils.find_socket(principled, 'metallic'))
    _frame(nodes, created, "Wear & Grime (Auto Material Manager)", WEAR_FRAME)
    return None


def _wear_targets(context, scope):
    if scope == 'ACTIVE':
        mat = core.get_active_material(context)
        return [mat] if mat is not None else []
    mats = []
    for obj in context.selected_objects:
        for slot in getattr(obj, "material_slots", []):
            if slot.material is not None and slot.material not in mats and not utils.is_internal(slot.material):
                mats.append(slot.material)
    return mats


class AMM_OT_WearAdd(Operator):
    """Add edge wear (worn edges, Cycles) and grime in cavities (EEVEE and Cycles) to the material.
    Running it again rebuilds the layer with the current settings"""
    bl_idname = "amm.wear_add"
    bl_label = "Add Wear & Grime"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        tools = context.scene.amm_props.tools
        mats = _wear_targets(context, tools.wear_scope)
        if not mats:
            self.report({'WARNING'}, "No material to process")
            return {'CANCELLED'}
        done, skipped = 0, []
        for mat in mats:
            error = add_wear(mat, tools)
            if error:
                skipped.append(f"{mat.name}: {error}")
            else:
                done += 1
                core.log_event(context.scene, 'EDITED', mat, detail="wear & grime added")
        core.CACHE.invalidate()
        msg = f"Wear & grime added to {done} material(s)"
        if skipped:
            msg += f", skipped {len(skipped)} ({'; '.join(skipped[:3])})"
        self.report({'INFO'} if done else {'WARNING'}, msg)
        return {'FINISHED'} if done else {'CANCELLED'}


class AMM_OT_WearRemove(Operator):
    """Remove the wear & grime layer and restore the original connections"""
    bl_idname = "amm.wear_remove"
    bl_label = "Remove Wear & Grime"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        tools = context.scene.amm_props.tools
        removed = 0
        for mat in _wear_targets(context, tools.wear_scope):
            if mat.library is None and remove_wear(mat):
                removed += 1
                core.log_event(context.scene, 'EDITED', mat, detail="wear & grime removed")
        core.CACHE.invalidate()
        if not removed:
            self.report({'WARNING'}, "No wear & grime layer found")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Removed wear & grime from {removed} material(s)")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# PBR texture set import
# ---------------------------------------------------------------------------

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".exr", ".tga", ".bmp", ".webp", ".hdr"}
MAP_TOKENS = (
    ('arm', ("arm",)),
    ('orm', ("orm",)),
    ('base_color', ("basecolor", "base", "albedo", "diffuse", "diff", "color", "colour", "col", "alb")),
    ('roughness', ("roughness", "rough", "rgh")),
    ('gloss', ("glossiness", "gloss")),
    ('metallic', ("metallic", "metalness", "metal", "mtl", "met")),
    ('normal', ("normal", "nor", "nrm", "norm", "normalgl", "normaldx")),
    ('height', ("height", "displacement", "disp", "bump", "depth")),
    ('ao', ("ambientocclusion", "occlusion", "ao")),
    ('opacity', ("opacity", "alpha", "transparency", "mask")),
    ('emission', ("emissive", "emission", "emit", "glow")),
)
TOKEN_MAP = {tok: key for key, toks in MAP_TOKENS for tok in toks}
IGNORE_WORDS = ("preview", "thumb", "thumbnail", "render", "sphere", "_cube")
DATA_MAPS = {'roughness', 'gloss', 'metallic', 'normal', 'height', 'ao', 'opacity', 'arm', 'orm'}


def classify_texture(filename):
    """Map type of a texture file name, e.g. 'rock_wall_nor_gl_2k.png' -> ('normal', False)."""
    stem = os.path.splitext(os.path.basename(filename))[0].lower()
    if any(w in stem for w in IGNORE_WORDS):
        return None, False
    tokens = [t for t in re.split(r"[_\-\s.]+", stem) if t]
    directx = any(t in ("dx", "directx", "normaldx") for t in tokens)
    for token in reversed(tokens):
        if re.fullmatch(r"\d+k|\d+|\d+x\d+|gl|dx|opengl|directx|lod\d*|var\d*", token):
            continue
        if token in TOKEN_MAP:
            return TOKEN_MAP[token], directx
        for key, toks in MAP_TOKENS:  # glued names such as "BrickBaseColor"
            if any(token.endswith(t) and len(t) >= 4 for t in toks):
                return key, directx
        break
    return None, False


def find_texture_set(directory):
    """{map: (path, directx)} for the image files of a folder (and its direct sub folders)."""
    found = {}
    candidates = []
    try:
        for entry in sorted(os.listdir(directory)):
            path = os.path.join(directory, entry)
            if os.path.isdir(path):
                try:
                    candidates += [os.path.join(path, f) for f in sorted(os.listdir(path))]
                except OSError:
                    pass
            else:
                candidates.append(path)
    except OSError:
        return found
    for path in candidates:
        if os.path.splitext(path)[1].lower() not in IMAGE_EXTS or not os.path.isfile(path):
            continue
        key, directx = classify_texture(path)
        if key is None:
            continue
        if key not in found or (os.path.dirname(found[key][0]) != directory and os.path.dirname(path) == directory):
            found[key] = (path, directx)
    if 'gloss' in found and 'roughness' in found:
        del found['gloss']
    return found


def _set_name(directory, found):
    folder = os.path.basename(os.path.normpath(directory))
    if folder.lower() in ("textures", "tex", "maps") and found:
        folder = os.path.basename(os.path.dirname(os.path.normpath(directory)))
    return folder or "Texture Set"


def build_texture_material(directory, found, tools):
    from . import cleanup
    from .material_presets import new_principled_material
    name = _set_name(directory, found)
    mat, principled, output = new_principled_material(utils.unique_name(name, bpy.data.materials.keys()))
    tree = mat.node_tree
    nodes, links = tree.nodes, tree.links
    created = []
    coord = _new(nodes, created, 'ShaderNodeTexCoord', (-1400, 0), None, "Texture Coordinate")
    mapping = _new(nodes, created, 'ShaderNodeMapping', (-1200, 0), "AMM_TEX_MAPPING", "Mapping (scale)")
    mapping.inputs["Scale"].default_value = (tools.tex_scale,) * 3
    links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    vec = mapping.outputs["Vector"]

    def image(key, y):
        path, _dx = found[key]
        img = bpy.data.images.load(path, check_existing=True)
        if key in DATA_MAPS:
            try:
                img.colorspace_settings.name = 'Non-Color'
            except TypeError:
                pass
        node = _new(nodes, created, 'ShaderNodeTexImage', (-900, y), f"AMM_TEX_{key}", key.replace("_", " ").title())
        node.image = img
        links.new(vec, node.inputs["Vector"])
        return node

    sock = lambda key: utils.find_socket(principled, key)  # noqa: E731
    ao_out = rough_out = metal_out = None
    packed = 'arm' if 'arm' in found else ('orm' if 'orm' in found else None)
    if packed:
        node = image(packed, -300)
        sep = _new(nodes, created, 'ShaderNodeSeparateColor', (-600, -300), None, "AO / Rough / Metal")
        links.new(node.outputs["Color"], sep.inputs[0])
        ao_out, rough_out, metal_out = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    if 'ao' in found:
        ao_out = image('ao', 300).outputs["Color"]
    if 'base_color' in found:
        base = image('base_color', 600)
        color = base.outputs["Color"]
        if ao_out is not None and tools.tex_use_ao:
            color = _color_mix(nodes, links, created, 1.0, color, ao_out, (-500, 500), "AMM_TEX_ao_mix", 'MULTIPLY')
        links.new(color, sock('base_color'))
        if 'opacity' not in found and base.image is not None and base.image.channels == 4 and \
                base.image.depth in (32, 64, 128) and tools.tex_alpha_from_base:
            links.new(base.outputs["Alpha"], sock('alpha'))
    if 'roughness' in found:
        rough_out = image('roughness', 0).outputs["Color"]
    elif 'gloss' in found:
        inv = _new(nodes, created, 'ShaderNodeInvert', (-600, 0), None, "Gloss -> Roughness")
        links.new(image('gloss', 0).outputs["Color"], inv.inputs["Color"])
        rough_out = inv.outputs["Color"]
    if rough_out is not None:
        links.new(rough_out, sock('roughness'))
    if 'metallic' in found:
        metal_out = image('metallic', -150).outputs["Color"]
    if metal_out is not None:
        links.new(metal_out, sock('metallic'))
    normal_out = None
    if 'normal' in found:
        nimg = image('normal', -600)
        color = nimg.outputs["Color"]
        if found['normal'][1]:  # DirectX normal map: flip green
            sep = _new(nodes, created, 'ShaderNodeSeparateColor', (-650, -650), None, "DirectX -> OpenGL")
            links.new(color, sep.inputs[0])
            inv = _new(nodes, created, 'ShaderNodeMath', (-500, -700), None, "Flip Green")
            inv.operation = 'SUBTRACT'
            inv.inputs[0].default_value = 1.0
            links.new(sep.outputs[1], inv.inputs[1])
            comb = _new(nodes, created, 'ShaderNodeCombineColor', (-350, -650))
            links.new(sep.outputs[0], comb.inputs[0])
            links.new(inv.outputs[0], comb.inputs[1])
            links.new(sep.outputs[2], comb.inputs[2])
            color = comb.outputs[0]
        nmap = _new(nodes, created, 'ShaderNodeNormalMap', (-250, -600), "AMM_TEX_normal_map")
        links.new(color, nmap.inputs["Color"])
        normal_out = nmap.outputs["Normal"]
    if 'height' in found:
        himg = image('height', -900)
        if tools.tex_displacement:
            disp = _new(nodes, created, 'ShaderNodeDisplacement', (-250, -900), "AMM_TEX_displacement")
            disp.inputs["Scale"].default_value = tools.tex_displacement_scale
            disp.inputs["Midlevel"].default_value = 0.5
            links.new(himg.outputs["Color"], disp.inputs["Height"])
            links.new(disp.outputs[0], output.inputs["Displacement"])
            if hasattr(mat, "displacement_method"):
                mat.displacement_method = 'BOTH'
            elif hasattr(mat, "cycles"):
                mat.cycles.displacement_method = 'BOTH'
        else:
            bump = _new(nodes, created, 'ShaderNodeBump', (-250, -900), "AMM_TEX_bump")
            bump.inputs["Strength"].default_value = 0.4
            links.new(himg.outputs["Color"], bump.inputs["Height"])
            if normal_out is not None:
                links.new(normal_out, bump.inputs["Normal"])
            normal_out = bump.outputs["Normal"]
    if normal_out is not None:
        links.new(normal_out, sock('normal'))
    if 'opacity' in found:
        links.new(image('opacity', 900).outputs["Color"], sock('alpha'))
    if 'opacity' in found or (sock('alpha') is not None and sock('alpha').is_linked):
        utils.set_blend_transparent(mat, True)
    if 'emission' in found:
        links.new(image('emission', 1100).outputs["Color"], sock('emission_color'))
        strength = sock('emission_strength')
        if strength is not None:
            strength.default_value = 1.0
    _frame(nodes, created, "Texture Set", "AMM_TEX_FRAME")
    lname = name.lower()
    mat.amm.category_id = next((cat for cat, words in cleanup.KEYWORDS if any(w in lname for w in words)),
                               'CUSTOM')
    mat.amm.tags = "pbr, textures"
    mat.amm.uid = utils.new_uid()
    return mat


class AMM_OT_ImportTextureSet(Operator):
    """Build a complete PBR material from a folder of texture maps (Poly Haven, ambientCG, Quixel, ...).
    Maps are recognised by their file names: albedo/basecolor, roughness/gloss, metallic, normal (GL/DX),
    height/displacement, AO, ARM/ORM packed, opacity, emission"""
    bl_idname = "amm.import_texture_set"
    bl_label = "Import Texture Set"
    bl_options = {'REGISTER', 'UNDO'}

    directory: StringProperty(subtype='DIR_PATH')
    filter_folder: BoolProperty(default=True, options={'HIDDEN'})
    filter_image: BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        if not self.directory:
            self.directory = bpy.path.abspath(context.scene.amm_props.tools.tex_directory)
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        tools = context.scene.amm_props.tools
        directory = bpy.path.abspath(self.directory or tools.tex_directory)
        if not directory or not os.path.isdir(directory):
            self.report({'ERROR'}, "Choose a folder that contains texture maps")
            return {'CANCELLED'}
        found = find_texture_set(directory)
        if not found:
            self.report({'ERROR'}, f"No texture maps recognised in '{directory}'")
            return {'CANCELLED'}
        tools.tex_directory = directory
        try:
            mat = build_texture_material(directory, found, tools)
        except RuntimeError as exc:  # unreadable image
            self.report({'ERROR'}, f"Could not load the textures: {exc}")
            return {'CANCELLED'}
        core.log_event(context.scene, 'IMPORTED', mat, detail=f"texture set: {', '.join(sorted(found))}")
        core.set_active_material(context, mat)
        core.CACHE.invalidate(images=True)
        if tools.tex_assign:
            from . import assignment
            assignment.report_result(self, assignment.assign_material(context, mat, 'SELECTED_ASSIGN'))
        self.report({'INFO'}, f"Created '{mat.name}' from {len(found)} map(s): {', '.join(sorted(found))}")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Bake to textures
# ---------------------------------------------------------------------------

BAKE_MAPS = (
    ('BASE_COLOR', "Base Color", "Albedo through an emission pass (metals keep their colour)", 'base_color'),
    ('ROUGHNESS', "Roughness", "Roughness map", 'roughness'),
    ('METALLIC', "Metallic", "Metallic map", 'metallic'),
    ('NORMAL', "Normal", "Tangent space normal map (OpenGL)", None),
    ('EMISSION', "Emission", "Emitted light", None),
)
BAKE_SUFFIX = {'BASE_COLOR': "BaseColor", 'ROUGHNESS': "Roughness", 'METALLIC': "Metallic",
               'NORMAL': "Normal", 'EMISSION': "Emission"}


def _bake_dir(tools):
    raw = tools.bake_directory or "//textures/"
    if raw.startswith("//") and not bpy.data.filepath:
        return None
    return bpy.path.abspath(raw)


def _ensure_uv(context, obj, auto):
    if obj.data.uv_layers:
        return None
    if not auto:
        return "has no UV map (enable Auto UV or unwrap it first)"
    view_layer = context.view_layer
    prev_active = view_layer.objects.active
    view_layer.objects.active = obj
    try:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15192, island_margin=0.02)
    except RuntimeError as exc:
        return f"automatic UV unwrap failed: {exc}"
    finally:
        if obj.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        view_layer.objects.active = prev_active
    return None


def bake_object(context, obj, tools, maps):
    """Bake the materials of a mesh object into image textures. Returns (images, error)."""
    scene = context.scene
    if obj is None or obj.type != 'MESH':
        return {}, "select a mesh object"
    mats = [s.material for s in obj.material_slots if s.material is not None]
    if not mats:
        return {}, f"'{obj.name}' has no material"
    if any(m.library is not None for m in mats):
        return {}, "linked materials cannot be baked"
    out_dir = _bake_dir(tools)
    if out_dir is None:
        return {}, "save the .blend file first or choose an absolute output folder"
    error = _ensure_uv(context, obj, tools.bake_auto_uv)
    if error:
        return {}, f"'{obj.name}' {error}"
    os.makedirs(out_dir, exist_ok=True)
    res = int(tools.bake_resolution)

    # bake operator works on the selected + active objects
    view_layer = context.view_layer
    prev_active = view_layer.objects.active
    prev_selected = [o for o in context.selected_objects]
    prev_engine = scene.render.engine
    prev_samples = scene.cycles.samples
    bake_settings = scene.render.bake
    prev_margin, prev_clear = bake_settings.margin, bake_settings.use_clear
    for o in prev_selected:
        o.select_set(False)
    obj.select_set(True)
    view_layer.objects.active = obj
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = tools.bake_samples
    bake_settings.margin = tools.bake_margin
    bake_settings.use_clear = True
    if hasattr(bake_settings, "target"):
        bake_settings.target = 'IMAGE_TEXTURES'

    images, temp_nodes = {}, []
    try:
        for kind in maps:
            img_name = f"{utils.safe_filename(obj.name)}_{BAKE_SUFFIX[kind]}"
            img = bpy.data.images.get(img_name)
            if img is not None and (img.size[0] != res or img.size[1] != res):
                bpy.data.images.remove(img)
                img = None
            if img is None:
                img = bpy.data.images.new(img_name, res, res, alpha=False, float_buffer=False)
            if kind in ('ROUGHNESS', 'METALLIC', 'NORMAL'):
                img.colorspace_settings.name = 'Non-Color'
            restore = []
            for mat in mats:
                tree = utils.ensure_node_tree(mat)
                target = tree.nodes.new('ShaderNodeTexImage')
                target.name = "AMM_BAKE_TARGET"
                target.image = img
                tree.nodes.active = target
                temp_nodes.append((tree, target))
                key = next((k for k_, _l, _d, k in BAKE_MAPS if k_ == kind), None)
                if key is not None:  # emission trick: show the socket's input as light
                    restore.append(_emit_socket(tree, mat, key, temp_nodes))
            bake_type = 'NORMAL' if kind == 'NORMAL' else 'EMIT'
            if kind == 'NORMAL':
                bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
            else:
                bpy.ops.object.bake(type=bake_type)
            for item in restore:
                if item:
                    item()
            for tree, node in temp_nodes:
                if node.name in tree.nodes:
                    tree.nodes.remove(node)
            temp_nodes.clear()
            path = os.path.join(out_dir, img_name + ".png")
            img.filepath_raw = path
            img.file_format = 'PNG'
            img.save()
            images[kind] = img
    except RuntimeError as exc:
        return images, f"bake failed: {exc}"
    finally:
        for tree, node in temp_nodes:
            try:
                tree.nodes.remove(node)
            except (RuntimeError, ReferenceError):
                pass
        scene.render.engine = prev_engine
        scene.cycles.samples = prev_samples
        bake_settings.margin, bake_settings.use_clear = prev_margin, prev_clear
        obj.select_set(False)
        for o in prev_selected:
            o.select_set(True)
        view_layer.objects.active = prev_active
    return images, None


def _emit_socket(tree, mat, key, temp_nodes):
    """Temporarily route what drives a Principled socket into an emission shader on the output.
    Returns a callable restoring the original surface link."""
    principled, _ = utils.find_principled(mat)
    output = utils.get_output_node(tree)
    if principled is None or output is None:
        return None
    sock = utils.find_socket(principled, key)
    surface = output.inputs["Surface"]
    original = surface.links[0].from_socket if surface.is_linked else None
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.name = "AMM_BAKE_EMIT"
    temp_nodes.append((tree, emit))
    emit.inputs["Strength"].default_value = 1.0
    if sock is not None and sock.is_linked:
        tree.links.new(sock.links[0].from_socket, emit.inputs["Color"])
    elif sock is not None:
        value = _value_default(sock)
        emit.inputs["Color"].default_value = value if isinstance(value, tuple) else (value, value, value, 1.0)
    tree.links.new(emit.outputs[0], surface)

    def restore():
        if original is not None:
            tree.links.new(original, surface)
    return restore


def build_baked_material(obj, images):
    from .material_presets import new_principled_material
    mat, principled, _output = new_principled_material(
        utils.unique_name(f"{obj.name}_Baked", bpy.data.materials.keys()))
    tree = mat.node_tree
    y = 400
    for kind, img in images.items():
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = img
        node.location = (-700, y)
        node.label = BAKE_SUFFIX[kind]
        y -= 300
        if kind == 'NORMAL':
            nmap = tree.nodes.new('ShaderNodeNormalMap')
            nmap.location = (-350, y + 300)
            tree.links.new(node.outputs["Color"], nmap.inputs["Color"])
            tree.links.new(nmap.outputs["Normal"], utils.find_socket(principled, 'normal'))
        else:
            key = {'BASE_COLOR': 'base_color', 'ROUGHNESS': 'roughness', 'METALLIC': 'metallic',
                   'EMISSION': 'emission_color'}[kind]
            tree.links.new(node.outputs["Color"], utils.find_socket(principled, key))
            if kind == 'EMISSION':
                utils.set_socket(principled, 'emission_strength', 1.0)
    mat.amm.tags = "baked, textures"
    mat.amm.uid = utils.new_uid()
    return mat


class AMM_OT_BakeMaterial(Operator):
    """Bake the active object's materials into image textures (Cycles) for game engines and export.
    Procedural nodes, wear and colour variation end up in the images"""
    bl_idname = "amm.bake_material"
    bl_label = "Bake to Textures"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and obj.type == 'MESH'

    def execute(self, context):
        tools = context.scene.amm_props.tools
        maps = [k for k, *_ in BAKE_MAPS if k in tools.bake_maps]
        if not maps:
            self.report({'ERROR'}, "Choose at least one map to bake")
            return {'CANCELLED'}
        obj = context.active_object
        images, error = bake_object(context, obj, tools, maps)
        if error:
            self.report({'ERROR'}, f"Bake: {error}")
            return {'CANCELLED'}
        text = f"Baked {len(images)} map(s) to '{_bake_dir(tools)}'"
        if tools.bake_create_material:
            mat = build_baked_material(obj, images)
            core.log_event(context.scene, 'CREATED', mat, detail="baked textures")
            core.CACHE.invalidate(images=True)
            text += f", created '{mat.name}'"
        self.report({'INFO'}, text)
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Variations
# ---------------------------------------------------------------------------

def make_variations(mat, tools):
    rng = random.Random(tools.var_seed)
    base_name = utils.strip_numeric_suffix(mat.name)
    result = []
    for i in range(tools.var_count):
        var = mat.copy()
        var.name = utils.unique_name(f"{base_name} Var {i + 1:02d}", bpy.data.materials.keys())
        var.use_fake_user = False
        var.amm.uid = utils.new_uid()
        if var.amm.is_favorite:
            var.amm.is_favorite = False
        var.amm.is_checked = False
        dh = rng.uniform(-tools.var_hue, tools.var_hue)
        ds = rng.uniform(-tools.var_saturation, tools.var_saturation)
        dv = rng.uniform(-tools.var_value, tools.var_value)
        dr = rng.uniform(-tools.var_roughness, tools.var_roughness)
        principled, _ = utils.find_principled(var)
        if principled is not None:
            _vary_color(var, principled, dh, ds, dv)
            _vary_roughness(var, principled, dr)
        else:
            r, g, b = var.diffuse_color[:3]
            var.diffuse_color = _shift_hsv((r, g, b), dh, ds, dv) + (1.0,)
        result.append(var)
    return result


def _shift_hsv(rgb, dh, ds, dv):
    h, s, v = colorsys.rgb_to_hsv(*[max(0.0, c) for c in rgb])
    h = (h + dh) % 1.0
    s = min(1.0, max(0.0, s * (1.0 + ds)))
    v = max(0.0, v * (1.0 + dv))
    return colorsys.hsv_to_rgb(h, s, v)


def _vary_color(mat, principled, dh, ds, dv):
    sock = utils.find_socket(principled, 'base_color')
    if sock is None:
        return
    if not sock.is_linked:
        rgb = _shift_hsv(tuple(sock.default_value)[:3], dh, ds, dv)
        sock.default_value = rgb + (1.0,)
        mat.diffuse_color = rgb + (1.0,)
        return
    tree = mat.node_tree
    node = tree.nodes.new('ShaderNodeHueSaturation')
    node.name = "AMM_VARIATION_COLOR"
    node.label = "Variation"
    node.location = (principled.location.x - 250, principled.location.y + 250)
    node.inputs["Hue"].default_value = 0.5 + dh
    node.inputs["Saturation"].default_value = 1.0 + ds
    node.inputs["Value"].default_value = 1.0 + dv
    tree.links.new(sock.links[0].from_socket, node.inputs["Color"])
    tree.links.new(node.outputs["Color"], sock)


def _vary_roughness(mat, principled, dr):
    sock = utils.find_socket(principled, 'roughness')
    if sock is None or not dr:
        return
    if not sock.is_linked:
        sock.default_value = min(1.0, max(0.0, sock.default_value + dr))
        mat.roughness = sock.default_value
        return
    tree = mat.node_tree
    node = tree.nodes.new('ShaderNodeMath')
    node.name = "AMM_VARIATION_ROUGH"
    node.label = "Roughness Variation"
    node.operation = 'ADD'
    node.use_clamp = True
    node.location = (principled.location.x - 250, principled.location.y - 100)
    tree.links.new(sock.links[0].from_socket, node.inputs[0])
    node.inputs[1].default_value = dr
    tree.links.new(node.outputs[0], sock)


def assign_variations(context, variants, mode):
    objs = [o for o in context.selected_objects if utils.object_supports_materials(o)
            and utils.object_is_editable(o)]
    if mode == 'NONE' or not variants or not objs:
        return 0
    rng = random.Random(len(variants) * 7919 + len(objs))
    for i, obj in enumerate(objs):
        var = variants[i % len(variants)] if mode == 'SEQUENCE' else rng.choice(variants)
        if obj.material_slots:
            obj.material_slots[obj.active_material_index].material = var
        else:
            obj.data.materials.append(var)
    return len(objs)


class AMM_OT_CreateVariations(Operator):
    """Create colour / roughness variations of the active material (optionally spread over the
    selected objects)"""
    bl_idname = "amm.create_variations"
    bl_label = "Create Variations"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        tools = context.scene.amm_props.tools
        mat = core.get_active_material(context)
        if mat is None:
            self.report({'WARNING'}, "No material selected")
            return {'CANCELLED'}
        variants = make_variations(mat, tools)
        for var in variants:
            core.log_event(context.scene, 'CREATED', var, detail=f"variation of {mat.name}")
        assigned = assign_variations(context, variants, tools.var_assign)
        core.CACHE.invalidate()
        text = f"Created {len(variants)} variation(s) of '{mat.name}'"
        if assigned:
            text += f", assigned to {assigned} object(s)"
        self.report({'INFO'}, text)
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# UI drawing (called from ui.py)
# ---------------------------------------------------------------------------

def draw_wear(context, layout, mat, wide):
    tools = context.scene.amm_props.tools
    box = layout.box()
    box.label(text="Wear & Grime", icon='MOD_NOISE')
    box.row().prop(tools, "wear_scope", expand=True)
    if mat is not None and has_wear(mat):
        nodes = mat.node_tree.nodes
        col = box.column(align=True)
        col.label(text="Live settings (change the nodes directly):", icon='HIDE_OFF')
        for name, label, _attr in WEAR_CONTROLS + WEAR_COLORS:
            node = nodes.get(name)
            if node is not None:
                col.prop(node.outputs[0], "default_value", text=label)
        row = box.row(align=True)
        row.operator("amm.wear_add", text="Rebuild", icon='FILE_REFRESH')
        row.operator("amm.wear_remove", text="Remove", icon='X')
    else:
        col = box.column(align=True)
        col.prop(tools, "wear_edge", slider=True)
        col.prop(tools, "wear_edge_width", slider=True)
        col.prop(tools, "wear_grime", slider=True)
        col.prop(tools, "wear_grime_distance")
        col.prop(tools, "wear_breakup", slider=True)
        col = box.column(align=True)
        col.prop(tools, "wear_edge_color")
        col.prop(tools, "wear_edge_metal")
        col.prop(tools, "wear_grime_color")
        row = box.row(align=True)
        row.scale_y = 1.4
        row.operator("amm.wear_add", icon='MOD_NOISE')
        if tools.wear_scope == 'SELECTED':
            row.operator("amm.wear_remove", text="", icon='X')
    info = box.column(align=True)
    info.label(text="Worn edges use the Bevel node: render in Cycles", icon='INFO')
    info.label(text="Grime in cavities works in EEVEE and Cycles", icon='BLANK1')


def draw_variations(context, layout, mat, wide):
    tools = context.scene.amm_props.tools
    box = layout.box()
    box.label(text="Variations", icon='SEQ_SPLITVIEW')
    col = box.column(align=True)
    col.prop(tools, "var_count")
    col.prop(tools, "var_hue", slider=True)
    col.prop(tools, "var_saturation", slider=True)
    col.prop(tools, "var_value", slider=True)
    col.prop(tools, "var_roughness", slider=True)
    col.prop(tools, "var_seed")
    box.prop(tools, "var_assign")
    row = box.row()
    row.scale_y = 1.4
    row.enabled = mat is not None
    row.operator("amm.create_variations", icon='DUPLICATE')


def draw_bake(context, layout, wide):
    tools = context.scene.amm_props.tools
    obj = context.active_object
    box = layout.box()
    box.label(text="Bake to Textures (Cycles)", icon='RENDER_STILL')
    box.label(text=f"Object: {obj.name}" if obj is not None and obj.type == 'MESH' else "Select a mesh object",
              icon='OBJECT_DATA' if obj is not None and obj.type == 'MESH' else 'ERROR')
    col = box.column(align=True)
    col.prop(tools, "bake_maps")
    col = box.column(align=True)
    col.prop(tools, "bake_resolution")
    col.prop(tools, "bake_samples")
    col.prop(tools, "bake_margin")
    box.prop(tools, "bake_directory")
    box.prop(tools, "bake_auto_uv")
    box.prop(tools, "bake_create_material")
    if obj is not None and obj.type == 'MESH' and not obj.data.uv_layers and not tools.bake_auto_uv:
        box.label(text="Object has no UV map", icon='ERROR')
    if tools.bake_directory.startswith("//") and not bpy.data.filepath:
        box.label(text="Save the .blend file or choose an absolute folder", icon='ERROR')
    row = box.row()
    row.scale_y = 1.4
    row.operator("amm.bake_material", icon='RENDER_STILL')


def draw_texture_import(context, layout, wide):
    tools = context.scene.amm_props.tools
    box = layout.box()
    box.label(text="PBR Texture Set Import", icon='TEXTURE')
    box.label(text="Poly Haven, ambientCG, Quixel and most texture packs", icon='INFO')
    col = box.column(align=True)
    col.prop(tools, "tex_scale")
    col.prop(tools, "tex_use_ao")
    col.prop(tools, "tex_alpha_from_base")
    col.prop(tools, "tex_displacement")
    sub = col.row()
    sub.enabled = tools.tex_displacement
    sub.prop(tools, "tex_displacement_scale")
    col.prop(tools, "tex_assign")
    row = box.row()
    row.scale_y = 1.4
    row.operator("amm.import_texture_set", text="Choose Folder & Import", icon='FILE_FOLDER')
    if tools.tex_directory:
        found = find_texture_set(bpy.path.abspath(tools.tex_directory)) if os.path.isdir(
            bpy.path.abspath(tools.tex_directory)) else {}
        box.label(text=f"Last folder: {os.path.basename(os.path.normpath(tools.tex_directory))}", icon='FILE_FOLDER')
        if found:
            box.label(text="Maps: " + ", ".join(sorted(found)), icon='CHECKMARK')


classes = (
    AMM_OT_PresetFavoriteToggle,
    AMM_OT_PresetRecentClear,
    AMM_OT_WearAdd,
    AMM_OT_WearRemove,
    AMM_OT_ImportTextureSet,
    AMM_OT_BakeMaterial,
    AMM_OT_CreateVariations,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
