# SPDX-License-Identifier: GPL-3.0-or-later
"""Batch Tools: run one operation on many materials with preview and report."""

import bpy
from bpy.props import EnumProperty
from bpy.types import Operator

from . import core, utils
from .material_inspector import pack_image
from .pbr_analyzer import analyze, fill_report

BATCH_OPERATIONS = [
    ('ASSIGN', "Bulk Assign", "Assign the target material to all selected objects", 'MATERIAL_DATA', 0),
    ('REPLACE', "Bulk Replace", "Replace one material with another everywhere", 'FILE_REFRESH', 1),
    ('RENAME', "Bulk Rename", "Rename materials of the scope", 'SORTALPHA', 2),
    ('DUPLICATE', "Bulk Duplicate", "Duplicate materials of the scope", 'DUPLICATE', 3),
    ('CATEGORIZE', "Bulk Categorize", "Set the category of the scope", 'BOOKMARKS', 4),
    ('FAVORITE', "Bulk Favorite", "Set or clear favorite on the scope", 'SOLO_ON', 5),
    ('REMOVE_UNUSED', "Remove Unused", "Delete materials of the scope that have no users", 'TRASH', 6),
    ('PACK', "Pack Textures", "Pack external textures used by the scope", 'PACKAGE', 7),
    ('ANALYZE', "Bulk Analysis", "Run the PBR analyzer on the scope", 'VIEWZOOM', 8),
]
OPS_WITH_SCOPE = {'RENAME', 'DUPLICATE', 'CATEGORIZE', 'FAVORITE', 'REMOVE_UNUSED', 'PACK', 'ANALYZE'}


def scope_materials(context, scope):
    settings = context.scene.amm_props
    if scope == 'CHECKED':
        mats = [m for m in bpy.data.materials if m.amm.is_checked]
    elif scope == 'FILTERED':
        mats = [core.resolve_ref(r) for r in core.filtered_refs(settings)]
    elif scope == 'SELECTED_OBJECTS':
        seen, mats = set(), []
        for obj in context.selected_objects:
            for slot in obj.material_slots:
                if slot.material is not None and slot.material not in seen:
                    seen.add(slot.material)
                    mats.append(slot.material)
    else:
        mats = list(bpy.data.materials)
    return [m for m in mats if m is not None and m.library is None and not utils.is_internal(m)]


def is_removable(mat):
    protect = utils.pref("protect_fake_user", True)
    if mat.library is not None or utils.is_internal(mat):
        return False
    if mat.use_fake_user:
        return not protect and mat.users <= 1
    return mat.users == 0


def rename_plan(settings, mats):
    plan = []
    for n, mat in enumerate(sorted(mats, key=lambda m: m.name.lower()), start=1):
        name = mat.name
        if settings.batch_rename_find:
            name = name.replace(settings.batch_rename_find, settings.batch_rename_replace)
        name = f"{settings.batch_rename_prefix}{name}{settings.batch_rename_suffix}"
        if settings.batch_rename_numbering:
            name = f"{name}_{n:03d}"
        name = name.strip()
        if name and name != mat.name:
            plan.append((mat, name))
    return plan


def batch_preview(context, operation):
    """Return (lines, materials_count, objects_count, error) for the UI/dialog."""
    settings = context.scene.amm_props
    lines = []
    if operation == 'ASSIGN':
        mat = core.resolve_ref(settings.batch_target)
        if mat is None:
            return [], 0, 0, "Choose a target material"
        objs = list(context.selected_objects)
        lines = [o.name for o in objs]
        return lines, 1, len(objs), "" if objs else "Select objects first"
    if operation == 'REPLACE':
        src = core.resolve_ref(settings.batch_source)
        dst = core.resolve_ref(settings.batch_target)
        if src is None or dst is None:
            return [], 0, 0, "Choose both materials"
        if src == dst:
            return [], 0, 0, "Source and target are the same material"
        users = core.CACHE.get(src).objects
        if settings.batch_replace_selected_only:
            sel = {o.name for o in context.selected_objects}
            users = [u for u in users if u in sel]
        lines = [f"{u}: {src.name} → {dst.name}" for u in users]
        return lines, 1, len(users), "" if (users or not settings.batch_replace_selected_only) else \
            "No selected object uses the source material"

    mats = scope_materials(context, settings.batch_scope)
    if not mats:
        return [], 0, 0, "Scope contains no local materials"
    if operation == 'RENAME':
        plan = rename_plan(settings, mats)
        lines = [f"{m.name} → {new}" for m, new in plan]
        return lines, len(plan), 0, "" if plan else "Names would not change"
    if operation == 'REMOVE_UNUSED':
        mats = [m for m in mats if is_removable(m)]
        lines = [m.name for m in mats]
        return lines, len(mats), 0, "" if mats else "No unused materials in scope"
    if operation == 'PACK':
        seen, imgs = set(), []
        for m in mats:
            for img in utils.material_images(m):
                if img.name_full not in seen and utils.image_is_external(img) and img.library is None:
                    seen.add(img.name_full)
                    imgs.append(img)
        lines = [img.name for img in imgs]
        return lines, len(mats), 0, "" if imgs else "No external textures in scope"
    lines = [m.name for m in mats]
    return lines, len(mats), 0, ""


