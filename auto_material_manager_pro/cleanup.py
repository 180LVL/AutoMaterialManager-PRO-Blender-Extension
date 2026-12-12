# SPDX-License-Identifier: GPL-3.0-or-later
"""Cleanup scanner and safe cleanup actions.

Materials that are used by objects are never deleted. Every destructive action
shows the affected data first and can be undone.
"""

import bpy
from bpy.props import EnumProperty
from bpy.types import Operator, UIList

from . import core, utils
from .batch_tools import is_removable
from .material_inspector import pack_image
from .properties import get_category

ISSUES = {
    'UNUSED': ("Unused", 'GHOST_DISABLED'),
    'NO_OBJECTS': ("Not on Any Object", 'OBJECT_HIDDEN'),
    'EMPTY': ("Empty Material", 'SELECT_SET'),
    'MISSING_TEX': ("Missing Textures", 'IMAGE'),
    'BROKEN': ("Broken Shader", 'UNLINKED'),
    'DUPLICATE': ("Duplicate Candidate", 'DUPLICATE'),
    'UNPACKED': ("External Textures", 'PACKAGE'),
}

KEYWORDS = (
    ('METAL', ("metal", "steel", "iron", "chrome", "gold", "silver", "copper", "brass", "alumin", "bronze")),
    ('WOOD', ("wood", "oak", "pine", "walnut", "plank", "timber", "bark", "ahsap", "ahşap")),
    ('GLASS', ("glass", "window", "glazing")),
    ('FABRIC', ("fabric", "cloth", "cotton", "leather", "textile", "carpet", "velvet", "kumas", "kumaş")),
    ('CONCRETE', ("concrete", "cement", "plaster", "beton")),
    ('STONE', ("stone", "marble", "granite", "rock", "brick", "tile", "mermer")),
    ('PLASTIC', ("plastic", "rubber", "vinyl", "plastik")),
    ('CERAMIC', ("ceramic", "porcelain", "seramik")),
    ('LIQUID', ("water", "liquid", "ocean", "juice", "su")),
    ('ORGANIC', ("skin", "leaf", "grass", "plant", "food", "organic")),
    ('EMISSION', ("emission", "emit", "light", "neon", "glow", "lamp")),
    ('GEMSTONE', ("diamond", "ruby", "sapphire", "emerald", "amethyst", "topaz", "jade", "opal", "pearl",
                  "gem", "crystal")),
    ('STYLIZED', ("toon", "cartoon", "anime", "cel", "noir", "npr", "clay", "outline")),
)


def material_signature(mat):
    """Content fingerprint used to find identical materials with different names."""
    if not utils.has_node_tree(mat):
        return ("basic", tuple(round(c, 3) for c in mat.diffuse_color), round(mat.roughness, 3))
    tree = mat.node_tree
    nodes = tuple(sorted(n.bl_idname for n in tree.nodes))
    images = tuple(sorted(img.name_full for img in utils.material_images(mat)))
    values = ()
    principled, _ = utils.find_principled(mat)
    if principled is not None:
        vals = []
        for sock in principled.inputs:
            if sock.is_linked or not hasattr(sock, "default_value"):
                continue
            v = sock.default_value
            vals.append(tuple(round(x, 3) for x in v) if hasattr(v, "__len__") else round(v, 3))
        values = tuple(vals)
    return (nodes, len(tree.links), images, values)


def classify_category(mat):
    name = mat.name.lower()
    for cat, words in KEYWORDS:
        if any(w in name for w in words if len(w) > 2) or any(w == name for w in words):
            return cat
    principled, _ = utils.find_principled(mat)
    if principled is not None:
        def val(key):
            sock = utils.find_socket(principled, key)
            return sock.default_value if sock is not None and not sock.is_linked else None
        transmission, metallic = val('transmission'), val('metallic')
        strength, color = val('emission_strength'), val('emission_color')
        if transmission is not None and transmission > 0.5:
            return 'GLASS'
        if metallic is not None and metallic > 0.5:
            return 'METAL'
        if strength and color is not None and max(color[:3]) > 0.001:
            return 'EMISSION'
    shader = utils.shader_type(mat)
    if shader == "Emission":
        return 'EMISSION'
    if shader == "Glass":
        return 'GLASS'
    return None


