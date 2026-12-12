# SPDX-License-Identifier: GPL-3.0-or-later
"""Material Library: browser list, library sources on disk, import/export,
collections and Asset Browser integration."""

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
from bpy.types import Operator, UIList
from bpy_extras.io_utils import ExportHelper, ImportHelper

from . import core, utils
from .properties import category_label, get_category

# ---------------------------------------------------------------------------
# Material list
# ---------------------------------------------------------------------------


class AMM_UL_MaterialList(UIList):
    """Project material list. Filtering and sorting come from the shared cache."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        mat = item
        info = core.CACHE.get(mat)
        show_thumbs = utils.pref("list_thumbnails", True, context)
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            row = layout.row(align=True)
            if context.scene.amm_props.batch_scope == 'CHECKED' and context.scene.amm_props.section == 'BATCH':
                row.prop(mat.amm, "is_checked", text="")
            icon_val = layout.icon(mat) if show_thumbs else 0
            split = row.split(factor=0.55, align=True)
            if icon_val:
                split.prop(mat, "name", text="", emboss=False, icon_value=icon_val)
            else:
                split.prop(mat, "name", text="", emboss=False, icon='MATERIAL')
            right = split.row(align=True)
            label, cat_icon = category_label(info.category)
            right.label(text=info.shader, icon=cat_icon)
            users = len(info.objects)
            right.label(text=str(users), icon='OBJECT_DATA' if users else 'GHOST_DISABLED')
            if info.missing_count:
                right.label(text="", icon='ERROR')
            right.label(text="", icon=utils.icon_for_source(mat))
            sub = right.row()
            sub.enabled = mat.library is None
            sub.prop(mat.amm, "is_favorite", text="", emboss=False,
                     icon='SOLO_ON' if info.favorite else 'SOLO_OFF')
        elif self.layout_type == 'GRID':
            layout.alignment = 'CENTER'
            layout.label(text="", icon_value=layout.icon(mat))

    def filter_items(self, context, data, propname):
        materials = getattr(data, propname)
        settings = context.scene.amm_props
        visible_refs = core.filtered_refs(settings)
        position = {ref: n for n, ref in enumerate(visible_refs)}
        flag = self.bitflag_filter_item
        flt_flags = []
        order_keys = []
        hidden_offset = len(visible_refs)
        for i, mat in enumerate(materials):
            pos = position.get(core.mat_ref(mat))
            if pos is None:
                flt_flags.append(0)
                order_keys.append(hidden_offset + i)
            else:
                flt_flags.append(flag)
                order_keys.append(pos)
        # flt_neworder[i] = new position of item i
        ranking = sorted(range(len(order_keys)), key=order_keys.__getitem__)
        flt_neworder = [0] * len(order_keys)
        for new_pos, old_index in enumerate(ranking):
            flt_neworder[old_index] = new_pos
        return flt_flags, flt_neworder


class AMM_UL_LibraryFiles(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.label(text=item.name, icon='FILE_BLEND')
        if item.error:
            row.label(text="", icon='ERROR')
        elif item.material_count >= 0:
            row.label(text=str(item.material_count))

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        text = self.filter_name.lower()
        flags = [self.bitflag_filter_item if (not text or text in it.name.lower()) else 0 for it in items]
        return flags, []


class AMM_UL_LibraryItems(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "selected", text="")
        row.label(text=item.name, icon='MATERIAL')
        if item.exists_locally:
            row.label(text="", icon='DUPLICATE')

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        text = self.filter_name.lower()
        flags = [self.bitflag_filter_item if (not text or text in it.name.lower()) else 0 for it in items]
        return flags, []


class AMM_UL_Collections(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon='OUTLINER_COLLECTION')
        row.label(text=str(len(item.items)))


# ---------------------------------------------------------------------------
# Library sources and progressive scanning
# ---------------------------------------------------------------------------

_source_items = []
_name_cache = {}   # filepath -> (mtime, [material names])
_scan_state = {"queue": [], "source": "", "running": False}


def clear_cache():
    _name_cache.clear()


def library_sources(context=None):
    """List of (identifier, label, path) for every enabled library folder."""
    prefs = utils.get_prefs(context)
    sources = []
    if prefs is None:
        return sources
    seen = set()
    if prefs.default_library_dir:
        path = bpy.path.abspath(prefs.default_library_dir)
        sources.append(("DEFAULT", "Default Library", path))
        seen.add(os.path.normcase(os.path.normpath(path)))
    for i, lib in enumerate(prefs.libraries):
        if not lib.enabled or not lib.path:
            continue
        path = bpy.path.abspath(lib.path)
        norm = os.path.normcase(os.path.normpath(path))
        if norm in seen:
            continue
        seen.add(norm)
        sources.append((f"LIB_{i}", lib.name or os.path.basename(path), path))
    return sources


def library_source_items(context):
    items = [(sid, label, path, 'FILE_FOLDER', n) for n, (sid, label, path) in enumerate(library_sources(context))]
    if not items:
        items = [('NONE', "No Library", "Add library folders in the preferences", 'ERROR', 0)]
    _source_items[:] = items
    return _source_items


def source_path(context, source_id):
    for sid, _label, path in library_sources(context):
        if sid == source_id:
            return path
    return ""


def read_material_names(filepath):
    """Read material names of a .blend without loading any data-block."""
    try:
        mtime = os.path.getmtime(filepath)
    except OSError as exc:
        raise OSError(f"Cannot access file: {exc}")
    cached = _name_cache.get(filepath)
    if cached and cached[0] == mtime:
        return cached[1]
    with bpy.data.libraries.load(filepath, link=False) as (data_from, _data_to):
        names = list(data_from.materials)
    _name_cache[filepath] = (mtime, names)
    return names


def _iter_blend_files(root, recursive):
    if recursive:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for fn in filenames:
                if fn.lower().endswith(".blend"):
                    yield os.path.join(dirpath, fn)
    else:
        try:
            for entry in os.scandir(root):
                if entry.is_file() and entry.name.lower().endswith(".blend"):
                    yield entry.path
        except OSError:
            return


def _scan_step():
    """Timer callback: read a few files per tick so the UI stays responsive."""
    wm = bpy.context.window_manager
    if wm is None or not _scan_state["running"]:
        _scan_state["running"] = False
        return None
    rt = wm.amm_runtime
    batch = max(1, utils.pref("scan_batch_size", 2))
    for _ in range(batch):
        if not _scan_state["queue"]:
            break
        index = _scan_state["queue"].pop(0)
        if index >= len(rt.lib_files):
            continue
        item = rt.lib_files[index]
        try:
            item.material_count = len(read_material_names(item.filepath))
            item.error = ""
        except Exception as exc:  # corrupt or unreadable files must not stop the scan
            item.material_count = 0
            item.error = str(exc)[:200]
    total = len(rt.lib_files)
    done = total - len(_scan_state["queue"])
    rt.lib_progress = f"Scanning {done}/{total}"
    _tag_redraw()
    if _scan_state["queue"]:
        return 0.01
    rt.lib_scanning = False
    rt.lib_progress = f"{total} file(s) scanned"
    _scan_state["running"] = False
    return None


def _tag_redraw():
    wm = bpy.context.window_manager
    if wm is None:
        return
    for window in wm.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def stop_scan():
    _scan_state["running"] = False
    _scan_state["queue"] = []
    if bpy.app.timers.is_registered(_scan_step):
        bpy.app.timers.unregister(_scan_step)


def load_file_materials(context, index):
    rt = context.window_manager.amm_runtime
    rt.lib_items.clear()
    if not (0 <= index < len(rt.lib_files)):
        return
    lib_file = rt.lib_files[index]
    try:
        names = read_material_names(lib_file.filepath)
    except Exception as exc:
        lib_file.error = str(exc)[:200]
        return
    lib_file.material_count = len(names)
    local = {m.name for m in bpy.data.materials if m.library is None}
    for name in names:
        item = rt.lib_items.add()
        item.name = name
        item.filepath = lib_file.filepath
        item.exists_locally = name in local


# ---------------------------------------------------------------------------
# Import helpers
# ---------------------------------------------------------------------------

def import_materials(context, filepath, names, link=False, policy='RENAME'):
    """Append or link ``names`` from ``filepath``.

    Returns a dict with lists: imported, skipped, replaced, errors.
    """
    result = {"imported": [], "skipped": [], "replaced": [], "errors": []}
    filepath = bpy.path.abspath(filepath)
    if not os.path.isfile(filepath):
        result["errors"].append(f"File not found: {filepath}")
        return result
    if bpy.data.filepath and os.path.normcase(os.path.abspath(bpy.data.filepath)) == os.path.normcase(filepath):
        result["errors"].append("Cannot import from the currently open file")
        return result

    local_names = {m.name for m in bpy.data.materials if m.library is None}
    wanted = list(dict.fromkeys(names))
    if policy == 'SKIP' and not link:
        result["skipped"] = [n for n in wanted if n in local_names]
        wanted = [n for n in wanted if n not in local_names]
    if not wanted:
        return result

    try:
        with bpy.data.libraries.load(filepath, link=link) as (data_from, data_to):
            available = set(data_from.materials)
            missing = [n for n in wanted if n not in available]
            result["errors"].extend(f"'{n}' not found in file" for n in missing)
            request = [n for n in wanted if n in available]
            # Blender replaces the names in the assigned list with the loaded
            # IDs, so give it a copy and keep the requested names.
            data_to.materials = list(request)
    except Exception as exc:
        result["errors"].append(f"Import failed: {exc}")
        return result

    default_cat = utils.pref("default_category_id", 'CUSTOM') or 'CUSTOM'
    for requested, mat in zip(request, data_to.materials):
        if mat is None:
            result["errors"].append(f"'{requested}' could not be loaded")
            continue
        if not link:
            mat.amm.uid = utils.new_uid()  # a new copy gets its own identity
            mat.amm.source_file = filepath
            if not mat.amm.category_id and mat.amm.category == 'CUSTOM':
                mat.amm.category_id = default_cat
            if policy == 'REPLACE' and mat.name != requested:
                old = bpy.data.materials.get(requested)
                if old is not None and old.library is None and old != mat:
                    old.user_remap(mat)
                    bpy.data.materials.remove(old)
                    mat.name = requested
                    result["replaced"].append(requested)
        result["imported"].append(mat)
        core.log_event(context.scene, 'IMPORTED', mat, detail=os.path.basename(filepath))
    core.CACHE.invalidate(images=True)
    return result


def report_import(op, result):
    imported = len(result["imported"])
    msg = f"Imported {imported} material(s)"
    if result["replaced"]:
        msg += f", replaced {len(result['replaced'])}"
    if result["skipped"]:
        msg += f", skipped {len(result['skipped'])} existing"
    if result["errors"]:
        for err in result["errors"][:5]:
            op.report({'WARNING'}, err)
        msg += f", {len(result['errors'])} error(s)"
    op.report({'WARNING'} if result["errors"] and not imported else {'INFO'}, msg)


CONFLICT_ITEMS = [
    ('PREFS', "Use Preferences", "Use the conflict policy from the add-on preferences"),
    ('RENAME', "Keep Both (Rename)", "Imported material gets a .001 suffix"),
    ('SKIP', "Skip Existing", "Do not import materials whose name already exists"),
    ('REPLACE', "Replace Existing", "Remap users of the existing material to the imported one"),
]


def _policy(value):
    return utils.pref("import_conflict", 'RENAME') if value == 'PREFS' else value


# ---------------------------------------------------------------------------
# Operators: selection & basic material management
# ---------------------------------------------------------------------------

class AMM_OT_SelectMaterial(Operator):
    """Make this the active material of the manager"""
    bl_idname = "amm.select_material"
    bl_label = "Select Material"
    bl_options = {'INTERNAL'}

    material: StringProperty()

    def execute(self, context):
        mat = core.resolve_ref(self.material)
        if mat is None:
            self.report({'ERROR'}, "Material no longer exists")
            return {'CANCELLED'}
        core.set_active_material(context, mat)
        return {'FINISHED'}


class AMM_OT_SetSection(Operator):
    """Switch the manager to another section"""
    bl_idname = "amm.set_section"
    bl_label = "Open Section"
    bl_options = {'INTERNAL'}

    section: StringProperty()
    library_tab: StringProperty(default="")

    def execute(self, context):
        settings = context.scene.amm_props
        try:
            settings.section = self.section
            if self.library_tab:
                settings.library_tab = self.library_tab
        except TypeError:
            return {'CANCELLED'}
        return {'FINISHED'}


class AMM_OT_GridPage(Operator):
    """Show another page of thumbnails"""
    bl_idname = "amm.grid_page"
    bl_label = "Change Page"
    bl_options = {'INTERNAL'}

    delta: IntProperty(default=1)

    def execute(self, context):
        settings = context.scene.amm_props
        settings.grid_page = max(0, settings.grid_page + self.delta)
        return {'FINISHED'}


class AMM_OT_Refresh(Operator):
    """Rebuild material statistics (use when Auto Refresh is disabled)"""
    bl_idname = "amm.refresh"
    bl_label = "Refresh"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        core.ensure_all_uids()
        core.CACHE.invalidate(images=True)
        core.CACHE.refresh()
        return {'FINISHED'}


class AMM_OT_DuplicateMaterial(Operator):
    """Duplicate the material (node tree and settings are copied)"""
    bl_idname = "amm.duplicate_material"
    bl_label = "Duplicate Material"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        if mat is None:
            self.report({'ERROR'}, "No material selected")
            return {'CANCELLED'}
        new = mat.copy()
        if mat.library is not None:
            new.name = mat.name
        new.amm.uid = utils.new_uid()
        new.amm.is_checked = False
        if new.asset_data is not None:
            new.asset_clear()
        core.log_event(context.scene, 'DUPLICATED', new, detail=f"from {mat.name}")
        core.set_active_material(context, new)
        core.CACHE.invalidate(images=False)
        self.report({'INFO'}, f"Created '{new.name}'")
        return {'FINISHED'}


class AMM_OT_DeleteMaterial(Operator):
    """Delete the material from the project (asks for confirmation)"""
    bl_idname = "amm.delete_material"
    bl_label = "Delete Material"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()

    def invoke(self, context, event):
        mat = core.material_from_op(context, self.material)
        if mat is None:
            self.report({'ERROR'}, "No material selected")
            return {'CANCELLED'}
        self.material = core.mat_ref(mat)
        if utils.pref("confirm_delete", True):
            return context.window_manager.invoke_props_dialog(self, width=360)
        return self.execute(context)

    def draw(self, context):
        mat = core.resolve_ref(self.material)
        col = self.layout.column()
        if mat is None:
            col.label(text="Material no longer exists", icon='ERROR')
            return
        info = core.CACHE.get(mat)
        col.label(text=f"Delete '{mat.name}'?", icon='TRASH')
        if info.objects:
            col.label(text=f"Used by {len(info.objects)} object(s): slots will become empty", icon='ERROR')
            col.label(text=", ".join(info.objects[:4]) + (" ..." if len(info.objects) > 4 else ""))
        if mat.use_fake_user:
            col.label(text="Material has a fake user (protected)", icon='FAKE_USER_ON')
        col.label(text="Can be restored with Undo (Ctrl+Z)", icon='INFO')

    def execute(self, context):
        mat = core.resolve_ref(self.material)
        if mat is None:
            self.report({'ERROR'}, "Material no longer exists")
            return {'CANCELLED'}
        if mat.library is not None:
            self.report({'ERROR'}, "Linked materials cannot be deleted here; remove the library link instead")
            return {'CANCELLED'}
        name = mat.name
        core.log_event(context.scene, 'DELETED', mat)
        bpy.data.materials.remove(mat)
        core.set_active_material(context, None)
        core.CACHE.invalidate(images=False)
        self.report({'INFO'}, f"Deleted '{name}'")
        return {'FINISHED'}


class AMM_OT_ToggleFavorite(Operator):
    """Toggle favorite state"""
    bl_idname = "amm.toggle_favorite"
    bl_label = "Toggle Favorite"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        if mat is None or mat.library is not None:
            return {'CANCELLED'}
        mat.amm.is_favorite = not mat.amm.is_favorite
        return {'FINISHED'}


class AMM_OT_MarkAsset(Operator):
    """Mark the material as an asset (visible in Blender's Asset Browser) or clear it"""
    bl_idname = "amm.mark_asset"
    bl_label = "Mark as Asset"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()
    clear: BoolProperty(default=False)

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        if mat is None or mat.library is not None:
            self.report({'ERROR'}, "Select a local material")
            return {'CANCELLED'}
        if self.clear:
            mat.asset_clear()
            self.report({'INFO'}, f"'{mat.name}' is no longer an asset")
        else:
            mark_as_asset(mat)
            self.report({'INFO'}, f"'{mat.name}' marked as asset")
        core.CACHE.mark_material(mat)
        return {'FINISHED'}


def mark_as_asset(mat):
    if mat.asset_data is None:
        mat.asset_mark()
    try:
        mat.asset_generate_preview()
    except (RuntimeError, AttributeError):
        pass
    if mat.asset_data is not None:
        label = category_label(get_category(mat))[0]
        tags = mat.asset_data.tags
        existing = {t.name for t in tags}
        for tag in [label] + [t.strip() for t in mat.amm.tags.split(",") if t.strip()]:
            if tag not in existing:
                tags.new(tag, skip_if_exists=True)


# ---------------------------------------------------------------------------
# Operators: import / export / library
# ---------------------------------------------------------------------------

class AMM_OT_ImportBlend(Operator, ImportHelper):
    """Import materials from a .blend file"""
    bl_idname = "amm.import_material"
    bl_label = "Import Materials"
    bl_options = {'REGISTER', 'UNDO'}

    filename_ext = ".blend"
    filter_glob: StringProperty(default="*.blend", options={'HIDDEN'})
    name_filter: StringProperty(
        name="Name Contains", default="",
        description="Only import materials whose name contains this text (empty = all)",
    )
    conflict: EnumProperty(name="Name Conflicts", items=CONFLICT_ITEMS, default='PREFS')
    link: BoolProperty(name="Link", default=False, description="Link instead of append")

    def execute(self, context):
        path = self.filepath
        if not path or not os.path.isfile(path):
            self.report({'ERROR'}, "Invalid file path")
            return {'CANCELLED'}
        try:
            names = read_material_names(path)
        except Exception as exc:
            self.report({'ERROR'}, f"Cannot read file: {exc}")
            return {'CANCELLED'}
        text = self.name_filter.lower().strip()
        if text:
            names = [n for n in names if text in n.lower()]
        if not names:
            self.report({'WARNING'}, "No matching materials found in the file")
            return {'CANCELLED'}
        result = import_materials(context, path, names, self.link, _policy(self.conflict))
        report_import(self, result)
        if result["imported"]:
            core.set_active_material(context, result["imported"][0])
        return {'FINISHED'} if result["imported"] or result["skipped"] else {'CANCELLED'}


class AMM_OT_LibraryScan(Operator):
    """Scan the selected library folder for .blend files (progressive, non-blocking)"""
    bl_idname = "amm.library_scan"
    bl_label = "Scan Library"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        rt = context.window_manager.amm_runtime
        path = source_path(context, rt.lib_source)
        if not path or not os.path.isdir(path):
            self.report({'ERROR'}, "Library folder not found. Check the preferences")
            return {'CANCELLED'}
        stop_scan()
        rt.lib_files.clear()
        rt.lib_items.clear()
        rt.lib_file_index = -1
        files = sorted(_iter_blend_files(path, utils.pref("scan_recursive", True)), key=str.lower)
        for fp in files:
            item = rt.lib_files.add()
            item.name = os.path.relpath(fp, path)
            item.filepath = fp
            item.material_count = -1
        if not files:
            rt.lib_progress = "No .blend files found"
            return {'FINISHED'}
        _scan_state["queue"] = list(range(len(files)))
        _scan_state["running"] = True
        rt.lib_scanning = True
        rt.lib_progress = f"Scanning 0/{len(files)}"
        bpy.app.timers.register(_scan_step, first_interval=0.01)
        return {'FINISHED'}


class AMM_OT_LibraryStopScan(Operator):
    """Stop the running library scan"""
    bl_idname = "amm.library_stop_scan"
    bl_label = "Stop Scan"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        stop_scan()
        rt = context.window_manager.amm_runtime
        rt.lib_scanning = False
        rt.lib_progress = "Scan stopped"
        return {'FINISHED'}


class AMM_OT_LibrarySelect(Operator):
    """Select or deselect all materials of the library file"""
    bl_idname = "amm.library_select"
    bl_label = "Select"
    bl_options = {'INTERNAL'}

    action: EnumProperty(items=[('ALL', "All", ""), ('NONE', "None", ""), ('NEW', "New Only", "")])

    def execute(self, context):
        for item in context.window_manager.amm_runtime.lib_items:
            if self.action == 'ALL':
                item.selected = True
            elif self.action == 'NONE':
                item.selected = False
            else:
                item.selected = not item.exists_locally
        return {'FINISHED'}


class AMM_OT_LibraryImportSelected(Operator):
    """Import the checked materials of the selected library file"""
    bl_idname = "amm.library_import_selected"
    bl_label = "Import Selected"
    bl_options = {'REGISTER', 'UNDO'}

    conflict: EnumProperty(name="Name Conflicts", items=CONFLICT_ITEMS, default='PREFS')

    @classmethod
    def poll(cls, context):
        return any(i.selected for i in context.window_manager.amm_runtime.lib_items)

    def execute(self, context):
        rt = context.window_manager.amm_runtime
        by_file = {}
        for item in rt.lib_items:
            if item.selected:
                by_file.setdefault(item.filepath, []).append(item.name)
        total = {"imported": [], "skipped": [], "replaced": [], "errors": []}
        for path, names in by_file.items():
            res = import_materials(context, path, names, rt.lib_link, _policy(self.conflict))
            for key in total:
                total[key].extend(res[key])
        report_import(self, total)
        if total["imported"]:
            core.set_active_material(context, total["imported"][0])
        local = {m.name for m in bpy.data.materials if m.library is None}
        for item in rt.lib_items:
            item.exists_locally = item.name in local
            item.selected = False
        return {'FINISHED'}


class AMM_OT_SaveToLibrary(Operator):
    """Save the material into a .blend file inside the chosen library folder"""
    bl_idname = "amm.save_to_library"
    bl_label = "Save to Library"
    bl_options = {'REGISTER'}

    material: StringProperty()
    library: EnumProperty(name="Library", items=lambda self, ctx: library_source_items(ctx))
    overwrite: BoolProperty(name="Overwrite Existing File", default=False)

    def invoke(self, context, event):
        if not library_sources(context):
            self.report({'ERROR'}, "No library folder configured (Preferences > Libraries)")
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=380)

    def draw(self, context):
        mat = core.material_from_op(context, self.material)
        col = self.layout.column()
        col.label(text=f"Material: {mat.name if mat else '-'}", icon='MATERIAL')
        col.prop(self, "library")
        col.prop(self, "overwrite")

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        if mat is None:
            self.report({'ERROR'}, "No material selected")
            return {'CANCELLED'}
        folder = source_path(context, self.library)
        if not folder or not os.path.isdir(folder):
            self.report({'ERROR'}, "Library folder does not exist")
            return {'CANCELLED'}
        filepath = os.path.join(folder, utils.safe_filename(mat.name) + ".blend")
        if os.path.exists(filepath) and not self.overwrite:
            self.report({'ERROR'}, f"'{os.path.basename(filepath)}' exists. Enable Overwrite to replace it")
            return {'CANCELLED'}
        try:
            write_materials(filepath, {mat}, as_asset=utils.pref("mark_saved_as_asset", True))
        except Exception as exc:
            self.report({'ERROR'}, f"Save failed: {exc}")
            return {'CANCELLED'}
        _name_cache.pop(filepath, None)
        core.log_event(context.scene, 'EXPORTED', mat, detail=filepath)
        self.report({'INFO'}, f"Saved to {filepath}")
        return {'FINISHED'}


