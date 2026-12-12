# SPDX-License-Identifier: GPL-3.0-or-later
"""User interface: 3D Viewport N-Panel and the expanded F5 manager window.

All draw functions only read data. Heavy work (statistics, filtering) comes
from ``core.CACHE`` which is rebuilt incrementally outside of drawing.
"""

import math

import bpy
from bpy.types import Operator, Panel

from . import core, utils
from .batch_tools import BATCH_OPERATIONS, batch_preview, scope_materials
from .material_creator import (
    GROUP_ICONS, PRESETS, current_user_preset, preview_material, search_presets, user_preset_names,
)
from .material_inspector import describe_source, inspect_material, slot_usage, texture_rows
from .pbr_analyzer import LEVEL_ICONS, SAFE_BULK_FIXES
from . import material_tools
from .properties import ASSIGN_MODES, SECTIONS, category_label

SECTION_ICONS = {s[0]: s[3] for s in SECTIONS}
SECTION_LABELS = {s[0]: s[1] for s in SECTIONS}
DETAIL_SECTIONS = {'DASHBOARD', 'LIBRARY', 'ASSIGN'}
# UILayout.prop(placeholder=...) only exists in newer Blender versions.
HAS_PLACEHOLDER = 'placeholder' in bpy.types.UILayout.bl_rna.functions['prop'].parameters


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _settings(context):
    return context.scene.amm_props


def _rt(context):
    return context.window_manager.amm_runtime


def _header(layout, text, icon='NONE'):
    row = layout.row()
    row.label(text=text, icon=icon)
    return row


def _select_button(layout, mat, text=None, icon='NONE', active=None):
    op = layout.operator("amm.select_material", text=text if text is not None else mat.name,
                         icon=icon, depress=bool(active is not None and mat == active))
    op.material = core.mat_ref(mat)
    return op


def _stat(layout, label, value, icon, alert=False):
    box = layout.box()
    col = box.column(align=True)
    col.alert = alert
    row = col.row()
    row.scale_y = 1.4
    row.label(text=str(value), icon=icon)
    col.label(text=label)


def draw_report(context, layout):
    rt = _rt(context)
    if not len(rt.report):
        return
    box = layout.box()
    row = box.row()
    row.label(text=f"Report: {rt.report_title}", icon='TEXT')
    row.operator("amm.report_clear", text="", icon='X', emboss=False)
    col = box.column(align=True)
    for item in list(rt.report)[:25]:
        r = col.row()
        r.label(text=item.title, icon=LEVEL_ICONS.get(item.level, 'DOT'))
        if item.message:
            r.label(text=item.message)
    if len(rt.report) > 25:
        col.label(text=f"... {len(rt.report) - 25} more line(s)")


def draw_nav(layout, settings, vertical=False):
    if vertical:
        col = layout.column(align=True)
        col.scale_y = 1.25
        for ident, label, _desc, icon, _n in SECTIONS:
            col.prop_enum(settings, "section", ident, text=label, icon=icon)
        return
    grid = layout.grid_flow(row_major=True, columns=5, even_columns=True, even_rows=True, align=True)
    grid.scale_y = 1.2
    for ident, _label, _desc, icon, _n in SECTIONS:
        grid.prop_enum(settings, "section", ident, text="", icon=icon)
    layout.label(text=SECTION_LABELS[settings.section], icon=SECTION_ICONS[settings.section])


def draw_section(context, layout, wide=False):
    section = _settings(context).section
    DRAWERS[section](context, layout, wide)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def draw_dashboard(context, layout, wide):
    stats = core.CACHE.get_stats()
    settings = _settings(context)
    grid = layout.grid_flow(row_major=True, columns=4 if wide else 2, even_columns=True, align=True)
    _stat(grid, "Total Materials", stats.get('total', 0), 'MATERIAL')
    _stat(grid, "Used", stats.get('used', 0), 'OBJECT_DATA')
    _stat(grid, "Unused", stats.get('unused', 0), 'GHOST_DISABLED')
    _stat(grid, "Favorites", stats.get('favorites', 0), 'SOLO_ON')
    libs = len(core_library_sources(context))
    _stat(grid, "Material Libraries", libs, 'FILE_FOLDER')
    _stat(grid, "Missing Textures", stats.get('missing_images', 0), 'IMAGE',
          alert=stats.get('missing_images', 0) > 0)
    _stat(grid, "Linked Materials", stats.get('linked', 0), 'LINKED')
    _stat(grid, "Assets", stats.get('assets', 0), 'ASSET_MANAGER')

    box = layout.box()
    _header(box, "Quick Actions", 'PLAY')
    grid = box.grid_flow(row_major=True, columns=3 if wide else 2, even_columns=True, align=True)
    grid.scale_y = 1.3
    grid.operator("amm.set_section", text="Create Material", icon='ADD').section = 'CREATOR'
    grid.operator("amm.import_material", text="Import Material", icon='IMPORT')
    grid.operator("amm.set_section", text="Assign Material", icon='MATERIAL_DATA').section = 'ASSIGN'
    op = grid.operator("amm.set_section", text="Open Library", icon='ASSET_MANAGER')
    op.section, op.library_tab = 'LIBRARY', 'PROJECT'
    grid.operator("amm.set_section", text="Analyze Material", icon='CHECKMARK').section = 'PBR'
    grid.operator("amm.set_section", text="Cleanup Materials", icon='BRUSH_DATA').section = 'CLEANUP'

    split = layout.split(factor=0.5) if wide else layout.column()
    box = split.box()
    _header(box, "Recent Materials", 'TIME')
    recent = core.recent_materials(context.scene, limit=utils.pref("recent_limit", 10))
    active = core.get_active_material(context)
    if not recent:
        box.label(text="Apply a material to fill this list")
    col = box.column(align=True)
    for mat, ts in recent:
        row = col.row(align=True)
        _select_button(row, mat, icon='MATERIAL', active=active)
        row.label(text=utils.timestamp_text(ts))

    box = split.box()
    obj = context.active_object
    _header(box, f"Selected Object: {obj.name}" if obj else "Selected Object Materials", 'OBJECT_DATA')
    if obj is None:
        box.label(text="No active object")
    elif not utils.object_supports_materials(obj):
        box.label(text=f"{obj.type.title()} objects have no materials")
    elif not obj.material_slots:
        box.label(text="Object has no material slots")
    else:
        col = box.column(align=True)
        for i, slot in enumerate(obj.material_slots):
            row = col.row(align=True)
            if slot.material is not None:
                _select_button(row, slot.material, f"{i + 1}. {slot.material.name}", 'MATERIAL', active)
            else:
                row.label(text=f"{i + 1}. (empty slot)", icon='SELECT_SET')
            row.label(text=slot.link.title())


def core_library_sources(context):
    from .material_library import library_sources
    return library_sources(context)


# ---------------------------------------------------------------------------
# Library
# ---------------------------------------------------------------------------

def draw_library(context, layout, wide):
    settings = _settings(context)
    layout.row().prop(settings, "library_tab", expand=True)
    tab = settings.library_tab
    if tab == 'PROJECT':
        _draw_project_library(context, layout, wide)
    elif tab == 'EXTERNAL':
        _draw_external_library(context, layout, wide)
    else:
        _draw_collections(context, layout, wide)


