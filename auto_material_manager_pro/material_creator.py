# SPDX-License-Identifier: GPL-3.0-or-later
"""Material Creator: ready-to-use presets, custom PBR creator and user presets."""

import os
import shutil

import bpy
from bpy.props import StringProperty
from bpy.types import Operator
from bpy_extras.io_utils import ExportHelper, ImportHelper

from . import core, utils

from .material_presets import (  # noqa: F401  (re-exported for ui/tests)
    GROUP_ICONS, GROUP_LABELS, PRESET_GROUPS, PRESET_ICONS, PRESETS, PROCEDURALS, TreeBuilder, apply_values,
    create_preset_material, new_principled_material, preset_tooltip, search_presets,
)

CREATOR_KEYS = (
    "base_color", "metallic", "roughness", "ior", "alpha", "transmission", "coat_weight",
    "coat_roughness", "emission_color", "emission_strength", "normal_strength",
    "displacement_scale", "category_id", "base_color_map", "roughness_map", "metallic_map",
    "normal_map", "displacement_map",
)
CREATOR_SOCKETS = (
    "base_color", "metallic", "roughness", "ior", "alpha", "transmission", "coat_weight",
    "coat_roughness", "emission_color", "emission_strength",
)


def _reset_tree(mat):
    tree = utils.ensure_node_tree(mat)
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location = (300, 0)
    principled = tree.nodes.new('ShaderNodeBsdfPrincipled')
    principled.location = (0, 0)
    tree.links.new(principled.outputs[0], output.inputs['Surface'])
    return principled, output


def _load_image(path, non_color):
    path = bpy.path.abspath(path)
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(path)
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        try:
            img.colorspace_settings.name = 'Non-Color'
        except TypeError:
            pass
    return img


def create_custom_material(creator):
    """Build a material from the custom creator properties. Returns (mat, warnings)."""
    mat, principled, output = new_principled_material(creator.name.strip() or "Material")
    warnings = build_custom_tree(mat, principled, output, creator)
    mat.amm.category_id = creator.category_id or utils.pref("default_category_id", 'CUSTOM') or 'CUSTOM'
    mat.amm.uid = utils.new_uid()
    return mat, warnings


def build_custom_tree(mat, principled, output, creator):
    """Fill a fresh Principled tree with the creator values and maps. Returns warnings."""
    warnings = []
    values = {key: getattr(creator, key) for key in CREATOR_SOCKETS}
    apply_values(mat, principled, values)
    b = TreeBuilder(mat)

    def texture(path, non_color, location):
        if not path:
            return None
        try:
            img = _load_image(path, non_color)
        except (FileNotFoundError, RuntimeError):
            warnings.append(f"Texture not found: {path}")
            return None
        node = b.node('ShaderNodeTexImage', location)
        node.image = img
        return node

    tex = texture(creator.base_color_map, False, (-600, 300))
    if tex:
        b.link(tex.outputs["Color"], utils.find_socket(principled, 'base_color'))
    tex = texture(creator.metallic_map, True, (-600, 50))
    if tex:
        b.link(tex.outputs["Color"], utils.find_socket(principled, 'metallic'))
    tex = texture(creator.roughness_map, True, (-600, -200))
    if tex:
        b.link(tex.outputs["Color"], utils.find_socket(principled, 'roughness'))
    tex = texture(creator.normal_map, True, (-800, -450))
    if tex:
        nmap = b.node('ShaderNodeNormalMap', (-350, -450))
        b.inp(nmap, "Strength", creator.normal_strength)
        b.link(tex.outputs["Color"], nmap.inputs["Color"])
        b.link(nmap.outputs["Normal"], utils.find_socket(principled, 'normal'))
    tex = texture(creator.displacement_map, True, (-350, -750))
    if tex:
        disp = b.node('ShaderNodeDisplacement', (50, -500))
        b.inp(disp, "Scale", creator.displacement_scale)
        b.link(tex.outputs["Color"], disp.inputs["Height"])
        b.link(disp.outputs["Displacement"], output.inputs["Displacement"])
        if hasattr(mat, "displacement_method"):
            mat.displacement_method = 'BOTH'
    utils.set_blend_transparent(mat, creator.alpha < 1.0 or creator.transmission > 0.0)
    return warnings


