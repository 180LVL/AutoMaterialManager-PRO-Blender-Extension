# SPDX-License-Identifier: GPL-3.0-or-later
"""Add-on preferences, persistent settings mirror and keymap registration."""

import os

import bpy
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    StringProperty,
)
from bpy.types import AddonPreferences, Operator, PropertyGroup

from . import core, utils
from .properties import ASSIGN_MODES, _category_enum_items, _enum_ident, _enum_number

SETTINGS_FILE = "settings.json"
SCALAR_KEYS = (
    "default_library_dir", "default_category_id", "default_view", "thumbnail_size",
    "grid_columns", "grid_page_size", "list_thumbnails", "recent_limit", "history_limit",
    "history_track_edits", "auto_refresh", "confirm_delete", "default_assign_mode",
    "import_conflict", "protect_fake_user", "sync_favorites", "scan_recursive",
    "scan_batch_size", "mark_saved_as_asset",
)

_restoring = False


def _settings_path():
    return os.path.join(utils.user_dir(), SETTINGS_FILE)


def save_settings(prefs=None):
    """Mirror preferences to the user directory so they survive disable/enable."""
    if _restoring:
        return
    prefs = prefs or utils.get_prefs()
    if prefs is None:
        return
    data = {key: getattr(prefs, key) for key in SCALAR_KEYS}
    data["libraries"] = [{"name": l.name, "path": l.path, "enabled": l.enabled} for l in prefs.libraries]
    data["user_categories"] = [c.name for c in prefs.user_categories if c.name]
    try:
        utils.save_json(_settings_path(), data)
    except OSError as exc:
        print(f"[AMM PRO] Could not save settings: {exc}")


def restore_settings():
    global _restoring
    prefs = utils.get_prefs()
    if prefs is None or prefs.settings_initialized:
        return
    data = utils.load_json(_settings_path(), None)
    _restoring = True
    try:
        if isinstance(data, dict):
            for key in SCALAR_KEYS:
                if key in data:
                    try:
                        setattr(prefs, key, data[key])
                    except (TypeError, ValueError):
                        pass
            if not len(prefs.libraries):
                for lib in data.get("libraries", []):
                    item = prefs.libraries.add()
                    item.name = lib.get("name", "Library")
                    item.path = lib.get("path", "")
                    item.enabled = lib.get("enabled", True)
            if not len(prefs.user_categories):
                for name in data.get("user_categories", []):
                    prefs.user_categories.add().name = name
        prefs.settings_initialized = True
    finally:
        _restoring = False


def _save_update(self, context):
    save_settings()


class AMM_LibraryPath(PropertyGroup):
    path: StringProperty(name="Path", subtype='DIR_PATH', update=_save_update)
    enabled: BoolProperty(name="Enabled", default=True, update=_save_update)


class AMM_UserCategory(PropertyGroup):
    pass


IMPORT_CONFLICT_ITEMS = [
    ('RENAME', "Keep Both (Rename)", "Imported material gets a .001 suffix"),
    ('SKIP', "Skip Existing", "Do not import materials whose name already exists"),
    ('REPLACE', "Replace Existing", "Remap users of the existing material to the imported one"),
]


