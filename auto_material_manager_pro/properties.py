# SPDX-License-Identifier: GPL-3.0-or-later
"""Data model: property groups stored on materials, scenes and the window manager."""

import bpy
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)
from bpy.types import PropertyGroup

from . import utils

# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

BUILTIN_CATEGORIES = (
    ('METAL', "Metal", 'SHADING_RENDERED'),
    ('WOOD', "Wood", 'NODE_MATERIAL'),
    ('PLASTIC', "Plastic", 'MATERIAL'),
    ('FABRIC', "Fabric", 'MATCLOTH'),
    ('STONE', "Stone", 'MESH_ICOSPHERE'),
    ('CONCRETE', "Concrete", 'MESH_CUBE'),
    ('GLASS', "Glass", 'SHADING_TEXTURE'),
    ('CERAMIC', "Ceramic", 'MESH_UVSPHERE'),
    ('LIQUID', "Liquid", 'MOD_FLUIDSIM'),
    ('ORGANIC', "Organic", 'MOD_PARTICLES'),
    ('EMISSION', "Emission", 'LIGHT_SUN'),
    ('GEMSTONE', "Gemstone", 'PMARKER_ACT'),
    ('STYLIZED', "Stylized / NPR", 'BRUSH_DATA'),
    ('CUSTOM', "Custom", 'COLOR'),  # keep last (enum fallback)
)
BUILTIN_IDS = {c[0] for c in BUILTIN_CATEGORIES}
USER_CATEGORY_ICON = 'BOOKMARKS'

# Items of the version 1.0 add-on. Kept with identical numbers so materials
# saved with the old add-on still report their category (read-only migration).
LEGACY_CATEGORY_ITEMS = [
    ('METAL', "Metal", "", 1), ('WOOD', "Wood", "", 2), ('PLASTIC', "Plastic", "", 3),
    ('FABRIC', "Fabric", "", 4), ('STONE', "Stone", "", 5), ('GLASS', "Glass", "", 6),
    ('CUSTOM', "Custom", "", 7),
]


def user_category_id(name):
    clean = "".join(ch if ch.isalnum() else "_" for ch in name.upper()).strip("_")
    return "USER_" + (clean or "CATEGORY")


def all_categories():
    """List of (id, label, icon) for built-in and user categories."""
    cats = list(BUILTIN_CATEGORIES)
    prefs = utils.get_prefs()
    if prefs is not None:
        for c in prefs.user_categories:
            if c.name:
                cats.append((user_category_id(c.name), c.name, USER_CATEGORY_ICON))
    return cats


def category_label(cat_id):
    for cid, label, icon in all_categories():
        if cid == cat_id:
            return label, icon
    return cat_id.replace("USER_", "").title() or "Custom", 'COLOR'


def get_category(mat):
    return mat.amm.category_id or mat.amm.category


# Dynamic enum items must stay referenced from Python, otherwise Blender may
# display garbage strings. These module level lists hold them.
_category_items = []
_filter_category_items = []


def _category_enum_items(self, context):
    items = []
    for i, (cid, label, icon) in enumerate(all_categories()):
        items.append((cid, label, f"{label} materials", icon, i + 1))
    _category_items[:] = items
    return _category_items


def _filter_category_enum_items(self, context):
    items = [('ALL', "All Categories", "Do not filter by category", 'ASSET_MANAGER', 0)]
    for i, (cid, label, icon) in enumerate(all_categories()):
        items.append((cid, label, f"Only {label} materials", icon, i + 1))
    _filter_category_items[:] = items
    return _filter_category_items


def _enum_number(cat_id, with_all=False):
    if with_all and cat_id in {"", 'ALL'}:
        return 0
    for i, (cid, _label, _icon) in enumerate(all_categories()):
        if cid == cat_id:
            return i + 1
    return 0 if with_all else len(BUILTIN_CATEGORIES)  # fallback: CUSTOM


def _enum_ident(value, with_all=False):
    if with_all and value == 0:
        return 'ALL'
    cats = all_categories()
    if 1 <= value <= len(cats):
        return cats[value - 1][0]
    return 'ALL' if with_all else 'CUSTOM'