def write_materials(filepath, materials, as_asset=False):
    """Write materials (and their images/node groups) into a standalone .blend."""
    marked = []
    if as_asset:
        for mat in materials:
            if mat.library is None and mat.asset_data is None:
                marked.append((mat, mat.use_fake_user))
                mark_as_asset(mat)
    try:
        bpy.data.libraries.write(filepath, set(materials), path_remap='RELATIVE_ALL', fake_user=True)
    finally:
        # The asset mark is only wanted in the library file, not in this project.
        # asset_clear() also clears the fake user: restore what the user had.
        for mat, had_fake_user in marked:
            mat.asset_clear()
            mat.use_fake_user = had_fake_user


class AMM_OT_ExportMaterials(Operator, ExportHelper):
    """Export materials to a new .blend file (usable as a library)"""
    bl_idname = "amm.export_materials"
    bl_label = "Export Materials"
    bl_options = {'REGISTER'}

    filename_ext = ".blend"
    filter_glob: StringProperty(default="*.blend", options={'HIDDEN'})
    scope: EnumProperty(
        name="Materials",
        items=[('ACTIVE', "Active Material", ""), ('FAVORITES', "Favorites", ""),
               ('FILTERED', "Filtered List", ""), ('CHECKED', "Checked", ""), ('ALL', "All Local", "")],
        default='ACTIVE',
    )
    as_asset: BoolProperty(name="Mark as Assets", default=True)

    def execute(self, context):
        settings = context.scene.amm_props
        if self.scope == 'ACTIVE':
            mat = core.get_active_material(context)
            mats = [mat] if mat else []
        elif self.scope == 'FAVORITES':
            mats = [m for m in bpy.data.materials if m.amm.is_favorite]
        elif self.scope == 'FILTERED':
            mats = [core.resolve_ref(r) for r in core.filtered_refs(settings)]
        elif self.scope == 'CHECKED':
            mats = [m for m in bpy.data.materials if m.amm.is_checked]
        else:
            mats = [m for m in bpy.data.materials if m.library is None]
        mats = [m for m in mats if m is not None and not m.is_grease_pencil and not utils.is_internal(m)]
        if not mats:
            self.report({'ERROR'}, "No materials to export")
            return {'CANCELLED'}
        try:
            write_materials(self.filepath, mats, as_asset=self.as_asset)
        except Exception as exc:
            self.report({'ERROR'}, f"Export failed: {exc}")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Exported {len(mats)} material(s) to {self.filepath}")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Operators: collections
