# SPDX-License-Identifier: GPL-3.0-or-later
"""Compatibility helpers and small, side-effect free utilities.

Everything that depends on the Blender version (socket names, deprecated
material settings, object type identifiers, storage paths) lives here so the
rest of the add-on never has to check ``bpy.app.version`` itself.
"""

import json
import os
import re
import time
import uuid

import bpy

ADDON_ID = __package__
VERSION = bpy.app.version
IS_BLENDER_42 = VERSION >= (4, 2, 0)
IS_BLENDER_5 = VERSION >= (5, 0, 0)

GP_OBJECT_TYPES = {'GPENCIL', 'GREASEPENCIL'}
MATERIAL_OBJECT_TYPES = {
    'MESH', 'CURVE', 'SURFACE', 'FONT', 'META', 'CURVES', 'POINTCLOUD', 'VOLUME',
} | GP_OBJECT_TYPES


# ---------------------------------------------------------------------------
# Preferences / storage
# ---------------------------------------------------------------------------

INTERNAL_PREFIX = ".AMM "


def is_internal(mat):
    """Helper data-blocks of the add-on (e.g. the creator preview) are hidden everywhere."""
    return mat is not None and mat.name.startswith(INTERNAL_PREFIX)


def get_prefs(context=None):
    context = context or bpy.context
    try:
        addon = context.preferences.addons.get(ADDON_ID)
    except AttributeError:
        return None
    return addon.preferences if addon else None


def pref(name, default=None, context=None):
    prefs = get_prefs(context)
    if prefs is None:
        return default
    return getattr(prefs, name, default)


