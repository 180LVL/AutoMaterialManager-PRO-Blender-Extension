# SPDX-License-Identifier: GPL-3.0-or-later
"""PBR Analyzer: diagnostic report and confirmed, undoable safe fixes."""

import bpy
from bpy.props import StringProperty
from bpy.types import Operator

from . import core, utils
from .material_inspector import pack_image

LEVEL_ORDER = {'ERROR': 0, 'WARNING': 1, 'INFO': 2, 'PASSED': 3}
LEVEL_ICONS = {'ERROR': 'CANCEL', 'WARNING': 'ERROR', 'INFO': 'INFO', 'PASSED': 'CHECKMARK'}

COLOR_SOCKETS = {"Base Color", "Emission Color", "Emission", "Subsurface Color",
                 "Specular Tint", "Coat Tint", "Sheen Tint", "Color"}
DATA_SOCKETS = {"Metallic", "Roughness", "Normal", "Alpha", "IOR", "Specular IOR Level", "Specular",
                "Coat Weight", "Coat Roughness", "Transmission Weight", "Transmission", "Anisotropic",
                "Height", "Clearcoat", "Clearcoat Roughness", "Sheen Weight", "Subsurface Weight",
                "Coat Normal", "Displacement"}
DATA_VIA = {'ShaderNodeNormalMap', 'ShaderNodeBump', 'ShaderNodeDisplacement', 'ShaderNodeVectorDisplacement'}

# Fixes that only change settings (safe for "Fix All"). Node removal is
# excluded on purpose and must be confirmed one by one.
SAFE_BULK_FIXES = {'ENABLE_NODES', 'ADD_OUTPUT', 'CONNECT_PRINCIPLED', 'SET_SRGB', 'SET_NONCOLOR',
                   'INSERT_NORMAL_MAP', 'PACK_IMAGE', 'SET_DISPLACEMENT_BOTH'}

FIX_DESCRIPTIONS = {
    'ENABLE_NODES': "Enable 'Use Nodes' on the material",
    'ADD_OUTPUT': "Add a Material Output node and connect the shader",
    'CONNECT_PRINCIPLED': "Connect the Principled BSDF to the Material Output surface",
    'SET_SRGB': "Set the image color space to sRGB",
    'SET_NONCOLOR': "Set the image color space to Non-Color",
    'INSERT_NORMAL_MAP': "Insert a Normal Map node between the texture and the Normal input",
    'PACK_IMAGE': "Pack the image into the .blend file",
    'REMOVE_NODE': "Remove the unused image texture node",
    'SET_DISPLACEMENT_BOTH': "Set displacement method to 'Displacement and Bump'",
}


def _issue(level, title, message, suggestion="", fix_id="", target=""):
    return dict(level=level, title=title, message=message, suggestion=suggestion, fix_id=fix_id, target=target)


def _luminance(color):
    return 0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2]


def _texture_usage(node):
    """Return ('COLOR'|'DATA'|'MIXED'|None) for how an image node is used."""
    kinds = set()
    for _target, sock_name, via in utils.trace_targets(node):
        if any(v.bl_idname in DATA_VIA for v in via) or sock_name in DATA_SOCKETS:
            kinds.add('DATA')
        elif sock_name in COLOR_SOCKETS:
            kinds.add('COLOR')
    if not kinds:
        return None
    return kinds.pop() if len(kinds) == 1 else 'MIXED'