class AMM_OT_BatchRun(Operator):
    """Run a batch operation (a preview of the affected data is shown first)"""
    bl_idname = "amm.batch_run"
    bl_label = "Run Batch Operation"
    bl_options = {'REGISTER', 'UNDO'}

    operation: EnumProperty(name="Operation", items=BATCH_OPERATIONS)

    @classmethod
    def description(cls, context, properties):
        for ident, _name, desc, *_ in BATCH_OPERATIONS:
            if ident == properties.operation:
                return desc
        return cls.__doc__

    def invoke(self, context, event):
        lines, _m, _o, error = batch_preview(context, self.operation)
        if error and not lines:
            self.report({'ERROR'}, error)
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=440)

    def draw(self, context):
        lines, mcount, ocount, error = batch_preview(context, self.operation)
        col = self.layout.column()
        label = next(n for i, n, *_ in BATCH_OPERATIONS if i == self.operation)
        col.label(text=f"{label}: {mcount} material(s), {ocount} object(s)", icon='INFO')
        if error:
            col.label(text=error, icon='ERROR')
        box = col.box().column(align=True)
        for line in lines[:15]:
            box.label(text=line)
        if len(lines) > 15:
            box.label(text=f"... and {len(lines) - 15} more")
        if self.operation == 'REMOVE_UNUSED':
            col.label(text="Deleted materials can be restored with Undo", icon='LOOP_BACK')

    def execute(self, context):
        settings = context.scene.amm_props
        rt = context.window_manager.amm_runtime
        rt.report.clear()
        label = next(n for i, n, *_ in BATCH_OPERATIONS if i == self.operation)
        rt.report_title = label
        ok_count, errors = 0, []

        def line(level, title, message=""):
            item = rt.report.add()
            item.level, item.title, item.message = level, title, message

        op = self.operation
        if op == 'ASSIGN':
            from . import assignment
            result = assignment.assign_material(context, core.resolve_ref(settings.batch_target), 'SELECTED_ASSIGN')
            if result["error"]:
                errors.append(result["error"])
            for name in result["done"]:
                line('PASSED', name, "assigned")
            for name, reason in result["skipped"]:
                line('WARNING', name, reason)
            ok_count = len(result["done"])
        elif op == 'REPLACE':
            src = core.resolve_ref(settings.batch_source)
            dst = core.resolve_ref(settings.batch_target)
            if src is None or dst is None or src == dst:
                errors.append("Choose two different materials")
            elif settings.batch_replace_selected_only:
                for obj in context.selected_objects:
                    if not utils.object_is_editable(obj):
                        line('WARNING', obj.name, "linked object skipped")
                        continue
                    for slot in obj.material_slots:
                        if slot.material == src:
                            slot.material = dst
                            ok_count += 1
                    line('PASSED', obj.name, f"{src.name} → {dst.name}")
            else:
                users = len(core.CACHE.get(src).objects)
                src.user_remap(dst)
                ok_count = max(users, 1)
                line('PASSED', src.name, f"all users remapped to {dst.name}")
            if ok_count:
                core.log_event(context.scene, 'APPLIED', dst, detail=f"replaced {settings.batch_source}")
        else:
            mats = scope_materials(context, settings.batch_scope)
            if op == 'RENAME':
                for mat, new in rename_plan(settings, mats):
                    old = mat.name
                    mat.name = new
                    if mat.name != new:
                        line('WARNING', old, f"name taken, became '{mat.name}'")
                    else:
                        line('PASSED', old, f"→ {mat.name}")
                    ok_count += 1
            elif op == 'DUPLICATE':
                for mat in mats:
                    new = mat.copy()
                    new.name = f"{mat.name}{settings.batch_duplicate_suffix}"
                    new.amm.uid = utils.new_uid()
                    new.amm.is_checked = False
                    if new.asset_data is not None:
                        new.asset_clear()
                    line('PASSED', mat.name, f"→ {new.name}")
                    ok_count += 1
            elif op == 'CATEGORIZE':
                cat = settings.batch_category_id or 'CUSTOM'
                for mat in mats:
                    mat.amm.category_id = cat
                    ok_count += 1
                line('PASSED', f"{ok_count} material(s)", f"category set to {cat}")
            elif op == 'FAVORITE':
                for mat in mats:
                    mat.amm.is_favorite = settings.batch_favorite_value
                    ok_count += 1
                line('PASSED', f"{ok_count} material(s)", "favorite " + ("set" if settings.batch_favorite_value else "cleared"))
            elif op == 'REMOVE_UNUSED':
                for mat in [m for m in mats if is_removable(m)]:
                    name = mat.name
                    core.log_event(context.scene, 'DELETED', mat)
                    bpy.data.materials.remove(mat)
                    line('PASSED', name, "removed")
                    ok_count += 1
            elif op == 'PACK':
                seen = set()
                for mat in mats:
                    for img in utils.material_images(mat):
                        if img.name_full in seen or img.library is not None or not utils.image_is_external(img):
                            continue
                        seen.add(img.name_full)
                        ok, msg = pack_image(img)
                        line('PASSED' if ok else 'ERROR', img.name, msg)
                        ok_count += ok
                        if not ok:
                            errors.append(msg)
            elif op == 'ANALYZE':
                for mat in mats:
                    issues = [i for i in analyze(mat) if i['level'] in {'ERROR', 'WARNING'}]
                    if issues:
                        fill_report(rt.report, mat, issues, prefix=True)
                    else:
                        line('PASSED', mat.name, "no problems")
                    ok_count += 1

        core.CACHE.invalidate(images=op == 'PACK')
        for err in errors[:5]:
            self.report({'WARNING'}, err)
        if errors and not ok_count:
            self.report({'ERROR'}, f"{label} failed")
            return {'CANCELLED'}
        self.report({'INFO'}, f"{label}: {ok_count} item(s) processed, {len(errors)} error(s)")
        return {'FINISHED'}