def _mark_material(self, context):
    from . import core
    core.CACHE.mark_material(self.id_data)


def _favorite_update(self, context):
    from . import core
    core.CACHE.mark_material(self.id_data)
    core.sync_global_favorite(self.id_data)


def _get_mat_category(self):
    return _enum_number(get_category(self.id_data))


def _set_mat_category(self, value):
    self.category_id = _enum_ident(value)


# ---------------------------------------------------------------------------
# Material level data
# ---------------------------------------------------------------------------

class AMM_MaterialProps(PropertyGroup):
    """Data stored on every material (saved inside the .blend file)."""

    category: EnumProperty(
        name="Legacy Category",
        description="Category stored by Auto Material Manager 1.x (read only migration source)",
        items=LEGACY_CATEGORY_ITEMS,
        default='CUSTOM',
    )
    category_id: StringProperty(name="Category", default="", update=_mark_material)
    category_enum: EnumProperty(
        name="Category",
        description="Material category",
        items=_category_enum_items,
        get=_get_mat_category,
        set=_set_mat_category,
        update=_mark_material,
    )
    is_favorite: BoolProperty(
        name="Favorite", description="Mark this material as favorite",
        default=False, update=_favorite_update,
    )
    tags: StringProperty(
        name="Tags", description="Comma separated search tags",
        default="", update=_mark_material,
    )
    uid: StringProperty(
        name="UID", description="Stable identifier used by history, recent list and collections",
        default="",
    )
    source_file: StringProperty(name="Source", description="File the material was imported from", default="")
    is_checked: BoolProperty(
        name="Checked", description="Include this material in batch operations (scope: Checked)",
        default=False,
    )


# ---------------------------------------------------------------------------
# Scene level data
# ---------------------------------------------------------------------------

class AMM_UidItem(PropertyGroup):
    uid: StringProperty()


class AMM_MaterialCollection(PropertyGroup):
    """User defined group of materials (name comes from PropertyGroup.name)."""
    items: CollectionProperty(type=AMM_UidItem)


class AMM_RecentItem(PropertyGroup):
    uid: StringProperty()
    last_name: StringProperty()
    time: FloatProperty()


class AMM_HistoryItem(PropertyGroup):
    action: StringProperty()
    uid: StringProperty()
    material_name: StringProperty()
    detail: StringProperty()
    time: FloatProperty()


SECTIONS = [
    ('DASHBOARD', "Dashboard", "Overview of the material state of this project", 'HOME', 0),
    ('LIBRARY', "Library", "Browse, search and organize materials", 'ASSET_MANAGER', 1),
    ('CREATOR', "Creator", "Create materials from presets or custom values", 'ADD', 2),
    ('EDITOR', "Editor", "Edit PBR values and compare materials", 'NODE_MATERIAL', 3),
    ('INSPECTOR', "Inspector", "Inspect shader nodes and textures", 'VIEWZOOM', 4),
    ('PBR', "PBR Analyzer", "Diagnose PBR workflow problems", 'CHECKMARK', 5),
    ('ASSIGN', "Assignment", "Smart assignment and material transfer", 'MATERIAL_DATA', 6),
    ('BATCH', "Batch Tools", "Operations on many materials at once", 'MODIFIER', 7),
    ('CLEANUP', "Cleanup", "Find and remove unused or broken materials", 'BRUSH_DATA', 8),
    ('SETTINGS', "Settings", "Add-on preferences", 'PREFERENCES', 9),
]

SOURCE_FILTERS = [
    ('ALL', "All", "All materials of this project", 'MATERIAL', 0),
    ('FAVORITES', "Favorites", "Favorite materials", 'SOLO_ON', 1),
    ('RECENT', "Recent", "Recently used materials", 'TIME', 2),
    ('ASSIGNED', "Assigned", "Materials used by at least one object", 'OBJECT_DATA', 3),
    ('UNUSED', "Unused", "Materials not used by any object", 'GHOST_DISABLED', 4),
    ('LOCAL', "Local", "Materials stored in this .blend file", 'FILE_BLEND', 5),
    ('LINKED', "Linked", "Materials linked from library .blend files", 'LINKED', 6),
    ('ASSETS', "Assets", "Materials marked as assets", 'ASSET_MANAGER', 7),
    ('COLLECTION', "Collection", "Materials of the active material collection", 'OUTLINER_COLLECTION', 8),
]