def analyze(mat):
    issues = []
    add = issues.append
    if mat.is_grease_pencil:
        add(_issue('INFO', "Grease Pencil Material", "Grease pencil materials are not PBR materials."))
        return issues
    if not utils.has_node_tree(mat):
        add(_issue('ERROR', "Nodes Disabled", "The material does not use shader nodes.",
                   "Enable nodes to build a PBR shader.", 'ENABLE_NODES'))
        return issues

    tree = mat.node_tree
    output = utils.get_output_node(tree)
    principled, connected = utils.find_principled(mat)

    # Output -----------------------------------------------------------------
    if output is None:
        add(_issue('ERROR', "Material Output Missing", "Nothing will render without an output node.",
                   "Add a Material Output node.", 'ADD_OUTPUT'))
    else:
        surf = output.inputs.get('Surface')
        if surf is not None and surf.is_linked:
            add(_issue('PASSED', "Material Output Valid", f"'{output.name}' surface is connected."))
        else:
            add(_issue('ERROR', "Material Output Not Connected", "The output surface input is empty, the "
                       "material renders black.", "Connect a shader to the Surface input.",
                       'CONNECT_PRINCIPLED' if principled is not None else ""))

    # Principled --------------------------------------------------------------
    if principled is None:
        add(_issue('INFO', "No Principled BSDF", f"Surface shader type: {utils.shader_type(mat)}.",
                   "PBR checks need a Principled BSDF node."))
    elif connected:
        add(_issue('PASSED', "Principled BSDF Connected", f"'{principled.name}' reaches the output."))
    elif output is not None and output.inputs['Surface'].is_linked:
        add(_issue('WARNING', "Principled BSDF Not Used",
                   "A Principled BSDF exists but another shader drives the output."))

    if principled is not None:
        _check_principled(mat, principled, add)

    # Textures ----------------------------------------------------------------
    status = core.CACHE.image_status
    for node in tree.nodes:
        if node.bl_idname != 'ShaderNodeTexImage':
            continue
        img = node.image
        if img is None:
            add(_issue('WARNING', "Empty Image Texture Node", f"Node '{node.name}' has no image.",
                       "Assign an image or remove the node.", 'REMOVE_NODE', node.name))
            continue
        if not any(out.is_linked for out in node.outputs):
            add(_issue('WARNING', "Unconnected Texture Node", f"'{img.name}' is not connected to anything.",
                       "Connect it or remove the node.", 'REMOVE_NODE', node.name))
        missing = status.get(img.name_full, (utils.image_file_missing(img), False))[0]
        if missing:
            add(_issue('ERROR', "Missing Texture Detected", f"'{img.name}': {utils.image_abspath(img)}",
                       "Relink it in the Inspector (Textures tab) or with 'Find Missing Textures'."))
        elif utils.image_is_external(img) and img.library is None:
            add(_issue('INFO', "Image Texture Not Packed", f"'{img.name}' is stored outside the .blend file.",
                       "Pack it if you share the file.", 'PACK_IMAGE', img.name))
        usage = _texture_usage(node)
        space = img.colorspace_settings.name
        if usage == 'DATA' and "sRGB" in space and img.library is None:
            add(_issue('WARNING', "Wrong Color Space (Data Texture)",
                       f"'{img.name}' drives non-color data but uses '{space}'.",
                       "Roughness/metallic/normal maps should use Non-Color.", 'SET_NONCOLOR', img.name))
        elif usage == 'COLOR' and space in {"Non-Color", "Raw"} and img.library is None:
            add(_issue('WARNING', "Wrong Color Space (Color Texture)",
                       f"'{img.name}' drives a color input but uses '{space}'.",
                       "Albedo/emission textures should use sRGB.", 'SET_SRGB', img.name))
        elif usage in {'DATA', 'COLOR'}:
            add(_issue('PASSED', "Texture Color Space OK", f"'{img.name}' ({space}) used as {usage.lower()}."))

    # Displacement --------------------------------------------------------------
    if output is not None:
        disp = output.inputs.get('Displacement')
        if disp is not None and disp.is_linked and getattr(mat, "displacement_method", 'BOTH') == 'BUMP':
            add(_issue('INFO', "Displacement Uses Bump Only",
                       "Real displacement in Cycles needs 'Displacement and Bump'.",
                       "Switch the displacement method (Cycles).", 'SET_DISPLACEMENT_BOTH'))

    if not any(i['level'] in {'ERROR', 'WARNING'} for i in issues):
        add(_issue('PASSED', "No Problems Found", "The material passes all PBR checks."))
    issues.sort(key=lambda i: LEVEL_ORDER[i['level']])
    return issues


