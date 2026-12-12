# SPDX-License-Identifier: GPL-3.0-or-later
"""Core services: material references, cache, history, recent list, handlers.

Design notes
------------
* The cache never stores Blender RNA objects, only strings and numbers, so it
  stays valid across undo/redo and file loads.
* Draw code only *reads* the cache. Rebuilding is incremental and triggered by
  dirty flags set from the depsgraph handler or explicit invalidation.
* Writing to ID data from handlers is deferred to a single one-shot timer that
  only exists while there is pending work.
"""

import os
import time

import bpy
from bpy.app.handlers import persistent

from . import utils
from .properties import get_category, category_label

REF_SEP = "\x1f"


# ---------------------------------------------------------------------------
# Material references (stable string handles usable in operator properties)
# ---------------------------------------------------------------------------

def mat_ref(mat):
    if mat is None:
        return ""
    if mat.library is not None:
        return mat.name + REF_SEP + mat.library.filepath
    return mat.name


def resolve_ref(ref):
    if not ref:
        return None
    if REF_SEP in ref:
        name, lib = ref.split(REF_SEP, 1)
        try:
            return bpy.data.materials.get((name, lib))
        except (TypeError, KeyError):
            for mat in bpy.data.materials:
                if mat.name == name and mat.library is not None and mat.library.filepath == lib:
                    return mat
            return None
    try:
        return bpy.data.materials.get((ref, None))
    except (TypeError, KeyError):
        return bpy.data.materials.get(ref)


def ref_display(ref):
    return ref.split(REF_SEP, 1)[0] if ref else ""


def get_uid(mat):
    if mat.library is not None:
        return f"lib:{mat.library.filepath}:{mat.name}"
    return mat.amm.uid


def ensure_uid(mat):
    """Assign a uid when missing. Must be called from a writable context."""
    if mat.library is None and not mat.amm.uid:
        mat.amm.uid = utils.new_uid()
    return get_uid(mat)


def ensure_all_uids():
    seen = set()
    for mat in bpy.data.materials:
        if mat.library is not None or utils.is_internal(mat):
            continue
        uid = mat.amm.uid
        if not uid or uid in seen:  # duplicated materials copy the uid -> re-issue
            mat.amm.uid = uid = utils.new_uid()
        seen.add(uid)


def find_by_uid(uid):
    if not uid:
        return None
    ref = CACHE.uid_to_ref.get(uid)
    mat = resolve_ref(ref) if ref else None
    if mat is not None and get_uid(mat) == uid:
        return mat
    for mat in bpy.data.materials:
        if get_uid(mat) == uid:
            CACHE.uid_to_ref[uid] = mat_ref(mat)
            return mat
    return None


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

class MaterialInfo:
    __slots__ = (
        "ref", "name", "uid", "category", "favorite", "tags", "shader", "node_count",
        "image_count", "missing_count", "external_count", "objects", "users",
        "fake_user", "linked", "asset", "grease_pencil", "has_nodes",
    )