# ---------------------------------------------------------------------------
# Live preview of the custom creator
# ---------------------------------------------------------------------------

PREVIEW_NAME = utils.INTERNAL_PREFIX + "Creator Preview"
_preview_lock = [0]


class suspend_preview:
    """Batch many creator property changes into a single preview rebuild."""

    def __init__(self, creator=None):
        self.creator = creator

    def __enter__(self):
        _preview_lock[0] += 1
        return self

    def __exit__(self, *exc):
        _preview_lock[0] -= 1
        if self.creator is not None and not _preview_lock[0]:
            update_preview(self.creator)
        return False


def preview_material():
    return bpy.data.materials.get(PREVIEW_NAME)


def update_preview(creator):
    """Rebuild the hidden preview material from the creator values.

    Called from property update callbacks (never from draw). The material is
    not saved with the file (no users, no fake user) and is hidden from every
    list, cleanup and batch tool via utils.is_internal().
    """
    if _preview_lock[0] or not creator.live_preview:
        return None
    mat = bpy.data.materials.get(PREVIEW_NAME)
    try:
        if mat is None:
            mat = bpy.data.materials.new(PREVIEW_NAME)
        mat.use_fake_user = False
        principled, output = _reset_tree(mat)
        build_custom_tree(mat, principled, output, creator)
        _set_preview_look(mat, creator)
    except Exception as exc:  # never break the UI because of the preview
        print(f"[AMM PRO] Creator preview update failed: {exc}")
        return None
    _schedule_preview_render()
    return mat


def _set_preview_look(mat, creator):
    if getattr(mat, "preview_render_type", None) != creator.preview_shape:
        mat.preview_render_type = creator.preview_shape
    world = creator.preview_light == 'WORLD'
    if getattr(mat, "use_preview_world", world) != world:
        mat.use_preview_world = world


def apply_preview_look(creator):
    """Preview shape / lighting changed: no rebuild needed, just re-render."""
    mat = preview_material()
    if mat is None:
        update_preview(creator)
        return
    _set_preview_look(mat, creator)
    _schedule_preview_render()


def _render_preview():
    """Re-render the preview image. The preview material has no users, so it is not
    part of the depsgraph and Blender would never refresh its icon by itself."""
    mat = bpy.data.materials.get(PREVIEW_NAME)
    if mat is not None:
        try:
            mat.asset_generate_preview()  # asynchronous, works for non-asset IDs too
        except (AttributeError, RuntimeError):
            try:
                mat.preview_ensure().reload()
            except (AttributeError, RuntimeError):
                pass
    return None


def _schedule_preview_render():
    # debounce: dragging a slider fires many updates, render once it settles
    if bpy.app.background:
        return
    if bpy.app.timers.is_registered(_render_preview):
        bpy.app.timers.unregister(_render_preview)
    bpy.app.timers.register(_render_preview, first_interval=0.12)


def remove_preview():
    mat = bpy.data.materials.get(PREVIEW_NAME)
    if mat is not None:
        try:
            bpy.data.materials.remove(mat)
        except (ReferenceError, RuntimeError):
            pass


def _finish_creation(op, context, mat, assign):
    core.log_event(context.scene, 'CREATED', mat)
    core.set_active_material(context, mat)
    core.CACHE.invalidate(images=True)
    if assign:
        from . import assignment
        result = assignment.assign_material(context, mat, 'SELECTED_ASSIGN')
        assignment.report_result(op, result)
    op.report({'INFO'}, f"Created material '{mat.name}'")