SORT_MODES = [
    ('NAME', "Name", "Sort alphabetically"),
    ('CATEGORY', "Category", "Sort by category"),
    ('USERS', "Users", "Most used first"),
    ('NODES', "Node Count", "Most complex first"),
    ('RECENT', "Recently Used", "Most recently used first"),
]

ASSIGN_MODES = [
    ('ACTIVE_ASSIGN', "Assign to Active Object",
     "Add the material to the active object (re-uses an existing or empty slot)", 'OBJECT_DATA', 0),
    ('ACTIVE_REPLACE', "Replace Active Material",
     "Replace the material in the active slot of the active object", 'FILE_REFRESH', 1),
    ('ACTIVE_NEW_SLOT', "Create New Material Slot",
     "Append a new slot with this material to the active object", 'ADD', 2),
    ('SELECTED_ASSIGN', "Assign to All Selected",
     "Add the material to every selected object", 'RESTRICT_SELECT_OFF', 3),
    ('SELECTED_REPLACE', "Replace on Selected Objects",
     "Replace the active slot material of every selected object", 'SELECT_SET', 4),
    ('FACES', "Assign to Selected Faces",
     "Edit Mode: assign the material to the selected faces", 'FACESEL', 5),
]

BATCH_SCOPES = [
    ('CHECKED', "Checked", "Materials checked in the library list"),
    ('FILTERED', "Filtered", "Materials visible with the current library filter"),
    ('SELECTED_OBJECTS', "Selected Objects", "Materials used by the selected objects"),
    ('ALL', "All", "Every local material"),
]


def _get_filter_category(self):
    return _enum_number(self.filter_category_id, with_all=True)


def _set_filter_category(self, value):
    self.filter_category_id = _enum_ident(value, with_all=True)


def _get_batch_category(self):
    return _enum_number(self.batch_category_id or 'CUSTOM')


def _set_batch_category(self, value):
    self.batch_category_id = _enum_ident(value)


def _active_index_update(self, context):
    from . import core
    core.on_active_index_changed(self)


def _reset_grid_page(self, context):
    self.grid_page = 0


def _view_mode_update(self, context):
    self.view_mode_set = True


_user_preset_enum = []


def _user_preset_items(self, context):
    from . import material_creator
    names = material_creator.user_preset_names()
    items = [(n, n, "User preset", 'PRESET', i + 1) for i, n in enumerate(names)]
    if not items:
        items = [('NONE', "No Presets", "Save a preset first", 'INFO', 0)]
    _user_preset_enum[:] = items
    return _user_preset_enum


def _get_user_preset(self):
    from . import material_creator
    names = material_creator.user_preset_names()
    if self.user_preset_name in names:
        return names.index(self.user_preset_name) + 1
    return 1 if names else 0


def _set_user_preset(self, value):
    from . import material_creator
    names = material_creator.user_preset_names()
    if 1 <= value <= len(names):
        self.user_preset_name = names[value - 1]


_preset_group_cache = []


def _preset_group_items(self, context):
    if not _preset_group_cache:
        from .material_presets import PRESET_GROUPS, PRESETS
        counts = {}
        for preset in PRESETS.values():
            counts[preset["group"]] = counts.get(preset["group"], 0) + 1
        for i, (gid, label, icon) in enumerate(PRESET_GROUPS):
            _preset_group_cache.append((gid, f"{label} ({counts.get(gid, 0)})", f"{label} presets", icon, i))
        _preset_group_cache.append(('ALL', f"All Presets ({len(PRESETS)})", "Every ready-to-use preset",
                                    'PRESET', len(PRESET_GROUPS)))
        _preset_group_cache.append(('FAVORITES', "Favorite Presets", "Presets you marked with the star "
                                    "(shared between projects)", 'SOLO_ON', len(PRESET_GROUPS) + 1))
        _preset_group_cache.append(('RECENT', "Recently Used", "Presets you created most recently",
                                    'TIME', len(PRESET_GROUPS) + 2))
    return _preset_group_cache