class MaterialCache:
    def __init__(self):
        self.reset()

    def reset(self):
        self.infos = {}
        self.usage = {}
        self.image_status = {}
        self.stats = {}
        self.version = 0
        self.full_dirty = True
        self.usage_dirty = True
        self.images_dirty = True
        self.dirty_refs = set()
        self.counts = (-1, -1, -1)
        self.uid_to_ref = {}
        self.uid_to_name = {}
        self.filter_key = None
        self.filter_result = []
        self.filter_set = frozenset()

    # Invalidation -----------------------------------------------------
    def invalidate(self, images=True):
        self.full_dirty = True
        self.usage_dirty = True
        if images:
            self.images_dirty = True

    def mark_material(self, mat):
        if mat is not None:
            self.dirty_refs.add(mat_ref(mat))

    # Rebuild ------------------------------------------------------------
    def refresh(self):
        data = bpy.data
        counts = (len(data.materials), len(data.objects), len(data.images))
        if counts != self.counts:
            if counts[0] != self.counts[0]:
                self.full_dirty = True
            if counts[1] != self.counts[1]:
                self.usage_dirty = True
            if counts[2] != self.counts[2]:
                self.images_dirty = True
            self.counts = counts

        if not (self.full_dirty or self.usage_dirty or self.images_dirty or self.dirty_refs):
            return False

        if self.images_dirty:
            self._rebuild_images()
            self.images_dirty = False
            self.full_dirty = True  # missing texture counts depend on it
        if self.usage_dirty:
            self._rebuild_usage()
            self.usage_dirty = False
            for info in self.infos.values():
                info.objects = tuple(sorted(self.usage.get(info.ref, ())))
        if self.full_dirty:
            self.infos = {}
            for mat in data.materials:
                if utils.is_internal(mat):
                    continue
                info = self._build_info(mat)
                self.infos[info.ref] = info
            self.full_dirty = False
        elif self.dirty_refs:
            for ref in self.dirty_refs:
                mat = resolve_ref(ref)
                if mat is None or utils.is_internal(mat):
                    self.infos.pop(ref, None)
                else:
                    self.infos[ref] = self._build_info(mat)
        self.dirty_refs.clear()
        self._sweep_uids()
        self._rebuild_stats()
        self.version += 1
        return True

    def _rebuild_images(self):
        status = {}
        for img in bpy.data.images:
            status[img.name_full] = (utils.image_file_missing(img), utils.image_is_external(img))
        self.image_status = status

    def _rebuild_usage(self):
        usage = {}
        for obj in bpy.data.objects:
            if obj.type not in utils.MATERIAL_OBJECT_TYPES:
                continue
            for slot in obj.material_slots:
                mat = slot.material
                if mat is not None:
                    usage.setdefault(mat_ref(mat), set()).add(obj.name)
        self.usage = usage

    def _build_info(self, mat):
        info = MaterialInfo()
        info.ref = mat_ref(mat)
        info.name = mat.name
        info.uid = get_uid(mat)
        info.category = get_category(mat)
        info.favorite = mat.amm.is_favorite
        info.tags = mat.amm.tags.lower()
        info.grease_pencil = bool(mat.is_grease_pencil)
        info.has_nodes = utils.has_node_tree(mat)
        info.shader = utils.shader_type(mat)
        info.node_count = len(mat.node_tree.nodes) if info.has_nodes else 0
        images = utils.material_images(mat)
        info.image_count = len(images)
        missing = external = 0
        for img in images:
            miss, ext = self.image_status.get(img.name_full, (False, False))
            missing += miss
            external += ext
        info.missing_count = missing
        info.external_count = external
        info.objects = tuple(sorted(self.usage.get(info.ref, ())))
        info.users = mat.users
        info.fake_user = mat.use_fake_user
        info.linked = mat.library is not None
        info.asset = mat.asset_data is not None
        return info

    def _sweep_uids(self):
        """Keep uid -> name maps current and detect renames for the history."""
        uid_to_ref, uid_to_name = {}, {}
        old_names = self.uid_to_name
        for ref, info in self.infos.items():
            if not info.uid:
                continue
            uid_to_ref[info.uid] = ref
            uid_to_name[info.uid] = info.name
            old = old_names.get(info.uid)
            if old and old != info.name and not info.linked:
                queue_event('RENAMED', info.uid, info.name, f"{old} → {info.name}")
        self.uid_to_ref = uid_to_ref
        self.uid_to_name = uid_to_name

    def _rebuild_stats(self):
        infos = self.infos.values()
        total = len(self.infos)
        used = sum(1 for i in infos if i.objects)
        self.stats = {
            'total': total,
            'used': used,
            'unused': total - used,
            'zero_users': sum(1 for i in infos if i.users - (1 if i.fake_user else 0) <= 0),
            'favorites': sum(1 for i in infos if i.favorite),
            'linked': sum(1 for i in infos if i.linked),
            'assets': sum(1 for i in infos if i.asset),
            'missing_images': sum(1 for miss, _ext in self.image_status.values() if miss),
            'external_images': sum(1 for _miss, ext in self.image_status.values() if ext),
            'images': len(self.image_status),
            'libraries': len(bpy.data.libraries),
        }

    # Access ---------------------------------------------------------------
    def get(self, mat):
        self.refresh()
        ref = mat_ref(mat)
        info = self.infos.get(ref)
        if info is None or info.name != mat.name:
            # Unknown name (renamed or brand new): build it now and schedule a
            # full rebuild so stale entries vanish and renames get logged.
            info = self._build_info(mat)
            self.infos[ref] = info
            self.full_dirty = True
        return info

    def all_infos(self):
        self.refresh()
        return self.infos

    def get_stats(self):
        self.refresh()
        return self.stats


