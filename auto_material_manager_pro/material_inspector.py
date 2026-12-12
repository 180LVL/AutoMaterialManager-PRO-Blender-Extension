# SPDX-License-Identifier: GPL-3.0-or-later
"""Material Inspector: shader node analysis, texture inspection, relinking."""

import os

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy.types import Operator
from bpy_extras.io_utils import ImportHelper

from . import core, utils

INSPECT_SOCKETS = ('base_color', 'metallic', 'roughness', 'normal', 'alpha',
                   'emission_color', 'emission_strength', 'transmission', 'coat_weight')


def describe_source(socket):
    """Human readable description of what drives a socket."""
    node, out = utils.linked_from(socket)
    if node is None:
        return None
    label = node.label or node.name
    if node.bl_idname == 'ShaderNodeTexImage':
        img = node.image
        return f"Image: {img.name if img else '(empty)'}"
    if node.bl_idname == 'ShaderNodeNormalMap':
        src, _ = utils.linked_from(node.inputs.get("Color"))
        if src is not None and src.bl_idname == 'ShaderNodeTexImage' and src.image:
            return f"Normal Map ← {src.image.name}"
        return "Normal Map (no texture)"
    return f"{label} ({out.name})" if out is not None else label


def socket_value_text(socket):
    value = socket.default_value
    if hasattr(value, "__len__"):
        return "(" + ", ".join(f"{v:.2f}" for v in list(value)[:3]) + ")"
    return f"{value:.3f}"


def texture_rows(mat):
    """List of dicts describing every image texture node of the material."""
    rows = []
    if not utils.has_node_tree(mat):
        return rows
    status = core.CACHE.image_status
    for node in utils.iter_tree_nodes(mat.node_tree):
        if node.bl_idname not in {'ShaderNodeTexImage', 'ShaderNodeTexEnvironment'}:
            continue
        img = node.image
        targets = []
        for target, sock_name, via in utils.trace_targets(node):
            via_txt = f" via {via[-1].bl_label}" if via else ""
            targets.append(f"{target.bl_label}: {sock_name}{via_txt}")
        row = {
            "node": node.name,
            "image": img.name if img else "",
            "targets": targets,
            "connected": bool(targets),
        }
        if img is not None:
            miss, _ext = status.get(img.name_full, (utils.image_file_missing(img), False))
            row.update(
                path=utils.image_abspath(img) if img.source in utils.FILE_SOURCES else f"({img.source.title()})",
                resolution=f"{img.size[0]} x {img.size[1]}" if img.has_data else "not loaded",
                colorspace=img.colorspace_settings.name,
                packed=utils.image_is_packed(img),
                missing=miss,
                linked=img.library is not None,
            )
        rows.append(row)
    return rows


def inspect_material(mat):
    """Structured analysis of a material's shader configuration."""
    info = {
        "name": mat.name,
        "type": utils.shader_type(mat),
        "has_nodes": utils.has_node_tree(mat),
        "node_count": 0,
        "link_count": 0,
        "group_count": 0,
        "principled": "Missing",
        "output": "Missing",
        "displacement": False,
        "sockets": [],
    }
    if not info["has_nodes"]:
        return info
    tree = mat.node_tree
    info["node_count"] = len(tree.nodes)
    info["link_count"] = len(tree.links)
    info["group_count"] = sum(1 for n in tree.nodes if n.bl_idname == 'ShaderNodeGroup')
    out = utils.get_output_node(tree)
    if out is not None:
        surf = out.inputs.get('Surface')
        info["output"] = "Connected" if surf is not None and surf.is_linked else "Surface not connected"
        disp = out.inputs.get('Displacement')
        info["displacement"] = bool(disp is not None and disp.is_linked)
    principled, connected = utils.find_principled(mat)
    if principled is not None:
        info["principled"] = "Connected" if connected else "Not connected to output"
        for key in INSPECT_SOCKETS:
            sock = utils.find_socket(principled, key)
            if sock is None:
                continue
            source = describe_source(sock) if sock.is_linked else None
            info["sockets"].append((utils.SOCKET_LABELS[key], source, None if source else socket_value_text(sock)))
    return info


def slot_usage(mat):
    """Number of objects and slots that reference the material."""
    objects = core.CACHE.get(mat).objects
    slots = 0
    for name in objects:
        obj = bpy.data.objects.get(name)
        if obj is not None:
            slots += sum(1 for s in obj.material_slots if s.material == mat)
    return len(objects), slots


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------

class AMM_OT_RelinkImage(Operator, ImportHelper):
    """Choose a new file for this image"""
    bl_idname = "amm.relink_image"
    bl_label = "Relink Image"
    bl_options = {'REGISTER', 'UNDO'}

    image: StringProperty()
    filter_glob: StringProperty(
        default="*.png;*.jpg;*.jpeg;*.tif;*.tiff;*.exr;*.hdr;*.tga;*.bmp;*.webp", options={'HIDDEN'},
    )

    def execute(self, context):
        img = bpy.data.images.get(self.image)
        if img is None:
            self.report({'ERROR'}, "Image not found")
            return {'CANCELLED'}
        if not os.path.isfile(self.filepath):
            self.report({'ERROR'}, "Selected file does not exist")
            return {'CANCELLED'}
        set_image_path(img, self.filepath)
        core.CACHE.invalidate(images=True)
        self.report({'INFO'}, f"'{img.name}' now points to {self.filepath}")
        return {'FINISHED'}