class AMM_AddonPreferences(AddonPreferences):
    bl_idname = utils.ADDON_ID

    default_library_dir: StringProperty(
        name="Default Library Directory", subtype='DIR_PATH', update=_save_update,
        description="Folder used by 'Save to Library' and as the first library source",
    )
    libraries: CollectionProperty(type=AMM_LibraryPath)
    library_index: IntProperty(default=0)
    user_categories: CollectionProperty(type=AMM_UserCategory)
    category_index: IntProperty(default=0)

    default_category_id: StringProperty(default='CUSTOM', update=_save_update)
    default_category: EnumProperty(
        name="Default Category", items=_category_enum_items,
        get=lambda self: _enum_number(self.default_category_id or 'CUSTOM'),
        set=lambda self, v: setattr(self, "default_category_id", _enum_ident(v)),
        description="Category given to materials created or imported by the add-on",
    )
    default_view: EnumProperty(
        name="Default View", items=[('LIST', "List", ""), ('GRID', "Grid", "")],
        default='LIST', update=_save_update,
    )
    thumbnail_size: FloatProperty(
        name="Thumbnail Size", min=2.0, max=10.0, default=5.0, update=_save_update,
        description="Scale of thumbnails in grid view and the details preview",
    )
    grid_columns: IntProperty(
        name="Grid Columns", min=1, max=8, default=2, update=_save_update,
        description="Columns in the sidebar grid (the F5 window adds two more)",
    )
    grid_page_size: IntProperty(
        name="Thumbnails per Page", min=4, max=64, default=12, update=_save_update,
        description="Limits how many previews are requested at once",
    )
    list_thumbnails: BoolProperty(
        name="Thumbnails in List", default=True, update=_save_update,
        description="Show material previews in list rows (disable for very large projects)",
    )
    recent_limit: IntProperty(name="Recent Materials Limit", min=1, max=50, default=10, update=_save_update)
    history_limit: IntProperty(name="History Limit", min=10, max=1000, default=100, update=_save_update)
    history_track_edits: BoolProperty(
        name="Track Edits in History", default=True, update=_save_update,
        description="Log 'Material Edited' entries (at most once a minute per material)",
    )
    auto_refresh: BoolProperty(
        name="Auto Refresh", default=True, update=_save_update,
        description="Update statistics automatically when the scene changes. "
                    "Disable for huge scenes and use the Refresh button instead",
    )
    confirm_delete: BoolProperty(name="Confirm Before Deletion", default=True, update=_save_update)
    default_assign_mode: EnumProperty(
        name="Default Assignment Mode", items=ASSIGN_MODES, default='ACTIVE_REPLACE', update=_save_update,
    )
    import_conflict: EnumProperty(
        name="Name Conflicts", items=IMPORT_CONFLICT_ITEMS, default='RENAME', update=_save_update,
        description="What to do when an imported material has the same name as a local one",
    )
    protect_fake_user: BoolProperty(
        name="Protect Fake User Materials", default=True, update=_save_update,
        description="Cleanup never removes materials with a fake user",
    )
    sync_favorites: BoolProperty(
        name="Global Favorites", default=False, update=_save_update,
        description="Store favorites in the user folder and re-apply them in every project by name",
    )
    scan_recursive: BoolProperty(name="Scan Sub-Folders", default=True, update=_save_update)
    scan_batch_size: IntProperty(
        name="Files per Step", min=1, max=20, default=2, update=_save_update,
        description="How many .blend files are read per step while scanning a library",
    )
    mark_saved_as_asset: BoolProperty(
        name="Mark Saved Materials as Assets", default=True, update=_save_update,
        description="Materials saved to a library appear in Blender's Asset Browser",
    )
    settings_initialized: BoolProperty(default=False, options={'HIDDEN'})

    def draw(self, context):
        draw_preferences(self, context, self.layout, full=True)


def draw_preferences(prefs, context, layout, full=False):
    col = layout.column()

    box = col.box()
    box.label(text="Libraries", icon='FILE_FOLDER')
    box.prop(prefs, "default_library_dir")
    row = box.row()
    row.template_list("AMM_UL_LibraryPaths", "", prefs, "libraries", prefs, "library_index", rows=3)
    sub = row.column(align=True)
    sub.operator("amm.library_path_add", text="", icon='ADD')
    sub.operator("amm.library_path_remove", text="", icon='REMOVE')
    sub.separator()
    sub.operator("amm.library_add_asset_libraries", text="", icon='ASSET_MANAGER')
    flow = box.column(align=True)
    flow.prop(prefs, "scan_recursive")
    flow.prop(prefs, "scan_batch_size")
    flow.prop(prefs, "import_conflict")
    flow.prop(prefs, "mark_saved_as_asset")

    box = col.box()
    box.label(text="Categories", icon='BOOKMARKS')
    box.prop(prefs, "default_category")
    row = box.row()
    row.template_list("AMM_UL_UserCategories", "", prefs, "user_categories", prefs, "category_index", rows=3)
    sub = row.column(align=True)
    sub.operator("amm.category_add", text="", icon='ADD')
    sub.operator("amm.category_remove", text="", icon='REMOVE')

    box = col.box()
    box.label(text="Interface", icon='WINDOW')
    flow = box.column(align=True)
    flow.prop(prefs, "default_view")
    flow.prop(prefs, "thumbnail_size")
    flow.prop(prefs, "grid_columns")
    flow.prop(prefs, "grid_page_size")
    flow.prop(prefs, "list_thumbnails")
    flow.prop(prefs, "default_assign_mode")

    box = col.box()
    box.label(text="Behavior", icon='SETTINGS')
    flow = box.column(align=True)
    flow.prop(prefs, "confirm_delete")
    flow.prop(prefs, "protect_fake_user")
    flow.prop(prefs, "auto_refresh")
    flow.prop(prefs, "sync_favorites")
    flow.prop(prefs, "recent_limit")
    flow.prop(prefs, "history_limit")
    flow.prop(prefs, "history_track_edits")

    box = col.box()
    box.label(text="Hotkey", icon='KEYINGSET')
    draw_hotkeys(context, box)

    box = col.box()
    box.label(text="Cache & Storage", icon='FILE_CACHE')
    stats = core.CACHE.stats
    box.label(text=f"Cached materials: {len(core.CACHE.infos)}   images: {len(core.CACHE.image_status)}")
    box.label(text=f"User data: {utils.user_dir()}")
    row = box.row(align=True)
    row.operator("amm.cache_clear", icon='FILE_REFRESH')
    row.operator("amm.open_user_dir", icon='FILE_FOLDER')
    if stats:
        box.label(text=f"Last refresh: {stats.get('total', 0)} materials", icon='INFO')

    row = col.row()
    row.alert = True
    row.operator("amm.prefs_reset", icon='LOOP_BACK')