class AMM_OT_CheckMaterials(Operator):
    """Check or uncheck materials for batch operations"""
    bl_idname = "amm.check_materials"
    bl_label = "Check Materials"
    bl_options = {'REGISTER', 'UNDO'}

    action: EnumProperty(items=[
        ('FILTERED', "Check Filtered", "Check all materials visible in the library list"),
        ('NONE', "Uncheck All", "Uncheck every material"),
        ('INVERT', "Invert", "Invert checks of local materials"),
    ])

    def execute(self, context):
        if self.action == 'FILTERED':
            visible = set(core.filtered_refs(context.scene.amm_props))
            for mat in bpy.data.materials:
                if mat.library is None:
                    mat.amm.is_checked = core.mat_ref(mat) in visible
        elif self.action == 'NONE':
            for mat in bpy.data.materials:
                if mat.library is None and mat.amm.is_checked:
                    mat.amm.is_checked = False
        else:
            for mat in bpy.data.materials:
                if mat.library is None:
                    mat.amm.is_checked = not mat.amm.is_checked
        return {'FINISHED'}


class AMM_OT_ReportClear(Operator):
    """Clear the operation report"""
    bl_idname = "amm.report_clear"
    bl_label = "Clear Report"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        rt = context.window_manager.amm_runtime
        rt.report.clear()
        rt.report_title = ""
        return {'FINISHED'}


classes = (AMM_OT_BatchRun, AMM_OT_CheckMaterials, AMM_OT_ReportClear)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