def user_dir(sub=""):
    """Per-user writable directory (never the add-on install folder)."""
    base = None
    if ADDON_ID.startswith("bl_ext.") and hasattr(bpy.utils, "extension_path_user"):
        try:
            base = bpy.utils.extension_path_user(ADDON_ID, create=True)
        except Exception:
            base = None
    if not base:
        base = bpy.utils.user_resource('CONFIG', path="auto_material_manager_pro", create=True)
    path = os.path.join(base, sub) if sub else base
    os.makedirs(path, exist_ok=True)
    return path


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    """Atomic JSON write (temp file + replace) so a crash never corrupts data."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def safe_filename(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name or "untitled"


def new_uid():
    return uuid.uuid4().hex


def timestamp_text(ts):
    if not ts:
        return ""
    return time.strftime("%d.%m %H:%M", time.localtime(ts))


def unique_name(base, existing):
    if base not in existing:
        return base
    i = 1
    while f"{base}.{i:03d}" in existing:
        i += 1
    return f"{base}.{i:03d}"


SUFFIX_RE = re.compile(r"^(.*)\.(\d{3,})$")


def strip_numeric_suffix(name):
    m = SUFFIX_RE.match(name)
    return m.group(1) if m else name


# ---------------------------------------------------------------------------
# Material / node compatibility
# ---------------------------------------------------------------------------

SOCKET_ALIASES = {
    'base_color': ("Base Color",),
    'metallic': ("Metallic",),
    'roughness': ("Roughness",),
    'ior': ("IOR",),
    'alpha': ("Alpha",),
    'normal': ("Normal",),
    'transmission': ("Transmission Weight", "Transmission"),
    'coat_weight': ("Coat Weight", "Clearcoat"),
    'coat_roughness': ("Coat Roughness", "Clearcoat Roughness"),
    'emission_color': ("Emission Color", "Emission"),
    'emission_strength': ("Emission Strength",),
    'specular': ("Specular IOR Level", "Specular"),
    'subsurface': ("Subsurface Weight", "Subsurface"),
    'sheen': ("Sheen Weight", "Sheen"),
    'anisotropic': ("Anisotropic",),
    'subsurface_scale': ("Subsurface Scale",),
    'subsurface_radius': ("Subsurface Radius",),
    'thin_film_thickness': ("Thin Film Thickness",),
    'thin_film_ior': ("Thin Film IOR",),
    'dispersion': ("Dispersion",),
    'specular_tint': ("Specular Tint",),
    'coat_tint': ("Coat Tint",),
    'coat_ior': ("Coat IOR",),
    'sheen_tint': ("Sheen Tint",),
    'sheen_roughness': ("Sheen Roughness",),
    'anisotropic_rotation': ("Anisotropic Rotation",),
}

SOCKET_LABELS = {
    'base_color': "Base Color", 'metallic': "Metallic", 'roughness': "Roughness",
    'ior': "IOR", 'alpha': "Alpha", 'normal': "Normal", 'transmission': "Transmission",
    'coat_weight': "Coat Weight", 'coat_roughness': "Coat Roughness",
    'emission_color': "Emission Color", 'emission_strength': "Emission Strength",
    'specular': "Specular", 'subsurface': "Subsurface", 'sheen': "Sheen",
    'anisotropic': "Anisotropic", 'subsurface_scale': "Subsurface Scale",
    'subsurface_radius': "Subsurface Radius", 'thin_film_thickness': "Thin Film Thickness",
    'thin_film_ior': "Thin Film IOR", 'dispersion': "Dispersion",
    'specular_tint': "Specular Tint", 'coat_tint': "Coat Tint", 'coat_ior': "Coat IOR",
    'sheen_tint': "Sheen Tint", 'sheen_roughness': "Sheen Roughness",
    'anisotropic_rotation': "Anisotropic Rotation",
}

# Filled lazily from a real Principled BSDF node (see core.probe_principled).
PRINCIPLED_INPUTS = set()


def socket_supported(key):
    if not PRINCIPLED_INPUTS:
        return True
    return any(n in PRINCIPLED_INPUTS for n in SOCKET_ALIASES.get(key, (key,)))


def find_socket(node, key):
    if node is None:
        return None
    for name in SOCKET_ALIASES.get(key, (key,)):
        sock = node.inputs.get(name)
        if sock is not None and getattr(sock, "enabled", True):
            return sock
    return None


def set_socket(node, key, value):
    sock = find_socket(node, key)
    if sock is None or sock.is_linked:
        return False
    try:
        if hasattr(sock.default_value, "__len__") and not isinstance(value, (int, float)):
            n = len(sock.default_value)
            vals = list(value)[:n]
            if len(vals) < n:
                vals += [1.0] * (n - len(vals))
            sock.default_value = vals
        else:
            sock.default_value = value
        return True
    except (TypeError, ValueError, AttributeError):
        return False


def has_node_tree(mat):
    if mat is None or getattr(mat, "node_tree", None) is None:
        return False
    if IS_BLENDER_5:
        return True
    return bool(mat.use_nodes)


def ensure_node_tree(mat):
    if not IS_BLENDER_5 and not mat.use_nodes:
        mat.use_nodes = True
    return mat.node_tree


def set_blend_transparent(mat, transparent=True):
    """Configure viewport/EEVEE transparency in a version safe way."""
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = 'BLENDED' if transparent else 'DITHERED'
    elif hasattr(mat, "blend_method"):
        mat.blend_method = 'BLEND' if transparent else 'OPAQUE'
    if transparent and hasattr(mat, "use_screen_refraction"):
        mat.use_screen_refraction = True


def get_output_node(tree):
    if tree is None:
        return None
    first = None
    for node in tree.nodes:
        if node.bl_idname == 'ShaderNodeOutputMaterial':
            if node.is_active_output:
                return node
            first = first or node
    return first


def linked_from(socket):
    if socket is not None and socket.is_linked and socket.links:
        link = socket.links[0]
        return link.from_node, link.from_socket
    return None, None


SHADER_COMBINERS = {'ShaderNodeMixShader', 'ShaderNodeAddShader', 'NodeReroute'}


def find_surface_shader(tree):
    out = get_output_node(tree)
    if out is None:
        return None, None
    node, _sock = linked_from(out.inputs.get('Surface'))
    while node is not None and node.bl_idname == 'NodeReroute':
        node, _sock = linked_from(node.inputs[0])
    return out, node


def find_principled(mat):
    """Return (principled_node, is_connected_to_output)."""
    if not has_node_tree(mat):
        return None, False
    tree = mat.node_tree
    _out, surf = find_surface_shader(tree)
    if surf is not None:
        stack, seen = [surf], set()
        while stack:
            node = stack.pop()
            if node.name in seen:
                continue
            seen.add(node.name)
            if node.bl_idname == 'ShaderNodeBsdfPrincipled':
                return node, True
            if node.bl_idname in SHADER_COMBINERS:
                for sock in node.inputs:
                    if sock.is_linked and sock.links:
                        stack.append(sock.links[0].from_node)
    for node in tree.nodes:
        if node.bl_idname == 'ShaderNodeBsdfPrincipled':
            return node, False
    return None, False


SHADER_LABELS = {
    'ShaderNodeBsdfPrincipled': "Principled",
    'ShaderNodeEmission': "Emission",
    'ShaderNodeBsdfGlass': "Glass",
    'ShaderNodeMixShader': "Mix",
    'ShaderNodeAddShader': "Add",
    'ShaderNodeGroup': "Group",
    'ShaderNodeBsdfDiffuse': "Diffuse",
    'ShaderNodeBsdfTransparent': "Transparent",
    'ShaderNodeBsdfToon': "Toon",
    'ShaderNodeSubsurfaceScattering': "Subsurface",
    'ShaderNodeBsdfMetallic': "Metallic",
    'ShaderNodeBsdfTranslucent': "Translucent",
    'ShaderNodeBsdfRefraction': "Refraction",
    'ShaderNodeBsdfSheen': "Sheen",
    'ShaderNodeHoldout': "Holdout",
    'ShaderNodeEeveeSpecular': "Specular",
    'ShaderNodeBsdfHairPrincipled': "Hair",
    'ShaderNodeBsdfHair': "Hair",
    'ShaderNodeBsdfRayPortal': "Portal",
}

SHADER_FILTER_ITEMS = [
    ('ALL', "Any Shader", "Do not filter by shader type"),
    ('Principled', "Principled", "Principled BSDF materials"),
    ('Emission', "Emission", "Emission shader materials"),
    ('Glass', "Glass", "Glass BSDF materials"),
    ('Mix', "Mix / Add", "Mixed or added shaders"),
    ('Group', "Node Group", "Surface driven by a node group"),
    ('Basic', "No Nodes", "Materials without a node tree"),
    ('Unconnected', "Broken", "Output exists but nothing is connected"),
    ('OTHER', "Other", "Any other shader"),
]


def shader_type(mat):
    if getattr(mat, "is_grease_pencil", False):
        return "Grease Pencil"
    if not has_node_tree(mat):
        return "Basic"
    out, surf = find_surface_shader(mat.node_tree)
    if out is None:
        return "No Output"
    if surf is None:
        vol = out.inputs.get('Volume')
        if vol is not None and vol.is_linked:
            return "Volume"
        return "Unconnected"
    if surf.bl_idname == 'ShaderNodeAddShader':
        return "Mix"
    return SHADER_LABELS.get(surf.bl_idname, surf.bl_label or surf.bl_idname)


# ---------------------------------------------------------------------------
# Images / textures
# ---------------------------------------------------------------------------

FILE_SOURCES = {'FILE', 'SEQUENCE', 'TILED', 'MOVIE'}


def image_abspath(img):
    try:
        path = bpy.path.abspath(img.filepath, library=img.library)
    except (TypeError, ValueError):
        path = img.filepath
    return os.path.normpath(path) if path else ""


def image_is_packed(img):
    return img.packed_file is not None or len(getattr(img, "packed_files", ())) > 0


def image_is_external(img):
    return img.source in FILE_SOURCES and not image_is_packed(img)


def image_file_missing(img):
    """True when the image references a file that cannot be found."""
    if img.source not in FILE_SOURCES or image_is_packed(img):
        return False
    path = image_abspath(img)
    if not path:
        return True
    if "<UDIM>" in path or "<UVTILE>" in path:
        folder = os.path.dirname(path)
        return not os.path.isdir(folder)
    return not os.path.exists(path)


PASS_THROUGH_NODES = {
    'NodeReroute', 'ShaderNodeNormalMap', 'ShaderNodeBump', 'ShaderNodeSeparateColor',
    'ShaderNodeSeparateRGB', 'ShaderNodeValToRGB', 'ShaderNodeMath', 'ShaderNodeMix',
    'ShaderNodeMixRGB', 'ShaderNodeInvert', 'ShaderNodeGamma', 'ShaderNodeHueSaturation',
    'ShaderNodeBrightContrast', 'ShaderNodeRGBCurve', 'ShaderNodeMapRange', 'ShaderNodeClamp',
    'ShaderNodeRGBToBW', 'ShaderNodeDisplacement', 'ShaderNodeVectorDisplacement',
    'ShaderNodeSeparateXYZ',
}


def trace_targets(node, max_depth=8):
    """Follow links downstream from ``node`` through utility nodes.

    Returns a list of ``(target_node, socket_name, via_nodes)`` tuples, where
    ``via_nodes`` are the intermediate utility nodes (e.g. a Normal Map node).
    """
    results = []
    stack = [(node, (), 0)]
    visited = set()
    while stack:
        current, via, depth = stack.pop()
        if (current.name, depth) in visited:
            continue
        visited.add((current.name, depth))
        for out in current.outputs:
            if not out.is_linked:
                continue
            for link in out.links:
                target = link.to_node
                if target.bl_idname in PASS_THROUGH_NODES and depth < max_depth:
                    if target.bl_idname == 'ShaderNodeDisplacement':
                        results.append((target, link.to_socket.name, via))
                    stack.append((target, via + (target,), depth + 1))
                else:
                    results.append((target, link.to_socket.name, via))
    return results


def iter_tree_nodes(tree, _seen=None):
    """Yield nodes of ``tree`` and of nested node groups (each group once)."""
    if tree is None:
        return
    _seen = _seen if _seen is not None else set()
    key = tree.as_pointer()
    if key in _seen:
        return
    _seen.add(key)
    for node in tree.nodes:
        yield node
        if node.bl_idname == 'ShaderNodeGroup' and node.node_tree is not None:
            yield from iter_tree_nodes(node.node_tree, _seen)


def material_images(mat):
    """Unique images used by image texture nodes of a material."""
    if not has_node_tree(mat):
        return []
    images, seen = [], set()
    for node in iter_tree_nodes(mat.node_tree):
        if node.bl_idname in {'ShaderNodeTexImage', 'ShaderNodeTexEnvironment'}:
            img = node.image
            if img is not None and img.name not in seen:
                seen.add(img.name)
                images.append(img)
    return images


# ---------------------------------------------------------------------------
# Objects
# ---------------------------------------------------------------------------

def object_supports_materials(obj):
    return (
        obj is not None and obj.type in MATERIAL_OBJECT_TYPES
        and obj.data is not None and hasattr(obj.data, "materials")
    )


def object_is_editable(obj):
    if obj.library is not None:
        return False
    data = obj.data
    if data is not None and getattr(data, "library", None) is not None:
        return False
    return True


def material_compatible(obj, mat):
    """Grease pencil objects need grease pencil materials and vice versa."""
    is_gp_obj = obj.type in GP_OBJECT_TYPES
    return bool(getattr(mat, "is_grease_pencil", False)) == is_gp_obj


def icon_for_source(mat):
    if mat.library is not None:
        return 'LINKED'
    if getattr(mat, "override_library", None) is not None:
        return 'LIBRARY_DATA_OVERRIDE'
    if mat.asset_data is not None:
        return 'ASSET_MANAGER'
    return 'FILE_BLEND'