def draw_hotkeys(context, layout):
    import rna_keymap_ui
    kc = context.window_manager.keyconfigs.user
    found = False
    for km_name in KEYMAP_SPACES:
        km = kc.keymaps.get(km_name[0])
        if km is None:
            continue
        for kmi in km.keymap_items:
            if kmi.idname == "amm.open_manager":
                rna_keymap_ui.draw_kmi([], kc, km, kmi, layout, 0)
                found = True
    if not found:
        layout.label(text="Hotkey not found. Re-enable the add-on to restore it.", icon='ERROR')


# ---------------------------------------------------------------------------
# Operators that belong to preferences
# ---------------------------------------------------------------------------

class AMM_OT_PrefsReset(Operator):
    """Reset all add-on settings to their defaults (libraries and categories are kept)"""
    bl_idname = "amm.prefs_reset"
    bl_label = "Reset Preferences"
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        prefs = utils.get_prefs(context)
        if prefs is None:
            self.report({'ERROR'}, "Preferences not available")
            return {'CANCELLED'}
        for key in SCALAR_KEYS:
            prefs.property_unset(key)
        save_settings(prefs)
        self.report({'INFO'}, "Preferences reset to defaults")
        return {'FINISHED'}


class AMM_OT_CacheClear(Operator):
    """Clear and rebuild all caches (statistics, library scans, texture status)"""
    bl_idname = "amm.cache_clear"
    bl_label = "Clear Cache"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        from . import material_library
        core.CACHE.reset()
        material_library.clear_cache()
        core.ensure_all_uids()
        core.CACHE.refresh()
        self.report({'INFO'}, f"Cache rebuilt ({len(core.CACHE.infos)} materials)")
        return {'FINISHED'}


class AMM_OT_OpenUserDir(Operator):
    """Open the folder where presets, settings and favorites are stored"""
    bl_idname = "amm.open_user_dir"
    bl_label = "Open Data Folder"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        open_folder(utils.user_dir())
        return {'FINISHED'}


def open_folder(path):
    """Open a folder in the system file browser (module level so tests can replace it)."""
    bpy.ops.wm.path_open(filepath=path)


class AMM_OT_LibraryPathAdd(Operator):
    """Add a folder containing .blend material libraries"""
    bl_idname = "amm.library_path_add"
    bl_label = "Add Library Folder"
    bl_options = {'INTERNAL'}

    directory: StringProperty(subtype='DIR_PATH')

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        prefs = utils.get_prefs(context)
        path = bpy.path.abspath(self.directory)
        if not path or not os.path.isdir(path):
            self.report({'ERROR'}, "Please choose an existing folder")
            return {'CANCELLED'}
        norm = os.path.normcase(os.path.normpath(path))
        for lib in prefs.libraries:
            if os.path.normcase(os.path.normpath(bpy.path.abspath(lib.path))) == norm:
                self.report({'INFO'}, "This folder is already a library")
                return {'CANCELLED'}
        item = prefs.libraries.add()
        item.name = os.path.basename(os.path.normpath(path)) or path
        item.path = path
        prefs.library_index = len(prefs.libraries) - 1
        save_settings(prefs)
        return {'FINISHED'}


class AMM_OT_LibraryPathRemove(Operator):
    """Remove the selected library folder from the list (files are not touched)"""
    bl_idname = "amm.library_path_remove"
    bl_label = "Remove Library Folder"
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        prefs = utils.get_prefs(context)
        return prefs is not None and 0 <= prefs.library_index < len(prefs.libraries)

    def execute(self, context):
        prefs = utils.get_prefs(context)
        prefs.libraries.remove(prefs.library_index)
        prefs.library_index = max(0, prefs.library_index - 1)
        save_settings(prefs)
        return {'FINISHED'}