def find_duplicates():
    """Return list of (original, [duplicates]) with identical content."""
    groups = {}
    for mat in bpy.data.materials:
        if mat.library is not None or mat.is_grease_pencil or utils.is_internal(mat):
            continue
        groups.setdefault(material_signature(mat), []).append(mat)
    result = []
    for mats in groups.values():
        if len(mats) < 2:
            continue
        mats.sort(key=lambda m: (utils.SUFFIX_RE.match(m.name) is not None, len(m.name), m.name))
        result.append((mats[0], mats[1:]))
    return result


def scan(context):
    rt = context.window_manager.amm_runtime
    rt.cleanup_items.clear()
    infos = core.CACHE.all_infos()
    counts = {k: 0 for k in ISSUES}

    def add(mat, issue, detail):
        item = rt.cleanup_items.add()
        item.name = mat.name
        item.material = core.mat_ref(mat)
        item.issue = issue
        item.detail = detail
        counts[issue] += 1

    duplicate_of = {}
    for original, dups in find_duplicates():
        for dup in dups:
            duplicate_of[dup.name] = original.name

    local_names = {m.name for m in bpy.data.materials if m.library is None}
    for mat in bpy.data.materials:
        if mat.library is not None or utils.is_internal(mat):
            continue
        info = infos.get(core.mat_ref(mat)) or core.CACHE.get(mat)
        if is_removable(mat):
            add(mat, 'UNUSED', "0 users" if not mat.use_fake_user else "only fake user")
        elif not info.objects:
            add(mat, 'NO_OBJECTS', f"{mat.users} user(s), fake user" if mat.use_fake_user else f"{mat.users} user(s)")
        if not mat.is_grease_pencil:
            if not info.has_nodes or info.node_count == 0:
                add(mat, 'EMPTY', "no shader nodes")
            else:
                tree = mat.node_tree
                out = utils.get_output_node(tree)
                if out is None:
                    add(mat, 'EMPTY', "no Material Output node")
                elif not out.inputs['Surface'].is_linked and not out.inputs['Volume'].is_linked:
                    add(mat, 'BROKEN', "output not connected")
                elif any(not link.is_valid for link in tree.links):
                    add(mat, 'BROKEN', "invalid (red) node links")
        if info.missing_count:
            add(mat, 'MISSING_TEX', f"{info.missing_count} missing file(s)")
        if info.external_count:
            add(mat, 'UNPACKED', f"{info.external_count} external file(s)")
        if mat.name in duplicate_of:
            add(mat, 'DUPLICATE', f"identical to '{duplicate_of[mat.name]}'")
        else:
            base = utils.strip_numeric_suffix(mat.name)
            if base != mat.name and base in local_names:
                add(mat, 'DUPLICATE', f"name copy of '{base}' (content differs)")

    rt.cleanup_scanned = True
    rt.cleanup_summary = ", ".join(f"{ISSUES[k][0]}: {v}" for k, v in counts.items() if v) or "No issues found"
    return counts


