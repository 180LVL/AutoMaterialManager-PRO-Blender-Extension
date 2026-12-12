# SPDX-License-Identifier: GPL-3.0-or-later
"""Smart material assignment and material transfer between objects.

Rules:
* Existing slots are never removed.
* Slot link mode (Object / Data) is respected: ``slot.material`` writes to
  the right place automatically, new slots are added to the object data.
* Linked (library) objects and incompatible object types are skipped and
  reported instead of failing silently.
"""

import json

import bmesh
import bpy
from bpy.props import EnumProperty, StringProperty
from bpy.types import Operator

from . import core, utils
from .properties import ASSIGN_MODES


def assignment_targets(context, mode):
    """Objects affected by an assignment mode (used for UI preview, too)."""
    if mode == 'FACES':
        if context.mode != 'EDIT_MESH':
            return []
        return [o for o in getattr(context, "objects_in_mode", [context.edit_object]) if o and o.type == 'MESH']
    if mode.startswith('ACTIVE'):
        obj = context.active_object
        return [obj] if obj is not None else []
    return list(context.selected_objects)


def _check_object(obj, mat):
    if not utils.object_supports_materials(obj):
        return f"{obj.type.title()} objects have no materials"
    if not utils.object_is_editable(obj):
        return "linked from a library (not editable)"
    if not utils.material_compatible(obj, mat):
        return "grease pencil / regular material type mismatch"
    return None


def _ensure_slot(obj, mat, fill_empty=True):
    """Return slot index holding ``mat``; reuse existing or empty slots."""
    for i, slot in enumerate(obj.material_slots):
        if slot.material == mat:
            return i, False
    if fill_empty:
        for i, slot in enumerate(obj.material_slots):
            if slot.material is None:
                slot.material = mat
                return i, False
    obj.data.materials.append(mat)
    return len(obj.material_slots) - 1, True


def _assign_faces(obj, mat):
    mesh = obj.data
    bm = bmesh.from_edit_mesh(mesh)
    selected = [f for f in bm.faces if f.select]
    if not selected:
        return 0, False
    idx, created = _ensure_slot(obj, mat, fill_empty=False)
    bm = bmesh.from_edit_mesh(mesh)  # slot changes may invalidate the bmesh wrapper
    count = 0
    for face in bm.faces:
        if face.select:
            face.material_index = idx
            count += 1
    bmesh.update_edit_mesh(mesh)
    obj.active_material_index = idx
    return count, created


def assign_material(context, mat, mode, exclude=()):
    result = {"done": [], "skipped": [], "slots": 0, "faces": 0, "error": ""}
    if mat is None:
        result["error"] = "No material selected"
        return result
    if mode == 'FACES' and context.mode != 'EDIT_MESH':
        result["error"] = "Assign to faces needs Mesh Edit Mode"
        return result
    targets = [o for o in assignment_targets(context, mode) if o not in exclude]
    if not targets:
        result["error"] = "No object selected" if mode != 'FACES' else "No mesh in Edit Mode"
        return result

    for obj in targets:
        reason = _check_object(obj, mat)
        if reason:
            result["skipped"].append((obj.name, reason))
            continue
        try:
            if mode == 'FACES':
                count, created = _assign_faces(obj, mat)
                if not count:
                    result["skipped"].append((obj.name, "no faces selected"))
                    continue
                result["faces"] += count
                result["slots"] += created
            elif mode in {'ACTIVE_ASSIGN', 'SELECTED_ASSIGN'}:
                idx, created = _ensure_slot(obj, mat)
                obj.active_material_index = idx
                result["slots"] += created
            elif mode in {'ACTIVE_REPLACE', 'SELECTED_REPLACE'}:
                if not obj.material_slots:
                    obj.data.materials.append(mat)
                    result["slots"] += 1
                else:
                    idx = min(obj.active_material_index, len(obj.material_slots) - 1)
                    obj.material_slots[idx].material = mat
            elif mode == 'ACTIVE_NEW_SLOT':
                obj.data.materials.append(mat)
                obj.active_material_index = len(obj.material_slots) - 1
                result["slots"] += 1
            else:
                result["error"] = f"Unknown mode {mode}"
                return result
        except (RuntimeError, TypeError, AttributeError) as exc:
            result["skipped"].append((obj.name, str(exc)))
            continue
        result["done"].append(obj.name)

    if result["done"]:
        core.touch_recent(context.scene, mat)
        core.log_event(context.scene, 'APPLIED', mat, detail=f"{len(result['done'])} object(s)")
        core.CACHE.usage_dirty = True
    return result