def _creator_tab_changed(self, context):
    if self.creator_tab == 'CUSTOM':
        from . import material_creator
        if material_creator.preview_material() is None:
            material_creator.update_preview(self)


def _section_changed(self, context):
    if self.section == 'CREATOR':
        from . import material_creator
        if material_creator.preview_material() is None:
            material_creator.update_preview(self.creator)


def _creator_changed(self, context):
    from . import material_creator
    material_creator.update_preview(self)


def _preview_look_changed(self, context):
    from . import material_creator
    material_creator.apply_preview_look(self)


PREVIEW_SHAPES = [
    ('SPHERE', "Sphere", "Preview on a sphere", 'MATSPHERE', 0),
    ('CUBE', "Cube", "Preview on a cube (shows edges and flat faces)", 'MATCUBE', 1),
    ('SHADERBALL', "Shader Ball", "Preview on a shader ball", 'MATSHADERBALL', 2),
    ('CLOTH', "Cloth", "Preview on draped cloth", 'MATCLOTH', 3),
    ('FLAT', "Plane", "Preview on a flat plane (textures, tiles)", 'MATPLANE', 4),
    ('FLUID', "Fluid", "Preview on a fluid splash", 'MATFLUID', 5),
]


def _live_preview_changed(self, context):
    from . import material_creator
    if self.live_preview:
        material_creator.update_preview(self)
    else:
        material_creator.remove_preview()


class AMM_CreatorProps(PropertyGroup):
    """Inputs of the custom material creator."""
    name: StringProperty(name="Name", default="New Material")
    base_color: FloatVectorProperty(
        name="Base Color", subtype='COLOR', size=4, min=0.0, max=1.0,
        default=(0.8, 0.8, 0.8, 1.0), update=_creator_changed)
    metallic: FloatProperty(name="Metallic", min=0.0, max=1.0, default=0.0, subtype='FACTOR', update=_creator_changed)
    roughness: FloatProperty(name="Roughness", min=0.0, max=1.0, default=0.5, subtype='FACTOR', update=_creator_changed)
    ior: FloatProperty(name="IOR", min=1.0, max=4.0, default=1.5, update=_creator_changed)
    alpha: FloatProperty(name="Alpha", min=0.0, max=1.0, default=1.0, subtype='FACTOR', update=_creator_changed)
    transmission: FloatProperty(name="Transmission", min=0.0, max=1.0, default=0.0, subtype='FACTOR', update=_creator_changed)
    coat_weight: FloatProperty(name="Coat Weight", min=0.0, max=1.0, default=0.0, subtype='FACTOR', update=_creator_changed)
    coat_roughness: FloatProperty(name="Coat Roughness", min=0.0, max=1.0, default=0.03, subtype='FACTOR', update=_creator_changed)
    emission_color: FloatVectorProperty(
        name="Emission Color", subtype='COLOR', size=4, min=0.0, max=1.0,
        default=(1.0, 1.0, 1.0, 1.0), update=_creator_changed)
    emission_strength: FloatProperty(name="Emission Strength", min=0.0, soft_max=100.0, default=0.0, update=_creator_changed)
    base_color_map: StringProperty(name="Base Color Map", subtype='FILE_PATH', default="", update=_creator_changed)
    roughness_map: StringProperty(name="Roughness Map", subtype='FILE_PATH', default="", update=_creator_changed)
    metallic_map: StringProperty(name="Metallic Map", subtype='FILE_PATH', default="", update=_creator_changed)
    normal_map: StringProperty(name="Normal Map", subtype='FILE_PATH', default="", update=_creator_changed)
    normal_strength: FloatProperty(name="Normal Strength", min=0.0, soft_max=5.0, default=1.0, update=_creator_changed)
    displacement_map: StringProperty(name="Displacement Map", subtype='FILE_PATH', default="", update=_creator_changed)
    displacement_scale: FloatProperty(name="Displacement Scale", min=0.0, soft_max=1.0, default=0.1, update=_creator_changed)
    category_id: StringProperty(default="")
    category_enum: EnumProperty(
        name="Category", items=_category_enum_items,
        get=lambda self: _enum_number(self.category_id or 'CUSTOM'),
        set=lambda self, v: setattr(self, "category_id", _enum_ident(v)),
    )
    assign_after_create: BoolProperty(
        name="Assign to Selection",
        description="Assign the new material to the selected objects after creating it",
        default=False,
    )
    show_textures: BoolProperty(name="Texture Maps", default=False)
    preview_scale: FloatProperty(name="Preview Size", min=3.0, max=14.0, default=8.0,
                                 description="Size of the live preview")
    preview_shape: EnumProperty(name="Preview Shape", items=PREVIEW_SHAPES, default='SPHERE',
                                update=_preview_look_changed, description="Object shown in the live preview")
    preview_light: EnumProperty(
        name="Preview Lighting",
        items=[('STUDIO', "Studio", "Neutral studio lighting of Blender's material preview", 'LIGHT_AREA', 0),
               ('WORLD', "Scene World", "Light the preview with the current scene's world (HDRI, sky)",
                'WORLD', 1)],
        default='STUDIO', update=_preview_look_changed)
    creator_tab: EnumProperty(
        name="Creator Tab",
        items=[('PRESETS', "Presets", "Ready-to-use material presets", 'PRESET', 0),
               ('CUSTOM', "Custom", "Build your own material with a live preview", 'NODE_MATERIAL', 1),
               ('USER', "My Presets", "Your saved presets (shared between projects)", 'BOOKMARKS', 2),
               ('TEXTURES', "Textures", "Build a material from a folder of PBR texture maps", 'TEXTURE', 3)],
        default='PRESETS', update=_creator_tab_changed,
    )
    preset_group: EnumProperty(name="Preset Group", items=_preset_group_items,
                               description="Group of ready-to-use presets to show")
    preset_search: StringProperty(
        name="Search Presets", default="", options={'TEXTEDIT_UPDATE'},
        description="Search all ready-to-use presets by name (e.g. ruby, anime, noir)",
    )
    live_preview: BoolProperty(
        name="Live Preview",
        description="Show a preview of the custom material that updates on every change",
        default=True, update=_live_preview_changed,
    )
    user_preset_name: StringProperty(default="")
    user_preset: EnumProperty(
        name="User Preset", items=_user_preset_items,
        get=_get_user_preset, set=_set_user_preset,
        description="Presets saved in your user folder (shared between projects)",
    )