def _check_principled(mat, principled, add):
    base = utils.find_socket(principled, 'base_color')
    metallic = utils.find_socket(principled, 'metallic')
    roughness = utils.find_socket(principled, 'roughness')
    normal = utils.find_socket(principled, 'normal')
    emission_color = utils.find_socket(principled, 'emission_color')
    emission_strength = utils.find_socket(principled, 'emission_strength')
    transmission = utils.find_socket(principled, 'transmission')
    alpha = utils.find_socket(principled, 'alpha')

    metal_value = metallic.default_value if metallic is not None and not metallic.is_linked else None

    if base is not None:
        if base.is_linked:
            add(_issue('PASSED', "Base Color Connected", "Base Color is driven by a texture or node."))
        else:
            lum = _luminance(base.default_value)
            if lum < 0.02 and not (metal_value or 0) > 0.5:
                add(_issue('WARNING', "Base Color Too Dark",
                           f"Luminance {lum:.3f}. Real-world albedo is rarely below ~0.02.",
                           "Use a slightly brighter base color (e.g. charcoal ~0.03)."))
            elif lum > 0.95:
                add(_issue('WARNING', "Base Color Too Bright",
                           f"Luminance {lum:.3f}. Pure white albedo looks unrealistic.",
                           "Keep albedo below ~0.9 (fresh snow)."))
            else:
                add(_issue('PASSED', "Base Color Valid", f"Luminance {lum:.2f} is in a plausible range."))

    if metallic is not None:
        if metallic.is_linked:
            add(_issue('PASSED', "Metallic Map Connected", "Metallic is driven by a texture or node."))
        elif 0.1 < metallic.default_value < 0.9:
            add(_issue('WARNING', "Partial Metallic Value",
                       f"Metallic = {metallic.default_value:.2f}. Surfaces are usually metal (1) or not (0).",
                       "Use 0 or 1, or a metallic map for mixed surfaces."))
        else:
            add(_issue('PASSED', "Metallic Value Valid", f"Metallic = {metallic.default_value:.2f}."))

    if roughness is not None:
        if roughness.is_linked:
            add(_issue('PASSED', "Roughness Map Connected", "Roughness is driven by a texture or node."))
        elif roughness.default_value < 0.01 and not (transmission is not None and transmission.default_value > 0.5):
            add(_issue('INFO', "Perfectly Smooth Surface",
                       "Roughness is 0. Few real materials are perfectly smooth.",
                       "A small value (0.02-0.1) usually looks more realistic."))
        else:
            add(_issue('PASSED', "Roughness Value Valid", f"Roughness = {roughness.default_value:.2f}."))

    if normal is not None:
        src, _sock = utils.linked_from(normal)
        if src is None:
            add(_issue('INFO', "Normal Map Not Used", "No normal or bump detail is connected.",
                       "Add a normal map for surface detail."))
        elif src.bl_idname == 'ShaderNodeTexImage':
            add(_issue('ERROR', "Normal Map Connection Missing",
                       f"Image '{src.image.name if src.image else src.name}' is plugged directly into Normal.",
                       "A Normal Map node is required between the texture and the shader.",
                       'INSERT_NORMAL_MAP', src.name))
        elif src.bl_idname == 'ShaderNodeNormalMap':
            color_src, _ = utils.linked_from(src.inputs.get("Color"))
            if color_src is None:
                add(_issue('WARNING', "Normal Map Node Without Texture",
                           f"'{src.name}' has nothing connected to Color."))
            else:
                add(_issue('PASSED', "Normal Map Connected", "Normal Map node feeds the shader normal."))
        else:
            add(_issue('PASSED', "Normal Input Connected", f"Driven by '{src.bl_label}'."))

    if emission_strength is not None and emission_color is not None and not emission_strength.is_linked:
        if emission_strength.default_value > 0 and not emission_color.is_linked \
                and _luminance(emission_color.default_value) < 0.001:
            add(_issue('WARNING', "Emission Has No Effect",
                       "Emission strength is above 0 but the emission color is black.",
                       "Set an emission color or set the strength to 0."))

    if transmission is not None and metallic is not None and not transmission.is_linked and not metallic.is_linked:
        if transmission.default_value > 0.5 and metallic.default_value > 0.5:
            add(_issue('WARNING', "Metallic Transmission",
                       "Transmission and Metallic are both high; metals are not transparent.",
                       "Lower Metallic for glass-like materials."))

    if alpha is not None and (alpha.is_linked or alpha.default_value < 1.0):
        add(_issue('INFO', "Uses Transparency", "Alpha is below 1 or driven by a texture.",
                   "Check the render method in Material Settings for correct sorting."))