class AMM_UL_CleanupItems(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        label, issue_icon = ISSUES.get(item.issue, (item.issue, 'DOT'))
        row = layout.row(align=True)
        row.prop(item, "selected", text="")
        split = row.split(factor=0.45, align=True)
        split.label(text=item.name, icon=issue_icon)
        split.label(text=f"{label}: {item.detail}")
        op = row.operator("amm.select_material", text="", icon='RESTRICT_SELECT_OFF', emboss=False)
        op.material = item.material

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        text = self.filter_name.lower()
        flags = [self.bitflag_filter_item if (not text or text in it.name.lower() or text in it.issue.lower())
                 else 0 for it in items]
        return flags, []


class AMM_OT_CleanupScan(Operator):
    """Scan the project for unused, empty, broken and duplicate materials"""
    bl_idname = "amm.cleanup_scan"
    bl_label = "Scan Project"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        core.CACHE.invalidate(images=True)
        scan(context)
        self.report({'INFO'}, context.window_manager.amm_runtime.cleanup_summary)
        return {'FINISHED'}


class AMM_OT_CleanupSelect(Operator):
    """Select cleanup results"""
    bl_idname = "amm.cleanup_select"
    bl_label = "Select Results"
    bl_options = {'INTERNAL'}

    action: EnumProperty(items=[('ALL', "All", ""), ('NONE', "None", ""), ('UNUSED', "Unused", ""),
                                ('DUPLICATE', "Duplicates", "")])

    def execute(self, context):
        for item in context.window_manager.amm_runtime.cleanup_items:
            if self.action == 'ALL':
                item.selected = True
            elif self.action == 'NONE':
                item.selected = False
            else:
                item.selected = item.issue == self.action
        return {'FINISHED'}


class _ConfirmList:
    """Mixin: props dialog that lists what will be affected."""
    preview_title = ""

    def preview(self, context):
        return []

    def invoke(self, context, event):
        if not self.preview(context):
            self.report({'INFO'}, "Nothing to do")
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=420)

    def draw(self, context):
        lines = self.preview(context)
        col = self.layout.column()
        col.label(text=f"{self.preview_title}: {len(lines)}", icon='INFO')
        box = col.box().column(align=True)
        for text in lines[:15]:
            box.label(text=text)
        if len(lines) > 15:
            box.label(text=f"... and {len(lines) - 15} more")
        col.label(text="Materials used by objects are never deleted. Undo with Ctrl+Z.", icon='LOCKED')


class AMM_OT_CleanupRemoveUnused(_ConfirmList, Operator):
    """Delete every material without users (fake-user materials are protected by default)"""
    bl_idname = "amm.cleanup_remove_unused"
    bl_label = "Remove Unused Materials"
    bl_options = {'REGISTER', 'UNDO'}
    preview_title = "Materials to delete"

    def preview(self, context):
        return [m.name for m in bpy.data.materials if is_removable(m)]

    def execute(self, context):
        removed = 0
        for mat in [m for m in bpy.data.materials if is_removable(m)]:
            core.log_event(context.scene, 'DELETED', mat, detail="cleanup")
            bpy.data.materials.remove(mat)
            removed += 1
        core.CACHE.invalidate(images=False)
        scan(context)
        self.report({'INFO'}, f"Removed {removed} unused material(s)")
        return {'FINISHED'}


class AMM_OT_CleanupRemoveSelected(_ConfirmList, Operator):
    """Delete the selected scan results that are not used (used materials are skipped)"""
    bl_idname = "amm.cleanup_remove_selected"
    bl_label = "Remove Selected"
    bl_options = {'REGISTER', 'UNDO'}
    preview_title = "Removable selected materials"

    def _targets(self, context):
        seen, mats = set(), []
        for item in context.window_manager.amm_runtime.cleanup_items:
            if item.selected and item.material not in seen:
                seen.add(item.material)
                mat = core.resolve_ref(item.material)
                if mat is not None:
                    mats.append(mat)
        return mats

    def preview(self, context):
        return [m.name for m in self._targets(context) if is_removable(m)]

    def execute(self, context):
        removed, skipped = 0, []
        for mat in self._targets(context):
            if is_removable(mat):
                core.log_event(context.scene, 'DELETED', mat, detail="cleanup")
                bpy.data.materials.remove(mat)
                removed += 1
            else:
                skipped.append(mat.name)
        core.CACHE.invalidate(images=False)
        scan(context)
        if skipped:
            self.report({'WARNING'}, f"{len(skipped)} used material(s) kept: {', '.join(skipped[:5])}")
        self.report({'INFO'}, f"Removed {removed} material(s)")
        return {'FINISHED'}