def set_image_path(img, path):
    if bpy.data.filepath:
        try:
            path = bpy.path.relpath(path)
        except ValueError:  # different drive on Windows
            pass
    img.filepath = path
    try:
        img.reload()
    except RuntimeError:
        pass


def missing_images(scope_materials=None):
    if scope_materials is None:
        images = list(bpy.data.images)
    else:
        seen, images = set(), []
        for mat in scope_materials:
            for img in utils.material_images(mat):
                if img.name_full not in seen:
                    seen.add(img.name_full)
                    images.append(img)
    return [img for img in images if img.library is None and utils.image_file_missing(img)]


class AMM_OT_RelinkMissing(Operator):
    """Search a folder (and sub-folders) for missing textures by file name and relink them"""
    bl_idname = "amm.relink_missing"
    bl_label = "Find Missing Textures"
    bl_options = {'REGISTER', 'UNDO'}

    directory: StringProperty(subtype='DIR_PATH')
    active_only: BoolProperty(name="Active Material Only", default=False)

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        root = bpy.path.abspath(self.directory)
        if not os.path.isdir(root):
            self.report({'ERROR'}, "Choose a valid folder")
            return {'CANCELLED'}
        scope = None
        if self.active_only:
            mat = core.get_active_material(context)
            scope = [mat] if mat else []
        targets = missing_images(scope)
        if not targets:
            self.report({'INFO'}, "No missing textures")
            return {'CANCELLED'}
        wanted = {os.path.basename(utils.image_abspath(img)).lower() for img in targets}
        index = {}
        scanned = 0
        for dirpath, _dirs, files in os.walk(root):
            for fn in files:
                key = fn.lower()
                if key in wanted and key not in index:
                    index[key] = os.path.join(dirpath, fn)
            scanned += len(files)
            if len(index) == len(wanted) or scanned > 500000:
                break
        fixed, failed = 0, []
        for img in targets:
            path = index.get(os.path.basename(utils.image_abspath(img)).lower())
            if path:
                set_image_path(img, path)
                fixed += 1
            else:
                failed.append(img.name)
        core.CACHE.invalidate(images=True)
        rt = context.window_manager.amm_runtime
        rt.report.clear()
        rt.report_title = "Relink Missing Textures"
        for img_name in failed:
            item = rt.report.add()
            item.level, item.title, item.message = 'WARNING', img_name, "Not found in the chosen folder"
        self.report({'INFO'} if not failed else {'WARNING'},
                    f"Relinked {fixed} texture(s), {len(failed)} still missing")
        return {'FINISHED'}


class AMM_OT_PackImage(Operator):
    """Pack the image into the .blend file"""
    bl_idname = "amm.pack_image"
    bl_label = "Pack Image"
    bl_options = {'REGISTER', 'UNDO'}

    image: StringProperty()

    def execute(self, context):
        img = bpy.data.images.get(self.image)
        if img is None or img.library is not None:
            self.report({'ERROR'}, "Image not found or linked")
            return {'CANCELLED'}
        ok, msg = pack_image(img)
        core.CACHE.invalidate(images=True)
        self.report({'INFO'} if ok else {'ERROR'}, msg)
        return {'FINISHED'} if ok else {'CANCELLED'}


def pack_image(img):
    if utils.image_is_packed(img):
        return True, f"'{img.name}' is already packed"
    if utils.image_file_missing(img):
        return False, f"'{img.name}': file is missing, cannot pack"
    if img.source not in {'FILE', 'TILED'}:
        return False, f"'{img.name}': only file and UDIM images can be packed"
    try:
        img.pack()
    except RuntimeError as exc:
        return False, f"'{img.name}': {exc}"
    return True, f"Packed '{img.name}'"


class AMM_OT_SelectUsers(Operator):
    """Select all objects in the view layer that use this material"""
    bl_idname = "amm.select_users"
    bl_label = "Select Objects Using Material"
    bl_options = {'REGISTER', 'UNDO'}

    material: StringProperty()

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT'

    def execute(self, context):
        mat = core.material_from_op(context, self.material)
        if mat is None:
            return {'CANCELLED'}
        names = set(core.CACHE.get(mat).objects)
        selected = 0
        for obj in context.view_layer.objects:
            state = obj.name in names
            try:
                obj.select_set(state)
            except RuntimeError:
                continue
            if state:
                selected += 1
                context.view_layer.objects.active = obj
        self.report({'INFO'}, f"Selected {selected} object(s)")
        return {'FINISHED'}


classes = (
    AMM_OT_RelinkImage,
    AMM_OT_RelinkMissing,
    AMM_OT_PackImage,
    AMM_OT_SelectUsers,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