# ---------------------------------------------------------------------------
# User presets (JSON files in the user directory, portable between projects)
# ---------------------------------------------------------------------------

_user_presets = []


def presets_dir():
    return utils.user_dir("presets")


def refresh_user_presets():
    try:
        names = sorted(os.path.splitext(f)[0] for f in os.listdir(presets_dir()) if f.lower().endswith(".json"))
    except OSError:
        names = []
    _user_presets[:] = names
    return names


def user_preset_names():
    return _user_presets


def preset_path(name):
    return os.path.join(presets_dir(), utils.safe_filename(name) + ".json")


def creator_to_dict(creator):
    data = {}
    for key in CREATOR_KEYS:
        value = getattr(creator, key)
        data[key] = list(value) if hasattr(value, "__len__") and not isinstance(value, str) else value
    data["_format"] = "amm_pro_preset"
    data["_version"] = 1
    return data


def dict_to_creator(data, creator):
    applied = 0
    with suspend_preview(creator):
        for key in CREATOR_KEYS:
            if key in data:
                try:
                    setattr(creator, key, data[key])
                    applied += 1
                except (TypeError, ValueError):
                    pass
    return applied


def valid_preset_data(data):
    return isinstance(data, dict) and any(k in data for k in CREATOR_KEYS)


def current_user_preset(creator):
    names = user_preset_names()
    if creator.user_preset_name in names:
        return creator.user_preset_name
    return names[0] if names else ""


def _material_to_creator(mat, creator):
    principled, _connected = utils.find_principled(mat)
    if principled is None:
        return False
    with suspend_preview(creator):
        for key in CREATOR_SOCKETS:
            sock = utils.find_socket(principled, key)
            if sock is None or sock.is_linked:
                continue
            value = sock.default_value
            try:
                setattr(creator, key, tuple(value) if hasattr(value, "__len__") else value)
            except (TypeError, ValueError):
                pass
        creator.category_id = mat.amm.category_id or mat.amm.category
        creator.name = mat.name
    return True


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------

class AMM_OT_CreateFromPreset(Operator):
    """Create a new material from a built-in preset"""
    bl_idname = "amm.create_from_preset"
    bl_label = "Create Preset Material"
    bl_options = {'REGISTER', 'UNDO'}

    preset: StringProperty()

    @classmethod
    def description(cls, context, properties):
        return preset_tooltip(properties.preset) or cls.__doc__

    def execute(self, context):
        if self.preset not in PRESETS:
            self.report({'ERROR'}, f"Unknown preset '{self.preset}'")
            return {'CANCELLED'}
        mat = create_preset_material(self.preset)
        from . import material_tools
        material_tools.touch_recent_preset(self.preset)
        _finish_creation(self, context, mat, context.scene.amm_props.creator.assign_after_create)
        return {'FINISHED'}


class AMM_OT_CreatorFromPreset(Operator):
    """Load the values of a built-in preset into the custom creator for tweaking"""
    bl_idname = "amm.creator_from_preset"
    bl_label = "Load Preset Values"
    bl_options = {'INTERNAL'}

    preset: StringProperty()

    def execute(self, context):
        preset = PRESETS.get(self.preset)
        if preset is None:
            self.report({'ERROR'}, f"Unknown preset '{self.preset}'")
            return {'CANCELLED'}
        if preset.get("npr"):
            self.report({'ERROR'}, f"'{preset['label']}' is a stylized shader without Principled BSDF values")
            return {'CANCELLED'}
        creator = context.scene.amm_props.creator
        with suspend_preview(creator):
            for key in CREATOR_SOCKETS:
                creator.property_unset(key)
            for key, value in preset["values"].items():
                if key in CREATOR_SOCKETS:
                    setattr(creator, key, value)
            creator.category_id = preset["category"]
            creator.name = preset["label"]
        creator.creator_tab = 'CUSTOM'  # show the values next to the live preview
        return {'FINISHED'}