BAKE_MAP_ITEMS = [
    ('BASE_COLOR', "Base Color", "Albedo (metals keep their colour)"),
    ('ROUGHNESS', "Roughness", "Roughness map"),
    ('METALLIC', "Metallic", "Metallic map"),
    ('NORMAL', "Normal", "Tangent space normal map (OpenGL)"),
    ('EMISSION', "Emission", "Emitted light"),
]


class AMM_ToolProps(PropertyGroup):
    """Settings of wear & grime, texture set import, baking and variations."""
    # wear & grime
    wear_scope: EnumProperty(
        name="Apply To",
        items=[('ACTIVE', "Active Material", "Only the active material", 'MATERIAL', 0),
               ('SELECTED', "Selected Objects", "Every material of the selected objects", 'RESTRICT_SELECT_OFF', 1)],
        default='ACTIVE')
    wear_edge: FloatProperty(name="Edge Wear", min=0.0, max=1.0, default=0.5, subtype='FACTOR',
                             description="How much paint / surface is worn off on sharp edges (Cycles)")
    wear_edge_width: FloatProperty(name="Edge Width", min=0.0, max=1.0, default=0.4, subtype='FACTOR',
                                   description="How far the wear reaches from the edge")
    wear_grime: FloatProperty(name="Grime", min=0.0, max=1.0, default=0.5, subtype='FACTOR',
                              description="Dirt collected in cavities and corners (EEVEE and Cycles)")
    wear_grime_distance: FloatProperty(name="Grime Distance", min=0.001, soft_max=2.0, default=0.25,
                                       subtype='DISTANCE', description="Size of the cavities that collect dirt")
    wear_breakup: FloatProperty(name="Breakup", min=0.0, max=1.0, default=0.6, subtype='FACTOR',
                                description="Noise that breaks wear and grime into natural patches")
    wear_edge_color: bpy.props.FloatVectorProperty(
        name="Worn Edge Color", subtype='COLOR', size=4, min=0.0, max=1.0, default=(0.56, 0.57, 0.58, 1.0),
        description="Colour revealed on worn edges (bare metal by default)")
    wear_edge_metal: BoolProperty(name="Bare Metal Under", default=True,
                                  description="Worn edges reveal shiny metal (off: rough primer / wood)")
    wear_grime_color: bpy.props.FloatVectorProperty(
        name="Grime Color", subtype='COLOR', size=4, min=0.0, max=1.0, default=(0.06, 0.045, 0.03, 1.0))
    # texture set import
    tex_directory: StringProperty(name="Texture Folder", subtype='DIR_PATH', default="")
    tex_scale: FloatProperty(name="Texture Scale", min=0.001, soft_max=50.0, default=1.0,
                             description="UV scale of the imported textures (higher repeats more)")
    tex_use_ao: BoolProperty(name="Multiply AO into Color", default=True,
                             description="Darken the base colour with the ambient occlusion map")
    tex_alpha_from_base: BoolProperty(name="Alpha from Base Color", default=False,
                                      description="Use the base colour image's alpha channel as opacity")
    tex_displacement: BoolProperty(name="True Displacement", default=False,
                                   description="Use the height map as real displacement (Cycles, needs geometry) "
                                               "instead of bump")
    tex_displacement_scale: FloatProperty(name="Displacement Scale", min=0.0, soft_max=1.0, default=0.05)
    tex_assign: BoolProperty(name="Assign to Selection", default=False)
    # bake
    bake_maps: EnumProperty(name="Maps", items=BAKE_MAP_ITEMS, options={'ENUM_FLAG'},
                            default={'BASE_COLOR', 'ROUGHNESS', 'METALLIC', 'NORMAL'})
    bake_resolution: EnumProperty(
        name="Resolution",
        items=[('256', "256", ""), ('512', "512", ""), ('1024', "1024", ""), ('2048', "2048", ""),
               ('4096', "4096", "")],
        default='1024')
    bake_samples: IntProperty(name="Samples", min=1, max=4096, default=16)
    bake_margin: IntProperty(name="Margin (px)", min=0, max=64, default=16)
    bake_directory: StringProperty(name="Output Folder", subtype='DIR_PATH', default="//textures/")
    bake_auto_uv: BoolProperty(name="Auto UV (Smart Project)", default=False,
                               description="Unwrap objects without a UV map automatically")
    bake_create_material: BoolProperty(name="Create Baked Material", default=True,
                                       description="Create a new material that uses the baked images")
    # variations
    var_count: IntProperty(name="Count", min=1, max=50, default=5)
    var_hue: FloatProperty(name="Hue", min=0.0, max=0.5, default=0.08, subtype='FACTOR')
    var_saturation: FloatProperty(name="Saturation", min=0.0, max=1.0, default=0.2, subtype='FACTOR')
    var_value: FloatProperty(name="Brightness", min=0.0, max=1.0, default=0.2, subtype='FACTOR')
    var_roughness: FloatProperty(name="Roughness", min=0.0, max=0.5, default=0.1, subtype='FACTOR')
    var_seed: IntProperty(name="Seed", min=0, default=0)
    var_assign: EnumProperty(
        name="Assign",
        items=[('NONE', "Don't Assign", "Only create the materials"),
               ('RANDOM', "Random to Selected", "Give each selected object a random variation"),
               ('SEQUENCE', "In Order to Selected", "Give the selected objects the variations in order")],
        default='NONE')