def _draw_project_library(context, layout, wide):
    settings = _settings(context)
    row = layout.row(align=True)
    row.scale_y = 1.15
    row.prop(settings, "search_query", text="", icon='VIEWZOOM')
    row.prop(settings, "show_filters", text="", icon='FILTER')
    row.prop(settings, "view_mode", text="", expand=True, icon_only=True)
    row.operator("amm.refresh", text="", icon='FILE_REFRESH')

    if settings.show_filters:
        box = layout.box()
        col = box.column(align=True)
        col.prop(settings, "filter_source")
        col.prop(settings, "filter_category")
        col.prop(settings, "filter_shader")
        col.prop(settings, "sort_mode")
        if settings.filter_source == 'COLLECTION':
            coll = core.active_collection(settings)
            col.label(text=f"Collection: {coll.name if coll else 'none (create one in Collections)'}",
                      icon='OUTLINER_COLLECTION')
        box.label(text="Tip: cat:metal  tag:floor  type:glass  fav:yes  used:no", icon='INFO')
    else:
        row = layout.row(align=True)
        row.prop(settings, "filter_source", text="")
        row.prop(settings, "filter_category", text="")

    refs = core.filtered_refs(settings)
    total = len(core.CACHE.infos)
    layout.label(text=f"{len(refs)} of {total} materials")

    if settings.view_mode == 'GRID':
        draw_grid(context, layout, settings, refs, wide)
    else:
        layout.template_list(
            "AMM_UL_MaterialList", "", bpy.data, "materials", settings, "active_material_index",
            rows=10 if wide else 7,
        )

    row = layout.row(align=True)
    row.operator("amm.import_material", text="Import .blend", icon='IMPORT')
    row.operator("amm.export_materials", text="Export", icon='EXPORT')


def draw_grid(context, layout, settings, refs, wide):
    page_size = utils.pref("grid_page_size", 12)
    columns = utils.pref("grid_columns", 3) + (2 if wide else 0)
    scale = utils.pref("thumbnail_size", 5.0)
    pages = max(1, math.ceil(len(refs) / page_size))
    page = min(settings.grid_page, pages - 1)
    active = core.get_active_material(context)
    if not refs:
        layout.box().label(text="No material matches the filter", icon='INFO')
        return
    grid = layout.grid_flow(row_major=True, columns=columns, even_columns=True, even_rows=True, align=False)
    for ref in refs[page * page_size:(page + 1) * page_size]:
        mat = core.resolve_ref(ref)
        if mat is None:
            continue
        info = core.CACHE.get(mat)
        cell = grid.box().column(align=True)
        cell.template_icon(icon_value=layout.icon(mat), scale=scale)
        row = cell.row(align=True)
        _select_button(row, mat, active=active)
        sub = row.row(align=True)
        sub.enabled = mat.library is None
        sub.prop(mat.amm, "is_favorite", text="", emboss=False, icon='SOLO_ON' if info.favorite else 'SOLO_OFF')
        label, cat_icon = category_label(info.category)
        cell.label(text=f"{label} · {info.shader}" if wide else label, icon=cat_icon)
    row = layout.row(align=True)
    sub = row.row(align=True)
    sub.enabled = page > 0
    sub.operator("amm.grid_page", text="", icon='TRIA_LEFT').delta = -1
    row.label(text=f"Page {page + 1} / {pages}")
    sub = row.row(align=True)
    sub.enabled = page < pages - 1
    sub.operator("amm.grid_page", text="", icon='TRIA_RIGHT').delta = 1


def _draw_external_library(context, layout, wide):
    rt = _rt(context)
    row = layout.row(align=True)
    row.prop(rt, "lib_source", text="")
    if rt.lib_scanning:
        row.operator("amm.library_stop_scan", text="", icon='CANCEL')
    else:
        row.operator("amm.library_scan", text="", icon='FILE_REFRESH')
    row.operator("preferences.addon_show", text="", icon='PREFERENCES').module = utils.ADDON_ID
    if rt.lib_progress:
        layout.label(text=rt.lib_progress, icon='SORTTIME' if rt.lib_scanning else 'INFO')
    if not core_library_sources(context):
        box = layout.box()
        box.label(text="No library folder configured", icon='ERROR')
        box.operator("amm.library_path_add", icon='ADD')
        box.operator("amm.library_add_asset_libraries", icon='ASSET_MANAGER')
        return

    container = layout.split(factor=0.45) if wide else layout.column()
    col = container.column()
    col.label(text="Files", icon='FILE_BLEND')
    col.template_list("AMM_UL_LibraryFiles", "", rt, "lib_files", rt, "lib_file_index", rows=6)
    if 0 <= rt.lib_file_index < len(rt.lib_files) and rt.lib_files[rt.lib_file_index].error:
        col.label(text=rt.lib_files[rt.lib_file_index].error, icon='ERROR')

    col = container.column()
    col.label(text="Materials in File", icon='MATERIAL')
    col.template_list("AMM_UL_LibraryItems", "", rt, "lib_items", rt, "lib_item_index", rows=6)
    row = col.row(align=True)
    row.operator("amm.library_select", text="All").action = 'ALL'
    row.operator("amm.library_select", text="None").action = 'NONE'
    row.operator("amm.library_select", text="New Only").action = 'NEW'
    row = col.row(align=True)
    row.prop(rt, "lib_link", toggle=True, icon='LINKED')
    sub = row.row(align=True)
    sub.scale_y = 1.3
    sub.operator("amm.library_import_selected", icon='IMPORT')
    col.label(text="Only material names are read until you import", icon='INFO')


def _draw_collections(context, layout, wide):
    settings = _settings(context)
    row = layout.row()
    row.template_list("AMM_UL_Collections", "", settings, "collections", settings, "active_collection_index", rows=4)
    col = row.column(align=True)
    col.operator("amm.collection_add", text="", icon='ADD')
    col.operator("amm.collection_remove", text="", icon='REMOVE')
    col.separator()
    col.operator("amm.collection_rename", text="", icon='GREASEPENCIL')
    col.operator("amm.collection_purge", text="", icon='BRUSH_DATA')

    coll = core.active_collection(settings)
    if coll is None:
        layout.label(text="Create a collection to group materials", icon='INFO')
        return
    active = core.get_active_material(context)
    row = layout.row(align=True)
    op = row.operator("amm.collection_add_material", text="Add Active Material", icon='ADD')
    op.material = core.mat_ref(active) if active else ""
    row.operator("amm.collection_add_material", text="Add Checked", icon='CHECKBOX_HLT').checked = True
    op = layout.operator("amm.set_section", text="Show in Library List", icon='FILTER')
    op.section, op.library_tab = 'LIBRARY', 'PROJECT'

    box = layout.box()
    box.label(text=f"{coll.name}: {len(coll.items)} material(s)", icon='OUTLINER_COLLECTION')
    col = box.column(align=True)
    for item in list(coll.items)[:60]:
        mat = core.find_by_uid(item.uid)
        row = col.row(align=True)
        if mat is None:
            row.label(text="(deleted material)", icon='GHOST_DISABLED')
            continue
        _select_button(row, mat, icon='MATERIAL', active=active)
        row.operator("amm.collection_remove_material", text="", icon='X').material = core.mat_ref(mat)