CACHE = MaterialCache()


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------

FIELD_ALIASES = {
    "cat": "cat", "category": "cat", "tag": "tag", "tags": "tag",
    "type": "type", "shader": "type", "fav": "fav", "favorite": "fav",
    "used": "used", "linked": "linked",
}


def _parse_query(query):
    text_tokens, fields = [], []
    for token in query.lower().split():
        if ":" in token:
            field, _sep, value = token.partition(":")
            key = FIELD_ALIASES.get(field)
            if key:
                fields.append((key, value))
                continue
        text_tokens.append(token)
    return text_tokens, fields


def _truthy(value):
    return value in {"1", "yes", "true", "y", "on", "evet"}


def _matches_query(info, text_tokens, fields):
    if text_tokens:
        cat_label = category_label(info.category)[0].lower()
        haystack = f"{info.name.lower()} {info.tags} {cat_label} {info.shader.lower()}"
        if not all(t in haystack for t in text_tokens):
            return False
    for key, value in fields:
        if key == "cat":
            if value not in info.category.lower() and value not in category_label(info.category)[0].lower():
                return False
        elif key == "tag":
            if value not in info.tags:
                return False
        elif key == "type":
            if value not in info.shader.lower():
                return False
        elif key == "fav":
            if info.favorite != _truthy(value):
                return False
        elif key == "used":
            if bool(info.objects) != _truthy(value):
                return False
        elif key == "linked":
            if info.linked != _truthy(value):
                return False
    return True


KNOWN_SHADER_FILTERS = {item[0] for item in utils.SHADER_FILTER_ITEMS} - {'ALL', 'OTHER'}


def filtered_refs(settings):
    """Return the ordered list of material refs visible in the library."""
    infos = CACHE.all_infos()
    recent_uids = tuple(r.uid for r in settings.recent)
    coll_uids = ()
    if settings.filter_source == 'COLLECTION':
        coll = active_collection(settings)
        coll_uids = tuple(i.uid for i in coll.items) if coll else ()
    key = (
        CACHE.version, settings.search_query, settings.filter_source,
        settings.filter_category_id, settings.filter_shader, settings.sort_mode,
        recent_uids if settings.filter_source == 'RECENT' or settings.sort_mode == 'RECENT' else (),
        coll_uids,
    )
    if key == CACHE.filter_key:
        return CACHE.filter_result

    text_tokens, fields = _parse_query(settings.search_query)
    source = settings.filter_source
    category = settings.filter_category_id
    shader = settings.filter_shader
    recent_set = set(recent_uids)
    coll_set = set(coll_uids)

    result = []
    for ref, info in infos.items():
        if info.grease_pencil:
            continue
        if source == 'FAVORITES' and not info.favorite:
            continue
        if source == 'RECENT' and info.uid not in recent_set:
            continue
        if source == 'ASSIGNED' and not info.objects:
            continue
        if source == 'UNUSED' and info.objects:
            continue
        if source == 'LOCAL' and info.linked:
            continue
        if source == 'LINKED' and not info.linked:
            continue
        if source == 'ASSETS' and not info.asset:
            continue
        if source == 'COLLECTION' and info.uid not in coll_set:
            continue
        if category not in {"", 'ALL'} and info.category != category:
            continue
        if shader != 'ALL':
            if shader == 'OTHER':
                if info.shader in KNOWN_SHADER_FILTERS:
                    continue
            elif info.shader != shader:
                continue
        if (text_tokens or fields) and not _matches_query(info, text_tokens, fields):
            continue
        result.append(info)

    sort = settings.sort_mode
    if sort == 'NAME':
        result.sort(key=lambda i: i.name.lower())
    elif sort == 'CATEGORY':
        result.sort(key=lambda i: (category_label(i.category)[0].lower(), i.name.lower()))
    elif sort == 'USERS':
        result.sort(key=lambda i: (-len(i.objects), i.name.lower()))
    elif sort == 'NODES':
        result.sort(key=lambda i: (-i.node_count, i.name.lower()))
    elif sort == 'RECENT':
        order = {uid: n for n, uid in enumerate(recent_uids)}
        result.sort(key=lambda i: (order.get(i.uid, len(order)), i.name.lower()))

    CACHE.filter_key = key
    CACHE.filter_result = [i.ref for i in result]
    CACHE.filter_set = frozenset(CACHE.filter_result)
    return CACHE.filter_result