# ---------------------------------------------------------------------------

class AMM_OT_CollectionAdd(Operator):
    """Create a new material collection"""
    bl_idname = "amm.collection_add"
    bl_label = "New Collection"
    bl_options = {'REGISTER', 'UNDO'}

    name: StringProperty(name="Name", default="New Collection")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        settings = context.scene.amm_props
        name = self.name.strip() or "Collection"
        existing = {c.name for c in settings.collections}
        coll = settings.collections.add()
        coll.name = utils.unique_name(name, existing)
        settings.active_collection_index = len(settings.collections) - 1
        return {'FINISHED'}


class AMM_OT_CollectionRemove(Operator):
    """Delete the active material collection (materials are kept)"""
    bl_idname = "amm.collection_remove"
    bl_label = "Delete Collection"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        s = context.scene.amm_props
        return 0 <= s.active_collection_index < len(s.collections)

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        s = context.scene.amm_props
        s.collections.remove(s.active_collection_index)
        s.active_collection_index = max(0, s.active_collection_index - 1)
        return {'FINISHED'}


class AMM_OT_CollectionRename(Operator):
    """Rename the active material collection"""
    bl_idname = "amm.collection_rename"
    bl_label = "Rename Collection"
    bl_options = {'REGISTER', 'UNDO'}

    name: StringProperty(name="Name")

    @classmethod
    def poll(cls, context):
        s = context.scene.amm_props
        return 0 <= s.active_collection_index < len(s.collections)

    def invoke(self, context, event):
        s = context.scene.amm_props
        self.name = s.collections[s.active_collection_index].name
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        s = context.scene.amm_props
        coll = s.collections[s.active_collection_index]
        name = self.name.strip()
        if not name:
            self.report({'ERROR'}, "Name is empty")
            return {'CANCELLED'}
        others = {c.name for c in s.collections if c != coll}
        coll.name = utils.unique_name(name, others)
        return {'FINISHED'}