# ---------------------------------------------------------------------------
# Details & action bar
# ---------------------------------------------------------------------------

def draw_material_details(context, layout, wide=False):
    settings = _settings(context)
    mat = core.get_active_material(context)
    if mat is None:
        layout.label(text="Select a material in the library", icon='INFO')
        return
    info = core.CACHE.get(mat)
    ref = core.mat_ref(mat)
    editable = mat.library is None

    col = layout.column()
    row = col.row(align=True)
    sub = row.row(align=True)
    sub.enabled = editable
    sub.prop(mat, "name", text="", icon='MATERIAL')
    sub.prop(mat.amm, "is_favorite", text="", icon='SOLO_ON' if info.favorite else 'SOLO_OFF')
    row.prop(settings, "show_preview", text="", icon='HIDE_OFF' if settings.show_preview else 'HIDE_ON')
    if not editable:
        col.label(text=f"Linked from {mat.library.filepath} (read only)", icon='LINKED')

    body = col.split(factor=0.42) if wide else col.column()
    if settings.show_preview:
        prev = body.column()
        prev.template_preview(mat, show_buttons=False)
    data = body.column(align=True)
    sub = data.column(align=True)
    sub.enabled = editable
    sub.prop(mat.amm, "category_enum", text="")
    if HAS_PLACEHOLDER:
        sub.prop(mat.amm, "tags", text="", icon='BOOKMARKS', placeholder="Tags (comma separated)")
    else:
        sub.prop(mat.amm, "tags", text="", icon='BOOKMARKS')
    grid = data.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    grid.label(text=info.shader, icon='NODE_MATERIAL')
    grid.label(text=f"{info.node_count} nodes", icon='NODETREE')
    grid.label(text=f"{info.image_count} textures", icon='TEXTURE')
    grid.label(text=f"{len(info.objects)} objects", icon='OBJECT_DATA')
    if info.missing_count:
        row = data.row()
        row.alert = True
        row.label(text=f"{info.missing_count} missing texture(s)", icon='ERROR')
    if mat.amm.source_file:
        data.label(text=f"Source: {bpy.path.basename(mat.amm.source_file)}", icon='FILE_BLEND')
    if info.objects:
        data.label(text="Used by: " + ", ".join(info.objects[:3]) + (" ..." if len(info.objects) > 3 else ""))

    grid = col.grid_flow(row_major=True, columns=4 if wide else 3, even_columns=True, align=True)
    grid.operator("amm.duplicate_material", text="Duplicate", icon='DUPLICATE').material = ref
    sub = grid.row(align=True)
    sub.enabled = editable
    sub.operator("amm.delete_material", text="Delete", icon='TRASH').material = ref
    sub = grid.row(align=True)
    sub.enabled = editable
    if info.asset:
        op = sub.operator("amm.mark_asset", text="Unmark", icon='ASSET_MANAGER')
        op.material, op.clear = ref, True
    else:
        op = sub.operator("amm.mark_asset", text="Asset", icon='ASSET_MANAGER')
        op.material, op.clear = ref, False
    grid.operator("amm.save_to_library", text="Save", icon='FILE_TICK').material = ref
    grid.operator("amm.select_users", text="Select Users", icon='RESTRICT_SELECT_OFF').material = ref
    grid.operator("amm.collection_add_material", text="Collect", icon='OUTLINER_COLLECTION').material = ref
    op = grid.operator("amm.pbr_analyze", text="Analyze", icon='CHECKMARK')
    op.material = ref


def draw_action_bar(context, layout, wide=False):
    settings = _settings(context)
    mat = core.get_active_material(context)
    from .assignment import assignment_targets
    ref = core.mat_ref(mat) if mat else ""

    col = layout.column(align=True)
    row = col.row(align=True)
    row.prop(settings, "assign_mode", text="")
    row = col.row(align=True)
    row.scale_y = 1.6
    row.enabled = mat is not None
    op = row.operator("amm.assign_material", text=f"Apply {mat.name}" if mat else "Apply", icon='CHECKMARK')
    op.material, op.mode = ref, settings.assign_mode
    targets = assignment_targets(context, settings.assign_mode)
    names = ", ".join(o.name for o in targets[:3]) + (" ..." if len(targets) > 3 else "")
    col.label(text=f"Affects: {names}" if targets else "Affects: nothing selected",
              icon='OBJECT_DATA' if targets else 'ERROR')

    grid = layout.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
    grid.enabled = mat is not None
    op = grid.operator("amm.assign_material", text="Replace", icon='FILE_REFRESH')
    op.material, op.mode = ref, 'ACTIVE_REPLACE'
    op = grid.operator("amm.assign_material", text="New Slot", icon='ADD')
    op.material, op.mode = ref, 'ACTIVE_NEW_SLOT'
    op = grid.operator("amm.assign_material", text="Selected", icon='RESTRICT_SELECT_OFF')
    op.material, op.mode = ref, 'SELECTED_ASSIGN'
    grid.operator("amm.duplicate_material", text="Duplicate", icon='DUPLICATE').material = ref
    grid.operator("amm.save_to_library", text="Save", icon='FILE_TICK').material = ref
    grid.operator("amm.copy_from_active", text="Pick", icon='EYEDROPPER')


# ---------------------------------------------------------------------------
# Creator
# ---------------------------------------------------------------------------

def draw_creator_preview(layout, creator):
    """Live preview: rebuilt by the creator property update callbacks, only drawn here."""
    pbox = layout.box()
    row = pbox.row(align=True)
    row.prop(creator, "live_preview", icon='HIDE_OFF' if creator.live_preview else 'HIDE_ON')
    row.operator("amm.creator_preview_refresh", text="", icon='FILE_REFRESH')
    if not creator.live_preview:
        return
    mat = preview_material()
    if mat is None:
        pbox.operator("amm.creator_preview_refresh", text="Show Preview", icon='MATERIAL')
        return
    # template_preview() only re-renders inside the Properties editor; the material
    # icon preview is re-rendered by Blender after every change of the material.
    pbox.template_icon(icon_value=pbox.icon(mat), scale=creator.preview_scale)
    pbox.row(align=True).prop(creator, "preview_shape", expand=True, icon_only=True)
    pbox.row(align=True).prop(creator, "preview_light", expand=True)
    pbox.prop(creator, "preview_scale", text="Preview Size", slider=True)


def draw_creator(context, layout, wide):
    creator = _settings(context).creator
    layout.row().prop(creator, "creator_tab", expand=True, icon_only=not wide)
    tab = creator.creator_tab
    if tab == 'PRESETS':
        _draw_preset_browser(layout, creator, wide)
    elif tab == 'CUSTOM':
        _draw_custom_creator(layout, creator, wide)
    elif tab == 'TEXTURES':
        material_tools.draw_texture_import(context, layout, wide)
    else:
        _draw_user_presets(layout, creator)