# ---------------------------------------------------------------------------
# Active material handling
# ---------------------------------------------------------------------------

_syncing_index = False


def on_active_index_changed(settings):
    global _syncing_index
    if _syncing_index:
        return
    idx = settings.active_material_index
    if 0 <= idx < len(bpy.data.materials):
        mat = bpy.data.materials[idx]
        settings.active_material_uid = ensure_uid(mat)
        settings.active_material_ref = mat_ref(mat)


def get_active_material(context):
    """Material shown in the details area, resolved by uid (rename safe)."""
    scene = getattr(context, "scene", None)
    if scene is None:
        return None
    settings = scene.amm_props
    mat = find_by_uid(settings.active_material_uid) if settings.active_material_uid else None
    if mat is None and settings.active_material_ref:
        mat = resolve_ref(settings.active_material_ref)
    return mat


def set_active_material(context, mat):
    global _syncing_index
    settings = context.scene.amm_props
    if mat is None:
        settings.active_material_uid = ""
        settings.active_material_ref = ""
        return
    settings.active_material_uid = ensure_uid(mat)
    settings.active_material_ref = mat_ref(mat)
    idx = -1
    for i, m in enumerate(bpy.data.materials):
        if m == mat:
            idx = i
            break
    if idx >= 0 and idx != settings.active_material_index:
        _syncing_index = True
        try:
            settings.active_material_index = idx
        finally:
            _syncing_index = False


def material_from_op(context, ref):
    """Resolve the material an operator works on: explicit ref or active."""
    if ref:
        return resolve_ref(ref)
    return get_active_material(context)


# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------

def active_collection(settings):
    idx = settings.active_collection_index
    if 0 <= idx < len(settings.collections):
        return settings.collections[idx]
    return None


def collection_contains(coll, uid):
    return any(item.uid == uid for item in coll.items)


# ---------------------------------------------------------------------------
# Recent materials & history
# ---------------------------------------------------------------------------

def touch_recent(scene, mat):
    settings = scene.amm_props
    uid = ensure_uid(mat)
    for i, item in enumerate(settings.recent):
        if item.uid == uid:
            settings.recent.remove(i)
            break
    item = settings.recent.add()
    item.uid = uid
    item.last_name = mat.name
    item.time = time.time()
    settings.recent.move(len(settings.recent) - 1, 0)
    limit = max(1, utils.pref("recent_limit", 10))
    while len(settings.recent) > limit:
        settings.recent.remove(len(settings.recent) - 1)


def recent_materials(scene, limit=None):
    """Resolve recent entries to (material, time) pairs; deleted ones are skipped."""
    result = []
    for item in scene.amm_props.recent:
        mat = find_by_uid(item.uid)
        if mat is not None:
            result.append((mat, item.time))
            if limit and len(result) >= limit:
                break
    return result


