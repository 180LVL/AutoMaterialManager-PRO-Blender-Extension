# SPDX-License-Identifier: GPL-3.0-or-later
"""Auto Material Manager PRO - material library, creator, inspector, PBR
analyzer, smart assignment, batch tools and cleanup for Blender 4.2+."""

bl_info = {
    "name": "Auto Material Manager PRO",
    "author": "Auto Material Manager Team",
    "version": (2, 3, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Material PRO  |  F5",
    "description": "Material library, creator, PBR analyzer, batch tools and cleanup",
    "category": "Material",
}

if "bpy" in locals():
    import importlib
    for _mod in (utils, properties, core, preferences, material_library, material_presets,  # noqa: F821
                 material_creator, material_tools, material_inspector, pbr_analyzer, assignment, batch_tools, cleanup, ui):
        importlib.reload(_mod)

import bpy

from . import utils
from . import properties
from . import core
from . import preferences
from . import material_library
from . import material_presets
from . import material_creator
from . import material_tools
from . import material_inspector
from . import pbr_analyzer
from . import assignment
from . import batch_tools
from . import cleanup
from . import ui

MODULES = (
    preferences,
    properties,
    core,
    material_library,
    material_creator,
    material_tools,
    material_inspector,
    pbr_analyzer,
    assignment,
    batch_tools,
    cleanup,
    ui,
)


def register():
    for module in MODULES:
        module.register()
    preferences.register_keymaps()


def unregister():
    preferences.unregister_keymaps()
    for module in reversed(MODULES):
        module.unregister()