def _draw_preset_browser(layout, creator, wide):
    box = layout.box()
    _header(box, f"Ready-to-Use Presets ({len(PRESETS)})", 'PRESET')
    row = box.row(align=True)
    row.prop(creator, "preset_group", text="")
    sub = row.row(align=True)
    if HAS_PLACEHOLDER:
        sub.prop(creator, "preset_search", text="", icon='VIEWZOOM', placeholder="Search presets")
    else:
        sub.prop(creator, "preset_search", text="", icon='VIEWZOOM')
    keys = material_tools.browse_presets(creator.preset_group, creator.preset_search)
    if creator.preset_group == 'FAVORITES' and not keys and not creator.preset_search.strip():
        box.label(text="No favorites yet: click the star next to a preset", icon='SOLO_OFF')
    if creator.preset_group == 'RECENT' and keys:
        box.operator("amm.preset_recent_clear", icon='X')
    if creator.preset_search.strip():
        box.label(text=f"{len(keys)} preset(s) match '{creator.preset_search.strip()}'", icon='INFO')
    if not keys and creator.preset_group not in ('FAVORITES', 'RECENT'):
        box.label(text="No preset matches the search", icon='ERROR')
    grid = box.grid_flow(row_major=True, columns=3 if wide else 2, even_columns=True, align=True)
    for key in keys:
        preset = PRESETS[key]
        row = grid.row(align=True)
        row.operator("amm.create_from_preset", text=preset["label"],
                     icon=GROUP_ICONS.get(preset["group"], 'MATERIAL')).preset = key
        row.operator("amm.preset_favorite_toggle", text="",
                     icon='SOLO_ON' if material_tools.is_preset_favorite(key) else 'SOLO_OFF').preset = key
        if not preset.get("npr"):  # stylized shaders have no Principled values to load
            row.operator("amm.creator_from_preset", text="", icon='GREASEPENCIL').preset = key
    box.prop(creator, "assign_after_create")
    box.label(text="Star: favorite  |  Pencil: tweak in the Custom tab", icon='GREASEPENCIL')


def _draw_custom_sliders(col, creator):
    sub = col.column(align=True)
    for key in ("base_color", "metallic", "roughness", "ior", "alpha", "transmission"):
        if utils.socket_supported(key):
            sub.prop(creator, key)
    if utils.socket_supported('coat_weight'):
        sub = col.column(align=True)
        sub.prop(creator, "coat_weight")
        sub.prop(creator, "coat_roughness")
    if utils.socket_supported('emission_strength'):
        sub = col.column(align=True)
        sub.prop(creator, "emission_color")
        sub.prop(creator, "emission_strength")
    col.prop(creator, "show_textures", icon='TRIA_DOWN' if creator.show_textures else 'TRIA_RIGHT', emboss=False)
    if creator.show_textures:
        sub = col.column(align=True)
        sub.prop(creator, "base_color_map")
        sub.prop(creator, "metallic_map")
        sub.prop(creator, "roughness_map")
        sub.prop(creator, "normal_map")
        sub.prop(creator, "normal_strength")
        sub.prop(creator, "displacement_map")
        sub.prop(creator, "displacement_scale")


def _draw_custom_creator(layout, creator, wide):
    box = layout.box()
    _header(box, "Custom Material", 'NODE_MATERIAL')
    col = box.column()
    col.prop(creator, "name")
    col.prop(creator, "category_enum")
    if wide:
        # wide window: settings on the left, live preview right next to them
        split = col.split(factor=0.55)
        _draw_custom_sliders(split.column(), creator)
        draw_creator_preview(split.column(), creator)
    else:
        # sidebar: preview directly above the settings so it stays in view while editing
        draw_creator_preview(col, creator)
        _draw_custom_sliders(col, creator)
    row = col.row(align=True)
    row.scale_y = 1.5
    row.operator("amm.create_custom", icon='ADD')
    row = col.row(align=True)
    row.operator("amm.creator_from_material", icon='EYEDROPPER')
    row.operator("amm.creator_reset", text="", icon='LOOP_BACK')
    col.prop(creator, "assign_after_create")


def _draw_user_presets(layout, creator):
    box = layout.box()
    _header(box, "My Presets (shared between projects)", 'BOOKMARKS')
    row = box.row(align=True)
    if user_preset_names():
        row.prop(creator, "user_preset", text="")
    else:
        row.label(text="No user presets yet")
    row.operator("amm.preset_save", text="", icon='ADD')
    grid = box.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
    grid.operator("amm.preset_load", text="Load", icon='IMPORT')
    grid.operator("amm.preset_duplicate", text="Duplicate", icon='DUPLICATE')
    grid.operator("amm.preset_rename", text="Rename", icon='SORTALPHA')
    grid.operator("amm.preset_delete", text="Delete", icon='TRASH')
    grid.operator("amm.preset_export", text="Export", icon='EXPORT')
    grid.operator("amm.preset_import", text="Import", icon='IMPORT')
    if user_preset_names():
        box.label(text=f"Selected: {current_user_preset(creator)}", icon='PRESET')
        box.label(text="Load puts the preset into the Custom tab", icon='INFO')


# ---------------------------------------------------------------------------
# Editor & comparison
# ---------------------------------------------------------------------------

EDITOR_GROUPS = (
    ("Surface", 'MATERIAL', ('base_color', 'metallic', 'roughness', 'ior', 'specular')),
    ("Transparency", 'MOD_OPACITY', ('alpha', 'transmission')),
    ("Coat", 'MOD_SMOOTH', ('coat_weight', 'coat_roughness')),
    ("Emission", 'LIGHT_SUN', ('emission_color', 'emission_strength')),
    ("More", 'MODIFIER', ('subsurface', 'sheen', 'anisotropic')),
)


def _material_picker(context, layout):
    mat = core.get_active_material(context)
    row = layout.row(align=True)
    row.label(text=mat.name if mat else "No material selected", icon='MATERIAL')
    row.operator("amm.copy_from_active", text="", icon='EYEDROPPER')
    op = row.operator("amm.set_section", text="", icon='ASSET_MANAGER')
    op.section, op.library_tab = 'LIBRARY', 'PROJECT'
    return mat