class AMM_SceneProps(PropertyGroup):
    """Per-project state of the add-on (saved with the .blend file)."""

    section: EnumProperty(name="Section", items=SECTIONS, default='LIBRARY', update=_section_changed)

    # Library browsing --------------------------------------------------
    search_query: StringProperty(
        name="Search",
        description=("Search by name, tag or category. Field filters: "
                     "cat:metal  tag:floor  type:glass  fav:yes"),
        default="", update=_reset_grid_page, options={'TEXTEDIT_UPDATE'},
    )
    filter_source: EnumProperty(name="Source", items=SOURCE_FILTERS, default='ALL', update=_reset_grid_page)
    filter_category_id: StringProperty(default='ALL')
    filter_category: EnumProperty(
        name="Category", items=_filter_category_enum_items,
        get=_get_filter_category, set=_set_filter_category, update=_reset_grid_page,
    )
    filter_shader: EnumProperty(
        name="Shader", items=utils.SHADER_FILTER_ITEMS, default='ALL', update=_reset_grid_page,
    )
    sort_mode: EnumProperty(name="Sort", items=SORT_MODES, default='NAME')
    view_mode: EnumProperty(
        name="View",
        items=[('LIST', "List", "Detailed list view", 'LONGDISPLAY', 0),
               ('GRID', "Grid", "Thumbnail grid view", 'IMGDISPLAY', 1)],
        default='LIST', update=_view_mode_update,
    )
    view_mode_set: BoolProperty(default=False)
    library_tab: EnumProperty(
        name="Library Tab",
        items=[('PROJECT', "Project", "Materials of the current project", 'FILE_BLEND', 0),
               ('EXTERNAL', "Libraries", "Material libraries on disk", 'FILE_FOLDER', 1),
               ('COLLECTIONS', "Collections", "Material collections", 'OUTLINER_COLLECTION', 2)],
        default='PROJECT',
    )
    grid_page: IntProperty(name="Page", default=0, min=0)
    show_filters: BoolProperty(name="Filters", default=False)
    show_preview: BoolProperty(name="Preview", default=True)

    active_material_index: IntProperty(name="Active Material Index", default=0, update=_active_index_update)
    active_material_uid: StringProperty(default="")
    active_material_ref: StringProperty(default="")

    # History -------------------------------------------------------------
    recent: CollectionProperty(type=AMM_RecentItem)
    history: CollectionProperty(type=AMM_HistoryItem)
    history_index: IntProperty(default=0)
    # Legacy (1.x) comma separated recent list, migrated on load.
    recent_materials: StringProperty(default="")

    # Collections -----------------------------------------------------------
    collections: CollectionProperty(type=AMM_MaterialCollection)
    active_collection_index: IntProperty(default=0, update=_reset_grid_page)

    # Assignment ------------------------------------------------------------
    assign_mode: EnumProperty(
        name="Assignment Mode", items=ASSIGN_MODES, default='ACTIVE_REPLACE',
        update=lambda self, ctx: setattr(self, "assign_mode_set", True),
    )
    assign_mode_set: BoolProperty(default=False)

    # Editor / comparison ---------------------------------------------------
    editor_tab: EnumProperty(
        name="Editor Tab",
        items=[('EDIT', "Edit", "Edit PBR values of the active material", 'NODE_MATERIAL', 0),
               ('COMPARE', "Compare", "Compare two materials", 'SPLIT_HORIZONTAL', 1),
               ('WEAR', "Wear", "Edge wear and grime", 'MOD_NOISE', 2),
               ('VARIATIONS', "Variations", "Create colour / roughness variations", 'SEQ_SPLITVIEW', 3),
               ('BAKE', "Bake", "Bake materials to image textures", 'RENDER_STILL', 4)],
        default='EDIT',
    )
    compare_a: StringProperty(name="Material A", default="")
    compare_b: StringProperty(name="Material B", default="")
    inspector_tab: EnumProperty(
        name="Inspector Tab",
        items=[('OVERVIEW', "Overview", "General information", 'INFO', 0),
               ('NODES', "Nodes", "Shader node inspector", 'NODETREE', 1),
               ('TEXTURES', "Textures", "Texture inspector", 'TEXTURE', 2)],
        default='OVERVIEW',
    )

    # Batch -------------------------------------------------------------------
    batch_scope: EnumProperty(name="Scope", items=BATCH_SCOPES, default='CHECKED')
    batch_target: StringProperty(name="Material", description="Material used by assign/replace", default="")
    batch_source: StringProperty(name="Replace", description="Material to be replaced", default="")
    batch_replace_selected_only: BoolProperty(
        name="Selected Objects Only",
        description="Replace only on selected objects instead of the whole project", default=False,
    )
    batch_rename_find: StringProperty(name="Find", default="")
    batch_rename_replace: StringProperty(name="Replace", default="")
    batch_rename_prefix: StringProperty(name="Prefix", default="")
    batch_rename_suffix: StringProperty(name="Suffix", default="")
    batch_rename_numbering: BoolProperty(name="Numbering", default=False)
    batch_duplicate_suffix: StringProperty(name="Suffix", default="_copy")
    batch_category_id: StringProperty(default="")
    batch_category: EnumProperty(
        name="Category", items=_category_enum_items, get=_get_batch_category, set=_set_batch_category,
    )
    batch_favorite_value: BoolProperty(name="Favorite", default=True)

    creator: PointerProperty(type=AMM_CreatorProps)
    tools: PointerProperty(type=AMM_ToolProps)