HISTORY_ICONS = {
    'CREATED': 'ADD', 'IMPORTED': 'IMPORT', 'APPLIED': 'CHECKMARK', 'RENAMED': 'SORTALPHA',
    'EDITED': 'GREASEPENCIL', 'DELETED': 'TRASH', 'DUPLICATED': 'DUPLICATE', 'FIXED': 'TOOL_SETTINGS',
    'EXPORTED': 'EXPORT',
}

_last_logged = {}


def log_event(scene, action, mat=None, name="", detail=""):
    if scene is None:
        return
    settings = scene.amm_props
    item = settings.history.add()
    item.action = action
    item.uid = get_uid(mat) if mat is not None else ""
    item.material_name = mat.name if mat is not None else name
    item.detail = detail
    item.time = time.time()
    if item.uid:
        _last_logged[item.uid] = item.time
    limit = max(1, utils.pref("history_limit", 100))
    while len(settings.history) > limit:
        settings.history.remove(0)


_pending_events = []


def queue_event(action, uid, name, detail=""):
    _pending_events.append((action, uid, name, detail))
    if not bpy.app.timers.is_registered(_flush_events):
        bpy.app.timers.register(_flush_events, first_interval=0.2)


def _current_scene():
    scene = getattr(bpy.context, "scene", None)
    if scene is None and bpy.data.scenes:
        scene = bpy.data.scenes[0]
    return scene


def _flush_events():
    scene = _current_scene()
    events = _pending_events[:]
    _pending_events.clear()
    if scene is None:
        return None
    for action, uid, name, detail in events:
        settings = scene.amm_props
        item = settings.history.add()
        item.action = action
        item.uid = uid
        item.material_name = name
        item.detail = detail
        item.time = time.time()
    limit = max(1, utils.pref("history_limit", 100))
    while len(scene.amm_props.history) > limit:
        scene.amm_props.history.remove(0)
    return None  # one-shot


# ---------------------------------------------------------------------------
# Global favorites (optional, stored in the user directory)
# ---------------------------------------------------------------------------

def _favorites_path():
    return os.path.join(utils.user_dir(), "favorites.json")


def load_global_favorites():
    return set(utils.load_json(_favorites_path(), []))


def sync_global_favorite(mat):
    if not utils.pref("sync_favorites", False) or mat.library is not None:
        return
    favs = load_global_favorites()
    if mat.amm.is_favorite:
        favs.add(mat.name)
    else:
        favs.discard(mat.name)
    try:
        utils.save_json(_favorites_path(), sorted(favs))
    except OSError as exc:
        print(f"[AMM PRO] Could not save favorites: {exc}")


def apply_global_favorites():
    if not utils.pref("sync_favorites", False):
        return 0
    favs = load_global_favorites()
    count = 0
    for mat in bpy.data.materials:
        if mat.library is None and mat.name in favs and not mat.amm.is_favorite:
            mat.amm.is_favorite = True
            count += 1
    return count


# ---------------------------------------------------------------------------
# Deferred initialisation (after register / file load)
# ---------------------------------------------------------------------------

def _migrate_legacy(scene):
    """Convert the 1.x comma separated recent list into the uid based list."""
    settings = scene.amm_props
    if not settings.recent_materials:
        return
    names = [n for n in settings.recent_materials.split(",") if n]
    for name in reversed(names):
        mat = bpy.data.materials.get(name)
        if mat is not None:
            touch_recent(scene, mat)
    settings.recent_materials = ""


def probe_principled():
    if utils.PRINCIPLED_INPUTS:
        return
    for mat in bpy.data.materials:
        principled, _connected = utils.find_principled(mat)
        if principled is not None:
            utils.PRINCIPLED_INPUTS.update(s.name for s in principled.inputs)
            return