def draw_editor(context, layout, wide):
    settings = _settings(context)
    layout.row().prop(settings, "editor_tab", expand=True, icon_only=not wide)
    if settings.editor_tab == 'COMPARE':
        draw_compare(context, layout, wide)
        return
    if settings.editor_tab == 'BAKE':
        material_tools.draw_bake(context, layout, wide)
        return
    mat = _material_picker(context, layout)
    if settings.editor_tab == 'WEAR':
        material_tools.draw_wear(context, layout, mat, wide)
        return
    if settings.editor_tab == 'VARIATIONS':
        material_tools.draw_variations(context, layout, mat, wide)
        return
    if mat is None:
        return
    if mat.library is not None:
        layout.label(text="Linked material: values are read only", icon='LINKED')
    principled, connected = utils.find_principled(mat)
    if principled is None:
        box = layout.box()
        box.label(text="No Principled BSDF found", icon='ERROR')
        box.label(text=f"Shader type: {utils.shader_type(mat)}")
        box.operator("amm.set_section", text="Open Inspector", icon='VIEWZOOM').section = 'INSPECTOR'
        return
    if not connected:
        layout.label(text="Principled BSDF is not connected to the output", icon='ERROR')

    for title, icon, keys in EDITOR_GROUPS:
        sockets = [(k, utils.find_socket(principled, k)) for k in keys]
        sockets = [(k, s) for k, s in sockets if s is not None]
        if not sockets:
            continue
        box = layout.box()
        box.label(text=title, icon=icon)
        col = box.column(align=True)
        col.enabled = mat.library is None
        for key, sock in sockets:
            if sock.is_linked:
                row = col.row(align=True)
                row.label(text=utils.SOCKET_LABELS[key])
                row.label(text=describe_source(sock) or "Linked", icon='LINKED')
            else:
                col.prop(sock, "default_value", text=utils.SOCKET_LABELS[key])

    normal = utils.find_socket(principled, 'normal')
    box = layout.box()
    box.label(text="Texture Connections", icon='TEXTURE')
    rows = texture_rows(mat)
    if normal is not None:
        box.label(text=f"Normal: {describe_source(normal) or 'not connected'}",
                  icon='LINKED' if normal.is_linked else 'DOT')
    if not rows:
        box.label(text="No image textures")
    for row_data in rows[:8]:
        r = box.row()
        r.alert = row_data.get("missing", False)
        r.label(text=row_data["image"] or "(empty node)", icon='IMAGE_DATA')
        r.label(text=row_data["targets"][0] if row_data["targets"] else "not connected")
    box.operator("amm.set_section", text="Texture Inspector", icon='VIEWZOOM').section = 'INSPECTOR'

    box = layout.box()
    box.label(text="Material Settings", icon='SETTINGS')
    col = box.column(align=True)
    col.enabled = mat.library is None
    if hasattr(mat, "surface_render_method"):
        col.prop(mat, "surface_render_method")
    elif hasattr(mat, "blend_method"):
        col.prop(mat, "blend_method")
    col.prop(mat, "use_backface_culling")
    if hasattr(mat, "displacement_method"):
        col.prop(mat, "displacement_method")
    col.prop(mat, "diffuse_color", text="Viewport Color")


COMPARE_KEYS = ('base_color', 'metallic', 'roughness', 'ior', 'alpha', 'transmission', 'emission_strength')


def _compare_value(mat, key):
    principled, _ = utils.find_principled(mat)
    sock = utils.find_socket(principled, key) if principled else None
    if sock is None:
        return "-", None
    if sock.is_linked:
        return describe_source(sock) or "Linked", ("linked", describe_source(sock))
    value = sock.default_value
    if hasattr(value, "__len__"):
        rounded = tuple(round(v, 3) for v in list(value)[:3])
        return "RGB(" + ", ".join(f"{v:.2f}" for v in rounded) + ")", rounded
    return f"{value:.3f}", round(value, 3)


def compare_rows(a, b):
    ia, ib = core.CACHE.get(a), core.CACHE.get(b)
    rows = []
    for key in COMPARE_KEYS:
        ta, va = _compare_value(a, key)
        tb, vb = _compare_value(b, key)
        rows.append((utils.SOCKET_LABELS[key], ta, tb, va != vb))
    for label, xa, xb in (
        ("Shader Type", ia.shader, ib.shader),
        ("Node Count", str(ia.node_count), str(ib.node_count)),
        ("Texture Count", str(ia.image_count), str(ib.image_count)),
        ("Material Type", category_label(ia.category)[0], category_label(ib.category)[0]),
        ("Objects", str(len(ia.objects)), str(len(ib.objects))),
    ):
        rows.append((label, xa, xb, xa != xb))
    ta = sorted(img.name for img in utils.material_images(a))
    tb = sorted(img.name for img in utils.material_images(b))
    rows.append(("Textures", ", ".join(ta[:2]) or "-", ", ".join(tb[:2]) or "-", ta != tb))
    na = sorted(n.bl_idname for n in a.node_tree.nodes) if utils.has_node_tree(a) else []
    nb = sorted(n.bl_idname for n in b.node_tree.nodes) if utils.has_node_tree(b) else []
    rows.append(("Shader Structure", "same" if na == nb else f"{len(na)} nodes",
                 "same" if na == nb else f"{len(nb)} nodes", na != nb))
    return rows


def draw_compare(context, layout, wide):
    settings = _settings(context)
    col = layout.column(align=True)
    col.prop_search(settings, "compare_a", bpy.data, "materials", text="A")
    col.prop_search(settings, "compare_b", bpy.data, "materials", text="B")
    row = layout.row(align=True)
    row.operator("amm.compare_use_active", text="Active → A").slot = 'A'
    row.operator("amm.compare_use_active", text="Active → B").slot = 'B'
    row.operator("amm.compare_swap", text="", icon='ARROW_LEFTRIGHT')
    a = bpy.data.materials.get(settings.compare_a)
    b = bpy.data.materials.get(settings.compare_b)
    if a is None or b is None:
        layout.label(text="Choose two materials to compare", icon='INFO')
        return
    rows = compare_rows(a, b)
    diff = sum(1 for r in rows if r[3])
    box = layout.box()
    header = box.split(factor=0.34)
    header.label(text=f"{diff} difference(s)", icon='SPLIT_HORIZONTAL')
    pair = header.split(factor=0.5)
    pair.label(text=a.name)
    pair.label(text=b.name)
    for label, ta, tb, differs in rows:
        r = box.split(factor=0.34)
        r.alert = differs
        r.label(text=label, icon='ERROR' if differs else 'CHECKMARK')
        pair = r.split(factor=0.5)
        pair.label(text=ta)
        pair.label(text=tb)
    if wide:
        split = layout.split()
        split.column().template_preview(a, show_buttons=False)
        split.column().template_preview(b, show_buttons=False)


class AMM_OT_CompareSwap(Operator):
    """Swap material A and B"""
    bl_idname = "amm.compare_swap"
    bl_label = "Swap"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        s = _settings(context)
        s.compare_a, s.compare_b = s.compare_b, s.compare_a
        return {'FINISHED'}


class AMM_OT_CompareUseActive(Operator):
    """Use the manager's active material for this side of the comparison"""
    bl_idname = "amm.compare_use_active"
    bl_label = "Use Active"
    bl_options = {'INTERNAL'}

    slot: bpy.props.StringProperty(default='A')

    def execute(self, context):
        mat = core.get_active_material(context)
        if mat is None:
            self.report({'ERROR'}, "No active material")
            return {'CANCELLED'}
        setattr(_settings(context), "compare_a" if self.slot == 'A' else "compare_b", mat.name)
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# Inspector
# ---------------------------------------------------------------------------

def _status_row(layout, label, ok, text, warn=False):
    row = layout.row()
    row.alert = not ok and not warn
    row.label(text=label, icon='CHECKMARK' if ok else ('ERROR' if warn else 'CANCEL'))
    row.label(text=text)