class AMM_OT_LibraryAddAssetLibraries(Operator):
    """Add every asset library configured in Blender's File Paths preferences"""
    bl_idname = "amm.library_add_asset_libraries"
    bl_label = "Add Blender Asset Libraries"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        prefs = utils.get_prefs(context)
        existing = {os.path.normcase(os.path.normpath(bpy.path.abspath(l.path))) for l in prefs.libraries}
        added = 0
        for lib in context.preferences.filepaths.asset_libraries:
            path = bpy.path.abspath(lib.path)
            norm = os.path.normcase(os.path.normpath(path))
            if path and os.path.isdir(path) and norm not in existing:
                item = prefs.libraries.add()
                item.name = lib.name
                item.path = path
                existing.add(norm)
                added += 1
        save_settings(prefs)
        self.report({'INFO'}, f"Added {added} asset librar{'y' if added == 1 else 'ies'}")
        return {'FINISHED'}


class AMM_OT_CategoryAdd(Operator):
    """Create a custom material category"""
    bl_idname = "amm.category_add"
    bl_label = "Add Category"
    bl_options = {'INTERNAL'}

    name: StringProperty(name="Name", default="My Category")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        from .properties import BUILTIN_CATEGORIES, user_category_id
        prefs = utils.get_prefs(context)
        name = self.name.strip()
        if not name:
            self.report({'ERROR'}, "Category name is empty")
            return {'CANCELLED'}
        new_id = user_category_id(name)
        taken = {c[1].lower() for c in BUILTIN_CATEGORIES} | {c.name.lower() for c in prefs.user_categories}
        taken_ids = {user_category_id(c.name) for c in prefs.user_categories}
        if name.lower() in taken or new_id in taken_ids:
            self.report({'ERROR'}, f"Category '{name}' already exists")
            return {'CANCELLED'}
        prefs.user_categories.add().name = name
        prefs.category_index = len(prefs.user_categories) - 1
        save_settings(prefs)
        return {'FINISHED'}


class AMM_OT_CategoryRemove(Operator):
    """Remove the selected custom category. Its materials fall back to 'Custom'"""
    bl_idname = "amm.category_remove"
    bl_label = "Remove Category"
    bl_options = {'INTERNAL', 'UNDO'}

    @classmethod
    def poll(cls, context):
        prefs = utils.get_prefs(context)
        return prefs is not None and 0 <= prefs.category_index < len(prefs.user_categories)

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        from .properties import user_category_id
        prefs = utils.get_prefs(context)
        cat = prefs.user_categories[prefs.category_index]
        cat_id = user_category_id(cat.name)
        moved = 0
        for mat in bpy.data.materials:
            if mat.library is None and mat.amm.category_id == cat_id:
                mat.amm.category_id = 'CUSTOM'
                moved += 1
        prefs.user_categories.remove(prefs.category_index)
        prefs.category_index = max(0, prefs.category_index - 1)
        save_settings(prefs)
        core.CACHE.invalidate(images=False)
        self.report({'INFO'}, f"Category removed, {moved} material(s) moved to Custom")
        return {'FINISHED'}


class AMM_UL_LibraryPaths(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        row.prop(item, "name", text="", emboss=False, icon='FILE_FOLDER')
        sub = row.row()
        sub.alert = bool(item.path) and not os.path.isdir(bpy.path.abspath(item.path))
        sub.prop(item, "path", text="")


class AMM_UL_UserCategories(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon='BOOKMARKS')


# ---------------------------------------------------------------------------
# Keymaps
# ---------------------------------------------------------------------------

KEYMAP_SPACES = (('3D View', 'VIEW_3D'),)
addon_keymaps = []


def register_keymaps():
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm else None
    if kc is None:
        return
    for name, space in KEYMAP_SPACES:
        km = kc.keymaps.new(name=name, space_type=space)
        kmi = km.keymap_items.new("amm.open_manager", 'F5', 'PRESS')
        addon_keymaps.append((km, kmi))


def unregister_keymaps():
    for km, kmi in addon_keymaps:
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    addon_keymaps.clear()


classes = (
    AMM_LibraryPath,
    AMM_UserCategory,
    AMM_AddonPreferences,
    AMM_OT_PrefsReset,
    AMM_OT_CacheClear,
    AMM_OT_OpenUserDir,
    AMM_OT_LibraryPathAdd,
    AMM_OT_LibraryPathRemove,
    AMM_OT_LibraryAddAssetLibraries,
    AMM_OT_CategoryAdd,
    AMM_OT_CategoryRemove,
    AMM_UL_LibraryPaths,
    AMM_UL_UserCategories,
)


def _deferred_restore():
    restore_settings()
    return None


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.app.timers.register(_deferred_restore, first_interval=0.05)


def unregister():
    if bpy.app.timers.is_registered(_deferred_restore):
        bpy.app.timers.unregister(_deferred_restore)
    unregister_keymaps()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