def sync_scene_defaults():
    """Apply preference defaults to scenes where the user did not choose yet."""
    prefs = utils.get_prefs()
    if prefs is None:
        return
    for scene in bpy.data.scenes:
        settings = scene.amm_props
        if not settings.view_mode_set and settings.view_mode != prefs.default_view:
            settings.view_mode = prefs.default_view
            settings.view_mode_set = False
        if not settings.assign_mode_set and settings.assign_mode != prefs.default_assign_mode:
            settings.assign_mode = prefs.default_assign_mode
            settings.assign_mode_set = False


def deferred_init():
    try:
        ensure_all_uids()
        sync_scene_defaults()
        for scene in bpy.data.scenes:
            _migrate_legacy(scene)
        apply_global_favorites()
        probe_principled()
        scene = bpy.context.scene
        if scene is not None and scene.amm_props.section == 'CREATOR':
            from . import material_creator
            if material_creator.preview_material() is None:
                material_creator.update_preview(scene.amm_props.creator)
    except AttributeError:
        # Data not yet available (e.g. restricted context); retry shortly.
        return 0.5
    CACHE.invalidate()
    return None


def schedule_init():
    if not bpy.app.timers.is_registered(deferred_init):
        bpy.app.timers.register(deferred_init, first_interval=0.1)


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

_uid_check_pending = False


def _deferred_uid_check():
    global _uid_check_pending
    _uid_check_pending = False
    try:
        ensure_all_uids()
    except AttributeError:
        return None
    CACHE.full_dirty = True
    return None


@persistent
def on_depsgraph_update(scene, depsgraph):
    global _uid_check_pending
    auto = utils.pref("auto_refresh", True)
    track_edits = utils.pref("history_track_edits", True)
    now = time.time()
    for update in depsgraph.updates:
        idd = update.id
        if isinstance(idd, bpy.types.Material):
            original = getattr(idd, "original", idd)
            if utils.is_internal(original):
                continue
            if auto:
                CACHE.mark_material(original)
            if track_edits and original.library is None:
                uid = original.amm.uid
                # Only materials known before this update: freshly created or
                # uid-stamped materials must not produce "Edited" entries.
                if uid in CACHE.uid_to_name and now - _last_logged.get(uid, 0.0) > 60.0:
                    _last_logged[uid] = now
                    queue_event('EDITED', uid, original.name)
        elif not auto:
            continue
        elif isinstance(idd, bpy.types.Object):
            if update.is_updated_geometry or not update.is_updated_transform:
                CACHE.usage_dirty = True
        elif isinstance(idd, bpy.types.Image):
            CACHE.images_dirty = True
        elif isinstance(idd, bpy.types.NodeTree):
            CACHE.full_dirty = True
        elif hasattr(idd, "materials"):
            CACHE.usage_dirty = True
    if len(bpy.data.materials) != CACHE.counts[0] and not _uid_check_pending:
        _uid_check_pending = True
        bpy.app.timers.register(_deferred_uid_check, first_interval=0.05)


@persistent
def on_load_post(*_args):
    CACHE.reset()
    _last_logged.clear()
    _pending_events.clear()
    schedule_init()


@persistent
def on_undo_redo(*_args):
    # Name maps from before the undo step would produce false rename events.
    CACHE.reset()


HANDLERS = (
    (bpy.app.handlers.depsgraph_update_post, on_depsgraph_update),
    (bpy.app.handlers.load_post, on_load_post),
    (bpy.app.handlers.undo_post, on_undo_redo),
    (bpy.app.handlers.redo_post, on_undo_redo),
)

TIMERS = (deferred_init, _flush_events, _deferred_uid_check)


def register():
    for handler_list, func in HANDLERS:
        if func not in handler_list:
            handler_list.append(func)
    CACHE.reset()
    schedule_init()


def unregister():
    for handler_list, func in HANDLERS:
        while func in handler_list:
            handler_list.remove(func)
    for timer in TIMERS:
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    _pending_events.clear()
    _last_logged.clear()
    CACHE.reset()