def draw_inspector(context, layout, wide):
    settings = _settings(context)
    mat = _material_picker(context, layout)
    if mat is None:
        return
    layout.row().prop(settings, "inspector_tab", expand=True)
    tab = settings.inspector_tab
    data = inspect_material(mat)
    info = core.CACHE.get(mat)

    if tab == 'OVERVIEW':
        box = layout.box()
        col = box.column(align=True)
        col.label(text=f"Name: {mat.name}", icon='MATERIAL')
        col.label(text=f"Material Type: {data['type']}  ·  {category_label(info.category)[0]}",
                  icon='NODE_MATERIAL')
        col.label(text=f"Nodes: {data['node_count']}  Links: {data['link_count']}  Groups: {data['group_count']}",
                  icon='NODETREE')
        n_obj, n_slots = slot_usage(mat)
        col.label(text=f"Linked Objects: {n_obj}", icon='OBJECT_DATA')
        col.label(text=f"Material Slots: {n_slots}", icon='MATERIAL_DATA')
        col.label(text=f"Image Textures: {info.image_count}", icon='TEXTURE')
        row = col.row()
        row.alert = info.missing_count > 0
        row.label(text=f"Missing Files: {info.missing_count}", icon='ERROR' if info.missing_count else 'CHECKMARK')
        col.label(text=f"External Paths: {info.external_count}", icon='FILE_FOLDER')
        packed = sum(1 for img in utils.material_images(mat) if utils.image_is_packed(img))
        col.label(text=f"Packed Resources: {packed}", icon='PACKAGE')
        col.label(text=f"Users: {mat.users}{'  (fake user)' if mat.use_fake_user else ''}", icon='USER')
        if hasattr(mat, "surface_render_method"):
            col.label(text=f"Render Method: {mat.surface_render_method.title()}", icon='SHADING_RENDERED')
        if info.objects:
            box = layout.box()
            box.label(text="Objects", icon='OBJECT_DATA')
            flow = box.column(align=True)
            for name in info.objects[:10]:
                flow.label(text=name, icon='DOT')
            if len(info.objects) > 10:
                flow.label(text=f"... {len(info.objects) - 10} more")
            box.operator("amm.select_users", icon='RESTRICT_SELECT_OFF').material = core.mat_ref(mat)

    elif tab == 'NODES':
        box = layout.box()
        box.label(text="Shader Node Inspector", icon='NODETREE')
        if not data["has_nodes"]:
            box.label(text="Material does not use nodes", icon='ERROR')
        else:
            _status_row(box, "Material Output", data["output"] == "Connected", data["output"])
            _status_row(box, "Principled BSDF", data["principled"] == "Connected", data["principled"],
                        warn=data["principled"] == "Missing")
            _status_row(box, "Displacement", True, "connected" if data["displacement"] else "not used")
            col = box.column(align=True)
            for label, source, value in data["sockets"]:
                row = col.row()
                row.label(text=label, icon='LINKED' if source else 'DOT')
                row.label(text=source or value)
        layout.operator("amm.pbr_analyze", text="Run PBR Analyzer", icon='CHECKMARK').material = core.mat_ref(mat)

    else:
        rows = texture_rows(mat)
        if not rows:
            layout.label(text="No image texture nodes", icon='INFO')
        for row_data in rows:
            box = layout.box()
            col = box.column(align=True)
            img = bpy.data.images.get(row_data["image"]) if row_data["image"] else None
            head = col.row(align=True)
            head.alert = row_data.get("missing", False)
            head.label(text=row_data["image"] or f"{row_data['node']} (no image)", icon='IMAGE_DATA')
            if img is None:
                continue
            if row_data.get("missing"):
                head.label(text="MISSING", icon='ERROR')
            col.label(text=row_data["path"], icon='FILE_FOLDER')
            col.label(text=f"{row_data['resolution']}   ·   "
                           f"{'Packed' if row_data['packed'] else 'External'}", icon='TEXTURE')
            sub = col.row(align=True)
            sub.enabled = not row_data.get("linked")
            sub.prop(img.colorspace_settings, "name", text="Color Space")
            for target in row_data["targets"] or ["Not connected"]:
                col.label(text=target, icon='FORWARD' if row_data["targets"] else 'UNLINKED')
            btn = box.row(align=True)
            btn.enabled = not row_data.get("linked")
            btn.operator("amm.relink_image", text="Relink", icon='FILE_FOLDER').image = img.name
            if not row_data["packed"] and not row_data.get("missing"):
                btn.operator("amm.pack_image", text="Pack", icon='PACKAGE').image = img.name
        row = layout.row(align=True)
        row.operator("amm.relink_missing", text="Find Missing (This Material)", icon='VIEWZOOM').active_only = True
        row.operator("amm.relink_missing", text="Find Missing (All)", icon='VIEWZOOM').active_only = False
        draw_report(context, layout)


# ---------------------------------------------------------------------------
# PBR Analyzer
# ---------------------------------------------------------------------------

def draw_pbr(context, layout, wide):
    rt = _rt(context)
    mat = _material_picker(context, layout)
    row = layout.row(align=True)
    row.scale_y = 1.4
    row.enabled = mat is not None
    row.operator("amm.pbr_analyze", text="Analyze Material", icon='CHECKMARK').material = \
        core.mat_ref(mat) if mat else ""
    if not len(rt.pbr_report):
        layout.label(text="Run the analyzer to see the report", icon='INFO')
        return
    reported = core.resolve_ref(rt.pbr_material)
    if reported is None:
        layout.label(text="Analyzed material no longer exists", icon='ERROR')
        return
    if mat is not None and reported != mat:
        layout.label(text=f"Report shows '{reported.name}' (re-analyze for the active one)", icon='INFO')
    counts = {}
    for item in rt.pbr_report:
        counts[item.level] = counts.get(item.level, 0) + 1
    row = layout.grid_flow(row_major=True, columns=4 if wide else 2, even_columns=True, align=True)
    for level in ('ERROR', 'WARNING', 'INFO', 'PASSED'):
        sub = row.row()
        sub.alert = level == 'ERROR' and counts.get(level, 0) > 0
        sub.label(text=f"{counts.get(level, 0)} {level.title()}", icon=LEVEL_ICONS[level])
    row = layout.row(align=True)
    row.prop(rt, "pbr_show_passed")
    if any(i.fix_id in SAFE_BULK_FIXES for i in rt.pbr_report):
        row.operator("amm.pbr_fix_all", icon='TOOL_SETTINGS')

    for item in rt.pbr_report:
        if item.level == 'PASSED' and not rt.pbr_show_passed:
            continue
        box = layout.box()
        col = box.column(align=True)
        head = col.row()
        head.alert = item.level == 'ERROR'
        head.label(text=item.title, icon=LEVEL_ICONS.get(item.level, 'DOT'))
        if item.fix_id:
            op = head.operator("amm.pbr_fix", text="Fix", icon='TOOL_SETTINGS')
            op.material, op.fix_id, op.target = item.material, item.fix_id, item.target
        if item.level != 'PASSED':
            col.label(text=item.message)
            if item.suggestion:
                col.label(text=item.suggestion, icon='LIGHT')


# ---------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------

SHORT_MODE_LABELS = {
    'ACTIVE_ASSIGN': "Active: Add", 'ACTIVE_REPLACE': "Active: Replace", 'ACTIVE_NEW_SLOT': "Active: New Slot",
    'SELECTED_ASSIGN': "Selected: Add", 'SELECTED_REPLACE': "Selected: Replace", 'FACES': "Selected Faces",
}