class AMM_OT_CreateCustom(Operator):
    """Create a material from the custom creator values"""
    bl_idname = "amm.create_custom"
    bl_label = "Create Material"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        creator = context.scene.amm_props.creator
        mat, warnings = create_custom_material(creator)
        for w in warnings:
            self.report({'WARNING'}, w)
        _finish_creation(self, context, mat, creator.assign_after_create)
        return {'FINISHED'}


class AMM_OT_CreatorFromMaterial(Operator):
    """Copy the Principled BSDF values of the active material into the creator"""
    bl_idname = "amm.creator_from_material"
    bl_label = "Load from Active Material"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        mat = core.get_active_material(context)
        if mat is None:
            self.report({'ERROR'}, "No active material in the manager")
            return {'CANCELLED'}
        creator = context.scene.amm_props.creator
        if not _material_to_creator(mat, creator):
            self.report({'ERROR'}, "Material has no Principled BSDF")
            return {'CANCELLED'}
        creator.creator_tab = 'CUSTOM'
        return {'FINISHED'}


class AMM_OT_CreatorReset(Operator):
    """Reset the custom creator to default values"""
    bl_idname = "amm.creator_reset"
    bl_label = "Reset Creator"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        creator = context.scene.amm_props.creator
        with suspend_preview(creator):
            for key in CREATOR_KEYS + ("name",):
                creator.property_unset(key)
        return {'FINISHED'}


class AMM_OT_CreatorPreviewRefresh(Operator):
    """Build (or rebuild) the live preview of the custom creator"""
    bl_idname = "amm.creator_preview_refresh"
    bl_label = "Refresh Preview"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        creator = context.scene.amm_props.creator
        if not creator.live_preview:
            creator.live_preview = True  # update callback builds it
        elif update_preview(creator) is None:
            self.report({'ERROR'}, "Could not build the preview material")
            return {'CANCELLED'}
        return {'FINISHED'}


class AMM_OT_PresetSave(Operator):
    """Save the current creator values as a user preset"""
    bl_idname = "amm.preset_save"
    bl_label = "Save Preset"
    bl_options = {'INTERNAL'}

    name: StringProperty(name="Preset Name", default="My Preset")

    def invoke(self, context, event):
        self.name = context.scene.amm_props.creator.name or "My Preset"
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        name = self.name.strip()
        if not name:
            self.report({'ERROR'}, "Preset name is empty")
            return {'CANCELLED'}
        creator = context.scene.amm_props.creator
        try:
            utils.save_json(preset_path(name), creator_to_dict(creator))
        except OSError as exc:
            self.report({'ERROR'}, f"Could not save preset: {exc}")
            return {'CANCELLED'}
        refresh_user_presets()
        creator.user_preset_name = utils.safe_filename(name)
        self.report({'INFO'}, f"Preset '{name}' saved")
        return {'FINISHED'}


class _PresetOp:
    @classmethod
    def poll(cls, context):
        return bool(user_preset_names())

    def preset_name(self, context):
        return current_user_preset(context.scene.amm_props.creator)


class AMM_OT_PresetLoad(_PresetOp, Operator):
    """Load the selected user preset into the creator"""
    bl_idname = "amm.preset_load"
    bl_label = "Load Preset"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        name = self.preset_name(context)
        data = utils.load_json(preset_path(name), None)
        if not valid_preset_data(data):
            self.report({'ERROR'}, f"Preset '{name}' is invalid or unreadable")
            return {'CANCELLED'}
        creator = context.scene.amm_props.creator
        dict_to_creator(data, creator)
        creator.name = name
        creator.creator_tab = 'CUSTOM'
        return {'FINISHED'}