class AMM_OT_CollectionAddMaterial(Operator):
    """Add the material(s) to the active collection"""
    bl_idname = "amm.collection_add_material"
    bl_label = "Add to Collection"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()
    checked: BoolProperty(default=False, description="Add all checked materials")

    @classmethod
    def poll(cls, context):
        return core.active_collection(context.scene.amm_props) is not None

    def execute(self, context):
        coll = core.active_collection(context.scene.amm_props)
        if self.checked:
            mats = [m for m in bpy.data.materials if m.amm.is_checked]
        else:
            mat = core.material_from_op(context, self.material)
            mats = [mat] if mat else []
        if not mats:
            self.report({'ERROR'}, "No material to add")
            return {'CANCELLED'}
        added = 0
        for mat in mats:
            uid = core.ensure_uid(mat)
            if not core.collection_contains(coll, uid):
                coll.items.add().uid = uid
                added += 1
        self.report({'INFO'}, f"Added {added} material(s) to '{coll.name}'")
        return {'FINISHED'}


class AMM_OT_CollectionRemoveMaterial(Operator):
    """Remove the material from the active collection"""
    bl_idname = "amm.collection_remove_material"
    bl_label = "Remove from Collection"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()

    @classmethod
    def poll(cls, context):
        return core.active_collection(context.scene.amm_props) is not None

    def execute(self, context):
        coll = core.active_collection(context.scene.amm_props)
        mat = core.material_from_op(context, self.material)
        if mat is None:
            return {'CANCELLED'}
        uid = core.get_uid(mat)
        for i, item in enumerate(coll.items):
            if item.uid == uid:
                coll.items.remove(i)
                return {'FINISHED'}
        self.report({'INFO'}, "Material is not in this collection")
        return {'CANCELLED'}