def draw_assign(context, layout, wide):
    from .assignment import assignment_targets
    settings = _settings(context)
    rt = _rt(context)
    mat = core.get_active_material(context)
    ref = core.mat_ref(mat) if mat else ""

    box = layout.box()
    _header(box, f"Material: {mat.name}" if mat else "No material selected", 'MATERIAL')
    col = box.column(align=True)
    col.enabled = mat is not None
    for ident, name, _desc, icon, _n in ASSIGN_MODES:
        row = col.row(align=True)
        op = row.operator("amm.assign_material", text=name if wide else SHORT_MODE_LABELS[ident], icon=icon)
        op.material, op.mode = ref, ident
        count = len(assignment_targets(context, ident))
        row.label(text=str(count))
    if len(context.selected_objects) > 1:
        flow = box.column(align=True)
        flow.label(text="Selected objects:", icon='RESTRICT_SELECT_OFF')
        for obj in context.selected_objects[:6]:
            ok = utils.object_supports_materials(obj) and utils.object_is_editable(obj)
            flow.label(text=f"{obj.name}" + ("" if ok else "  (skipped)"), icon='DOT' if ok else 'ERROR')
        if len(context.selected_objects) > 6:
            flow.label(text=f"... {len(context.selected_objects) - 6} more")

    box = layout.box()
    _header(box, "Material Transfer", 'MOD_DATA_TRANSFER')
    grid = box.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    grid.operator("amm.copy_from_active", text="Copy from Active", icon='EYEDROPPER')
    grid.operator("amm.copy_to_selected", text="Copy to Selected", icon='PASTEDOWN')
    grid.operator("amm.clipboard_copy", text="Copy Material", icon='COPYDOWN').what = 'MATERIAL'
    grid.operator("amm.clipboard_paste", text="Paste Material", icon='PASTEDOWN')
    grid.operator("amm.clipboard_copy", text="Copy All Slots", icon='COPYDOWN').what = 'SLOTS'
    grid.operator("amm.clipboard_paste_slots", text="Paste Slots", icon='PASTEDOWN')
    row = box.row(align=True)
    row.operator("amm.transfer_slots", text="Transfer Slots (Match)", icon='MOD_DATA_TRANSFER').mode = 'MATCH'
    row.operator("amm.transfer_slots", text="Append Missing", icon='ADD').mode = 'APPEND'
    clip = core.resolve_ref(rt.clipboard_material) if rt.clipboard_material else None
    if clip:
        box.label(text=f"Clipboard: {clip.name}", icon='COPYDOWN')
    row = box.row(align=True)
    row.operator("object.material_slot_copy", text="Blender: Copy All to Selected", icon='BLENDER')
    row.operator("object.material_slot_remove_unused", text="Remove Unused Slots", icon='BRUSH_DATA')

    obj = context.active_object
    if obj is not None and utils.object_supports_materials(obj):
        box = layout.box()
        _header(box, f"Slots of {obj.name}", 'MATERIAL_DATA')
        box.template_list("MATERIAL_UL_matslots", "amm", obj, "material_slots", obj, "active_material_index",
                          rows=3)
        if obj.material_slots and 0 <= obj.active_material_index < len(obj.material_slots):
            slot = obj.material_slots[obj.active_material_index]
            box.prop(slot, "link", text="Link")


# ---------------------------------------------------------------------------
# Batch tools
# ---------------------------------------------------------------------------

def _batch_box(context, layout, operation, title, icon, draw_fields=None):
    box = layout.box()
    box.label(text=title, icon=icon)
    if draw_fields:
        draw_fields(box.column(align=True))
    lines, mcount, ocount, error = batch_preview(context, operation)
    row = box.row(align=True)
    sub = row.row()
    sub.alert = bool(error)
    sub.label(text=error or f"{mcount} material(s)" + (f", {ocount} object(s)" if ocount else ""))
    run = row.row()
    run.enabled = not error
    run.operator("amm.batch_run", text="Run", icon='PLAY').operation = operation


def draw_batch(context, layout, wide):
    settings = _settings(context)
    box = layout.box()
    box.label(text="Scope", icon='FILTER')
    box.row().prop(settings, "batch_scope", expand=True)
    mats = scope_materials(context, settings.batch_scope)
    box.label(text=f"{len(mats)} local material(s) in scope", icon='MATERIAL')
    if settings.batch_scope == 'CHECKED':
        row = box.row(align=True)
        row.operator("amm.check_materials", text="Check Filtered").action = 'FILTERED'
        row.operator("amm.check_materials", text="Invert").action = 'INVERT'
        row.operator("amm.check_materials", text="Uncheck").action = 'NONE'
        box.label(text="Checkboxes appear in the library list while this tab is open", icon='INFO')
        box.template_list("AMM_UL_MaterialList", "batch", bpy.data, "materials", settings,
                          "active_material_index", rows=5)

    def target_fields(col):
        col.prop_search(settings, "batch_target", bpy.data, "materials", text="Material")

    def replace_fields(col):
        col.prop_search(settings, "batch_source", bpy.data, "materials", text="Replace")
        col.prop_search(settings, "batch_target", bpy.data, "materials", text="With")
        col.prop(settings, "batch_replace_selected_only")

    def rename_fields(col):
        col.prop(settings, "batch_rename_find")
        col.prop(settings, "batch_rename_replace")
        col.prop(settings, "batch_rename_prefix")
        col.prop(settings, "batch_rename_suffix")
        col.prop(settings, "batch_rename_numbering")

    labels = {i: (n, ic) for i, n, _d, ic, _x in BATCH_OPERATIONS}
    _batch_box(context, layout, 'ASSIGN', *labels['ASSIGN'], target_fields)
    _batch_box(context, layout, 'REPLACE', *labels['REPLACE'], replace_fields)
    _batch_box(context, layout, 'RENAME', *labels['RENAME'], rename_fields)
    _batch_box(context, layout, 'DUPLICATE', *labels['DUPLICATE'],
               lambda col: col.prop(settings, "batch_duplicate_suffix"))
    _batch_box(context, layout, 'CATEGORIZE', *labels['CATEGORIZE'],
               lambda col: col.prop(settings, "batch_category"))
    _batch_box(context, layout, 'FAVORITE', *labels['FAVORITE'],
               lambda col: col.prop(settings, "batch_favorite_value"))
    _batch_box(context, layout, 'REMOVE_UNUSED', *labels['REMOVE_UNUSED'])
    _batch_box(context, layout, 'PACK', *labels['PACK'])
    _batch_box(context, layout, 'ANALYZE', *labels['ANALYZE'])
    draw_report(context, layout)


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