# ---------------------------------------------------------------------------
# Runtime data (window manager, never saved)
# ---------------------------------------------------------------------------

class AMM_ReportItem(PropertyGroup):
    level: StringProperty()        # ERROR / WARNING / INFO / PASSED
    title: StringProperty()
    message: StringProperty()
    suggestion: StringProperty()
    material: StringProperty()     # material reference
    fix_id: StringProperty()
    target: StringProperty()       # node or image name


class AMM_LibraryFile(PropertyGroup):
    filepath: StringProperty()
    material_count: IntProperty(default=-1)
    error: StringProperty()


class AMM_LibraryItem(PropertyGroup):
    filepath: StringProperty()
    selected: BoolProperty(name="Select", default=False)
    exists_locally: BoolProperty(default=False)


class AMM_CleanupItem(PropertyGroup):
    material: StringProperty()
    issue: StringProperty()
    detail: StringProperty()
    selected: BoolProperty(name="Select", default=False)


def _library_source_items(self, context):
    from . import material_library
    return material_library.library_source_items(context)


def _library_file_index_update(self, context):
    from . import material_library
    material_library.load_file_materials(context, self.lib_file_index)


class AMM_WindowProps(PropertyGroup):
    report: CollectionProperty(type=AMM_ReportItem)
    report_title: StringProperty(default="")
    report_index: IntProperty(default=0)

    pbr_report: CollectionProperty(type=AMM_ReportItem)
    pbr_material: StringProperty(default="")
    pbr_index: IntProperty(default=0)
    pbr_show_passed: BoolProperty(name="Show Passed", default=True)

    lib_source: EnumProperty(name="Library", items=_library_source_items)
    lib_files: CollectionProperty(type=AMM_LibraryFile)
    lib_file_index: IntProperty(default=-1, update=_library_file_index_update)
    lib_items: CollectionProperty(type=AMM_LibraryItem)
    lib_item_index: IntProperty(default=0)
    lib_scanning: BoolProperty(default=False)
    lib_progress: StringProperty(default="")
    lib_link: BoolProperty(
        name="Link", description="Link materials instead of appending (read-only, stays in sync with library)",
        default=False,
    )

    cleanup_items: CollectionProperty(type=AMM_CleanupItem)
    cleanup_index: IntProperty(default=0)
    cleanup_scanned: BoolProperty(default=False)
    cleanup_summary: StringProperty(default="")

    clipboard_material: StringProperty(default="")
    clipboard_slots: StringProperty(default="")


classes = (
    AMM_MaterialProps,
    AMM_UidItem,
    AMM_MaterialCollection,
    AMM_RecentItem,
    AMM_HistoryItem,
    AMM_CreatorProps,
    AMM_ToolProps,
    AMM_SceneProps,
    AMM_ReportItem,
    AMM_LibraryFile,
    AMM_LibraryItem,
    AMM_CleanupItem,
    AMM_WindowProps,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Material.amm = PointerProperty(type=AMM_MaterialProps)
    bpy.types.Scene.amm_props = PointerProperty(type=AMM_SceneProps)
    bpy.types.WindowManager.amm_runtime = PointerProperty(type=AMM_WindowProps)


def unregister():
    del bpy.types.WindowManager.amm_runtime
    del bpy.types.Scene.amm_props
    del bpy.types.Material.amm
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