def report_result(op, result):
    if result["error"]:
        op.report({'ERROR'}, result["error"])
        return False
    for name, reason in result["skipped"][:6]:
        op.report({'WARNING'}, f"Skipped '{name}': {reason}")
    if not result["done"]:
        op.report({'ERROR'}, "Material was not assigned to any object")
        return False
    msg = f"Assigned to {len(result['done'])} object(s)"
    if result["faces"]:
        msg += f", {result['faces']} face(s)"
    if result["slots"]:
        msg += f", {result['slots']} new slot(s)"
    if result["skipped"]:
        msg += f", {len(result['skipped'])} skipped"
    op.report({'INFO'}, msg)
    return True


class AMM_OT_AssignMaterial(Operator):
    """Assign the material using the chosen mode"""
    bl_idname = "amm.assign_material"
    bl_label = "Apply Material"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()
    mode: EnumProperty(name="Mode", items=ASSIGN_MODES, default='ACTIVE_REPLACE')

    @classmethod
    def description(cls, context, properties):
        for ident, name, desc, *_rest in ASSIGN_MODES:
            if ident == properties.mode:
                return f"{name}: {desc}"
        return cls.__doc__

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        result = assign_material(context, mat, self.mode)
        return {'FINISHED'} if report_result(self, result) else {'CANCELLED'}


class AMM_OT_CopyFromActive(Operator):
    """Make the active object's active material the manager's active material"""
    bl_idname = "amm.copy_from_active"
    bl_label = "Pick from Active Object"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        obj = context.active_object
        mat = obj.active_material if obj is not None else None
        if mat is None:
            self.report({'ERROR'}, "Active object has no active material")
            return {'CANCELLED'}
        core.set_active_material(context, mat)
        self.report({'INFO'}, f"Picked '{mat.name}'")
        return {'FINISHED'}


class AMM_OT_CopyToSelected(Operator):
    """Copy the active object's active material into the active slot of the other selected objects"""
    bl_idname = "amm.copy_to_selected"
    bl_label = "Copy Material to Selected"
    bl_options = {'REGISTER', 'UNDO'}

    mode: EnumProperty(
        name="Mode",
        items=[('SELECTED_REPLACE', "Replace Active Slot", ""), ('SELECTED_ASSIGN', "Add to Slots", "")],
        default='SELECTED_REPLACE',
    )

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and obj.active_material is not None and len(context.selected_objects) > 1

    def execute(self, context):
        src = context.active_object
        result = assign_material(context, src.active_material, self.mode, exclude=(src,))
        return {'FINISHED'} if report_result(self, result) else {'CANCELLED'}


class AMM_OT_ClipboardCopy(Operator):
    """Copy the active object's active material (or all its slots) to the add-on clipboard"""
    bl_idname = "amm.clipboard_copy"
    bl_label = "Copy Material"
    bl_options = {'INTERNAL'}

    what: EnumProperty(items=[('MATERIAL', "Material", ""), ('SLOTS', "All Slots", "")], default='MATERIAL')

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and utils.object_supports_materials(context.active_object)

    def execute(self, context):
        obj = context.active_object
        rt = context.window_manager.amm_runtime
        if self.what == 'MATERIAL':
            mat = obj.active_material
            if mat is None:
                self.report({'ERROR'}, "Active slot is empty")
                return {'CANCELLED'}
            rt.clipboard_material = core.mat_ref(mat)
            self.report({'INFO'}, f"Copied '{mat.name}'")
        else:
            slots = [[core.mat_ref(s.material) if s.material else "", s.link] for s in obj.material_slots]
            if not slots:
                self.report({'ERROR'}, "Object has no material slots")
                return {'CANCELLED'}
            rt.clipboard_slots = json.dumps({"source": obj.name, "slots": slots})
            self.report({'INFO'}, f"Copied {len(slots)} slot(s) from '{obj.name}'")
        return {'FINISHED'}