def draw_cleanup(context, layout, wide):
    rt = _rt(context)
    stats = core.CACHE.get_stats()
    row = layout.row()
    row.scale_y = 1.4
    row.operator("amm.cleanup_scan", icon='VIEWZOOM')
    layout.label(text=f"No users: {stats.get('zero_users', 0)}  ·  Not on objects: {stats.get('unused', 0)}",
                 icon='INFO')
    if rt.cleanup_scanned:
        layout.label(text=rt.cleanup_summary, icon='TEXT')
        layout.template_list("AMM_UL_CleanupItems", "", rt, "cleanup_items", rt, "cleanup_index",
                             rows=8 if wide else 6)
        row = layout.row(align=True)
        row.operator("amm.cleanup_select", text="All").action = 'ALL'
        row.operator("amm.cleanup_select", text="None").action = 'NONE'
        row.operator("amm.cleanup_select", text="Unused").action = 'UNUSED'
        row.operator("amm.cleanup_select", text="Duplicates").action = 'DUPLICATE'

    box = layout.box()
    box.label(text="Cleanup Actions", icon='BRUSH_DATA')
    grid = box.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
    grid.operator("amm.cleanup_remove_unused", text="Remove Unused", icon='TRASH')
    grid.operator("amm.cleanup_remove_selected", text="Remove Selected", icon='X')
    grid.operator("amm.cleanup_pack", text="Pack External Textures", icon='PACKAGE')
    grid.operator("amm.cleanup_fix_names", text="Rename (.001 Fix)", icon='SORTALPHA')
    grid.operator("amm.cleanup_merge_duplicates", text="Merge Duplicates", icon='AUTOMERGE_ON')
    grid.operator("amm.cleanup_organize", text="Organize Categories", icon='BOOKMARKS')
    box.operator("amm.relink_missing", text="Find Missing Textures in Folder", icon='FILE_FOLDER').active_only = False
    box.label(text="Used materials are never deleted; every action can be undone", icon='LOCKED')


# ---------------------------------------------------------------------------
# Settings & history
# ---------------------------------------------------------------------------

def draw_settings(context, layout, wide):
    from .preferences import draw_preferences
    prefs = utils.get_prefs(context)
    row = layout.row()
    row.operator("preferences.addon_show", text="Open in Preferences", icon='PREFERENCES').module = utils.ADDON_ID
    if prefs is None:
        layout.label(text="Preferences not available", icon='ERROR')
        return
    draw_preferences(prefs, context, layout)
    draw_history(context, layout.box())


def draw_history(context, layout):
    settings = _settings(context)
    row = layout.row()
    row.label(text=f"History ({len(settings.history)})", icon='TIME')
    row.operator("amm.history_clear", text="", icon='TRASH').what = 'HISTORY'
    row.operator("amm.history_clear", text="", icon='GHOST_DISABLED').what = 'RECENT'
    col = layout.column(align=True)
    if not len(settings.history):
        col.label(text="No entries yet")
    for item in list(settings.history)[::-1][:15]:
        r = col.row()
        r.label(text=f"{item.action.title()}: {item.material_name}", icon=core.HISTORY_ICONS.get(item.action, 'DOT'))
        r.label(text=(item.detail[:28] + " · " if item.detail else "") + utils.timestamp_text(item.time))


class AMM_OT_HistoryClear(Operator):
    """Clear the history or the recent materials list of this project"""
    bl_idname = "amm.history_clear"
    bl_label = "Clear"
    bl_options = {'REGISTER', 'UNDO'}

    what: bpy.props.EnumProperty(items=[('HISTORY', "History", ""), ('RECENT', "Recent", "")])

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        settings = _settings(context)
        (settings.history if self.what == 'HISTORY' else settings.recent).clear()
        return {'FINISHED'}


DRAWERS = {
    'DASHBOARD': draw_dashboard,
    'LIBRARY': draw_library,
    'CREATOR': draw_creator,
    'EDITOR': draw_editor,
    'INSPECTOR': draw_inspector,
    'PBR': draw_pbr,
    'ASSIGN': draw_assign,
    'BATCH': draw_batch,
    'CLEANUP': draw_cleanup,
    'SETTINGS': draw_settings,
}


# ---------------------------------------------------------------------------
# Panels
# ---------------------------------------------------------------------------

class AMM_PT_Base:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Material PRO"

    @classmethod
    def poll(cls, context):
        return context.scene is not None


class AMM_PT_Main(AMM_PT_Base, Panel):
    bl_idname = "AMM_PT_main"
    bl_label = "Material Manager PRO"

    def draw_header_preset(self, context):
        row = self.layout.row(align=True)
        row.operator("amm.open_manager", text="", icon='FULLSCREEN_ENTER', emboss=False)

    def draw(self, context):
        layout = self.layout
        draw_nav(layout, _settings(context))
        draw_section(context, layout, wide=context.region.width > 520)


class AMM_PT_Details(AMM_PT_Base, Panel):
    bl_idname = "AMM_PT_details"
    bl_label = "Material Details"
    bl_parent_id = "AMM_PT_main"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.amm_props.section in DETAIL_SECTIONS

    def draw(self, context):
        draw_material_details(context, self.layout)


class AMM_PT_Actions(AMM_PT_Base, Panel):
    bl_idname = "AMM_PT_actions"
    bl_label = "Quick Actions"
    bl_parent_id = "AMM_PT_main"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.amm_props.section not in {'SETTINGS', 'BATCH'}

    def draw(self, context):
        draw_action_bar(context, self.layout)


class AMM_PT_History(AMM_PT_Base, Panel):
    bl_idname = "AMM_PT_history"
    bl_label = "History"
    bl_parent_id = "AMM_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.amm_props.section == 'DASHBOARD'

    def draw(self, context):
        draw_history(context, self.layout)


class AMM_OT_OpenManager(Operator):
    """Open the expanded Auto Material Manager PRO window (F5)"""
    bl_idname = "amm.open_manager"
    bl_label = "Auto Material Manager PRO"
    bl_options = {'REGISTER'}

    def invoke(self, context, event):
        wm = context.window_manager
        width = min(1100, max(700, int(context.window.width * 0.6))) if context.window else 900
        try:
            return wm.invoke_props_dialog(self, width=width, title="Auto Material Manager PRO",
                                          confirm_text="Close")
        except TypeError:  # older signature
            return wm.invoke_props_dialog(self, width=width)

    def execute(self, context):
        return {'FINISHED'}

    def draw(self, context):
        settings = _settings(context)
        split = self.layout.split(factor=0.18)
        left = split.column()
        draw_nav(left, settings, vertical=True)
        left.separator()
        stats = core.CACHE.get_stats()
        box = left.box()
        box.label(text=f"{stats.get('total', 0)} materials", icon='MATERIAL')
        box.label(text=f"{stats.get('favorites', 0)} favorites", icon='SOLO_ON')
        if stats.get('missing_images'):
            row = box.row()
            row.alert = True
            row.label(text=f"{stats['missing_images']} missing", icon='ERROR')

        right = split.column()
        section = settings.section
        if section in DETAIL_SECTIONS:
            body = right.split(factor=0.58)
            main = body.column()
            side = body.column()
            draw_section(context, main, wide=False)
            draw_material_details(context, side.box(), wide=False)
            if section != 'SETTINGS':
                draw_action_bar(context, side.box(), wide=False)
        else:
            draw_section(context, right, wide=True)
            if section not in {'SETTINGS', 'BATCH'}:
                draw_action_bar(context, right.box(), wide=True)


classes = (
    AMM_OT_CompareSwap,
    AMM_OT_CompareUseActive,
    AMM_OT_HistoryClear,
    AMM_OT_OpenManager,
    AMM_PT_Main,
    AMM_PT_Details,
    AMM_PT_Actions,
    AMM_PT_History,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