class AMM_OT_CollectionPurge(Operator):
    """Remove entries of deleted materials from all collections"""
    bl_idname = "amm.collection_purge"
    bl_label = "Remove Missing Entries"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        removed = 0
        valid = {core.get_uid(m) for m in bpy.data.materials}
        for coll in context.scene.amm_props.collections:
            for i in range(len(coll.items) - 1, -1, -1):
                if coll.items[i].uid not in valid:
                    coll.items.remove(i)
                    removed += 1
        self.report({'INFO'}, f"Removed {removed} missing entr{'y' if removed == 1 else 'ies'}")
        return {'FINISHED'}


classes = (
    AMM_UL_MaterialList,
    AMM_UL_LibraryFiles,
    AMM_UL_LibraryItems,
    AMM_UL_Collections,
    AMM_OT_SelectMaterial,
    AMM_OT_SetSection,
    AMM_OT_GridPage,
    AMM_OT_Refresh,
    AMM_OT_DuplicateMaterial,
    AMM_OT_DeleteMaterial,
    AMM_OT_ToggleFavorite,
    AMM_OT_MarkAsset,
    AMM_OT_ImportBlend,
    AMM_OT_LibraryScan,
    AMM_OT_LibraryStopScan,
    AMM_OT_LibrarySelect,
    AMM_OT_LibraryImportSelected,
    AMM_OT_SaveToLibrary,
    AMM_OT_ExportMaterials,
    AMM_OT_CollectionAdd,
    AMM_OT_CollectionRemove,
    AMM_OT_CollectionRename,
    AMM_OT_CollectionAddMaterial,
    AMM_OT_CollectionRemoveMaterial,
    AMM_OT_CollectionPurge,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    stop_scan()
    clear_cache()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