class AMM_OT_ClipboardPaste(Operator):
    """Paste the copied material onto the selected objects"""
    bl_idname = "amm.clipboard_paste"
    bl_label = "Paste Material"
    bl_options = {'REGISTER', 'UNDO'}

    mode: EnumProperty(
        name="Mode",
        items=[('SELECTED_REPLACE', "Replace Active Slot", ""), ('SELECTED_ASSIGN', "Add to Slots", "")],
        default='SELECTED_REPLACE',
    )

    @classmethod
    def poll(cls, context):
        return bool(context.window_manager.amm_runtime.clipboard_material)

    def execute(self, context):
        mat = core.resolve_ref(context.window_manager.amm_runtime.clipboard_material)
        if mat is None:
            self.report({'ERROR'}, "Copied material no longer exists")
            return {'CANCELLED'}
        result = assign_material(context, mat, self.mode)
        return {'FINISHED'} if report_result(self, result) else {'CANCELLED'}


def transfer_slots(context, slots, targets, mode):
    """Apply a slot layout to targets. MATCH overwrites slot i, APPEND only adds.

    Extra slots of the target are never removed.
    """
    done, skipped = [], []
    mats = [(core.resolve_ref(ref) if ref else None, link) for ref, link in slots]
    for obj in targets:
        if not utils.object_supports_materials(obj) or not utils.object_is_editable(obj):
            skipped.append((obj.name, "not editable or has no materials"))
            continue
        try:
            if mode == 'MATCH':
                for i, (mat, link) in enumerate(mats):
                    if mat is not None and not utils.material_compatible(obj, mat):
                        continue
                    if i >= len(obj.material_slots):
                        obj.data.materials.append(None)
                    slot = obj.material_slots[i]
                    if link == 'OBJECT' and slot.link != 'OBJECT':
                        slot.link = 'OBJECT'
                    slot.material = mat
            else:
                present = {s.material for s in obj.material_slots}
                for mat, _link in mats:
                    if mat is not None and mat not in present and utils.material_compatible(obj, mat):
                        obj.data.materials.append(mat)
                        present.add(mat)
        except (RuntimeError, TypeError) as exc:
            skipped.append((obj.name, str(exc)))
            continue
        done.append(obj.name)
    core.CACHE.usage_dirty = True
    return done, skipped


SLOT_MODES = [
    ('MATCH', "Match Slots", "Slot N gets the material of source slot N (extra slots are kept)"),
    ('APPEND', "Append Missing", "Only add materials the target does not have yet"),
]


class AMM_OT_ClipboardPasteSlots(Operator):
    """Paste the copied slot layout onto the selected objects"""
    bl_idname = "amm.clipboard_paste_slots"
    bl_label = "Paste Slots"
    bl_options = {'REGISTER', 'UNDO'}

    mode: EnumProperty(name="Mode", items=SLOT_MODES, default='MATCH')

    @classmethod
    def poll(cls, context):
        return bool(context.window_manager.amm_runtime.clipboard_slots) and bool(context.selected_objects)

    def execute(self, context):
        try:
            data = json.loads(context.window_manager.amm_runtime.clipboard_slots)
        except ValueError:
            self.report({'ERROR'}, "Clipboard is corrupted, copy again")
            return {'CANCELLED'}
        done, skipped = transfer_slots(context, data["slots"], context.selected_objects, self.mode)
        for name, reason in skipped[:5]:
            self.report({'WARNING'}, f"Skipped '{name}': {reason}")
        self.report({'INFO'}, f"Slots pasted to {len(done)} object(s)")
        return {'FINISHED'} if done else {'CANCELLED'}


class AMM_OT_TransferSlots(Operator):
    """Transfer all material slots from the active object to the other selected objects"""
    bl_idname = "amm.transfer_slots"
    bl_label = "Transfer Material Slots"
    bl_options = {'REGISTER', 'UNDO'}

    mode: EnumProperty(name="Mode", items=SLOT_MODES, default='MATCH')

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return obj is not None and len(obj.material_slots) > 0 and len(context.selected_objects) > 1

    def execute(self, context):
        src = context.active_object
        slots = [[core.mat_ref(s.material) if s.material else "", s.link] for s in src.material_slots]
        targets = [o for o in context.selected_objects if o != src]
        done, skipped = transfer_slots(context, slots, targets, self.mode)
        for name, reason in skipped[:5]:
            self.report({'WARNING'}, f"Skipped '{name}': {reason}")
        self.report({'INFO'}, f"Transferred {len(slots)} slot(s) to {len(done)} object(s)")
        return {'FINISHED'} if done else {'CANCELLED'}


classes = (
    AMM_OT_AssignMaterial,
    AMM_OT_CopyFromActive,
    AMM_OT_CopyToSelected,
    AMM_OT_ClipboardCopy,
    AMM_OT_ClipboardPaste,
    AMM_OT_ClipboardPasteSlots,
    AMM_OT_TransferSlots,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