class AMM_OT_CleanupPack(_ConfirmList, Operator):
    """Pack all external textures (missing files are skipped)"""
    bl_idname = "amm.cleanup_pack"
    bl_label = "Pack External Textures"
    bl_options = {'REGISTER', 'UNDO'}
    preview_title = "Images to pack"

    def _images(self):
        return [img for img in bpy.data.images
                if img.library is None and utils.image_is_external(img) and not utils.image_file_missing(img)
                and img.users > 0]

    def preview(self, context):
        return [img.name for img in self._images()]

    def execute(self, context):
        packed, failed = 0, []
        for img in self._images():
            ok, msg = pack_image(img)
            packed += ok
            if not ok:
                failed.append(msg)
        for msg in failed[:5]:
            self.report({'WARNING'}, msg)
        core.CACHE.invalidate(images=True)
        scan(context)
        self.report({'INFO'}, f"Packed {packed} image(s), {len(failed)} failed")
        return {'FINISHED'}


class AMM_OT_CleanupFixNames(_ConfirmList, Operator):
    """Remove .001 style suffixes when the base name is free"""
    bl_idname = "amm.cleanup_fix_names"
    bl_label = "Fix Material Names"
    bl_options = {'REGISTER', 'UNDO'}
    preview_title = "Materials to rename"

    def _plan(self):
        taken = {m.name for m in bpy.data.materials if m.library is None}
        plan = []
        for mat in sorted((m for m in bpy.data.materials if m.library is None and not utils.is_internal(m)), key=lambda m: m.name):
            base = utils.strip_numeric_suffix(mat.name)
            if base != mat.name and base not in taken:
                plan.append((mat, base))
                taken.add(base)
        return plan

    def preview(self, context):
        return [f"{m.name} → {new}" for m, new in self._plan()]

    def execute(self, context):
        count = 0
        for mat, new in self._plan():
            mat.name = new
            count += 1
        self.report({'INFO'}, f"Renamed {count} material(s)")
        scan(context)
        return {'FINISHED'}


class AMM_OT_CleanupMergeDuplicates(_ConfirmList, Operator):
    """Replace identical duplicate materials by their original and delete the copies"""
    bl_idname = "amm.cleanup_merge_duplicates"
    bl_label = "Merge Identical Duplicates"
    bl_options = {'REGISTER', 'UNDO'}
    preview_title = "Duplicates to merge"

    def preview(self, context):
        return [f"{d.name} → {orig.name}" for orig, dups in find_duplicates() for d in dups]

    def execute(self, context):
        merged = 0
        for original, dups in find_duplicates():
            for dup in dups:
                if dup.use_fake_user and utils.pref("protect_fake_user", True):
                    continue
                dup.user_remap(original)
                if dup.users == 0:
                    core.log_event(context.scene, 'DELETED', dup, detail=f"merged into {original.name}")
                    bpy.data.materials.remove(dup)
                merged += 1
        core.CACHE.invalidate(images=False)
        scan(context)
        self.report({'INFO'}, f"Merged {merged} duplicate(s)")
        return {'FINISHED'}


class AMM_OT_CleanupOrganize(_ConfirmList, Operator):
    """Auto-categorize uncategorized (Custom) materials by name keywords and shader values"""
    bl_idname = "amm.cleanup_organize"
    bl_label = "Organize Materials"
    bl_options = {'REGISTER', 'UNDO'}
    preview_title = "Materials to categorize"

    def _plan(self):
        plan = []
        for mat in bpy.data.materials:
            if mat.library is None and not mat.is_grease_pencil and not utils.is_internal(mat) \
                    and get_category(mat) == 'CUSTOM':
                cat = classify_category(mat)
                if cat:
                    plan.append((mat, cat))
        return plan

    def preview(self, context):
        return [f"{m.name} → {cat.title()}" for m, cat in self._plan()]

    def execute(self, context):
        plan = self._plan()
        for mat, cat in plan:
            mat.amm.category_id = cat
        core.CACHE.invalidate(images=False)
        self.report({'INFO'}, f"Categorized {len(plan)} material(s)")
        return {'FINISHED'}


classes = (
    AMM_UL_CleanupItems,
    AMM_OT_CleanupScan,
    AMM_OT_CleanupSelect,
    AMM_OT_CleanupRemoveUnused,
    AMM_OT_CleanupRemoveSelected,
    AMM_OT_CleanupPack,
    AMM_OT_CleanupFixNames,
    AMM_OT_CleanupMergeDuplicates,
    AMM_OT_CleanupOrganize,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