# ---------------------------------------------------------------------------
# Fixes
# ---------------------------------------------------------------------------

def apply_fix(mat, fix_id, target):
    """Apply one fix. Returns (success, message). Never removes links silently."""
    if mat.library is not None:
        return False, "Linked materials cannot be modified"
    if fix_id == 'ENABLE_NODES':
        utils.ensure_node_tree(mat)
        return True, "Nodes enabled"
    tree = mat.node_tree
    if tree is None:
        return False, "Material has no node tree"

    if fix_id in {'ADD_OUTPUT', 'CONNECT_PRINCIPLED'}:
        output = utils.get_output_node(tree)
        if output is None:
            output = tree.nodes.new('ShaderNodeOutputMaterial')
            output.is_active_output = True
        principled, _ = utils.find_principled(mat)
        surf = output.inputs['Surface']
        if principled is not None and not surf.is_linked:
            output.location = (principled.location.x + 400, principled.location.y)
            tree.links.new(principled.outputs[0], surf)
            return True, "Principled BSDF connected to Material Output"
        return True, "Material Output added"

    if fix_id in {'SET_SRGB', 'SET_NONCOLOR', 'PACK_IMAGE'}:
        img = bpy.data.images.get(target)
        if img is None:
            return False, f"Image '{target}' not found"
        if fix_id == 'PACK_IMAGE':
            return pack_image(img)
        space = 'sRGB' if fix_id == 'SET_SRGB' else 'Non-Color'
        try:
            img.colorspace_settings.name = space
        except TypeError:
            return False, f"Color space '{space}' not available in this OCIO config"
        return True, f"'{img.name}' color space set to {space}"

    if fix_id == 'INSERT_NORMAL_MAP':
        tex = tree.nodes.get(target)
        principled, _ = utils.find_principled(mat)
        normal = utils.find_socket(principled, 'normal') if principled else None
        if tex is None or normal is None:
            return False, "Texture node or Normal input not found"
        src, src_sock = utils.linked_from(normal)
        if src != tex:
            return False, "Connection changed since the analysis, re-analyze first"
        nmap = tree.nodes.new('ShaderNodeNormalMap')
        nmap.location = ((tex.location.x + principled.location.x) / 2, tex.location.y)
        tree.links.new(src_sock, nmap.inputs['Color'])
        tree.links.new(nmap.outputs['Normal'], normal)
        if tex.image is not None:
            try:
                tex.image.colorspace_settings.name = 'Non-Color'
            except TypeError:
                pass
        return True, "Normal Map node inserted"

    if fix_id == 'REMOVE_NODE':
        node = tree.nodes.get(target)
        if node is None:
            return False, f"Node '{target}' not found"
        if node.image is not None and any(o.is_linked for o in node.outputs):
            return False, "Node is connected, it will not be removed"
        tree.nodes.remove(node)
        return True, f"Node '{target}' removed"

    if fix_id == 'SET_DISPLACEMENT_BOTH':
        if hasattr(mat, "displacement_method"):
            mat.displacement_method = 'BOTH'
            return True, "Displacement method set to Displacement and Bump"
        return False, "Setting not available in this Blender version"

    return False, f"Unknown fix '{fix_id}'"


def fill_report(collection, mat, issues, prefix=False):
    for issue in issues:
        item = collection.add()
        item.level = issue['level']
        item.title = f"{mat.name}: {issue['title']}" if prefix else issue['title']
        item.message = issue['message']
        item.suggestion = issue['suggestion']
        item.fix_id = issue['fix_id']
        item.target = issue['target']
        item.material = core.mat_ref(mat)


def run_analysis(context, mat):
    rt = context.window_manager.amm_runtime
    rt.pbr_report.clear()
    rt.pbr_material = core.mat_ref(mat)
    fill_report(rt.pbr_report, mat, analyze(mat))
    rt.pbr_index = 0