class AMM_OT_PresetDuplicate(_PresetOp, Operator):
    """Duplicate the selected user preset"""
    bl_idname = "amm.preset_duplicate"
    bl_label = "Duplicate Preset"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        name = self.preset_name(context)
        new_name = utils.unique_name(name, set(user_preset_names()))
        try:
            shutil.copyfile(preset_path(name), preset_path(new_name))
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        refresh_user_presets()
        context.scene.amm_props.creator.user_preset_name = new_name
        return {'FINISHED'}


class AMM_OT_PresetRename(_PresetOp, Operator):
    """Rename the selected user preset"""
    bl_idname = "amm.preset_rename"
    bl_label = "Rename Preset"
    bl_options = {'INTERNAL'}

    name: StringProperty(name="New Name")

    def invoke(self, context, event):
        self.name = self.preset_name(context)
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        old = self.preset_name(context)
        new = utils.safe_filename(self.name.strip())
        if not new or new == old:
            return {'CANCELLED'}
        if new in user_preset_names():
            self.report({'ERROR'}, f"Preset '{new}' already exists")
            return {'CANCELLED'}
        try:
            os.replace(preset_path(old), preset_path(new))
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        refresh_user_presets()
        context.scene.amm_props.creator.user_preset_name = new
        return {'FINISHED'}


class AMM_OT_PresetDelete(_PresetOp, Operator):
    """Delete the selected user preset file"""
    bl_idname = "amm.preset_delete"
    bl_label = "Delete Preset"
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        name = self.preset_name(context)
        try:
            os.remove(preset_path(name))
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        refresh_user_presets()
        context.scene.amm_props.creator.user_preset_name = ""
        self.report({'INFO'}, f"Preset '{name}' deleted")
        return {'FINISHED'}


class AMM_OT_PresetExport(_PresetOp, Operator, ExportHelper):
    """Export the selected user preset to a .json file"""
    bl_idname = "amm.preset_export"
    bl_label = "Export Preset"
    bl_options = {'INTERNAL'}

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def invoke(self, context, event):
        self.filepath = self.preset_name(context) + ".json"
        return ExportHelper.invoke(self, context, event)

    def execute(self, context):
        try:
            shutil.copyfile(preset_path(self.preset_name(context)), self.filepath)
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Preset exported to {self.filepath}")
        return {'FINISHED'}


class AMM_OT_PresetImport(Operator, ImportHelper):
    """Import a preset .json file into your user presets"""
    bl_idname = "amm.preset_import"
    bl_label = "Import Preset"
    bl_options = {'INTERNAL'}

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        data = utils.load_json(self.filepath, None)
        if not valid_preset_data(data):
            self.report({'ERROR'}, "File is not an Auto Material Manager preset")
            return {'CANCELLED'}
        base = utils.safe_filename(os.path.splitext(os.path.basename(self.filepath))[0])
        name = utils.unique_name(base, set(user_preset_names()))
        clean = {k: data[k] for k in CREATOR_KEYS if k in data}
        clean.update({"_format": "amm_pro_preset", "_version": 1})
        try:
            utils.save_json(preset_path(name), clean)
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        refresh_user_presets()
        context.scene.amm_props.creator.user_preset_name = name
        self.report({'INFO'}, f"Preset '{name}' imported")
        return {'FINISHED'}


classes = (
    AMM_OT_CreateFromPreset,
    AMM_OT_CreatorFromPreset,
    AMM_OT_CreateCustom,
    AMM_OT_CreatorFromMaterial,
    AMM_OT_CreatorReset,
    AMM_OT_CreatorPreviewRefresh,
    AMM_OT_PresetSave,
    AMM_OT_PresetLoad,
    AMM_OT_PresetDuplicate,
    AMM_OT_PresetRename,
    AMM_OT_PresetDelete,
    AMM_OT_PresetExport,
    AMM_OT_PresetImport,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    refresh_user_presets()


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    _user_presets.clear()
    if bpy.app.timers.is_registered(_render_preview):
        bpy.app.timers.unregister(_render_preview)
    try:
        remove_preview()
    except AttributeError:  # restricted context
        pass