class AMM_OT_PbrAnalyze(Operator):
    """Run the PBR diagnostic on the material"""
    bl_idname = "amm.pbr_analyze"
    bl_label = "Analyze Material"
    bl_options = {'INTERNAL'}

    material: StringProperty()

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        if mat is None:
            self.report({'ERROR'}, "No material selected")
            return {'CANCELLED'}
        run_analysis(context, mat)
        counts = {}
        for item in context.window_manager.amm_runtime.pbr_report:
            counts[item.level] = counts.get(item.level, 0) + 1
        self.report({'INFO'}, f"{mat.name}: {counts.get('ERROR', 0)} error(s), "
                              f"{counts.get('WARNING', 0)} warning(s)")
        return {'FINISHED'}


class AMM_OT_PbrFix(Operator):
    """Apply the suggested fix (asks for confirmation, can be undone)"""
    bl_idname = "amm.pbr_fix"
    bl_label = "Apply Fix"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()
    fix_id: StringProperty()
    target: StringProperty()

    @classmethod
    def description(cls, context, properties):
        return FIX_DESCRIPTIONS.get(properties.fix_id, cls.__doc__)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=380)

    def draw(self, context):
        col = self.layout.column()
        col.label(text=FIX_DESCRIPTIONS.get(self.fix_id, self.fix_id), icon='TOOL_SETTINGS')
        if self.target:
            col.label(text=f"Target: {self.target}")
        col.label(text="Other nodes and links stay unchanged. Undo with Ctrl+Z.", icon='INFO')

    def execute(self, context):
        mat = core.resolve_ref(self.material)
        if mat is None:
            self.report({'ERROR'}, "Material no longer exists")
            return {'CANCELLED'}
        ok, msg = apply_fix(mat, self.fix_id, self.target)
        if ok:
            core.log_event(context.scene, 'FIXED', mat, detail=msg)
            core.CACHE.invalidate(images=True)
            core.CACHE.refresh()
            run_analysis(context, mat)
        self.report({'INFO'} if ok else {'ERROR'}, msg)
        return {'FINISHED'} if ok else {'CANCELLED'}


class AMM_OT_PbrFixAll(Operator):
    """Apply every safe fix of the current report (node removal is excluded)"""
    bl_idname = "amm.pbr_fix_all"
    bl_label = "Fix All Safe Issues"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return any(i.fix_id in SAFE_BULK_FIXES for i in context.window_manager.amm_runtime.pbr_report)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420)

    def draw(self, context):
        col = self.layout.column()
        items = [i for i in context.window_manager.amm_runtime.pbr_report if i.fix_id in SAFE_BULK_FIXES]
        col.label(text=f"{len(items)} fix(es) will be applied:", icon='TOOL_SETTINGS')
        for item in items[:12]:
            col.label(text=f"• {FIX_DESCRIPTIONS.get(item.fix_id, item.fix_id)} {item.target}")
        if len(items) > 12:
            col.label(text=f"... and {len(items) - 12} more")

    def execute(self, context):
        rt = context.window_manager.amm_runtime
        jobs = [(i.material, i.fix_id, i.target) for i in rt.pbr_report if i.fix_id in SAFE_BULK_FIXES]
        done, failed = 0, []
        mat = None
        for ref, fix_id, target in jobs:
            mat = core.resolve_ref(ref)
            if mat is None:
                continue
            ok, msg = apply_fix(mat, fix_id, target)
            if ok:
                done += 1
            else:
                failed.append(msg)
        if mat is not None:
            core.log_event(context.scene, 'FIXED', mat, detail=f"{done} fix(es)")
            core.CACHE.invalidate(images=True)
            core.CACHE.refresh()
            run_analysis(context, mat)
        for msg in failed[:5]:
            self.report({'WARNING'}, msg)
        self.report({'INFO'}, f"Applied {done} fix(es), {len(failed)} failed")
        return {'FINISHED'}


classes = (AMM_OT_PbrAnalyze, AMM_OT_PbrFix, AMM_OT_PbrFixAll)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
