# SPDX-License-Identifier: GPL-3.0-or-later
"""Built-in ready-to-use material presets and their procedural node builders.

Every preset is a plain dict:
    label       shown in the UI
    group       PRESET_GROUPS id (UI grouping)
    category    material category id stored on the created material
    values      Principled BSDF socket values (keys of utils.SOCKET_ALIASES)
    procedural  optional builder id (PROCEDURALS) adding nodes to the tree
    params      optional dict passed to the builder
    transparent optional, configures blending for EEVEE
    npr         optional, the builder replaces the Principled BSDF (stylized)
    eevee       optional, uses Shader to RGB (only renders correctly in EEVEE)
    desc        optional tooltip text
    finish      optional surface finish profile (FINISH_PROFILES), None to disable;
                defaults to the group's profile (GROUP_FINISH)

Values follow measured data where it exists: metal colours are linear F0 reflectance
(physicallybased.info / Naty Hoffman's tables), gem and glass IORs are refractometer values.
"""

import bpy

from . import utils

# ---------------------------------------------------------------------------
# Groups
# ---------------------------------------------------------------------------

PRESET_GROUPS = (
    ('METALS', "Metals", 'SHADING_RENDERED'),
    ('PLASTICS', "Plastic & Rubber", 'MATERIAL'),
    ('WOOD', "Wood", 'NODE_MATERIAL'),
    ('STONE', "Stone & Concrete", 'MESH_ICOSPHERE'),
    ('GEMS', "Gemstones", 'PMARKER_ACT'),
    ('GLASS', "Glass & Ice", 'SHADING_TEXTURE'),
    ('LIQUID', "Liquids", 'MOD_FLUIDSIM'),
    ('FABRIC', "Fabric & Leather", 'MATCLOTH'),
    ('ORGANIC', "Organic & Food", 'MOD_PARTICLES'),
    ('CERAMIC', "Ceramic & Paint", 'MESH_UVSPHERE'),
    ('EMISSION', "Light & Sci-Fi", 'LIGHT_SUN'),
    ('STYLIZED', "Stylized / NPR", 'BRUSH_DATA'),
    ('GAMEDEV', "Game Dev & Utility", 'MESH_GRID'),
)
GROUP_IDS = [g[0] for g in PRESET_GROUPS]
GROUP_LABELS = {g[0]: g[1] for g in PRESET_GROUPS}
GROUP_ICONS = {g[0]: g[2] for g in PRESET_GROUPS}

# category -> icon (kept for backwards compatibility with ui/tests)
PRESET_ICONS = {
    'METAL': 'SHADING_RENDERED', 'PLASTIC': 'MATERIAL', 'WOOD': 'NODE_MATERIAL', 'CONCRETE': 'MESH_CUBE',
    'STONE': 'MESH_ICOSPHERE', 'GLASS': 'SHADING_TEXTURE', 'CERAMIC': 'MESH_UVSPHERE', 'FABRIC': 'MATCLOTH',
    'EMISSION': 'LIGHT_SUN', 'LIQUID': 'MOD_FLUIDSIM', 'ORGANIC': 'MOD_PARTICLES', 'GEMSTONE': 'PMARKER_ACT',
    'STYLIZED': 'BRUSH_DATA', 'CUSTOM': 'COLOR',
}

# ---------------------------------------------------------------------------
# Preset definitions
# ---------------------------------------------------------------------------

PRESETS = {}


def _p(key, label, group, category, values=None, **extra):
    PRESETS[key] = dict(label=label, group=group, category=category, values=values or {}, **extra)


def _rgb(r, g, b):
    return (r, g, b, 1.0)


# --- Metals -----------------------------------------------------------------
M = 'METALS'
_p('BRUSHED_METAL', "Brushed Metal", M, 'METAL', dict(base_color=_rgb(0.72, 0.72, 0.74), metallic=1.0,
   roughness=0.32, anisotropic=0.6), procedural='brushed')
_p('CHROME', "Chrome", M, 'METAL', dict(base_color=_rgb(0.549, 0.556, 0.554), metallic=1.0, roughness=0.03))
_p('GOLD', "Gold", M, 'METAL', dict(base_color=_rgb(1.0, 0.766, 0.336), metallic=1.0, roughness=0.15,
   specular_tint=_rgb(0.99, 0.9, 0.7)))
_p('SILVER', "Silver", M, 'METAL', dict(base_color=_rgb(0.962, 0.949, 0.922), metallic=1.0, roughness=0.12))
_p('COPPER', "Copper", M, 'METAL', dict(base_color=_rgb(0.955, 0.637, 0.538), metallic=1.0, roughness=0.2,
   specular_tint=_rgb(0.99, 0.85, 0.75)))
_p('ALUMINUM', "Aluminum", M, 'METAL', dict(base_color=_rgb(0.912, 0.914, 0.920), metallic=1.0, roughness=0.25))
_p('BRASS', "Brass", M, 'METAL', dict(base_color=_rgb(0.910, 0.778, 0.423), metallic=1.0, roughness=0.22,
   specular_tint=_rgb(0.99, 0.93, 0.78)))
_p('BRONZE', "Bronze", M, 'METAL', dict(base_color=_rgb(0.714, 0.428, 0.181), metallic=1.0, roughness=0.3))
_p('IRON', "Iron", M, 'METAL', dict(base_color=_rgb(0.531, 0.512, 0.496), metallic=1.0, roughness=0.45))
_p('STEEL', "Steel", M, 'METAL', dict(base_color=_rgb(0.63, 0.62, 0.6), metallic=1.0, roughness=0.3))
_p('STAINLESS_STEEL', "Stainless Steel", M, 'METAL', dict(base_color=_rgb(0.75, 0.75, 0.76), metallic=1.0,
   roughness=0.22, anisotropic=0.4), procedural='brushed')
_p('TITANIUM', "Titanium", M, 'METAL', dict(base_color=_rgb(0.616, 0.582, 0.544), metallic=1.0, roughness=0.28))
_p('PLATINUM', "Platinum", M, 'METAL', dict(base_color=_rgb(0.679, 0.642, 0.588), metallic=1.0, roughness=0.12))
_p('ROSE_GOLD', "Rose Gold", M, 'METAL', dict(base_color=_rgb(0.98, 0.66, 0.55), metallic=1.0, roughness=0.15))
_p('PEWTER', "Pewter", M, 'METAL', dict(base_color=_rgb(0.55, 0.56, 0.55), metallic=1.0, roughness=0.42))
_p('GUNMETAL', "Gunmetal", M, 'METAL', dict(base_color=_rgb(0.18, 0.19, 0.2), metallic=1.0, roughness=0.35))
_p('RUSTY_IRON', "Rusty Iron", M, 'METAL', dict(base_color=_rgb(0.56, 0.57, 0.58), metallic=1.0, roughness=0.4),
   procedural='rust', params=dict(rust=(0.28, 0.09, 0.03, 1), rust2=(0.5, 0.2, 0.06, 1), amount=0.5))
_p('COPPER_PATINA', "Copper Patina", M, 'METAL', dict(base_color=_rgb(0.955, 0.637, 0.538), metallic=1.0,
   roughness=0.3), procedural='rust', params=dict(rust=(0.16, 0.45, 0.36, 1), rust2=(0.35, 0.65, 0.55, 1),
                                                  amount=0.55))
_p('HAMMERED_COPPER', "Hammered Copper", M, 'METAL', dict(base_color=_rgb(0.955, 0.637, 0.538), metallic=1.0,
   roughness=0.25), procedural='hammered')
_p('GALVANIZED', "Galvanized Steel", M, 'METAL', dict(base_color=_rgb(0.7, 0.72, 0.74), metallic=1.0,
   roughness=0.35), procedural='galvanized')
_p('ANODIZED_BLUE', "Anodized Blue", M, 'METAL', dict(base_color=_rgb(0.1, 0.25, 0.75), metallic=1.0,
   roughness=0.3))
_p('ANODIZED_PURPLE', "Anodized Purple", M, 'METAL', dict(base_color=_rgb(0.45, 0.12, 0.6), metallic=1.0,
   roughness=0.3))
_p('CAR_PAINT_RED', "Car Paint Red", M, 'METAL', dict(base_color=_rgb(0.6, 0.02, 0.02), metallic=0.5,
   roughness=0.35, coat_weight=1.0, coat_roughness=0.02), procedural='flakes')
_p('CAR_PAINT_BLUE', "Car Paint Metallic Blue", M, 'METAL', dict(base_color=_rgb(0.02, 0.1, 0.5), metallic=0.7,
   roughness=0.3, coat_weight=1.0, coat_roughness=0.02), procedural='flakes')
_p('CAR_PAINT_BLACK', "Car Paint Black", M, 'METAL', dict(base_color=_rgb(0.01, 0.01, 0.012), metallic=0.4,
   roughness=0.3, coat_weight=1.0, coat_roughness=0.01), procedural='flakes')
_p('MERCURY', "Liquid Mercury", M, 'METAL', dict(base_color=_rgb(0.781, 0.779, 0.779), metallic=1.0,
   roughness=0.02), finish=None)

# --- Plastic & rubber -------------------------------------------------------
P = 'PLASTICS'
_p('MATTE_PLASTIC', "Matte Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.6, 0.08, 0.06), roughness=0.6, ior=1.46))
_p('GLOSSY_PLASTIC', "Glossy Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.04, 0.22, 0.7), roughness=0.08,
   ior=1.46, coat_weight=0.4, coat_roughness=0.05))
_p('RUBBER', "Rubber", P, 'PLASTIC', dict(base_color=_rgb(0.025, 0.025, 0.025), roughness=0.85, ior=1.52))
_p('SOFT_TOUCH', "Soft-Touch Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.05, 0.05, 0.055), roughness=0.75,
   sheen=0.2))
_p('TOY_PLASTIC', "Toy Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.9, 0.6, 0.0), roughness=0.15,
   coat_weight=0.3))
_p('TRANSLUCENT_PLASTIC', "Translucent Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.6, 0.85, 0.95),
   roughness=0.3, transmission=0.8, ior=1.46), transparent=True)
_p('ACRYLIC', "Clear Acrylic", P, 'PLASTIC', dict(base_color=_rgb(1, 1, 1), roughness=0.02, transmission=1.0,
   ior=1.49), transparent=True)
_p('SILICONE', "Silicone", P, 'PLASTIC', dict(base_color=_rgb(0.85, 0.3, 0.35), roughness=0.45, subsurface=0.4,
   subsurface_scale=0.05))
_p('VINYL', "Vinyl", P, 'PLASTIC', dict(base_color=_rgb(0.01, 0.01, 0.01), roughness=0.12, coat_weight=0.5))
_p('CARBON_FIBER', "Carbon Fiber", P, 'PLASTIC', dict(base_color=_rgb(0.02, 0.02, 0.022), roughness=0.3,
   metallic=0.3, coat_weight=1.0, coat_roughness=0.02), procedural='carbon')
_p('TIRE_RUBBER', "Tire Rubber", P, 'PLASTIC', dict(base_color=_rgb(0.018, 0.018, 0.018), roughness=0.9),
   procedural='speckle', params=dict(c1=(0.012, 0.012, 0.012, 1), c2=(0.04, 0.04, 0.04, 1), scale=180.0,
                                     bump=0.15))

# --- Wood -------------------------------------------------------------------
W = 'WOOD'
_p('WOOD', "Wood", W, 'WOOD', dict(base_color=_rgb(0.35, 0.18, 0.08), roughness=0.5, ior=1.5), procedural='wood')
_p('OAK', "Oak", W, 'WOOD', dict(roughness=0.55), procedural='wood',
   params=dict(dark=(0.25, 0.14, 0.06, 1), light=(0.6, 0.4, 0.2, 1), scale=2.2))
_p('WALNUT', "Walnut", W, 'WOOD', dict(roughness=0.45), procedural='wood',
   params=dict(dark=(0.06, 0.03, 0.015, 1), light=(0.25, 0.13, 0.06, 1), scale=2.8))
_p('PINE', "Pine", W, 'WOOD', dict(roughness=0.6), procedural='wood',
   params=dict(dark=(0.45, 0.25, 0.1, 1), light=(0.85, 0.65, 0.4, 1), scale=1.6))
_p('CHERRY', "Cherry", W, 'WOOD', dict(roughness=0.4), procedural='wood',
   params=dict(dark=(0.2, 0.05, 0.02, 1), light=(0.55, 0.2, 0.09, 1), scale=2.5))
_p('MAHOGANY', "Mahogany", W, 'WOOD', dict(roughness=0.4), procedural='wood',
   params=dict(dark=(0.12, 0.03, 0.015, 1), light=(0.35, 0.1, 0.05, 1), scale=3.0))
_p('EBONY', "Ebony", W, 'WOOD', dict(roughness=0.3, coat_weight=0.3), procedural='wood',
   params=dict(dark=(0.008, 0.006, 0.005, 1), light=(0.05, 0.035, 0.025, 1), scale=3.5))
_p('BIRCH', "Birch", W, 'WOOD', dict(roughness=0.55), procedural='wood',
   params=dict(dark=(0.6, 0.45, 0.28, 1), light=(0.88, 0.76, 0.58, 1), scale=1.8))
_p('VARNISHED_WOOD', "Varnished Wood", W, 'WOOD', dict(roughness=0.3, coat_weight=1.0, coat_roughness=0.05),
   procedural='wood', params=dict(dark=(0.15, 0.06, 0.02, 1), light=(0.5, 0.25, 0.1, 1), scale=2.5))
_p('DRIFTWOOD', "Driftwood", W, 'WOOD', dict(roughness=0.85), procedural='wood',
   params=dict(dark=(0.3, 0.28, 0.25, 1), light=(0.62, 0.6, 0.55, 1), scale=2.0, bump=0.2))
_p('PAINTED_WOOD', "Painted Wood", W, 'WOOD', dict(roughness=0.45), procedural='wood',
   params=dict(dark=(0.82, 0.82, 0.8, 1), light=(0.9, 0.9, 0.88, 1), scale=2.0, bump=0.04))

# --- Stone & concrete ---------------------------------------------------------
S = 'STONE'
_p('CONCRETE', "Concrete", S, 'CONCRETE', dict(base_color=_rgb(0.45, 0.45, 0.43), roughness=0.9),
   procedural='concrete')
_p('POLISHED_CONCRETE', "Polished Concrete", S, 'CONCRETE', dict(roughness=0.25), procedural='concrete',
   params=dict(c1=(0.35, 0.35, 0.34, 1), c2=(0.6, 0.6, 0.58, 1), bump=0.05))
_p('PLASTER', "Plaster", S, 'CONCRETE', dict(roughness=0.85), procedural='concrete',
   params=dict(c1=(0.82, 0.8, 0.76, 1), c2=(0.9, 0.88, 0.84, 1), bump=0.1, scale=8.0))
_p('ASPHALT', "Asphalt", S, 'CONCRETE', dict(roughness=0.9), procedural='speckle',
   params=dict(c1=(0.03, 0.03, 0.03, 1), c2=(0.18, 0.18, 0.17, 1), scale=120.0, bump=0.4))
_p('MARBLE', "Marble", S, 'STONE', dict(base_color=_rgb(0.9, 0.9, 0.88), roughness=0.12, coat_weight=0.3,
   coat_roughness=0.05), procedural='marble')
_p('BLACK_MARBLE', "Black Marble", S, 'STONE', dict(roughness=0.08, coat_weight=0.4, coat_roughness=0.03),
   procedural='marble', params=dict(vein=(0.75, 0.6, 0.3, 1), base=(0.015, 0.015, 0.015, 1)))
_p('GREEN_MARBLE', "Green Marble", S, 'STONE', dict(roughness=0.1, coat_weight=0.3), procedural='marble',
   params=dict(vein=(0.8, 0.85, 0.8, 1), base=(0.02, 0.12, 0.06, 1)))
_p('GRANITE', "Granite", S, 'STONE', dict(roughness=0.35), procedural='speckle',
   params=dict(c1=(0.15, 0.14, 0.14, 1), c2=(0.75, 0.72, 0.7, 1), scale=60.0, bump=0.05))
_p('BLACK_GRANITE', "Black Granite", S, 'STONE', dict(roughness=0.15, coat_weight=0.3), procedural='speckle',
   params=dict(c1=(0.01, 0.01, 0.01, 1), c2=(0.3, 0.3, 0.3, 1), scale=70.0, bump=0.02))
_p('SLATE', "Slate", S, 'STONE', dict(roughness=0.7), procedural='concrete',
   params=dict(c1=(0.06, 0.07, 0.08, 1), c2=(0.18, 0.2, 0.22, 1), bump=0.35, scale=6.0))
_p('SANDSTONE', "Sandstone", S, 'STONE', dict(roughness=0.9), procedural='concrete',
   params=dict(c1=(0.55, 0.38, 0.22, 1), c2=(0.8, 0.62, 0.42, 1), bump=0.3, scale=18.0))
_p('BASALT', "Basalt", S, 'STONE', dict(roughness=0.8), procedural='speckle',
   params=dict(c1=(0.03, 0.03, 0.035, 1), c2=(0.12, 0.12, 0.13, 1), scale=45.0, bump=0.3))
_p('BRICK', "Brick", S, 'STONE', dict(roughness=0.85), procedural='brick')
_p('TERRAZZO', "Terrazzo", S, 'STONE', dict(roughness=0.2, coat_weight=0.3), procedural='terrazzo')

# --- Gemstones --------------------------------------------------------------
G = 'GEMS'


def _gem(key, label, color, ior, roughness=0.0, desc=""):
    _p(key, label, G, 'GEMSTONE', dict(base_color=color, roughness=roughness, ior=ior, transmission=1.0),
       transparent=True, desc=(desc or f"{label} gemstone") + f" (IOR {ior}). Refraction looks best in Cycles.")


_gem('DIAMOND', "Diamond", _rgb(1, 1, 1), 2.417)
_gem('RUBY', "Ruby", _rgb(0.85, 0.02, 0.08), 1.77)
_gem('SAPPHIRE', "Sapphire", _rgb(0.05, 0.15, 0.85), 1.77)
_gem('EMERALD', "Emerald", _rgb(0.02, 0.7, 0.25), 1.57)
_gem('AMETHYST', "Amethyst", _rgb(0.55, 0.15, 0.85), 1.544)
_gem('TOPAZ', "Topaz", _rgb(1.0, 0.55, 0.12), 1.62)
_gem('CITRINE', "Citrine", _rgb(1.0, 0.78, 0.15), 1.544)
_gem('AQUAMARINE', "Aquamarine", _rgb(0.45, 0.85, 0.95), 1.577)
_gem('PERIDOT', "Peridot", _rgb(0.55, 0.85, 0.1), 1.65)
_gem('GARNET', "Garnet", _rgb(0.45, 0.02, 0.04), 1.79)
_gem('TANZANITE', "Tanzanite", _rgb(0.3, 0.2, 0.85), 1.69)
_gem('PINK_TOURMALINE', "Pink Tourmaline", _rgb(0.95, 0.35, 0.6), 1.62)
_gem('ROSE_QUARTZ', "Rose Quartz", _rgb(0.97, 0.72, 0.78), 1.544, roughness=0.08)
_gem('CLEAR_QUARTZ', "Clear Quartz", _rgb(1, 1, 1), 1.544)
_gem('ALEXANDRITE', "Alexandrite", _rgb(0.25, 0.55, 0.45), 1.75)
_p('JADE', "Jade", G, 'GEMSTONE', dict(base_color=_rgb(0.15, 0.55, 0.3), roughness=0.2, subsurface=0.8,
   subsurface_scale=0.2, coat_weight=0.5, ior=1.66), procedural='veins',
   params=dict(c1=(0.08, 0.4, 0.2, 1), c2=(0.3, 0.7, 0.45, 1), scale=3.0))
_p('TURQUOISE', "Turquoise", G, 'GEMSTONE', dict(roughness=0.35), procedural='veins',
   params=dict(c1=(0.1, 0.6, 0.6, 1), c2=(0.25, 0.78, 0.72, 1), line=(0.12, 0.09, 0.06, 1), scale=4.0))
_p('LAPIS_LAZULI', "Lapis Lazuli", G, 'GEMSTONE', dict(roughness=0.25, coat_weight=0.3), procedural='lapis')
_p('MALACHITE', "Malachite", G, 'GEMSTONE', dict(roughness=0.2, coat_weight=0.4), procedural='malachite')
_p('ONYX', "Onyx", G, 'GEMSTONE', dict(base_color=_rgb(0.01, 0.01, 0.01), roughness=0.05, coat_weight=1.0,
   coat_roughness=0.02))
_p('OBSIDIAN', "Obsidian", G, 'GEMSTONE', dict(base_color=_rgb(0.015, 0.012, 0.02), roughness=0.03, ior=1.49,
   coat_weight=0.5))
_p('AMBER', "Amber", G, 'GEMSTONE', dict(base_color=_rgb(1.0, 0.5, 0.05), roughness=0.05, transmission=0.9,
   subsurface=0.3, ior=1.54), transparent=True)
_p('OPAL', "Opal", G, 'GEMSTONE', dict(base_color=_rgb(0.9, 0.92, 0.95), roughness=0.1, subsurface=0.6,
   coat_weight=1.0, thin_film_thickness=450.0, thin_film_ior=1.45), procedural='opal')
_p('MOONSTONE', "Moonstone", G, 'GEMSTONE', dict(base_color=_rgb(0.85, 0.88, 0.95), roughness=0.08,
   subsurface=0.8, transmission=0.3, thin_film_thickness=300.0, thin_film_ior=1.5, coat_weight=1.0))
_p('PEARL', "Pearl", G, 'GEMSTONE', dict(base_color=_rgb(0.95, 0.93, 0.9), roughness=0.15, coat_weight=1.0,
   sheen=0.4, subsurface=0.2, thin_film_thickness=380.0, thin_film_ior=1.6))

# --- Glass & ice ------------------------------------------------------------
GL = 'GLASS'
_p('GLASS', "Glass", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.0, ior=1.45, transmission=1.0),
   transparent=True)
_p('FROSTED_GLASS', "Frosted Glass", GL, 'GLASS', dict(base_color=(0.95, 0.97, 1, 1), roughness=0.35, ior=1.45,
   transmission=1.0), transparent=True)
_p('TINTED_GLASS', "Tinted Glass", GL, 'GLASS', dict(base_color=_rgb(0.25, 0.27, 0.28), roughness=0.0, ior=1.5,
   transmission=1.0), transparent=True)
_p('BOTTLE_GLASS', "Green Bottle Glass", GL, 'GLASS', dict(base_color=_rgb(0.15, 0.5, 0.15), roughness=0.02,
   ior=1.52, transmission=1.0), transparent=True)
_p('BLUE_GLASS', "Blue Glass", GL, 'GLASS', dict(base_color=_rgb(0.2, 0.45, 0.95), roughness=0.0, ior=1.5,
   transmission=1.0), transparent=True)
_p('AMBER_GLASS', "Amber Glass", GL, 'GLASS', dict(base_color=_rgb(0.8, 0.4, 0.05), roughness=0.0, ior=1.5,
   transmission=1.0), transparent=True)
_p('CRYSTAL', "Lead Crystal", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.0, ior=1.7,
   transmission=1.0), transparent=True)
_p('STAINED_GLASS', "Stained Glass", GL, 'GLASS', dict(roughness=0.05, ior=1.5, transmission=1.0),
   procedural='stained', transparent=True)
_p('MIRROR', "Mirror", GL, 'GLASS', dict(base_color=_rgb(0.98, 0.98, 0.98), metallic=1.0, roughness=0.0))
_p('ICE', "Ice", GL, 'GLASS', dict(base_color=_rgb(0.85, 0.95, 1.0), roughness=0.08, ior=1.31, transmission=1.0),
   procedural='ice', transparent=True)

# --- Liquids ----------------------------------------------------------------
L = 'LIQUID'
_p('WATER', "Water", L, 'LIQUID', dict(base_color=_rgb(0.8, 0.92, 1.0), roughness=0.02, ior=1.333,
   transmission=1.0), procedural='water', transparent=True)
_p('OCEAN_WATER', "Ocean Water", L, 'LIQUID', dict(base_color=_rgb(0.1, 0.45, 0.5), roughness=0.03, ior=1.333,
   transmission=1.0), procedural='water', params=dict(scale=1.5, bump=0.35), transparent=True)
_p('MILK', "Milk", L, 'LIQUID', dict(base_color=_rgb(0.95, 0.94, 0.9), roughness=0.15, subsurface=1.0,
   subsurface_scale=0.3))
_p('HONEY', "Honey", L, 'LIQUID', dict(base_color=_rgb(1.0, 0.55, 0.05), roughness=0.05, ior=1.5,
   transmission=1.0, subsurface=0.2), transparent=True)
_p('COFFEE', "Coffee", L, 'LIQUID', dict(base_color=_rgb(0.12, 0.05, 0.02), roughness=0.05, ior=1.34,
   transmission=0.8), transparent=True)
_p('RED_WINE', "Red Wine", L, 'LIQUID', dict(base_color=_rgb(0.45, 0.01, 0.05), roughness=0.02, ior=1.35,
   transmission=1.0), transparent=True)
_p('ORANGE_JUICE', "Orange Juice", L, 'LIQUID', dict(base_color=_rgb(1.0, 0.45, 0.02), roughness=0.1,
   subsurface=0.8, transmission=0.3, ior=1.35), transparent=True)
_p('OIL', "Oil", L, 'LIQUID', dict(base_color=_rgb(0.55, 0.4, 0.05), roughness=0.02, ior=1.47, transmission=1.0),
   transparent=True)
_p('SLIME', "Slime", L, 'LIQUID', dict(base_color=_rgb(0.3, 0.9, 0.1), roughness=0.08, subsurface=0.6,
   transmission=0.6, ior=1.4), procedural='water', params=dict(scale=3.0, bump=0.15), transparent=True)
_p('JELLY', "Jelly", L, 'LIQUID', dict(base_color=_rgb(0.9, 0.1, 0.25), roughness=0.05, subsurface=0.5,
   transmission=0.8, ior=1.4), transparent=True)

# --- Fabric & leather -------------------------------------------------------
F = 'FABRIC'
_p('FABRIC', "Fabric", F, 'FABRIC', dict(base_color=_rgb(0.18, 0.24, 0.42), roughness=0.92, sheen=0.6),
   procedural='fabric')
_p('COTTON', "Cotton", F, 'FABRIC', dict(base_color=_rgb(0.85, 0.85, 0.82), roughness=0.95, sheen=0.5),
   procedural='fabric')
_p('LINEN', "Linen", F, 'FABRIC', dict(base_color=_rgb(0.72, 0.66, 0.55), roughness=0.9, sheen=0.4),
   procedural='fabric', params=dict(scale=80.0))
_p('DENIM', "Denim", F, 'FABRIC', dict(base_color=_rgb(0.08, 0.14, 0.32), roughness=0.9, sheen=0.3),
   procedural='fabric', params=dict(scale=150.0))
_p('WOOL', "Wool", F, 'FABRIC', dict(base_color=_rgb(0.6, 0.12, 0.1), roughness=1.0, sheen=1.0),
   procedural='fabric', params=dict(scale=60.0, bump=0.4))
_p('VELVET', "Velvet", F, 'FABRIC', dict(base_color=_rgb(0.35, 0.02, 0.08), roughness=0.9, sheen=1.0))
_p('SILK', "Silk", F, 'FABRIC', dict(base_color=_rgb(0.75, 0.55, 0.2), roughness=0.3, sheen=0.8, anisotropic=0.6))
_p('SATIN', "Satin", F, 'FABRIC', dict(base_color=_rgb(0.05, 0.05, 0.2), roughness=0.25, sheen=0.7,
   anisotropic=0.5))
_p('LEATHER', "Leather", F, 'FABRIC', dict(base_color=_rgb(0.22, 0.1, 0.05), roughness=0.55, coat_weight=0.15),
   procedural='leather')
_p('BLACK_LEATHER', "Black Leather", F, 'FABRIC', dict(base_color=_rgb(0.015, 0.015, 0.015), roughness=0.45,
   coat_weight=0.2), procedural='leather')
_p('SUEDE', "Suede", F, 'FABRIC', dict(base_color=_rgb(0.4, 0.25, 0.14), roughness=0.95, sheen=0.8),
   procedural='leather')
_p('PATENT_LEATHER', "Patent Leather", F, 'FABRIC', dict(base_color=_rgb(0.3, 0.01, 0.02), roughness=0.05,
   coat_weight=1.0, coat_roughness=0.01))

# --- Organic & food ---------------------------------------------------------
O = 'ORGANIC'
_p('SKIN_LIGHT', "Skin (Light)", O, 'ORGANIC', dict(base_color=_rgb(0.85, 0.62, 0.52), roughness=0.45,
   subsurface=1.0, subsurface_scale=0.05), procedural='skin')
_p('SKIN_TAN', "Skin (Tan)", O, 'ORGANIC', dict(base_color=_rgb(0.62, 0.4, 0.27), roughness=0.45,
   subsurface=1.0, subsurface_scale=0.05), procedural='skin')
_p('SKIN_DARK', "Skin (Dark)", O, 'ORGANIC', dict(base_color=_rgb(0.27, 0.15, 0.09), roughness=0.4,
   subsurface=1.0, subsurface_scale=0.04), procedural='skin')
_p('WAX', "Candle Wax", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.9, 0.78), roughness=0.35, subsurface=1.0,
   subsurface_scale=0.2))
_p('SOAP', "Soap", O, 'ORGANIC', dict(base_color=_rgb(0.75, 0.9, 0.85), roughness=0.25, subsurface=0.8,
   subsurface_scale=0.1))
_p('CHOCOLATE', "Chocolate", O, 'ORGANIC', dict(base_color=_rgb(0.08, 0.035, 0.015), roughness=0.3,
   subsurface=0.2, coat_weight=0.2))
_p('BREAD', "Bread Crust", O, 'ORGANIC', dict(roughness=0.8, subsurface=0.3), procedural='concrete',
   params=dict(c1=(0.4, 0.17, 0.04, 1), c2=(0.75, 0.45, 0.15, 1), bump=0.3, scale=10.0))
_p('SNOW', "Snow", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.97, 1.0), roughness=0.6, subsurface=1.0,
   subsurface_scale=0.3), procedural='water', params=dict(scale=8.0, bump=0.3))
_p('SAND', "Sand", O, 'ORGANIC', dict(roughness=0.95), procedural='speckle',
   params=dict(c1=(0.55, 0.42, 0.25, 1), c2=(0.8, 0.68, 0.48, 1), scale=250.0, bump=0.25))
_p('MUD', "Wet Mud", O, 'ORGANIC', dict(roughness=0.25), procedural='concrete',
   params=dict(c1=(0.06, 0.04, 0.02, 1), c2=(0.16, 0.1, 0.05, 1), bump=0.4, scale=5.0))
_p('SOIL', "Soil", O, 'ORGANIC', dict(roughness=0.95), procedural='speckle',
   params=dict(c1=(0.08, 0.05, 0.03, 1), c2=(0.22, 0.14, 0.08, 1), scale=90.0, bump=0.5))
_p('BONE', "Bone", O, 'ORGANIC', dict(base_color=_rgb(0.85, 0.8, 0.68), roughness=0.55, subsurface=0.3,
   subsurface_scale=0.05))
_p('PAPER', "Paper", O, 'ORGANIC', dict(base_color=_rgb(0.92, 0.91, 0.88), roughness=0.9, subsurface=0.15,
   subsurface_scale=0.02))
_p('CARDBOARD', "Cardboard", O, 'ORGANIC', dict(roughness=0.9), procedural='concrete',
   params=dict(c1=(0.4, 0.27, 0.14, 1), c2=(0.55, 0.38, 0.2, 1), bump=0.05, scale=40.0))
_p('LEAF', "Leaf", O, 'ORGANIC', dict(base_color=_rgb(0.08, 0.35, 0.05), roughness=0.45, subsurface=0.3,
   subsurface_scale=0.02))
_p('MOSS', "Moss", O, 'ORGANIC', dict(roughness=1.0, sheen=0.5), procedural='speckle',
   params=dict(c1=(0.04, 0.12, 0.02, 1), c2=(0.2, 0.35, 0.05, 1), scale=40.0, bump=0.5))

# --- Ceramic & paint --------------------------------------------------------
C = 'CERAMIC'
_p('CERAMIC', "Ceramic", C, 'CERAMIC', dict(base_color=_rgb(0.9, 0.9, 0.88), roughness=0.3, coat_weight=1.0,
   coat_roughness=0.04, ior=1.5))
_p('PORCELAIN', "Porcelain", C, 'CERAMIC', dict(base_color=_rgb(0.95, 0.95, 0.94), roughness=0.15,
   subsurface=0.2, subsurface_scale=0.05, coat_weight=1.0, coat_roughness=0.02))
_p('TERRACOTTA', "Terracotta", C, 'CERAMIC', dict(roughness=0.85), procedural='concrete',
   params=dict(c1=(0.5, 0.18, 0.08, 1), c2=(0.68, 0.3, 0.15, 1), bump=0.1, scale=15.0))
_p('GLAZED_TILE', "Glazed Tile", C, 'CERAMIC', dict(base_color=_rgb(0.15, 0.45, 0.6), roughness=0.1,
   coat_weight=1.0, coat_roughness=0.02))
_p('ENAMEL', "Enamel", C, 'CERAMIC', dict(base_color=_rgb(0.75, 0.05, 0.05), roughness=0.15, coat_weight=1.0,
   coat_roughness=0.03))
_p('MATTE_PAINT', "Matte Paint", C, 'CERAMIC', dict(base_color=_rgb(0.7, 0.7, 0.68), roughness=0.85))
_p('SATIN_PAINT', "Satin Paint", C, 'CERAMIC', dict(base_color=_rgb(0.2, 0.35, 0.3), roughness=0.4))
_p('GLOSSY_PAINT', "Glossy Paint", C, 'CERAMIC', dict(base_color=_rgb(0.85, 0.5, 0.05), roughness=0.08,
   coat_weight=0.6))
_p('CHALKBOARD', "Chalkboard", C, 'CERAMIC', dict(roughness=0.95), procedural='concrete',
   params=dict(c1=(0.03, 0.06, 0.04, 1), c2=(0.07, 0.1, 0.08, 1), bump=0.02, scale=20.0))

# --- Light & sci-fi ---------------------------------------------------------
E = 'EMISSION'
_p('EMISSION', "Emission", E, 'EMISSION', dict(base_color=_rgb(0, 0, 0), emission_color=_rgb(1.0, 0.55, 0.2),
   emission_strength=10.0))


def _neon(key, label, color, strength=15.0):
    _p(key, label, E, 'EMISSION', dict(base_color=_rgb(0, 0, 0), emission_color=color, emission_strength=strength))


_neon('NEON_PINK', "Neon Pink", _rgb(1.0, 0.1, 0.6))
_neon('NEON_BLUE', "Neon Blue", _rgb(0.1, 0.4, 1.0))
_neon('NEON_GREEN', "Neon Green", _rgb(0.2, 1.0, 0.2))
_neon('NEON_RED', "Neon Red", _rgb(1.0, 0.05, 0.03))
_neon('WARM_LED', "Warm LED", _rgb(1.0, 0.75, 0.45), 8.0)
_neon('COOL_LED', "Cool LED", _rgb(0.85, 0.92, 1.0), 8.0)
_p('SCREEN_GLOW', "Screen Glow", E, 'EMISSION', dict(base_color=_rgb(0.02, 0.02, 0.02), roughness=0.05,
   emission_color=_rgb(0.4, 0.6, 1.0), emission_strength=2.0))
_p('LAVA', "Lava", E, 'EMISSION', dict(roughness=0.8), procedural='lava')
_p('PLASMA', "Plasma", E, 'EMISSION', dict(base_color=_rgb(0, 0, 0)), procedural='plasma')
_p('HOLOGRAM', "Hologram", E, 'EMISSION', dict(base_color=_rgb(0.1, 0.8, 1.0)), procedural='hologram', npr=True,
   transparent=True, desc="See-through sci-fi hologram with fresnel edges and scan lines")
_p('FORCE_FIELD', "Force Field", E, 'EMISSION', dict(base_color=_rgb(0.3, 0.6, 1.0)), procedural='forcefield',
   npr=True, transparent=True, desc="Transparent energy shield that glows at the edges")
_p('SCIFI_PANEL', "Sci-Fi Panel", E, 'EMISSION', dict(base_color=_rgb(0.12, 0.13, 0.15), metallic=0.8,
   roughness=0.35), procedural='scifi')
_p('XRAY', "X-Ray Ghost", E, 'EMISSION', dict(base_color=_rgb(0.6, 0.85, 1.0)), procedural='xray', npr=True,
   transparent=True, desc="Fresnel based X-ray look, transparent in the middle")

# --- Stylized / NPR ---------------------------------------------------------
N = 'STYLIZED'
TOON_DESC = "Cel shading through Shader to RGB: renders in EEVEE (Cycles does not support Shader to RGB)"


def _toon(key, label, base, **params):
    _p(key, label, N, 'STYLIZED', dict(base_color=base), procedural='toon', params=params, npr=True, eevee=True,
       desc=params.pop("desc", TOON_DESC))


_toon('CARTOON', "Cartoon (2-Tone)", _rgb(0.9, 0.3, 0.15), bands=2, shadow=(0.45, 0.4, 0.5, 1))
_toon('CARTOON_3TONE', "Cartoon (3-Tone)", _rgb(0.2, 0.55, 0.9), bands=3, shadow=(0.35, 0.33, 0.45, 1))
_toon('CARTOON_GLOSSY', "Cartoon Glossy", _rgb(0.95, 0.75, 0.1), bands=2, shadow=(0.5, 0.42, 0.45, 1),
      spec=0.8)
_toon('PASTEL_TOON', "Pastel Toon", _rgb(0.95, 0.75, 0.85), bands=2, shadow=(0.75, 0.72, 0.85, 1), rim=0.3)
_toon('SOFT_TOON', "Soft Toon", _rgb(0.55, 0.8, 0.6), bands=0, shadow=(0.45, 0.45, 0.55, 1))
_toon('ANIME_CEL', "Anime Cel", _rgb(0.95, 0.95, 0.97), bands=2, shadow=(0.62, 0.6, 0.78, 1), rim=0.6, spec=0.5,
      threshold=0.45)
_toon('ANIME_SKIN', "Anime Skin", _rgb(1.0, 0.86, 0.78), bands=2, shadow=(0.93, 0.68, 0.65, 1), rim=0.25,
      threshold=0.35, softness=0.04)
_toon('ANIME_HAIR', "Anime Hair", _rgb(0.25, 0.12, 0.08), bands=2, shadow=(0.55, 0.45, 0.6, 1), spec=1.0,
      spec_size=0.75, rim=0.4)
_toon('ANIME_EYES', "Anime Eyes", _rgb(0.2, 0.45, 0.95), bands=2, shadow=(0.55, 0.55, 0.75, 1), spec=1.0,
      spec_size=0.85)
_toon('ANIME_CLOTH', "Anime Cloth", _rgb(0.12, 0.15, 0.4), bands=2, shadow=(0.55, 0.5, 0.7, 1), rim=0.35)
_toon('ANIME_METAL', "Anime Metal", _rgb(0.75, 0.78, 0.82), bands=3, shadow=(0.35, 0.38, 0.5, 1), spec=1.0,
      spec_size=0.6, rim=0.5)
_p('NOIR', "Film Noir", N, 'STYLIZED', dict(base_color=_rgb(1, 1, 1)), procedural='noir', npr=True, eevee=True,
   params=dict(threshold=0.4, grain=0.06), desc="High contrast black & white. " + TOON_DESC)
_p('NOIR_SOFT', "Noir (Soft Gray)", N, 'STYLIZED', dict(base_color=_rgb(1, 1, 1)), procedural='noir', npr=True,
   eevee=True, params=dict(threshold=0.4, levels=3, grain=0.05), desc="Three gray levels. " + TOON_DESC)
_p('NOIR_GLOSSY', "Noir Glossy", N, 'STYLIZED', dict(base_color=_rgb(1, 1, 1)), procedural='noir', npr=True,
   eevee=True, params=dict(threshold=0.35, spec=1.0, grain=0.04), desc="Noir with a hard specular highlight. "
   + TOON_DESC)
_p('NOIR_RED', "Noir Red Accent", N, 'STYLIZED', dict(base_color=_rgb(0.9, 0.02, 0.02)), procedural='noir',
   npr=True, eevee=True, params=dict(threshold=0.4, tint=True, grain=0.04),
   desc="Black & white shading with a single colour accent. " + TOON_DESC)
_p('COMIC_HALFTONE', "Comic Halftone", N, 'STYLIZED', dict(base_color=_rgb(0.95, 0.8, 0.2)), procedural='halftone',
   npr=True, eevee=True, desc="Comic-book halftone dots in the shadows. " + TOON_DESC)
_p('SKETCH_HATCHING', "Sketch Hatching", N, 'STYLIZED', dict(base_color=_rgb(0.95, 0.93, 0.88)),
   procedural='hatching', npr=True, eevee=True, desc="Pencil hatching lines in the shadows. " + TOON_DESC)
_p('TOON_OUTLINE', "Toon Outline (Inverted Hull)", N, 'STYLIZED', dict(base_color=_rgb(0.02, 0.02, 0.02)),
   procedural='outline', npr=True, transparent=True,
   desc="Use as 2nd material with a Solidify modifier (Flip normals, material offset 1) for outlines")
_p('FLAT_COLOR', "Flat Color (Unlit)", N, 'STYLIZED', dict(base_color=_rgb(0.2, 0.6, 0.9)), procedural='flat',
   npr=True, desc="Unlit flat colour, ignores lights")
_p('WIREFRAME', "Wireframe", N, 'STYLIZED', dict(base_color=_rgb(0.05, 0.05, 0.06)), procedural='wireframe',
   npr=True, params=dict(line=(0.1, 0.9, 1.0, 1)), desc="Glowing wireframe lines over a dark surface")
_p('CLAY', "Clay", N, 'STYLIZED', dict(base_color=_rgb(0.72, 0.5, 0.38), roughness=0.85, subsurface=0.1,
   subsurface_scale=0.05), procedural='clay')
_p('SCULPT_CLAY', "Sculpt Clay (Gray)", N, 'STYLIZED', dict(base_color=_rgb(0.5, 0.5, 0.5), roughness=0.7,
   subsurface=0.05), procedural='clay', params=dict(bump=0.02))
_p('WHITE_CLAY', "White Clay", N, 'STYLIZED', dict(base_color=_rgb(0.88, 0.86, 0.82), roughness=0.8,
   subsurface=0.1), procedural='clay')
_p('TERRACOTTA_CLAY', "Terracotta Clay", N, 'STYLIZED', dict(base_color=_rgb(0.62, 0.25, 0.12), roughness=0.9,
   subsurface=0.08), procedural='clay')
_p('PLASTICINE', "Plasticine", N, 'STYLIZED', dict(base_color=_rgb(0.95, 0.35, 0.1), roughness=0.45,
   subsurface=0.2, subsurface_scale=0.05), procedural='clay', params=dict(bump=0.08))
_p('POLYMER_CLAY', "Polymer Clay", N, 'STYLIZED', dict(base_color=_rgb(0.3, 0.7, 0.85), roughness=0.55,
   subsurface=0.15), procedural='clay', params=dict(bump=0.04))


# ===========================================================================
# Extended professional library
# ===========================================================================

# --- Metals (measured F0, edge tint, wear) ---------------------------------
_p('NICKEL', "Nickel", M, 'METAL', dict(base_color=_rgb(0.649, 0.610, 0.541), metallic=1.0, roughness=0.18))
_p('ZINC', "Zinc", M, 'METAL', dict(base_color=_rgb(0.664, 0.824, 0.850), metallic=1.0, roughness=0.3))
_p('COBALT', "Cobalt", M, 'METAL', dict(base_color=_rgb(0.662, 0.655, 0.634), metallic=1.0, roughness=0.2))
_p('TUNGSTEN', "Tungsten", M, 'METAL', dict(base_color=_rgb(0.504, 0.498, 0.478), metallic=1.0, roughness=0.25))
_p('LEAD', "Lead", M, 'METAL', dict(base_color=_rgb(0.632, 0.626, 0.641), metallic=1.0, roughness=0.5))
_p('WHITE_GOLD', "White Gold", M, 'METAL', dict(base_color=_rgb(0.83, 0.81, 0.76), metallic=1.0, roughness=0.1))
_p('BRUSHED_GOLD', "Brushed Gold", M, 'METAL', dict(base_color=_rgb(1.0, 0.766, 0.336), metallic=1.0,
   roughness=0.3, anisotropic=0.6, specular_tint=_rgb(0.99, 0.9, 0.7)), procedural='brushed')
_p('BRUSHED_COPPER', "Brushed Copper", M, 'METAL', dict(base_color=_rgb(0.955, 0.637, 0.538), metallic=1.0,
   roughness=0.3, anisotropic=0.6), procedural='brushed')
_p('BRUSHED_ALUMINUM', "Brushed Aluminum", M, 'METAL', dict(base_color=_rgb(0.912, 0.914, 0.920), metallic=1.0,
   roughness=0.35, anisotropic=0.7), procedural='brushed')
_p('CAST_IRON', "Cast Iron", M, 'METAL', dict(metallic=1.0, roughness=0.6), procedural='speckle',
   params=dict(c1=(0.22, 0.21, 0.2, 1), c2=(0.42, 0.41, 0.4, 1), scale=90.0, bump=0.25))
_p('SCRATCHED_STEEL', "Scratched Steel", M, 'METAL', dict(base_color=_rgb(0.63, 0.62, 0.6), metallic=1.0,
   roughness=0.22), procedural='scratches', desc="Steel with fine random scratches that catch the light")
_p('SCRATCHED_CHROME', "Scratched Chrome", M, 'METAL', dict(base_color=_rgb(0.549, 0.556, 0.554), metallic=1.0,
   roughness=0.05), procedural='scratches', params=dict(amount=0.35))
_p('SCRATCHED_ALUMINUM', "Scratched Aluminum", M, 'METAL', dict(base_color=_rgb(0.912, 0.914, 0.920),
   metallic=1.0, roughness=0.28), procedural='scratches', params=dict(amount=0.6))
_p('DAMASCUS_STEEL', "Damascus Steel", M, 'METAL', dict(base_color=_rgb(0.63, 0.62, 0.6), metallic=1.0,
   roughness=0.25), procedural='damascus', desc="Folded pattern-welded steel with contrasting layers")
_p('BLUED_STEEL', "Blued Steel", M, 'METAL', dict(base_color=_rgb(0.1, 0.14, 0.3), metallic=1.0,
   roughness=0.2, specular_tint=_rgb(0.6, 0.75, 1.0)), desc="Gun-blued steel: deep blue oxide finish")
_p('HEAT_TINT_TITANIUM', "Heat-Tinted Titanium", M, 'METAL', dict(base_color=_rgb(0.616, 0.582, 0.544),
   metallic=1.0, roughness=0.15), procedural='iridescent',
   params=dict(scale=0.8, swirl=1.0, film=False, tint=1.0,
               colors=[(0.0, (0.85, 0.72, 0.4, 1)), (0.3, (0.75, 0.42, 0.2, 1)), (0.5, (0.45, 0.15, 0.5, 1)),
                       (0.7, (0.15, 0.3, 0.8, 1)), (1.0, (0.45, 0.65, 0.85, 1))]),
   desc="Straw, bronze, purple and blue oxide colours of heated titanium")
_p('CORRUGATED_METAL', "Corrugated Metal", M, 'METAL', dict(base_color=_rgb(0.7, 0.72, 0.74), metallic=1.0,
   roughness=0.35), procedural='ridges', params=dict(axis='X', scale=12.0, depth=0.04, profile='SIN'))
_p('TARNISHED_SILVER', "Tarnished Silver", M, 'METAL', dict(base_color=_rgb(0.962, 0.949, 0.922), metallic=1.0,
   roughness=0.2), procedural='rust', params=dict(rust=(0.05, 0.045, 0.04, 1), rust2=(0.16, 0.13, 0.1, 1),
                                                  amount=0.45))
_p('TARNISHED_BRASS', "Tarnished Brass", M, 'METAL', dict(base_color=_rgb(0.910, 0.778, 0.423), metallic=1.0,
   roughness=0.3), procedural='rust', params=dict(rust=(0.12, 0.09, 0.04, 1), rust2=(0.25, 0.19, 0.08, 1),
                                                  amount=0.5))
_p('VERDIGRIS_BRONZE', "Verdigris Bronze", M, 'METAL', dict(base_color=_rgb(0.714, 0.428, 0.181), metallic=1.0,
   roughness=0.35), procedural='rust', params=dict(rust=(0.1, 0.4, 0.33, 1), rust2=(0.3, 0.62, 0.5, 1),
                                                   amount=0.8))
_p('HEAVY_RUST', "Heavy Rust", M, 'METAL', dict(base_color=_rgb(0.531, 0.512, 0.496), metallic=1.0,
   roughness=0.5), procedural='rust', params=dict(rust=(0.16, 0.05, 0.02, 1), rust2=(0.42, 0.15, 0.04, 1),
                                                  amount=0.95))
_p('ANODIZED_RED', "Anodized Red", M, 'METAL', dict(base_color=_rgb(0.7, 0.05, 0.05), metallic=1.0,
   roughness=0.3))
_p('ANODIZED_BLACK', "Anodized Black", M, 'METAL', dict(base_color=_rgb(0.04, 0.04, 0.045), metallic=1.0,
   roughness=0.35))
_p('ANODIZED_GOLD', "Anodized Gold", M, 'METAL', dict(base_color=_rgb(0.85, 0.6, 0.2), metallic=1.0,
   roughness=0.28))
_p('CAR_PAINT_PEARL', "Car Paint Pearl White", M, 'METAL', dict(base_color=_rgb(0.82, 0.82, 0.8), metallic=0.0,
   roughness=0.3, specular=1.0, coat_weight=1.0, coat_roughness=0.02), procedural='iridescent',
   params=dict(scale=2.0, film=False, spec=True, tint=0.25, colors=[(0.0, (1.0, 0.85, 0.9, 1)), (0.35, (0.85, 1.0, 0.9, 1)), (0.7, (0.85, 0.9, 1.0, 1)), (1.0, (1.0, 0.95, 0.8, 1))]),
   desc="Pearlescent white with clear coat")
_p('CAR_PAINT_CANDY', "Car Paint Candy Green", M, 'METAL', dict(base_color=_rgb(0.02, 0.35, 0.06),
   metallic=0.8, roughness=0.25, coat_weight=1.0, coat_roughness=0.01, coat_tint=_rgb(0.6, 1.0, 0.6)),
   procedural='flakes')
_p('CAR_PAINT_ORANGE', "Car Paint Orange", M, 'METAL', dict(base_color=_rgb(0.85, 0.2, 0.01), metallic=0.6,
   roughness=0.3, coat_weight=1.0, coat_roughness=0.02), procedural='flakes')
_p('CAR_PAINT_MATTE', "Car Paint Matte Gray", M, 'METAL', dict(base_color=_rgb(0.18, 0.19, 0.2), metallic=0.4,
   roughness=0.55), procedural='flakes')
_p('CHIPPED_PAINT', "Chipped Paint on Metal", M, 'METAL', dict(base_color=_rgb(0.08, 0.25, 0.45),
   roughness=0.45), procedural='chipped', desc="Painted metal with chips showing the bare metal")
_p('MOLTEN_GOLD', "Molten Gold", M, 'METAL', dict(base_color=_rgb(1.0, 0.766, 0.336), metallic=1.0,
   roughness=0.15), procedural='lava', params=dict(c1=(0.4, 0.2, 0.02, 1), c2=(1.0, 0.55, 0.1, 1),
                                                   c3=(1.0, 0.85, 0.4, 1), strength=4.0, scale=2.0),
   finish=None)

# --- Plastic & rubber -------------------------------------------------------
_p('ABS_PLASTIC', "ABS Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.75, 0.75, 0.72), roughness=0.35, ior=1.53))
_p('MATTE_BLACK_PLASTIC', "Matte Black Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.02, 0.02, 0.022),
   roughness=0.55, ior=1.5))
_p('GLOSSY_WHITE_PLASTIC', "Glossy White Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.85, 0.85, 0.84),
   roughness=0.1, ior=1.5))
_p('TEXTURED_PLASTIC', "Textured Plastic (Casing)", P, 'PLASTIC', dict(base_color=_rgb(0.06, 0.06, 0.065),
   roughness=0.5, ior=1.5), procedural='hammered', params=dict(scale=320.0, depth=0.0004),
   desc="Fine spark-eroded texture of electronics casings")
_p('TOY_BRICK', "Toy Brick ABS", P, 'PLASTIC', dict(base_color=_rgb(0.75, 0.03, 0.02), roughness=0.12,
   ior=1.53, subsurface=0.05, subsurface_scale=0.01))
_p('PVC_WHITE', "PVC (White)", P, 'PLASTIC', dict(base_color=_rgb(0.82, 0.82, 0.8), roughness=0.3, ior=1.54))
_p('NYLON', "Nylon", P, 'PLASTIC', dict(base_color=_rgb(0.88, 0.86, 0.8), roughness=0.45, subsurface=0.15,
   subsurface_scale=0.02, ior=1.53))
_p('POLYCARBONATE', "Polycarbonate (Clear)", P, 'PLASTIC', dict(base_color=_rgb(1, 1, 1), roughness=0.02,
   transmission=1.0, ior=1.585), transparent=True)
_p('BAKELITE', "Bakelite", P, 'PLASTIC', dict(base_color=_rgb(0.12, 0.04, 0.015), roughness=0.2,
   coat_weight=0.3, ior=1.6))
_p('LATEX', "Latex", P, 'PLASTIC', dict(base_color=_rgb(0.03, 0.03, 0.03), roughness=0.12, coat_weight=0.6,
   coat_roughness=0.05, sheen=0.1))
_p('EVA_FOAM', "EVA Foam", P, 'PLASTIC', dict(base_color=_rgb(0.1, 0.35, 0.12), roughness=0.9, subsurface=0.1,
   subsurface_scale=0.01), procedural='hammered', params=dict(scale=180.0, depth=0.0006))
_p('PLA_3D_PRINT', "3D Print (PLA)", P, 'PLASTIC', dict(base_color=_rgb(0.95, 0.4, 0.04), roughness=0.4,
   ior=1.46), procedural='ridges', params=dict(axis='Z', scale=500.0, depth=0.0002, profile='SIN'),
   desc="Visible print layer lines along Z (object space)")
_p('RESIN_3D_PRINT', "3D Print (Resin)", P, 'PLASTIC', dict(base_color=_rgb(0.5, 0.55, 0.6), roughness=0.25,
   subsurface=0.3, subsurface_scale=0.02, ior=1.5))
_p('EPOXY_RESIN', "Epoxy Resin", P, 'PLASTIC', dict(base_color=_rgb(0.98, 0.9, 0.7), roughness=0.01,
   transmission=1.0, ior=1.55), transparent=True)
_p('RUBBER_GRIP', "Rubber Grip", P, 'PLASTIC', dict(base_color=_rgb(0.03, 0.03, 0.03), roughness=0.8, ior=1.52),
   procedural='ridges', params=dict(axis='X', scale=60.0, depth=0.002, profile='SIN'))

# --- Wood ---------------------------------------------------------------------
for _k, _l, _d, _li, _sc, _r in (
        ('TEAK', "Teak", (0.25, 0.12, 0.04), (0.55, 0.33, 0.15), 2.4, 0.5),
        ('MAPLE', "Maple", (0.65, 0.48, 0.3), (0.9, 0.75, 0.55), 1.6, 0.45),
        ('ASH', "Ash", (0.55, 0.45, 0.32), (0.85, 0.76, 0.6), 2.0, 0.55),
        ('ROSEWOOD', "Rosewood", (0.06, 0.015, 0.01), (0.3, 0.08, 0.04), 3.5, 0.35),
        ('ZEBRAWOOD', "Zebrawood", (0.1, 0.06, 0.025), (0.8, 0.65, 0.4), 6.0, 0.45),
        ('WENGE', "Wenge", (0.03, 0.02, 0.015), (0.18, 0.12, 0.08), 4.0, 0.5),
        ('OLIVE_WOOD', "Olive Wood", (0.2, 0.13, 0.06), (0.75, 0.6, 0.35), 3.0, 0.4),
        ('CEDAR', "Cedar", (0.35, 0.12, 0.06), (0.7, 0.38, 0.22), 2.2, 0.55),
        ('BAMBOO', "Bamboo", (0.6, 0.45, 0.2), (0.85, 0.72, 0.42), 1.0, 0.4),
        ('SPRUCE', "Spruce", (0.6, 0.42, 0.22), (0.92, 0.8, 0.6), 1.4, 0.6)):
    _p(_k, _l, W, 'WOOD', dict(roughness=_r, ior=1.5), procedural='wood',
       params=dict(dark=_d + (1,), light=_li + (1,), scale=_sc))
_p('LACQUERED_WALNUT', "Lacquered Walnut", W, 'WOOD', dict(roughness=0.4, coat_weight=1.0, coat_roughness=0.03),
   procedural='wood', params=dict(dark=(0.06, 0.03, 0.015, 1), light=(0.25, 0.13, 0.06, 1), scale=2.8))
_p('WEATHERED_PLANKS', "Weathered Wood", W, 'WOOD', dict(roughness=0.9), procedural='wood',
   params=dict(dark=(0.18, 0.17, 0.15, 1), light=(0.48, 0.45, 0.4, 1), scale=2.0, bump=0.3))
_p('BURNT_WOOD', "Burnt Wood (Shou Sugi Ban)", W, 'WOOD', dict(roughness=0.7, sheen=0.3), procedural='cracks',
   params=dict(c1=(0.012, 0.011, 0.01, 1), c2=(0.05, 0.045, 0.04, 1), crack=(0.0, 0.0, 0.0, 1), scale=9.0,
               width=0.07, bump=0.6, stretch=(1.0, 1.0, 0.35)),
   desc="Charred Japanese wood finish with alligator cracks")
_p('CORK', "Cork", W, 'WOOD', dict(roughness=0.9), procedural='speckle',
   params=dict(c1=(0.3, 0.17, 0.08, 1), c2=(0.62, 0.43, 0.25, 1), scale=80.0, bump=0.35))
_p('PIANO_BLACK', "Piano Black Lacquer", W, 'WOOD', dict(base_color=_rgb(0.006, 0.006, 0.006), roughness=0.1,
   coat_weight=1.0, coat_roughness=0.005))
_p('TREE_BARK', "Tree Bark", W, 'WOOD', dict(roughness=0.9), procedural='bark')
_p('BIRCH_BARK', "Birch Bark", W, 'WOOD', dict(roughness=0.75), procedural='bark',
   params=dict(c1=(0.05, 0.045, 0.04, 1), c2=(0.82, 0.8, 0.75, 1), stretch=(0.6, 0.6, 6.0), depth=0.004))

# --- Stone & concrete ---------------------------------------------------------
_p('TRAVERTINE', "Travertine", S, 'STONE', dict(roughness=0.6), procedural='concrete',
   params=dict(c1=(0.62, 0.53, 0.4, 1), c2=(0.85, 0.78, 0.65, 1), bump=0.2, scale=10.0, pores=0.25))
_p('LIMESTONE', "Limestone", S, 'STONE', dict(roughness=0.8), procedural='concrete',
   params=dict(c1=(0.66, 0.64, 0.57, 1), c2=(0.85, 0.83, 0.76, 1), bump=0.25, scale=15.0, pores=0.12))
_p('CALACATTA', "Calacatta Marble", S, 'STONE', dict(roughness=0.1, coat_weight=0.4, coat_roughness=0.03),
   procedural='marble', params=dict(vein=(0.55, 0.42, 0.22, 1), base=(0.93, 0.92, 0.9, 1)))
_p('NERO_MARQUINA', "Nero Marquina Marble", S, 'STONE', dict(roughness=0.06, coat_weight=0.5),
   procedural='marble', params=dict(vein=(0.85, 0.85, 0.85, 1), base=(0.012, 0.012, 0.013, 1)))
_p('PINK_MARBLE', "Pink Marble", S, 'STONE', dict(roughness=0.1, coat_weight=0.3), procedural='marble',
   params=dict(vein=(0.45, 0.3, 0.3, 1), base=(0.85, 0.66, 0.6, 1)))
_p('RED_GRANITE', "Red Granite", S, 'STONE', dict(roughness=0.18, coat_weight=0.3), procedural='speckle',
   params=dict(c1=(0.2, 0.05, 0.035, 1), c2=(0.75, 0.45, 0.38, 1), scale=65.0, bump=0.03))
_p('COBBLESTONE', "Cobblestone", S, 'STONE', dict(roughness=0.8), procedural='cracks',
   params=dict(c1=(0.22, 0.21, 0.2, 1), c2=(0.45, 0.43, 0.4, 1), crack=(0.08, 0.07, 0.06, 1), scale=4.0,
               width=0.1, bump=1.0, cells=0.3))
_p('CRACKED_EARTH', "Cracked Earth", S, 'STONE', dict(roughness=0.95), procedural='cracks',
   params=dict(c1=(0.33, 0.23, 0.14, 1), c2=(0.5, 0.38, 0.24, 1), crack=(0.04, 0.03, 0.02, 1), scale=3.5,
               width=0.05, bump=1.0))
_p('GRAVEL', "Gravel", S, 'STONE', dict(roughness=0.85), procedural='speckle',
   params=dict(c1=(0.16, 0.15, 0.14, 1), c2=(0.55, 0.53, 0.5, 1), scale=25.0, bump=0.9))
_p('STUCCO', "Stucco", S, 'CONCRETE', dict(roughness=0.9), procedural='concrete',
   params=dict(c1=(0.78, 0.76, 0.72, 1), c2=(0.88, 0.86, 0.82, 1), bump=0.7, scale=30.0))
_p('RAW_ROCK', "Raw Rock", S, 'STONE', dict(roughness=0.85), procedural='concrete',
   params=dict(c1=(0.16, 0.15, 0.14, 1), c2=(0.42, 0.4, 0.38, 1), bump=0.9, scale=3.0))
_p('PUMICE', "Pumice", S, 'STONE', dict(roughness=0.95), procedural='concrete',
   params=dict(c1=(0.6, 0.6, 0.57, 1), c2=(0.78, 0.77, 0.74, 1), bump=0.5, scale=20.0, pores=0.5))
_p('WET_ASPHALT', "Wet Asphalt", S, 'CONCRETE', dict(roughness=0.25, coat_weight=0.7, coat_roughness=0.03),
   procedural='speckle', params=dict(c1=(0.015, 0.015, 0.015, 1), c2=(0.09, 0.09, 0.085, 1), scale=120.0,
                                    bump=0.3))
_p('LAYERED_SANDSTONE', "Layered Sandstone", S, 'STONE', dict(roughness=0.9), procedural='bands',
   params=dict(type='BANDS', axis='Z', scale=3.0, distortion=4.0,
               stops=[(0.0, (0.55, 0.32, 0.18, 1)), (0.4, (0.78, 0.56, 0.36, 1)), (0.7, (0.68, 0.42, 0.25, 1)),
                      (1.0, (0.85, 0.66, 0.45, 1))], bump=0.15))
_p('EXPOSED_CONCRETE', "Exposed Concrete", S, 'CONCRETE', dict(roughness=0.85), procedural='concrete',
   params=dict(c1=(0.38, 0.38, 0.37, 1), c2=(0.58, 0.58, 0.56, 1), bump=0.3, scale=12.0, pores=0.35))

# --- Gemstones ------------------------------------------------------------------
_gem('SPINEL', "Red Spinel", _rgb(0.9, 0.08, 0.25), 1.718)
_gem('MORGANITE', "Morganite", _rgb(0.98, 0.72, 0.66), 1.585)
_gem('KUNZITE', "Kunzite", _rgb(0.92, 0.66, 0.9), 1.66)
_gem('IOLITE', "Iolite", _rgb(0.35, 0.35, 0.82), 1.54)
_gem('ZIRCON', "Blue Zircon", _rgb(0.55, 0.85, 0.95), 1.95)
_gem('MOISSANITE', "Moissanite", _rgb(1, 1, 0.98), 2.65)
_gem('CUBIC_ZIRCONIA', "Cubic Zirconia", _rgb(1, 1, 1), 2.16)
_gem('YELLOW_DIAMOND', "Yellow Diamond", _rgb(1.0, 0.88, 0.35), 2.417)
_gem('BLUE_DIAMOND', "Blue Diamond", _rgb(0.6, 0.78, 1.0), 2.417)
_gem('PINK_DIAMOND', "Pink Diamond", _rgb(1.0, 0.7, 0.8), 2.417)
_gem('SMOKY_QUARTZ', "Smoky Quartz", _rgb(0.45, 0.35, 0.25), 1.544)
_gem('PADPARADSCHA', "Padparadscha Sapphire", _rgb(1.0, 0.55, 0.45), 1.77)
_gem('TSAVORITE', "Tsavorite Garnet", _rgb(0.1, 0.75, 0.2), 1.74)
_gem('FIRE_OPAL', "Fire Opal", _rgb(1.0, 0.35, 0.05), 1.45, roughness=0.02)
_p('BLACK_DIAMOND', "Black Diamond", G, 'GEMSTONE', dict(base_color=_rgb(0.01, 0.01, 0.01), roughness=0.02,
   ior=2.417, coat_weight=1.0, coat_ior=2.417, coat_roughness=0.0), desc="Opaque black diamond with a hard shine")
_p('LABRADORITE', "Labradorite", G, 'GEMSTONE', dict(base_color=_rgb(0.06, 0.07, 0.08), roughness=0.12,
   thin_film_ior=1.6), procedural='iridescent',
   params=dict(low=200.0, high=650.0, scale=1.5, swirl=3.0, patches=True, tint=0.75,
               colors=[(0.0, (0.05, 0.2, 0.75, 1)), (0.45, (0.05, 0.55, 0.55, 1)), (1.0, (0.7, 0.55, 0.1, 1))]),
   desc="Dark feldspar with blue-gold flashes (labradorescence)")
_p('TIGERS_EYE', "Tiger's Eye", G, 'GEMSTONE', dict(roughness=0.15, anisotropic=0.8, coat_weight=0.5),
   procedural='bands', params=dict(type='BANDS', axis='X', scale=6.0, distortion=2.0,
                                   stops=[(0.0, (0.15, 0.06, 0.01, 1)), (0.45, (0.7, 0.42, 0.08, 1)),
                                          (0.6, (0.9, 0.65, 0.2, 1)), (1.0, (0.25, 0.1, 0.02, 1))]),
   desc="Chatoyant golden-brown bands")
_p('AGATE', "Banded Agate", G, 'GEMSTONE', dict(roughness=0.08, coat_weight=0.5, subsurface=0.3,
   subsurface_scale=0.02), procedural='bands',
   params=dict(type='RINGS', scale=3.0, distortion=5.0,
               stops=[(0.0, (0.45, 0.12, 0.05, 1)), (0.3, (0.85, 0.75, 0.65, 1)), (0.5, (0.6, 0.25, 0.1, 1)),
                      (0.75, (0.9, 0.85, 0.8, 1)), (1.0, (0.35, 0.1, 0.05, 1))]))
_p('RHODOCHROSITE', "Rhodochrosite", G, 'GEMSTONE', dict(roughness=0.1, coat_weight=0.5), procedural='bands',
   params=dict(type='RINGS', scale=4.0, distortion=6.0,
               stops=[(0.0, (0.85, 0.35, 0.45, 1)), (0.5, (0.95, 0.7, 0.72, 1)), (1.0, (0.7, 0.2, 0.3, 1))]))
_p('CORAL', "Red Coral", G, 'GEMSTONE', dict(base_color=_rgb(0.75, 0.12, 0.08), roughness=0.25,
   subsurface=0.3, subsurface_scale=0.02, coat_weight=0.4))
_p('JET', "Jet", G, 'GEMSTONE', dict(base_color=_rgb(0.008, 0.008, 0.008), roughness=0.1, coat_weight=0.6,
   ior=1.66))
_p('BLACK_PEARL', "Black Pearl (Tahitian)", G, 'GEMSTONE', dict(base_color=_rgb(0.08, 0.08, 0.09),
   roughness=0.12, specular=1.0, sheen=0.3), procedural='iridescent',
   params=dict(scale=3.0, film=False, spec=True,
               colors=[(0.0, (0.5, 1.0, 0.7, 1)), (0.5, (1.0, 0.6, 0.85, 1)), (1.0, (0.6, 0.7, 1.0, 1))]))

# --- Glass & ice ----------------------------------------------------------------
_p('BOROSILICATE', "Borosilicate (Lab Glass)", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.0,
   ior=1.47, transmission=1.0), transparent=True)
_p('SMOKED_GLASS', "Smoked Glass", GL, 'GLASS', dict(base_color=_rgb(0.12, 0.12, 0.12), roughness=0.0, ior=1.5,
   transmission=1.0), transparent=True)
_p('MILK_GLASS', "Milk Glass", GL, 'GLASS', dict(base_color=_rgb(0.92, 0.92, 0.9), roughness=0.08, ior=1.5,
   subsurface=1.0, subsurface_scale=0.05, coat_weight=0.5))
_p('REEDED_GLASS', "Reeded Glass", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.02, ior=1.5,
   transmission=1.0), procedural='ridges', params=dict(axis='X', scale=40.0, depth=0.0015, profile='SIN'),
   transparent=True, desc="Fluted / ribbed privacy glass")
_p('SEA_GLASS', "Sea Glass", GL, 'GLASS', dict(base_color=_rgb(0.55, 0.85, 0.7), roughness=0.45, ior=1.5,
   transmission=1.0), transparent=True, desc="Tumbled, frosted beach glass")
_p('CRACKLE_GLASS', "Crackle Glass", GL, 'GLASS', dict(base_color=_rgb(0.85, 0.95, 1.0), roughness=0.02, ior=1.5,
   transmission=1.0), procedural='cracks',
   params=dict(c1=(0.85, 0.95, 1.0, 1), c2=(0.9, 0.97, 1.0, 1), crack=(1.0, 1.0, 1.0, 1), scale=6.0, width=0.012,
               bump=0.1), transparent=True)
_p('SOAP_BUBBLE', "Soap Bubble", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.0, ior=1.33,
   transmission=1.0, specular=1.0, thin_film_ior=1.33), procedural='iridescent',
   params=dict(low=150.0, high=900.0, scale=1.2, swirl=4.0, spec=True, colors=[(0.0, (1.0, 0.35, 0.6, 1)), (0.25, (1.0, 0.85, 0.3, 1)), (0.5, (0.3, 1.0, 0.5, 1)), (0.75, (0.25, 0.6, 1.0, 1)), (1.0, (0.8, 0.35, 1.0, 1))]),
   transparent=True, finish=None,
   desc="Swirling thin-film rainbow colours")
_p('CATHEDRAL_GLASS', "Cathedral Glass", GL, 'GLASS', dict(base_color=_rgb(0.9, 0.55, 0.15), roughness=0.05,
   ior=1.52, transmission=1.0), procedural='hammered', params=dict(scale=8.0, depth=0.004), transparent=True)
_p('CAR_WINDSHIELD', "Windshield Glass", GL, 'GLASS', dict(base_color=_rgb(0.75, 0.85, 0.82), roughness=0.0,
   ior=1.52, transmission=1.0), transparent=True)

# --- Liquids ----------------------------------------------------------------------
_p('BEER', "Beer", L, 'LIQUID', dict(base_color=_rgb(0.95, 0.55, 0.08), roughness=0.02, ior=1.345,
   transmission=1.0), transparent=True)
_p('WHISKEY', "Whiskey", L, 'LIQUID', dict(base_color=_rgb(0.85, 0.42, 0.08), roughness=0.0, ior=1.36,
   transmission=1.0), transparent=True)
_p('COLA', "Cola", L, 'LIQUID', dict(base_color=_rgb(0.25, 0.07, 0.02), roughness=0.0, ior=1.345,
   transmission=1.0), transparent=True)
_p('TEA', "Tea", L, 'LIQUID', dict(base_color=_rgb(0.75, 0.32, 0.06), roughness=0.0, ior=1.335,
   transmission=1.0), transparent=True)
_p('OLIVE_OIL', "Olive Oil", L, 'LIQUID', dict(base_color=_rgb(0.75, 0.7, 0.1), roughness=0.0, ior=1.47,
   transmission=1.0), transparent=True)
_p('BLOOD', "Blood", L, 'LIQUID', dict(base_color=_rgb(0.3, 0.005, 0.01), roughness=0.08, ior=1.35,
   subsurface=0.4, subsurface_scale=0.01, coat_weight=0.5))
_p('INK', "Ink", L, 'LIQUID', dict(base_color=_rgb(0.005, 0.008, 0.02), roughness=0.03, ior=1.4))
_p('POOL_WATER', "Pool Water", L, 'LIQUID', dict(base_color=_rgb(0.55, 0.9, 0.95), roughness=0.01, ior=1.333,
   transmission=1.0), procedural='water', params=dict(scale=2.0, bump=0.25), transparent=True)
_p('OIL_SLICK', "Oil Slick", L, 'LIQUID', dict(base_color=_rgb(0.01, 0.01, 0.012), roughness=0.03, ior=1.47,
   specular=1.0), procedural='iridescent',
   params=dict(scale=1.0, swirl=5.0, film=False, spec=True, colors=[(0.0, (1.0, 0.35, 0.6, 1)), (0.25, (1.0, 0.85, 0.3, 1)), (0.5, (0.3, 1.0, 0.5, 1)), (0.75, (0.25, 0.6, 1.0, 1)), (1.0, (0.8, 0.35, 1.0, 1))]),
   desc="Black oil with a rainbow thin film")
_p('CHOCOLATE_SYRUP', "Chocolate Syrup", L, 'LIQUID', dict(base_color=_rgb(0.06, 0.025, 0.01), roughness=0.05,
   subsurface=0.2, subsurface_scale=0.01, coat_weight=0.4))
_p('YOGURT', "Yogurt", L, 'LIQUID', dict(base_color=_rgb(0.95, 0.94, 0.9), roughness=0.3, subsurface=1.0,
   subsurface_scale=0.1))

# --- Fabric & leather ------------------------------------------------------------
_p('CANVAS', "Canvas", F, 'FABRIC', dict(base_color=_rgb(0.62, 0.57, 0.46), roughness=0.95, sheen=0.3),
   procedural='fabric', params=dict(scale=90.0, bump=0.35))
_p('BURLAP', "Burlap", F, 'FABRIC', dict(base_color=_rgb(0.5, 0.38, 0.22), roughness=1.0, sheen=0.4),
   procedural='fabric', params=dict(scale=35.0, bump=0.6, gaps=0.6))
_p('TWEED', "Tweed", F, 'FABRIC', dict(base_color=_rgb(0.3, 0.25, 0.2), roughness=0.95, sheen=0.7),
   procedural='fabric', params=dict(scale=70.0, bump=0.4, flecks=True))
_p('CORDUROY', "Corduroy", F, 'FABRIC', dict(base_color=_rgb(0.4, 0.2, 0.08), roughness=0.9, sheen=0.9),
   procedural='ridges', params=dict(axis='X', scale=60.0, depth=0.004, profile='SIN', shade=0.5))
_p('FLEECE', "Fleece", F, 'FABRIC', dict(base_color=_rgb(0.15, 0.3, 0.55), roughness=1.0, sheen=1.0,
   sheen_roughness=0.6), procedural='concrete',
   params=dict(c1=(0.12, 0.26, 0.5, 1), c2=(0.18, 0.34, 0.6, 1), bump=0.4, scale=60.0))
_p('FELT', "Felt", F, 'FABRIC', dict(base_color=_rgb(0.08, 0.3, 0.12), roughness=1.0, sheen=0.8,
   sheen_roughness=0.7), procedural='concrete',
   params=dict(c1=(0.06, 0.25, 0.1, 1), c2=(0.1, 0.34, 0.14, 1), bump=0.15, scale=80.0))
_p('NYLON_FABRIC', "Nylon Fabric", F, 'FABRIC', dict(base_color=_rgb(0.7, 0.1, 0.08), roughness=0.4, sheen=0.4),
   procedural='fabric', params=dict(scale=250.0, bump=0.1))
_p('CARPET', "Carpet", F, 'FABRIC', dict(base_color=_rgb(0.35, 0.3, 0.26), roughness=1.0, sheen=1.0),
   procedural='speckle', params=dict(c1=(0.28, 0.24, 0.2, 1), c2=(0.42, 0.37, 0.32, 1), scale=200.0, bump=0.4))
_p('WORN_LEATHER', "Worn Leather", F, 'FABRIC', dict(base_color=_rgb(0.25, 0.12, 0.05), roughness=0.6,
   coat_weight=0.1), procedural='chipped',
   params=dict(under=(0.45, 0.3, 0.18, 1), under_rough=0.85, metal=False, scale=2.0, amount=0.35))
_p('CROC_LEATHER', "Crocodile Leather", F, 'FABRIC', dict(roughness=0.35, coat_weight=0.4), procedural='cracks',
   params=dict(c1=(0.03, 0.06, 0.03, 1), c2=(0.08, 0.12, 0.06, 1), crack=(0.01, 0.015, 0.01, 1), scale=14.0,
               width=0.06, bump=0.8, cells=0.4))
_p('NUBUCK', "Nubuck", F, 'FABRIC', dict(base_color=_rgb(0.5, 0.35, 0.2), roughness=0.95, sheen=0.9,
   sheen_roughness=0.4), procedural='leather')

# --- Organic & food ----------------------------------------------------------------
_p('ORANGE_PEEL', "Orange Peel", O, 'ORGANIC', dict(base_color=_rgb(0.9, 0.35, 0.02), roughness=0.35,
   subsurface=0.3, subsurface_scale=0.01), procedural='hammered', params=dict(scale=90.0, depth=0.002))
_p('APPLE_SKIN', "Apple Skin", O, 'ORGANIC', dict(roughness=0.25, subsurface=0.05, subsurface_scale=0.01,
   coat_weight=0.4), procedural='veins', params=dict(c1=(0.38, 0.015, 0.025, 1), c2=(0.75, 0.12, 0.05, 1),
                                                    scale=2.5))
_p('BANANA', "Banana Peel", O, 'ORGANIC', dict(base_color=_rgb(0.85, 0.65, 0.08), roughness=0.4,
   subsurface=0.2, subsurface_scale=0.01))
_p('RAW_MEAT', "Raw Meat", O, 'ORGANIC', dict(roughness=0.3, subsurface=0.8, subsurface_scale=0.02,
   coat_weight=0.3), procedural='veins', params=dict(c1=(0.45, 0.04, 0.05, 1), c2=(0.7, 0.18, 0.15, 1),
                                                    scale=6.0))
_p('EGGSHELL', "Eggshell", O, 'ORGANIC', dict(base_color=_rgb(0.85, 0.7, 0.55), roughness=0.55, subsurface=0.2,
   subsurface_scale=0.01), procedural='hammered', params=dict(scale=250.0, depth=0.0003))
_p('BUTTER', "Butter", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.82, 0.4), roughness=0.4, subsurface=0.8,
   subsurface_scale=0.03))
_p('CHEESE', "Cheese", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.72, 0.2), roughness=0.5, subsurface=0.6,
   subsurface_scale=0.02))
_p('ICE_CREAM', "Ice Cream", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.85, 0.7), roughness=0.55,
   subsurface=1.0, subsurface_scale=0.05), procedural='concrete',
   params=dict(c1=(0.92, 0.82, 0.68, 1), c2=(0.97, 0.9, 0.78, 1), bump=0.3, scale=12.0))
_p('DONUT_ICING', "Glazed Icing", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.55, 0.7), roughness=0.15,
   subsurface=0.3, subsurface_scale=0.01, coat_weight=0.5))
_p('COOKIE', "Cookie / Biscuit", O, 'ORGANIC', dict(roughness=0.85), procedural='concrete',
   params=dict(c1=(0.5, 0.28, 0.1, 1), c2=(0.75, 0.52, 0.25, 1), bump=0.4, scale=14.0, pores=0.2))
_p('MARSHMALLOW', "Marshmallow", O, 'ORGANIC', dict(base_color=_rgb(0.95, 0.93, 0.9), roughness=0.7,
   subsurface=1.0, subsurface_scale=0.1, sheen=0.3))
_p('COAL', "Coal", O, 'ORGANIC', dict(base_color=_rgb(0.02, 0.02, 0.02), roughness=0.35), procedural='cracks',
   params=dict(c1=(0.015, 0.015, 0.015, 1), c2=(0.04, 0.04, 0.042, 1), crack=(0.005, 0.005, 0.005, 1),
               scale=5.0, width=0.04, bump=0.8))
_p('EMBERS', "Glowing Embers", O, 'ORGANIC', dict(roughness=0.9), procedural='lava',
   params=dict(c1=(0.02, 0.015, 0.015, 1), c2=(0.6, 0.06, 0.0, 1), c3=(1.0, 0.35, 0.05, 1), strength=5.0,
               scale=6.0), finish=None)
_p('ASH', "Ash", O, 'ORGANIC', dict(roughness=1.0), procedural='concrete',
   params=dict(c1=(0.35, 0.34, 0.33, 1), c2=(0.6, 0.59, 0.57, 1), bump=0.2, scale=40.0))
_p('GRASS_GROUND', "Grass (Ground)", O, 'ORGANIC', dict(roughness=0.8, sheen=0.4), procedural='speckle',
   params=dict(c1=(0.03, 0.12, 0.02, 1), c2=(0.15, 0.32, 0.05, 1), scale=150.0, bump=0.5))
_p('MUSHROOM', "Mushroom", O, 'ORGANIC', dict(base_color=_rgb(0.75, 0.62, 0.48), roughness=0.6, subsurface=0.5,
   subsurface_scale=0.02))
_p('TOOTH_ENAMEL', "Tooth Enamel", O, 'ORGANIC', dict(base_color=_rgb(0.9, 0.87, 0.78), roughness=0.15,
   subsurface=0.6, subsurface_scale=0.01, coat_weight=0.6, ior=1.63))
_p('EYE_SCLERA', "Eye (Sclera)", O, 'ORGANIC', dict(base_color=_rgb(0.9, 0.85, 0.82), roughness=0.05,
   subsurface=0.8, subsurface_scale=0.01, coat_weight=1.0, coat_roughness=0.0, coat_ior=1.376))

# --- Ceramic & paint ----------------------------------------------------------------
_p('CELADON', "Celadon Crackle Glaze", C, 'CERAMIC', dict(roughness=0.12, coat_weight=1.0, coat_roughness=0.02),
   procedural='cracks', params=dict(c1=(0.55, 0.72, 0.6, 1), c2=(0.6, 0.78, 0.66, 1),
                                    crack=(0.25, 0.32, 0.25, 1), scale=8.0, width=0.012, bump=0.05))
_p('RAKU', "Raku Crackle", C, 'CERAMIC', dict(roughness=0.2, coat_weight=0.8), procedural='cracks',
   params=dict(c1=(0.85, 0.84, 0.8, 1), c2=(0.92, 0.91, 0.88, 1), crack=(0.02, 0.02, 0.02, 1), scale=6.0,
               width=0.015, bump=0.05))
_p('STONEWARE', "Speckled Stoneware", C, 'CERAMIC', dict(roughness=0.5, coat_weight=0.3), procedural='speckle',
   params=dict(c1=(0.55, 0.5, 0.42, 1), c2=(0.82, 0.78, 0.7, 1), scale=120.0, bump=0.05))
_p('MATTE_CERAMIC', "Matte Ceramic", C, 'CERAMIC', dict(base_color=_rgb(0.8, 0.78, 0.74), roughness=0.6,
   ior=1.5))
_p('BLUE_GLAZE', "Cobalt Blue Glaze", C, 'CERAMIC', dict(base_color=_rgb(0.03, 0.08, 0.4), roughness=0.08,
   coat_weight=1.0, coat_roughness=0.02, subsurface=0.1))
_p('BATHROOM_TILES', "White Tiles", C, 'CERAMIC', dict(roughness=0.08, coat_weight=0.5), procedural='tiles',
   params=dict(c1=(0.88, 0.88, 0.86, 1), c2=(0.85, 0.85, 0.83, 1), grout=(0.5, 0.5, 0.48, 1), scale=6.0))
_p('SUBWAY_TILES', "Subway Tiles", C, 'CERAMIC', dict(roughness=0.06, coat_weight=0.6), procedural='tiles',
   params=dict(c1=(0.9, 0.9, 0.88, 1), c2=(0.86, 0.86, 0.84, 1), grout=(0.3, 0.3, 0.3, 1), scale=8.0,
               offset=0.5, width=1.0, height=0.5))
_p('TERRACOTTA_TILES', "Terracotta Floor Tiles", C, 'CERAMIC', dict(roughness=0.7), procedural='tiles',
   params=dict(c1=(0.55, 0.22, 0.1, 1), c2=(0.62, 0.28, 0.13, 1), grout=(0.6, 0.57, 0.52, 1), scale=3.0,
               grout_size=0.03))
_p('GREEN_TILES', "Green Glazed Tiles", C, 'CERAMIC', dict(roughness=0.05, coat_weight=1.0), procedural='tiles',
   params=dict(c1=(0.05, 0.3, 0.2, 1), c2=(0.08, 0.38, 0.25, 1), grout=(0.75, 0.74, 0.7, 1), scale=10.0))
_p('POWDER_COAT', "Powder Coat (Black)", C, 'CERAMIC', dict(base_color=_rgb(0.02, 0.02, 0.022), roughness=0.5),
   procedural='hammered', params=dict(scale=400.0, depth=0.0002))
_p('HAMMERTONE', "Hammertone Paint", C, 'CERAMIC', dict(base_color=_rgb(0.15, 0.25, 0.3), metallic=0.6,
   roughness=0.3), procedural='hammered', params=dict(scale=25.0, depth=0.002))
_p('PEARLESCENT_PAINT', "Pearlescent Paint", C, 'CERAMIC', dict(base_color=_rgb(0.75, 0.75, 0.8),
   roughness=0.25, specular=1.0, coat_weight=1.0), procedural='iridescent',
   params=dict(scale=2.0, film=False, spec=True, tint=0.3, colors=[(0.0, (1.0, 0.85, 0.9, 1)), (0.35, (0.85, 1.0, 0.9, 1)), (0.7, (0.85, 0.9, 1.0, 1)), (1.0, (1.0, 0.95, 0.8, 1))]))
_p('CHALK_PAINT', "Chalk Paint", C, 'CERAMIC', dict(base_color=_rgb(0.6, 0.7, 0.68), roughness=0.95))
_p('RUBBERIZED_PAINT', "Rubberized Coating", C, 'CERAMIC', dict(base_color=_rgb(0.04, 0.04, 0.045),
   roughness=0.75, sheen=0.15))
_p('PEELING_PAINT', "Peeling Paint (Wall)", C, 'CERAMIC', dict(base_color=_rgb(0.7, 0.72, 0.65),
   roughness=0.7), procedural='chipped',
   params=dict(under=(0.45, 0.42, 0.38, 1), under_rough=0.95, metal=False, amount=0.4, scale=1.5))
_p('GOLD_LEAF', "Gold Leaf", C, 'CERAMIC', dict(base_color=_rgb(1.0, 0.766, 0.336), metallic=1.0,
   roughness=0.25), procedural='cracks',
   params=dict(c1=(1.0, 0.766, 0.336, 1), c2=(0.92, 0.68, 0.28, 1), crack=(0.3, 0.12, 0.05, 1), scale=6.0,
               width=0.01, bump=0.15))

# --- Light & sci-fi -------------------------------------------------------------------
_neon('NEON_PURPLE', "Neon Purple", _rgb(0.6, 0.1, 1.0))
_neon('NEON_YELLOW', "Neon Yellow", _rgb(1.0, 0.85, 0.05))
_neon('NEON_ORANGE', "Neon Orange", _rgb(1.0, 0.35, 0.02))
_neon('NEON_CYAN', "Neon Cyan", _rgb(0.05, 0.9, 1.0))
_neon('NEON_WHITE', "Neon White", _rgb(1.0, 1.0, 1.0))
_neon('TUNGSTEN_BULB', "Tungsten Bulb (2700K)", _rgb(1.0, 0.65, 0.33), 20.0)
_neon('DAYLIGHT_PANEL', "Daylight Panel (6500K)", _rgb(1.0, 0.98, 1.0), 10.0)
_p('MAGMA', "Magma Flow", E, 'EMISSION', dict(roughness=0.7), procedural='lava',
   params=dict(c1=(0.015, 0.01, 0.01, 1), c2=(0.9, 0.12, 0.0, 1), c3=(1.0, 0.75, 0.2, 1), strength=10.0,
               scale=1.5))
_p('RADIOACTIVE', "Radioactive Glow", E, 'EMISSION', dict(base_color=_rgb(0.2, 0.6, 0.05), roughness=0.3,
   subsurface=0.5, subsurface_scale=0.05), procedural='plasma',
   params=dict(c1=(0.0, 0.08, 0.0, 1), c2=(0.3, 1.0, 0.05, 1), c3=(0.85, 1.0, 0.5, 1), strength=6.0))
_p('ENERGY_CORE', "Energy Core", E, 'EMISSION', dict(base_color=_rgb(0, 0, 0)), procedural='plasma',
   params=dict(c1=(0.0, 0.05, 0.3, 1), c2=(0.1, 0.6, 1.0, 1), c3=(0.9, 1.0, 1.0, 1), strength=15.0))
_p('GLOW_CRYSTAL', "Glowing Crystal", E, 'EMISSION', dict(base_color=_rgb(0.6, 0.3, 1.0), roughness=0.05,
   transmission=0.8, ior=1.544, emission_color=_rgb(0.5, 0.2, 1.0), emission_strength=3.0), transparent=True)
_p('BIOLUMINESCENT', "Bioluminescent", E, 'EMISSION', dict(base_color=_rgb(0.05, 0.2, 0.25), roughness=0.4,
   subsurface=0.6, subsurface_scale=0.05), procedural='veins',
   params=dict(c1=(0.02, 0.1, 0.12, 1), c2=(0.05, 0.25, 0.3, 1), line=(0.1, 1.0, 0.9, 1), scale=3.0, glow=8.0))
_p('LED_SCREEN', "LED Screen", E, 'EMISSION', dict(base_color=_rgb(0.01, 0.01, 0.01), roughness=0.2),
   procedural='scifi', params=dict(color=(1.0, 0.2, 0.6, 1), scale=40.0, strength=6.0, mortar=0.06, flat=True))
_p('TRON_GRID', "Tron Grid", E, 'EMISSION', dict(base_color=_rgb(0.01, 0.012, 0.02), metallic=0.5,
   roughness=0.2), procedural='scifi', params=dict(color=(1.0, 0.45, 0.05, 1), scale=4.0, strength=12.0,
                                                    square=True))
_p('SCIFI_PANEL_RED', "Sci-Fi Panel (Red)", E, 'EMISSION', dict(base_color=_rgb(0.1, 0.1, 0.11), metallic=0.8,
   roughness=0.3), procedural='scifi', params=dict(color=(1.0, 0.05, 0.02, 1)))
_p('ENERGY_SHIELD_RED', "Energy Shield (Red)", E, 'EMISSION', dict(base_color=_rgb(1.0, 0.15, 0.1)),
   procedural='forcefield', npr=True, transparent=True, desc="Transparent red energy shield")
_p('GHOST', "Ghost", E, 'EMISSION', dict(base_color=_rgb(0.75, 0.9, 0.85)), procedural='xray', npr=True,
   transparent=True, desc="Faint glowing see-through ghost")

# --- Stylized / NPR ---------------------------------------------------------------------
_toon('PAINTERLY_TOON', "Painterly Toon", _rgb(0.55, 0.75, 0.4), bands=2, shadow=(0.4, 0.45, 0.6, 1),
      paint=0.12, rim=0.25, desc="Hand-painted look: brush-like, uneven shadow edge. " + TOON_DESC)
_toon('PAINTERLY_SKY', "Painterly Soft", _rgb(0.95, 0.85, 0.7), bands=0, shadow=(0.55, 0.5, 0.7, 1), paint=0.15)
_toon('TOON_GOLD', "Toon Gold", _rgb(1.0, 0.75, 0.15), bands=3, shadow=(0.55, 0.3, 0.2, 1), spec=1.0,
      spec_size=0.6, rim=0.4)
_toon('TOON_SILVER', "Toon Silver", _rgb(0.85, 0.88, 0.92), bands=3, shadow=(0.3, 0.32, 0.45, 1), spec=1.0,
      spec_size=0.55, rim=0.5)
_toon('TOON_GRASS', "Toon Grass", _rgb(0.35, 0.75, 0.2), bands=2, shadow=(0.35, 0.55, 0.5, 1), paint=0.08)
_toon('TOON_WATER', "Toon Water", _rgb(0.2, 0.6, 0.95), bands=2, shadow=(0.3, 0.4, 0.75, 1), spec=1.0,
      spec_size=0.8, rim=0.6)
_toon('TOON_SKIN_WARM', "Toon Skin (Warm)", _rgb(0.95, 0.7, 0.55), bands=2, shadow=(0.85, 0.55, 0.55, 1),
      rim=0.2, softness=0.03)
_toon('TOON_SKIN_DEEP', "Toon Skin (Deep)", _rgb(0.5, 0.3, 0.2), bands=2, shadow=(0.7, 0.5, 0.6, 1), rim=0.3,
      softness=0.03)
_toon('ANIME_UNIFORM', "Anime Uniform (Navy)", _rgb(0.1, 0.12, 0.3), bands=2, shadow=(0.5, 0.5, 0.75, 1),
      rim=0.3)
_toon('ANIME_BLONDE', "Anime Hair (Blonde)", _rgb(0.98, 0.85, 0.45), bands=2, shadow=(0.8, 0.55, 0.5, 1),
      spec=1.0, spec_size=0.75, rim=0.4)
_toon('ANIME_PINK_HAIR', "Anime Hair (Pink)", _rgb(1.0, 0.6, 0.75), bands=2, shadow=(0.75, 0.5, 0.75, 1),
      spec=1.0, spec_size=0.75, rim=0.4)
_toon('ANIME_SKY', "Anime Sky Blue", _rgb(0.45, 0.7, 1.0), bands=0, shadow=(0.6, 0.65, 0.95, 1))
_p('NOIR_SEPIA', "Sepia Noir", N, 'STYLIZED', dict(base_color=_rgb(1, 1, 1)), procedural='noir', npr=True,
   eevee=True, params=dict(threshold=0.4, levels=3, grain=0.05, dark=(0.08, 0.04, 0.02, 1),
                           light=(0.95, 0.82, 0.6, 1)), desc="Old photograph tones. " + TOON_DESC)
_p('NOIR_NIGHT', "Noir Blue Night", N, 'STYLIZED', dict(base_color=_rgb(1, 1, 1)), procedural='noir', npr=True,
   eevee=True, params=dict(threshold=0.45, grain=0.04, dark=(0.005, 0.01, 0.03, 1), light=(0.55, 0.7, 0.95, 1)),
   desc="Moonlit blue noir. " + TOON_DESC)
_p('INK_WASH', "Ink Wash (Sumi-e)", N, 'STYLIZED', dict(base_color=_rgb(1, 1, 1)), procedural='noir', npr=True,
   eevee=True, params=dict(threshold=0.45, levels=3, grain=0.08, dark=(0.04, 0.04, 0.05, 1),
                           light=(0.93, 0.9, 0.84, 1)), desc="Brush ink on rice paper. " + TOON_DESC)
_p('POP_ART_RED', "Pop Art Red", N, 'STYLIZED', dict(base_color=_rgb(0.95, 0.1, 0.1)), procedural='halftone',
   npr=True, eevee=True, params=dict(ink=(0.1, 0.05, 0.3, 1), dots=35.0), desc="Bold pop-art dots. " + TOON_DESC)
_p('POP_ART_CYAN', "Pop Art Cyan", N, 'STYLIZED', dict(base_color=_rgb(0.1, 0.8, 0.95)), procedural='halftone',
   npr=True, eevee=True, params=dict(ink=(0.9, 0.1, 0.5, 1), dots=35.0), desc="Bold pop-art dots. " + TOON_DESC)
_p('BLUE_INK_SKETCH', "Blue Ink Sketch", N, 'STYLIZED', dict(base_color=_rgb(0.96, 0.95, 0.9)),
   procedural='hatching', npr=True, eevee=True, params=dict(ink=(0.05, 0.12, 0.45, 1)),
   desc="Ballpoint pen hatching. " + TOON_DESC)
_p('BLUEPRINT', "Blueprint", N, 'STYLIZED', dict(base_color=_rgb(0.03, 0.15, 0.45)), procedural='wireframe',
   npr=True, params=dict(line=(0.85, 0.92, 1.0, 1), width=1.0, strength=1.5), desc="White lines on blueprint blue")
_p('LOW_POLY_FLAT', "Low Poly Flat", N, 'STYLIZED', dict(base_color=_rgb(0.3, 0.65, 0.45), roughness=0.9),
   desc="Matte faceted look for low-poly art (use with flat shading)")
_p('MATCAP_CLAY', "Studio Clay (Look-Dev)", N, 'STYLIZED', dict(base_color=_rgb(0.18, 0.18, 0.18),
   roughness=0.5, ior=1.5), desc="Neutral 18% gray for checking lighting and models")
_p('CHROME_BALL', "Chrome Ball (Look-Dev)", N, 'STYLIZED', dict(base_color=_rgb(0.95, 0.95, 0.95), metallic=1.0,
   roughness=0.0), desc="Perfect mirror for lighting reference")
_p('GLOSSY_CLAY', "Glossy Clay", N, 'STYLIZED', dict(base_color=_rgb(0.6, 0.42, 0.33), roughness=0.3,
   subsurface=0.1, coat_weight=0.4), procedural='clay', params=dict(bump=0.03))
_p('GREEN_SCULPT_WAX', "Sculpting Wax (Green)", N, 'STYLIZED', dict(base_color=_rgb(0.2, 0.35, 0.22),
   roughness=0.4, subsurface=0.4, subsurface_scale=0.02), procedural='clay', params=dict(bump=0.015))


# ===========================================================================
# Production library: environment, game and arch-viz workhorses
# ===========================================================================

# --- Metals: worn, painted and industrial -------------------------------------
_p('DIAMOND_PLATE', "Diamond Tread Plate (Steel)", M, 'METAL', dict(base_color=_rgb(0.6, 0.6, 0.59), metallic=1.0,
   roughness=0.38), procedural='tread', desc="Industrial floor plate with raised diamond lugs, tops polished by wear")
_p('ALUMINUM_TREAD', "Aluminum Tread Plate", M, 'METAL', dict(base_color=_rgb(0.912, 0.914, 0.92), metallic=1.0,
   roughness=0.25, anisotropic=0.3), procedural='tread', params=dict(scale=10.0, polish=0.7),
   desc="Bright truck-box / stair tread plate")
_p('RUSTY_TREAD', "Rusty Tread Plate", M, 'METAL', dict(base_color=_rgb(0.531, 0.512, 0.496), metallic=1.0,
   roughness=0.45), procedural='layered',
   params=dict(base='tread', base_params=dict(scale=12.0), facing=0.0, amount=0.45, scale=3.0, soft=0.12,
               c1=(0.16, 0.05, 0.02, 1), c2=(0.42, 0.16, 0.05, 1), rough=0.85, thickness=0.0008, label="Rust"),
   desc="Tread plate with rust eating into the lugs")
_p('KNURLED_STEEL', "Knurled Steel", M, 'METAL', dict(base_color=_rgb(0.63, 0.62, 0.6), metallic=1.0,
   roughness=0.3), procedural='tread', params=dict(scale=180.0, size=(0.45, 0.45), alternate=False, edge=0.3,
                                                   depth=0.0004, polish=0.3),
   desc="Fine knurled grip of tool handles and knobs")
_p('PAINTED_METAL_YELLOW', "Industrial Yellow Paint (Chipped)", M, 'METAL', dict(base_color=_rgb(0.85, 0.55, 0.02),
   roughness=0.42), procedural='chipped', params=dict(scale=2.5, amount=0.35),
   desc="Machinery / forklift yellow paint chipped to the steel")
_p('OLIVE_DRAB_CHIPPED', "Military Olive Drab (Chipped)", M, 'METAL', dict(base_color=_rgb(0.12, 0.13, 0.06),
   roughness=0.6), procedural='chipped', params=dict(scale=3.0, amount=0.3, under_rough=0.35),
   desc="Matte military paint worn through on edges and handles")
_p('FIRE_RED_CHIPPED', "Fire Red Paint (Chipped)", M, 'METAL', dict(base_color=_rgb(0.55, 0.02, 0.015),
   roughness=0.3, coat_weight=0.4), procedural='chipped', params=dict(scale=3.5, amount=0.25),
   desc="Glossy red paint (extinguishers, hydrants, tool boxes) with chips")
_p('RUST_UNDER_PAINT', "Peeling Paint over Rust", M, 'METAL', dict(base_color=_rgb(0.15, 0.32, 0.4),
   roughness=0.5), procedural='chipped',
   params=dict(under=(0.3, 0.1, 0.03, 1), under_rough=0.9, metal=False, scale=2.0, amount=0.6),
   desc="Old painted metal where the paint flakes off to rust (abandoned, post-apocalyptic)")
_p('CORTEN_STEEL', "Weathering Steel (Corten)", M, 'METAL', dict(base_color=_rgb(0.531, 0.512, 0.496), metallic=1.0,
   roughness=0.6), procedural='rust', params=dict(rust=(0.2, 0.06, 0.02, 1), rust2=(0.45, 0.17, 0.05, 1),
                                                  amount=1.0),
   desc="Uniform stable rust patina used in architecture and sculpture")
_p('OXIDIZED_COPPER_ROOF', "Oxidized Copper Roof", M, 'METAL', dict(base_color=_rgb(0.955, 0.637, 0.538),
   metallic=1.0, roughness=0.4), procedural='rust',
   params=dict(rust=(0.2, 0.5, 0.42, 1), rust2=(0.42, 0.68, 0.58, 1), amount=1.0),
   desc="Fully green verdigris of old copper roofs and domes")
_p('ANTIQUE_GOLD', "Antique Gold", M, 'METAL', dict(base_color=_rgb(0.95, 0.72, 0.33), metallic=1.0,
   roughness=0.25), procedural='rust', params=dict(rust=(0.08, 0.05, 0.02, 1), rust2=(0.2, 0.13, 0.05, 1),
                                                   amount=0.4),
   desc="Gold with dark tarnish in the recesses (treasure, frames, relics)")
_p('POLISHED_BRASS', "Polished Brass", M, 'METAL', dict(base_color=_rgb(0.910, 0.778, 0.423), metallic=1.0,
   roughness=0.06, specular_tint=_rgb(0.99, 0.93, 0.78)))
_p('BLACK_CHROME', "Black Chrome", M, 'METAL', dict(base_color=_rgb(0.12, 0.12, 0.13), metallic=1.0,
   roughness=0.05), desc="Dark smoked chrome (wheels, trims, fixtures)")
_p('FORGED_IRON', "Forged Iron (Blackened)", M, 'METAL', dict(base_color=_rgb(0.08, 0.08, 0.08), metallic=1.0,
   roughness=0.5), procedural='hammered', params=dict(scale=10.0),
   desc="Hand-forged blackened iron: railings, gates, medieval hardware")
_p('SAND_CAST_ALUMINUM', "Sand-Cast Aluminum", M, 'METAL', dict(base_color=_rgb(0.8, 0.8, 0.8), metallic=1.0,
   roughness=0.55), procedural='speckle', params=dict(c1=(0.6, 0.6, 0.6, 1), c2=(0.85, 0.85, 0.85, 1),
                                                      scale=150.0, bump=0.12))
_p('STANDING_SEAM_ROOF', "Metal Roof (Standing Seam)", M, 'METAL', dict(base_color=_rgb(0.22, 0.24, 0.26),
   roughness=0.4, coat_weight=0.3), procedural='ridges', params=dict(axis='X', scale=2.0, depth=0.012,
                                                                    profile='TRI'),
   desc="Painted steel roof with raised seams along X")
_p('SCIFI_ARMOR', "Sci-Fi Armor (White)", M, 'METAL', dict(base_color=_rgb(0.82, 0.83, 0.85), roughness=0.3,
   coat_weight=0.5, coat_roughness=0.1), procedural='scratches', params=dict(amount=0.25),
   desc="Clean white armour plating with light scuffs")
_p('GUN_STEEL_WORN', "Gun Steel (Worn Edges)", M, 'METAL', dict(base_color=_rgb(0.05, 0.05, 0.055),
   roughness=0.35), procedural='chipped', params=dict(under=(0.6, 0.6, 0.6, 1), under_rough=0.2, scale=4.0,
                                                      amount=0.2),
   desc="Blued / parkerized weapon steel worn to bright metal")

# --- Plastic & rubber ------------------------------------------------------------
_p('POLYPROPYLENE', "Polypropylene (Matte White)", P, 'PLASTIC', dict(base_color=_rgb(0.8, 0.8, 0.78),
   roughness=0.5, ior=1.49, subsurface=0.1, subsurface_scale=0.01))
_p('GARDEN_PLASTIC', "Garden Furniture Plastic (Green)", P, 'PLASTIC', dict(base_color=_rgb(0.05, 0.25, 0.08),
   roughness=0.4, ior=1.49), procedural='hammered', params=dict(scale=250.0, depth=0.0003))
_p('RIBBED_RUBBER_MAT', "Ribbed Rubber Mat", P, 'PLASTIC', dict(base_color=_rgb(0.025, 0.025, 0.025),
   roughness=0.85, ior=1.52), procedural='ridges', params=dict(axis='Y', scale=25.0, depth=0.003,
                                                               profile='SIN'))
_p('STUDDED_RUBBER', "Studded Rubber Floor", P, 'PLASTIC', dict(base_color=_rgb(0.03, 0.03, 0.032),
   roughness=0.8, ior=1.52), procedural='tread', params=dict(scale=20.0, size=(0.3, 0.3), alternate=False,
                                                             depth=0.002, polish=0.2),
   desc="Round-stud rubber flooring (gyms, buses, industrial)")
_p('STYROFOAM', "Styrofoam (EPS)", P, 'PLASTIC', dict(roughness=0.85, subsurface=0.3, subsurface_scale=0.01),
   procedural='cracks', params=dict(c1=(0.85, 0.85, 0.84, 1), c2=(0.93, 0.93, 0.92, 1), crack=(0.7, 0.7, 0.7, 1),
                                    scale=60.0, width=0.03, bump=0.3, cells=0.15))
_p('CAR_INTERIOR_PLASTIC', "Car Interior Plastic (Grained)", P, 'PLASTIC', dict(base_color=_rgb(0.04, 0.04, 0.042),
   roughness=0.6, ior=1.5), procedural='leather', desc="Leather-grain dashboard / door panel plastic")
_p('TINTED_VISOR', "Tinted Visor", P, 'PLASTIC', dict(base_color=_rgb(0.08, 0.06, 0.03), roughness=0.02,
   transmission=1.0, ior=1.585, coat_weight=1.0, coat_roughness=0.0), transparent=True,
   desc="Dark helmet visor / sunglasses lens")
_p('GLOW_PLASTIC', "Glow-in-the-Dark Plastic", P, 'PLASTIC', dict(base_color=_rgb(0.6, 0.85, 0.55), roughness=0.4,
   emission_color=_rgb(0.3, 1.0, 0.4), emission_strength=0.6))
_p('PLASTIC_BAG', "Plastic Bag (LDPE)", P, 'PLASTIC', dict(base_color=_rgb(0.92, 0.92, 0.9), roughness=0.35,
   transmission=0.6, ior=1.5), transparent=True)
_p('GAME_CONTROLLER', "Matte Device Plastic (Black)", P, 'PLASTIC', dict(base_color=_rgb(0.03, 0.03, 0.033),
   roughness=0.45, ior=1.5), procedural='hammered', params=dict(scale=500.0, depth=0.00015),
   desc="Fine bead-blasted plastic of controllers, phones and remotes")

# --- Wood: floors, planks and boards -------------------------------------------------
for _k, _l, _d, _li, _extra, _vals in (
        ('OAK_FLOOR', "Oak Floorboards", (0.28, 0.16, 0.07), (0.62, 0.42, 0.22), {}, dict(roughness=0.4,
                                                                                            coat_weight=0.3)),
        ('WALNUT_FLOOR', "Walnut Floorboards", (0.06, 0.03, 0.015), (0.26, 0.14, 0.07), {}, dict(roughness=0.35,
                                                                                                  coat_weight=0.4)),
        ('ASH_FLOOR', "Scandinavian Ash Floor", (0.55, 0.46, 0.34), (0.86, 0.78, 0.64),
         dict(width=0.2, length=2.2, variation=0.2), dict(roughness=0.5)),
        ('PINE_PLANKS', "Rustic Pine Planks", (0.42, 0.22, 0.08), (0.82, 0.58, 0.32),
         dict(width=0.22, gap=0.005, depth=0.003), dict(roughness=0.6)),
        ('BARN_WOOD', "Old Barn Planks", (0.12, 0.11, 0.1), (0.42, 0.39, 0.35),
         dict(width=0.25, gap=0.012, variation=0.5, grain_depth=0.25, depth=0.006), dict(roughness=0.92)),
        ('DECKING', "Outdoor Decking", (0.3, 0.15, 0.07), (0.6, 0.35, 0.18),
         dict(width=0.14, length=3.0, gap=0.018, depth=0.01), dict(roughness=0.7)),
        ('WHITE_PLANKS', "White Painted Planks", (0.75, 0.75, 0.72), (0.86, 0.86, 0.83),
         dict(width=0.15, gap=0.006, variation=0.08, distortion=1.0), dict(roughness=0.45)),
        ('PARQUET_CHERRY', "Short Parquet (Cherry)", (0.22, 0.06, 0.025), (0.55, 0.22, 0.1),
         dict(width=0.08, length=0.45, offset=0.5), dict(roughness=0.3, coat_weight=0.6)),
        ('LAMINATE_GRAY', "Laminate Floor (Gray Oak)", (0.3, 0.29, 0.27), (0.6, 0.58, 0.54),
         dict(width=0.19, length=1.3, gap=0.0015, variation=0.25), dict(roughness=0.5)),
        ('SHIP_DECK', "Ship Deck (Teak & Caulk)", (0.25, 0.14, 0.06), (0.6, 0.42, 0.24),
         dict(width=0.09, length=4.0, gap=0.008, gap_color=(0.01, 0.01, 0.01, 1)), dict(roughness=0.65)),
        ('CRATE_WOOD', "Wooden Crate / Pallet", (0.4, 0.28, 0.15), (0.78, 0.62, 0.42),
         dict(width=0.12, length=1.2, gap=0.02, variation=0.45, gap_color=(0.03, 0.025, 0.02, 1), depth=0.008),
         dict(roughness=0.85)),
        ('DARK_WALNUT_TABLE', "Dark Walnut Tabletop", (0.04, 0.02, 0.01), (0.2, 0.1, 0.05),
         dict(width=0.3, length=3.0, gap=0.0008, variation=0.15), dict(roughness=0.3, coat_weight=1.0,
                                                                         coat_roughness=0.05))):
    _p(_k, _l, W, 'WOOD', dict(ior=1.5, **_vals), procedural='planks',
       params=dict(dark=_d + (1,), light=_li + (1,), **_extra), desc=f"{_l}: boards along X, each with its own grain and tone")
_p('PLYWOOD', "Plywood", W, 'WOOD', dict(roughness=0.6), procedural='wood',
   params=dict(dark=(0.6, 0.45, 0.28, 1), light=(0.85, 0.72, 0.52, 1), scale=0.6, bump=0.03))
_p('OSB_BOARD', "OSB Board", W, 'WOOD', dict(roughness=0.75), procedural='speckle',
   params=dict(c1=(0.4, 0.27, 0.13, 1), c2=(0.78, 0.6, 0.36, 1), scale=12.0, bump=0.3),
   desc="Oriented strand board: construction sites, sheds, interiors")
_p('MDF', "MDF (Raw)", W, 'WOOD', dict(roughness=0.8), procedural='concrete',
   params=dict(c1=(0.45, 0.3, 0.17, 1), c2=(0.55, 0.38, 0.22, 1), bump=0.05, scale=80.0))
_p('MOSSY_LOG', "Mossy Tree Bark", W, 'WOOD', dict(roughness=0.9), procedural='layered',
   params=dict(base='bark', amount=0.45, scale=2.5, sheen=0.6, thickness=0.008, label="Moss"),
   desc="Bark with moss growing on the upward faces")
_p('PINE_BARK', "Pine Bark", W, 'WOOD', dict(roughness=0.85), procedural='bark',
   params=dict(c1=(0.06, 0.03, 0.02, 1), c2=(0.42, 0.24, 0.14, 1), stretch=(3.0, 3.0, 1.2), depth=0.03))

# --- Stone, ground & terrain -----------------------------------------------------
_MOSS = dict(c1=(0.05, 0.14, 0.02, 1), c2=(0.18, 0.32, 0.05, 1), rough=0.9, sheen=0.6, label="Moss")
_SNOW = dict(c1=(0.82, 0.85, 0.9, 1), c2=(0.95, 0.96, 0.98, 1), rough=0.55, detail_scale=40.0, soft=0.04,
             thickness=0.02, label="Snow")
_SAND = dict(c1=(0.6, 0.45, 0.28, 1), c2=(0.8, 0.66, 0.45, 1), rough=0.95, detail_scale=120.0, label="Sand")
_ROCK = dict(c1=(0.16, 0.15, 0.14, 1), c2=(0.42, 0.4, 0.38, 1), bump=0.9, scale=3.0)
_p('MOSSY_ROCK', "Mossy Rock", S, 'STONE', dict(roughness=0.85), procedural='layered',
   params=dict(base='concrete', base_params=_ROCK, amount=0.5, **_MOSS), desc="Rock with moss on top surfaces")
_p('SNOWY_ROCK', "Snowy Rock", S, 'STONE', dict(roughness=0.85), procedural='layered',
   params=dict(base='concrete', base_params=_ROCK, amount=0.5, **_SNOW), desc="Rock with snow settled on top")
_p('DESERT_ROCK', "Desert Rock (Sand Covered)", S, 'STONE', dict(roughness=0.9), procedural='layered',
   params=dict(base='bands', base_params=dict(type='BANDS', axis='Z', scale=2.5, distortion=6.0, bump=0.4,
                                               stops=[(0.0, (0.45, 0.25, 0.14, 1)), (0.5, (0.65, 0.4, 0.24, 1)),
                                                      (1.0, (0.55, 0.33, 0.2, 1))]),
               amount=0.35, **_SAND))
_p('MOSSY_COBBLESTONE', "Mossy Cobblestone", S, 'STONE', dict(roughness=0.8), procedural='layered',
   params=dict(base='cracks', base_params=dict(c1=(0.22, 0.21, 0.2, 1), c2=(0.45, 0.43, 0.4, 1),
                                                crack=(0.08, 0.07, 0.06, 1), scale=4.0, width=0.1, bump=1.0,
                                                cells=0.3), facing=0.0, amount=0.3, scale=4.0, **_MOSS),
   desc="Old cobbled street with moss between and on the stones")
_p('MOSSY_BRICK', "Mossy Brick Wall", S, 'STONE', dict(roughness=0.85), procedural='layered',
   params=dict(base='brick', facing=0.0, amount=0.3, scale=1.5, **_MOSS))
_p('SNOWY_GROUND', "Snowy Ground", S, 'STONE', dict(roughness=0.9), procedural='layered',
   params=dict(base='pebbles', base_params=dict(scale=5.0), facing=0.0, amount=0.75, scale=1.5, **_SNOW),
   desc="Patchy snow over dirt and stones")
_p('DIRT_PATH', "Dirt Path", S, 'STONE', dict(roughness=0.92), procedural='pebbles',
   params=dict(scale=8.0, size=0.25, density=0.5, depth=0.01), desc="Packed earth with small stones")
_p('FOREST_FLOOR', "Forest Floor (Leaf Litter)", S, 'STONE', dict(roughness=0.85, sheen=0.3), procedural='pebbles',
   params=dict(scale=12.0, size=0.55, warp=0.4, c1=(0.04, 0.03, 0.02, 1), c2=(0.12, 0.08, 0.04, 1),
               s1=(0.25, 0.1, 0.03, 1), s2=(0.55, 0.32, 0.08, 1), depth=0.004, stone_rough=0.7),
   desc="Dark soil covered with dry brown and orange leaves")
_p('RIVERBED', "Riverbed Pebbles", S, 'STONE', dict(roughness=0.5, coat_weight=0.4, coat_roughness=0.05),
   procedural='pebbles', params=dict(scale=7.0, size=0.48, c1=(0.15, 0.13, 0.1, 1), c2=(0.3, 0.27, 0.22, 1),
                                     s1=(0.25, 0.23, 0.2, 1), s2=(0.6, 0.56, 0.5, 1), depth=0.02, stone_rough=0.25),
   desc="Wet, rounded river stones")
_p('GRAVEL_PATH', "Gravel Path", S, 'STONE', dict(roughness=0.85), procedural='pebbles',
   params=dict(scale=14.0, size=0.45, c1=(0.25, 0.23, 0.2, 1), c2=(0.38, 0.35, 0.31, 1),
               s1=(0.4, 0.38, 0.35, 1), s2=(0.75, 0.72, 0.68, 1), depth=0.006))
_p('MUD_STONES', "Wet Mud with Stones", S, 'STONE', dict(roughness=0.35, coat_weight=0.5, coat_roughness=0.1),
   procedural='pebbles', params=dict(scale=6.0, size=0.3, density=0.45, c1=(0.05, 0.035, 0.02, 1),
                                     c2=(0.12, 0.08, 0.05, 1), depth=0.015))
_p('SAND_DUNES', "Desert Sand (Ripples)", S, 'STONE', dict(base_color=_rgb(0.75, 0.55, 0.32), roughness=0.95),
   procedural='ridges', params=dict(axis='X', scale=8.0, depth=0.01, distortion=3.0, profile='SIN', shade=0.15),
   desc="Wind ripples in desert sand")
_p('BEACH_SAND_WET', "Wet Beach Sand", S, 'STONE', dict(roughness=0.3, coat_weight=0.3), procedural='speckle',
   params=dict(c1=(0.3, 0.24, 0.16, 1), c2=(0.5, 0.42, 0.3, 1), scale=200.0, bump=0.15))
_p('CLIFF_ROCK', "Cliff Rock (Strata)", S, 'STONE', dict(roughness=0.85), procedural='bands',
   params=dict(type='BANDS', axis='Z', scale=1.5, distortion=8.0, bump=0.8,
               stops=[(0.0, (0.2, 0.19, 0.17, 1)), (0.35, (0.38, 0.35, 0.31, 1)), (0.6, (0.28, 0.26, 0.23, 1)),
                      (1.0, (0.48, 0.45, 0.4, 1))]))
_p('POROUS_BASALT', "Porous Lava Rock", S, 'STONE', dict(roughness=0.9), procedural='concrete',
   params=dict(c1=(0.04, 0.035, 0.03, 1), c2=(0.14, 0.11, 0.09, 1), bump=0.8, scale=8.0, pores=0.55))
_p('SALT_FLATS', "Salt Flats", S, 'STONE', dict(roughness=0.8), procedural='cracks',
   params=dict(c1=(0.82, 0.8, 0.76, 1), c2=(0.92, 0.91, 0.88, 1), crack=(0.55, 0.52, 0.48, 1), scale=2.5,
               width=0.03, bump=0.4))
_p('RED_CLAY_GROUND', "Red Clay Ground", S, 'STONE', dict(roughness=0.9), procedural='concrete',
   params=dict(c1=(0.3, 0.1, 0.04, 1), c2=(0.5, 0.2, 0.09, 1), bump=0.4, scale=6.0))
_p('PACKED_SNOW', "Packed Snow", S, 'STONE', dict(base_color=_rgb(0.85, 0.88, 0.92), roughness=0.6, subsurface=0.4,
   subsurface_scale=0.05), procedural='hammered', params=dict(scale=8.0), desc="Trodden snow with footprint-like dents")
for _k, _l, _c1, _c2, _grout, _extra in (
        ('RED_BRICK_WALL', "Red Brick Wall", (0.35, 0.09, 0.05), (0.5, 0.17, 0.09), (0.55, 0.53, 0.5), {}),
        ('WHITE_PAINTED_BRICK', "White Painted Brick", (0.78, 0.77, 0.74), (0.85, 0.84, 0.81), (0.7, 0.69, 0.66), {}),
        ('YELLOW_BRICK', "Yellow Stock Brick", (0.55, 0.42, 0.22), (0.7, 0.56, 0.32), (0.5, 0.48, 0.44), {}),
        ('GRAY_BRICK', "Gray Modern Brick", (0.2, 0.2, 0.2), (0.3, 0.29, 0.28), (0.12, 0.12, 0.12),
         dict(width=0.75, height=0.17)),
        ('STONE_BLOCK_WALL', "Stone Block Wall", (0.35, 0.33, 0.3), (0.5, 0.48, 0.44), (0.18, 0.17, 0.16),
         dict(scale=1.5, width=0.6, height=0.35, grout_size=0.025)),
        ('CINDER_BLOCK', "Cinder Block Wall", (0.42, 0.42, 0.41), (0.48, 0.48, 0.47), (0.35, 0.35, 0.34),
         dict(scale=2.5, width=0.5, height=0.25, grout_size=0.012))):
    _p(_k, _l, S, 'STONE', dict(roughness=0.85), procedural='tiles',
       params=dict(dict(c1=_c1 + (1,), c2=_c2 + (1,), grout=_grout + (1,), scale=4.0, width=0.5, height=0.21,
                        offset=0.5, grout_size=0.018), **_extra))
_p('PAVING_SLABS', "Paving Slabs", S, 'CONCRETE', dict(roughness=0.85), procedural='tiles',
   params=dict(c1=(0.45, 0.44, 0.42, 1), c2=(0.52, 0.51, 0.49, 1), grout=(0.2, 0.19, 0.18, 1), scale=2.0,
               grout_size=0.012))
_p('ROOF_TILES', "Clay Roof Tiles", S, 'CERAMIC', dict(roughness=0.7), procedural='tiles',
   params=dict(c1=(0.45, 0.13, 0.05, 1), c2=(0.6, 0.22, 0.1, 1), grout=(0.15, 0.05, 0.02, 1), scale=5.0,
               width=0.5, height=0.3, offset=0.5, grout_size=0.03))
_p('CONCRETE_WALL_PANELS', "Concrete Wall Panels", S, 'CONCRETE', dict(roughness=0.8), procedural='tiles',
   params=dict(c1=(0.5, 0.5, 0.48, 1), c2=(0.55, 0.55, 0.53, 1), grout=(0.25, 0.25, 0.24, 1), scale=0.8,
               width=0.5, height=0.25, grout_size=0.006))

# --- Glass & ice -----------------------------------------------------------------
_p('DIRTY_GLASS', "Dirty Window Glass", GL, 'GLASS', dict(base_color=_rgb(0.9, 0.9, 0.86), roughness=0.08, ior=1.52,
   transmission=1.0), procedural='concrete',
   params=dict(c1=(0.75, 0.73, 0.68, 1), c2=(0.95, 0.95, 0.93, 1), scale=4.0, bump=0.0), transparent=True,
   desc="Window glass with dust and grime haze")
_p('PEBBLED_GLASS', "Obscure Glass (Pebbled)", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.05, ior=1.52,
   transmission=1.0), procedural='hammered', params=dict(scale=40.0, depth=0.002), transparent=True,
   desc="Bathroom privacy glass")
_p('WET_GLASS', "Wet Glass (Droplets)", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.02, ior=1.52,
   transmission=1.0), procedural='hammered', params=dict(scale=18.0, depth=0.0015), transparent=True)
_p('HEADLIGHT_LENS', "Headlight Lens", GL, 'GLASS', dict(base_color=_rgb(1, 1, 1), roughness=0.01, ior=1.585,
   transmission=1.0), procedural='tread', params=dict(scale=40.0, size=(0.45, 0.45), alternate=False, edge=0.0,
                                                    depth=0.001, polish=0.0), transparent=True,
   desc="Prismatic dimpled lens of lamps and headlights")
_p('PRIVACY_GLASS', "Privacy Glass (Dark Tint)", GL, 'GLASS', dict(base_color=_rgb(0.05, 0.055, 0.06), roughness=0.0,
   ior=1.52, transmission=1.0), transparent=True)
_p('ICE_CUBE', "Ice Cube", GL, 'GLASS', dict(base_color=_rgb(0.95, 0.98, 1.0), roughness=0.03, ior=1.31,
   transmission=1.0), procedural='ice', transparent=True)
_p('GLASS_BLOCK', "Glass Block", GL, 'GLASS', dict(base_color=_rgb(0.85, 0.95, 0.95), roughness=0.03, ior=1.52,
   transmission=1.0), procedural='ridges', params=dict(axis='X', scale=18.0, depth=0.002, profile='SIN'),
   transparent=True)
_p('BULLETPROOF_GLASS', "Armored Glass", GL, 'GLASS', dict(base_color=_rgb(0.75, 0.92, 0.85), roughness=0.0,
   ior=1.55, transmission=1.0), transparent=True, desc="Thick laminated glass with a green tint")

# --- Liquids -------------------------------------------------------------------------
_p('RIVER_WATER', "River Water", L, 'LIQUID', dict(base_color=_rgb(0.55, 0.7, 0.6), roughness=0.02, ior=1.333,
   transmission=1.0), procedural='water', params=dict(scale=3.0, bump=0.25), transparent=True)
_p('SWAMP_WATER', "Swamp Water", L, 'LIQUID', dict(base_color=_rgb(0.12, 0.16, 0.05), roughness=0.08, ior=1.333,
   transmission=0.5, subsurface=0.3), procedural='water', params=dict(scale=2.0, bump=0.1), transparent=True)
_p('TROPICAL_WATER', "Tropical Sea", L, 'LIQUID', dict(base_color=_rgb(0.3, 0.85, 0.8), roughness=0.02, ior=1.333,
   transmission=1.0), procedural='water', params=dict(scale=1.2, bump=0.3), transparent=True)
_p('TOXIC_SLUDGE', "Toxic Sludge", L, 'LIQUID', dict(base_color=_rgb(0.3, 0.7, 0.05), roughness=0.15,
   subsurface=0.5, emission_color=_rgb(0.4, 1.0, 0.1), emission_strength=1.5), procedural='water',
   params=dict(scale=2.5, bump=0.4), desc="Glowing radioactive goo (games, sci-fi)")
_p('WET_PAINT_RED', "Wet Paint (Red)", L, 'LIQUID', dict(base_color=_rgb(0.6, 0.02, 0.02), roughness=0.05,
   coat_weight=0.5))
_p('MILKSHAKE', "Milkshake (Strawberry)", L, 'LIQUID', dict(base_color=_rgb(0.95, 0.6, 0.65), roughness=0.4,
   subsurface=1.0, subsurface_scale=0.1))
_p('ORANGE_SODA', "Orange Soda", L, 'LIQUID', dict(base_color=_rgb(1.0, 0.4, 0.02), roughness=0.02, ior=1.34,
   transmission=1.0), transparent=True)
_p('GASOLINE', "Gasoline", L, 'LIQUID', dict(base_color=_rgb(0.95, 0.85, 0.55), roughness=0.01, ior=1.41,
   transmission=1.0), procedural='iridescent', params=dict(scale=2.0, swirl=3.0, low=250.0, high=650.0),
   transparent=True)

# --- Fabric & leather -----------------------------------------------------------------
_p('CAMO_WOODLAND', "Camouflage (Woodland)", F, 'FABRIC', dict(roughness=0.9, sheen=0.3), procedural='camo',
   params=dict(colors=[(0.2, 0.22, 0.12, 1), (0.08, 0.12, 0.05, 1), (0.25, 0.17, 0.08, 1), (0.02, 0.02, 0.015, 1)],
               weave=180.0))
_p('CAMO_DESERT', "Camouflage (Desert)", F, 'FABRIC', dict(roughness=0.9, sheen=0.3), procedural='camo',
   params=dict(colors=[(0.68, 0.56, 0.38, 1), (0.52, 0.4, 0.25, 1), (0.36, 0.26, 0.16, 1)], scale=1.2,
               weave=180.0))
_p('CAMO_DIGITAL', "Digital Camo (Urban)", F, 'FABRIC', dict(roughness=0.85, sheen=0.3), procedural='camo',
   params=dict(colors=[(0.5, 0.5, 0.5, 1), (0.3, 0.3, 0.31, 1), (0.12, 0.12, 0.13, 1), (0.72, 0.72, 0.72, 1)],
               pixel=0.025, scale=2.5, weave=180.0))
_p('CAMO_SNOW', "Camouflage (Snow)", F, 'FABRIC', dict(roughness=0.9, sheen=0.3), procedural='camo',
   params=dict(colors=[(0.9, 0.9, 0.9, 1), (0.65, 0.67, 0.68, 1), (0.35, 0.37, 0.38, 1)], weave=180.0))
_p('TARTAN_RED', "Tartan (Red)", F, 'FABRIC', dict(roughness=0.9, sheen=0.15, sheen_roughness=0.6), procedural='plaid',
   params=dict(scale=2.0, stops=[(0.0, (0.4, 0.01, 0.015, 1)), (0.3, (0.015, 0.06, 0.025, 1)),
                                 (0.55, (0.4, 0.01, 0.015, 1)), (0.65, (0.008, 0.01, 0.04, 1)),
                                 (0.85, (0.75, 0.6, 0.08, 1)), (0.88, (0.4, 0.01, 0.015, 1))]))
_p('FLANNEL_BLUE', "Flannel Shirt (Blue)", F, 'FABRIC', dict(roughness=0.95, sheen=0.2, sheen_roughness=0.6),
   procedural='plaid', params=dict(scale=1.6, stops=[(0.0, (0.02, 0.05, 0.18, 1)), (0.45, (0.22, 0.3, 0.48, 1)),
                                                     (0.6, (0.01, 0.01, 0.015, 1)), (0.85, (0.02, 0.05, 0.18, 1))]))
_p('GINGHAM', "Gingham (Picnic)", F, 'FABRIC', dict(roughness=0.9, sheen=0.15, sheen_roughness=0.6), procedural='plaid',
   params=dict(scale=5.0, stops=[(0.0, (0.85, 0.85, 0.83, 1)), (0.5, (0.6, 0.02, 0.03, 1))]))
_p('WHITE_TSHIRT', "Cotton Jersey (White)", F, 'FABRIC', dict(base_color=_rgb(0.85, 0.85, 0.83), roughness=0.95,
   sheen=0.6), procedural='fabric', params=dict(scale=300.0, bump=0.15, gaps=0.15))
_p('BLACK_COTTON', "Black Cotton", F, 'FABRIC', dict(base_color=_rgb(0.02, 0.02, 0.022), roughness=0.95,
   sheen=0.25, sheen_roughness=0.5), procedural='fabric', params=dict(scale=200.0, bump=0.2))
_p('RED_VELVET', "Red Velvet (Curtain)", F, 'FABRIC', dict(base_color=_rgb(0.3, 0.01, 0.02), roughness=0.9,
   sheen=1.0, sheen_roughness=0.3))
_p('KNIT_WOOL', "Knitted Wool (Gray)", F, 'FABRIC', dict(base_color=_rgb(0.35, 0.35, 0.34), roughness=1.0, sheen=1.0),
   procedural='ridges', params=dict(axis='X', scale=45.0, depth=0.003, profile='SIN', shade=0.35, distortion=0.5))
_p('UPHOLSTERY_LINEN', "Upholstery Fabric (Gray)", F, 'FABRIC', dict(base_color=_rgb(0.32, 0.31, 0.3),
   roughness=0.95, sheen=0.6), procedural='fabric', params=dict(scale=70.0, bump=0.35, flecks=True))
_p('SADDLE_LEATHER', "Saddle Leather (Tan)", F, 'FABRIC', dict(base_color=_rgb(0.35, 0.16, 0.05), roughness=0.45,
   coat_weight=0.2), procedural='leather')
_p('RED_LEATHER', "Red Leather", F, 'FABRIC', dict(base_color=_rgb(0.35, 0.02, 0.02), roughness=0.4,
   coat_weight=0.2), procedural='leather')
_p('PERFORATED_LEATHER', "Perforated Car Seat Leather", F, 'FABRIC', dict(base_color=_rgb(0.03, 0.03, 0.03),
   roughness=0.5, sheen=0.2), procedural='tread',
   params=dict(scale=70.0, size=(0.18, 0.18), alternate=False, holes=True, edge=0.8, depth=0.0008))
_p('FAUX_FUR', "Faux Fur (Short)", F, 'FABRIC', dict(base_color=_rgb(0.55, 0.45, 0.35), roughness=1.0, sheen=1.0,
   sheen_roughness=0.8), procedural='speckle', params=dict(c1=(0.35, 0.27, 0.2, 1), c2=(0.7, 0.6, 0.48, 1),
                                                           scale=300.0, bump=0.5))
_p('DIRTY_SACKCLOTH', "Dirty Sackcloth", F, 'FABRIC', dict(base_color=_rgb(0.3, 0.24, 0.15), roughness=1.0,
   sheen=0.4), procedural='fabric', params=dict(scale=30.0, bump=0.7, gaps=0.7, flecks=True))

# --- Organic & food ---------------------------------------------------------------------
_p('SKIN_MEDIUM', "Skin (Medium)", O, 'ORGANIC', dict(base_color=_rgb(0.55, 0.33, 0.22), roughness=0.45,
   subsurface=0.2, subsurface_scale=0.012, coat_weight=0.1), procedural='skin')
_p('SKIN_PALE', "Skin (Pale)", O, 'ORGANIC', dict(base_color=_rgb(0.85, 0.68, 0.6), roughness=0.45, subsurface=0.25,
   subsurface_scale=0.015, coat_weight=0.1), procedural='skin')
_p('ZOMBIE_SKIN', "Zombie Skin", O, 'ORGANIC', dict(roughness=0.55, subsurface=0.15, subsurface_scale=0.01),
   procedural='veins', params=dict(c1=(0.25, 0.3, 0.2, 1), c2=(0.42, 0.45, 0.33, 1), line=(0.2, 0.08, 0.1, 1),
                                   scale=4.0), desc="Decaying greenish skin with dark veins (horror games)")
_p('REPTILE_SCALES', "Reptile Scales", O, 'ORGANIC', dict(roughness=0.4, coat_weight=0.3), procedural='cracks',
   params=dict(c1=(0.12, 0.2, 0.06, 1), c2=(0.3, 0.4, 0.12, 1), crack=(0.03, 0.05, 0.02, 1), scale=25.0,
               width=0.08, bump=0.7, cells=0.5), desc="Lizard / dragon / snake scales")
_p('DRAGON_SCALES_RED', "Dragon Scales (Red)", O, 'ORGANIC', dict(roughness=0.3, coat_weight=0.7, coat_roughness=0.1),
   procedural='cracks', params=dict(c1=(0.25, 0.02, 0.01, 1), c2=(0.55, 0.08, 0.02, 1), crack=(0.04, 0.0, 0.0, 1),
                                    scale=12.0, width=0.1, bump=1.0, cells=0.5))
_p('AGED_BONE', "Aged Bone", O, 'ORGANIC', dict(roughness=0.6, subsurface=0.1), procedural='concrete',
   params=dict(c1=(0.55, 0.47, 0.33, 1), c2=(0.8, 0.74, 0.6, 1), bump=0.2, scale=8.0, pores=0.1))
_p('DRY_GRASS', "Dry Grass (Ground)", O, 'ORGANIC', dict(roughness=0.85, sheen=0.4), procedural='speckle',
   params=dict(c1=(0.3, 0.24, 0.1, 1), c2=(0.6, 0.5, 0.25, 1), scale=150.0, bump=0.5))
_p('LUSH_GRASS', "Lush Grass (Ground)", O, 'ORGANIC', dict(roughness=0.75, sheen=0.5), procedural='speckle',
   params=dict(c1=(0.02, 0.1, 0.01, 1), c2=(0.12, 0.38, 0.04, 1), scale=220.0, bump=0.6))
_p('BREAD_CRUMB', "Bread (Crumb)", O, 'ORGANIC', dict(roughness=0.8, subsurface=0.3, subsurface_scale=0.01),
   procedural='concrete', params=dict(c1=(0.75, 0.6, 0.4, 1), c2=(0.9, 0.8, 0.62, 1), bump=0.6, scale=12.0,
                                     pores=0.45))
_p('SEALING_WAX', "Sealing Wax (Red)", O, 'ORGANIC', dict(base_color=_rgb(0.45, 0.02, 0.02), roughness=0.3,
   subsurface=0.3, subsurface_scale=0.005, coat_weight=0.3), procedural='clay', params=dict(bump=0.04))
_p('CORAL', "Coral (Pink)", O, 'ORGANIC', dict(base_color=_rgb(0.9, 0.45, 0.4), roughness=0.7, subsurface=0.4,
   subsurface_scale=0.01), procedural='concrete', params=dict(c1=(0.75, 0.35, 0.3, 1), c2=(0.95, 0.55, 0.48, 1),
                                                              bump=0.6, scale=25.0, pores=0.4))
_p('SLIMY_FLESH', "Slimy Flesh", O, 'ORGANIC', dict(roughness=0.15, subsurface=0.7, subsurface_scale=0.02,
   coat_weight=0.8, coat_roughness=0.05), procedural='veins',
   params=dict(c1=(0.45, 0.1, 0.12, 1), c2=(0.7, 0.3, 0.3, 1), line=(0.2, 0.02, 0.05, 1), scale=3.0),
   desc="Wet organic surface for creatures and horror")

# --- Ceramic & paint ----------------------------------------------------------------------
for _k, _l, _c in (
        ('WALL_WARM_WHITE', "Wall Paint (Warm White)", (0.82, 0.79, 0.72)),
        ('WALL_GREIGE', "Wall Paint (Greige)", (0.55, 0.52, 0.47)),
        ('WALL_SAGE', "Wall Paint (Sage Green)", (0.33, 0.4, 0.3)),
        ('WALL_TERRACOTTA', "Wall Paint (Terracotta)", (0.55, 0.22, 0.12)),
        ('WALL_NAVY', "Wall Paint (Navy)", (0.04, 0.06, 0.14)),
        ('WALL_CHARCOAL', "Wall Paint (Charcoal)", (0.06, 0.06, 0.065))):
    _p(_k, _l, C, 'CERAMIC', dict(base_color=_c + (1,), roughness=0.75, ior=1.5), procedural='hammered',
       params=dict(scale=400.0, depth=0.00015), desc="Interior matte wall paint with a fine roller texture")
_p('CHECKER_FLOOR', "Checkerboard Floor Tiles", C, 'CERAMIC', dict(roughness=0.15), procedural='tiles',
   params=dict(c1=(0.85, 0.85, 0.83, 1), c2=(0.85, 0.85, 0.83, 1), grout=(0.4, 0.4, 0.38, 1), scale=3.0,
               grout_size=0.008, checker=(0.02, 0.02, 0.022, 1)), desc="Classic black & white diner floor")
_p('POOL_MOSAIC', "Pool Mosaic Tiles", C, 'CERAMIC', dict(roughness=0.08), procedural='tiles',
   params=dict(c1=(0.05, 0.35, 0.65, 1), c2=(0.25, 0.65, 0.85, 1), grout=(0.8, 0.82, 0.82, 1), scale=25.0,
               grout_size=0.04))
_p('BATHROOM_TILES_BLUE', "Bathroom Tiles (Blue)", C, 'CERAMIC', dict(roughness=0.06), procedural='tiles',
   params=dict(c1=(0.15, 0.3, 0.45, 1), c2=(0.17, 0.33, 0.48, 1), grout=(0.75, 0.75, 0.73, 1), scale=8.0,
               grout_size=0.02))
_p('LARGE_TILES', "Large Format Tiles (Gray)", C, 'CERAMIC', dict(roughness=0.3), procedural='tiles',
   params=dict(c1=(0.42, 0.41, 0.39, 1), c2=(0.46, 0.45, 0.43, 1), grout=(0.3, 0.3, 0.29, 1), scale=1.2,
               width=0.5, height=0.5, offset=0.5, grout_size=0.006))
_p('PORCELAIN_WHITE', "Sanitary Porcelain (White)", C, 'CERAMIC', dict(base_color=_rgb(0.9, 0.9, 0.88),
   roughness=0.04, coat_weight=1.0, coat_roughness=0.01, subsurface=0.05), desc="Sinks, toilets, bathtubs")
_p('MUG_GLAZE_RED', "Glazed Mug (Red)", C, 'CERAMIC', dict(base_color=_rgb(0.5, 0.03, 0.02), roughness=0.08,
   coat_weight=1.0, coat_roughness=0.02))
_p('GLOSSY_BLACK_CERAMIC', "Glossy Black Ceramic", C, 'CERAMIC', dict(base_color=_rgb(0.01, 0.01, 0.011),
   roughness=0.05, coat_weight=1.0, coat_roughness=0.01))
_p('EPOXY_FLOOR', "Epoxy Floor Coating (Gray)", C, 'CERAMIC', dict(roughness=0.25, coat_weight=0.6,
   coat_roughness=0.05), procedural='speckle',
   params=dict(c1=(0.3, 0.31, 0.32, 1), c2=(0.42, 0.43, 0.44, 1), scale=90.0, bump=0.02),
   desc="Garage / factory floor coating with fine flakes")
_p('ROAD_PAINT', "Road Marking Paint", C, 'CERAMIC', dict(base_color=_rgb(0.85, 0.85, 0.82), roughness=0.6),
   procedural='speckle', params=dict(c1=(0.7, 0.7, 0.68, 1), c2=(0.9, 0.9, 0.88, 1), scale=300.0, bump=0.3),
   desc="Reflective road paint with glass beads")
_p('HAZARD_STRIPES', "Hazard Stripes (Yellow/Black)", C, 'CERAMIC', dict(roughness=0.45), procedural='stripes',
   desc="Warning stripes: use the Wear tab for chipped edges")
_p('HAZARD_RED_WHITE', "Hazard Stripes (Red/White)", C, 'CERAMIC', dict(roughness=0.4), procedural='stripes',
   params=dict(c1=(0.7, 0.02, 0.02, 1), c2=(0.85, 0.85, 0.83, 1)))
_p('STRIPED_WALLPAPER', "Striped Wallpaper", C, 'CERAMIC', dict(roughness=0.7, sheen=0.2), procedural='stripes',
   params=dict(angle=0.0, scale=8.0, ratio=0.6, c1=(0.55, 0.6, 0.5, 1), c2=(0.72, 0.74, 0.66, 1)))

# --- Light & sci-fi ---------------------------------------------------------------------------
_p('COOLING_LAVA', "Cooling Lava Rock", E, 'EMISSION', dict(roughness=0.85), procedural='lava',
   params=dict(c1=(0.02, 0.015, 0.012, 1), c2=(0.5, 0.04, 0.0, 1), c3=(1.0, 0.4, 0.05, 1), strength=4.0, scale=4.0),
   finish=None, desc="Mostly cooled black crust with glowing cracks")
_neon('WARNING_LIGHT_RED', "Warning Light (Red)", _rgb(1.0, 0.03, 0.01), 25.0)
_neon('AMBER_BEACON', "Amber Beacon", _rgb(1.0, 0.45, 0.0), 20.0)
_neon('LIGHTSABER_CORE', "Energy Blade Core", _rgb(0.9, 0.95, 1.0), 60.0)
_p('SCIFI_PANEL_GREEN', "Sci-Fi Panel (Green)", E, 'EMISSION', dict(base_color=_rgb(0.12, 0.13, 0.14), metallic=0.8,
   roughness=0.32), procedural='scifi', params=dict(color=(0.1, 1.0, 0.25, 1)))
_p('SCIFI_PANEL_PURPLE', "Sci-Fi Panel (Purple)", E, 'EMISSION', dict(base_color=_rgb(0.1, 0.1, 0.12), metallic=0.8,
   roughness=0.3), procedural='scifi', params=dict(color=(0.6, 0.1, 1.0, 1), square=True, scale=2.0))
_p('TRON_GRID_CYAN', "Tron Grid (Cyan)", E, 'EMISSION', dict(base_color=_rgb(0.01, 0.012, 0.02), metallic=0.5,
   roughness=0.2), procedural='scifi', params=dict(color=(0.05, 0.85, 1.0, 1), scale=4.0, strength=12.0,
                                                    square=True))
_p('MATRIX_SCREEN', "LED Screen (Green)", E, 'EMISSION', dict(base_color=_rgb(0.01, 0.01, 0.01), roughness=0.2),
   procedural='scifi', params=dict(color=(0.1, 1.0, 0.2, 1), scale=60.0, strength=5.0, mortar=0.08, flat=True))
_p('HOLOGRAM_GREEN', "Hologram (Green)", E, 'EMISSION', dict(base_color=_rgb(0.15, 1.0, 0.35)),
   procedural='hologram', npr=True, transparent=True, desc="Green sci-fi hologram")
_p('FORCE_FIELD_PURPLE', "Force Field (Purple)", E, 'EMISSION', dict(base_color=_rgb(0.65, 0.2, 1.0)),
   procedural='forcefield', npr=True, transparent=True, desc="Transparent purple energy shield")
_p('MAGIC_CRYSTAL_BLUE', "Magic Crystal (Blue)", E, 'EMISSION', dict(base_color=_rgb(0.3, 0.6, 1.0), roughness=0.05,
   transmission=0.7, ior=1.544, emission_color=_rgb(0.2, 0.55, 1.0), emission_strength=4.0), transparent=True,
   desc="Glowing fantasy crystal (mana, power-ups)")
_p('PORTAL_SWIRL', "Portal Energy", E, 'EMISSION', dict(base_color=_rgb(0, 0, 0)), procedural='plasma',
   params=dict(c1=(0.15, 0.0, 0.3, 1), c2=(0.1, 0.8, 0.6, 1), c3=(0.9, 1.0, 0.95, 1), strength=10.0))

# --- Stylized / NPR -------------------------------------------------------------------------
_toon('TOON_RED', "Toon Red", _rgb(0.85, 0.08, 0.06), bands=2, shadow=(0.5, 0.35, 0.5, 1), rim=0.3)
_toon('TOON_BLUE', "Toon Blue", _rgb(0.1, 0.35, 0.9), bands=2, shadow=(0.4, 0.4, 0.65, 1), rim=0.3)
_toon('TOON_WOOD', "Toon Wood", _rgb(0.6, 0.35, 0.15), bands=2, shadow=(0.55, 0.4, 0.45, 1), paint=0.08)
_toon('TOON_STONE', "Toon Stone", _rgb(0.55, 0.55, 0.58), bands=3, shadow=(0.4, 0.42, 0.55, 1), paint=0.1)
_toon('TOON_LEAVES', "Toon Leaves", _rgb(0.25, 0.6, 0.15), bands=2, shadow=(0.25, 0.4, 0.45, 1), paint=0.12)
_toon('TOON_METAL', "Toon Steel", _rgb(0.6, 0.63, 0.68), bands=3, shadow=(0.25, 0.27, 0.38, 1), spec=1.0,
      spec_size=0.65, rim=0.5)
_toon('ANIME_BLACK_HAIR', "Anime Hair (Black)", _rgb(0.04, 0.04, 0.06), bands=2, shadow=(0.6, 0.6, 0.8, 1), spec=1.0,
      spec_size=0.75, rim=0.5)
_toon('ANIME_SILVER_HAIR', "Anime Hair (Silver)", _rgb(0.85, 0.87, 0.92), bands=2, shadow=(0.55, 0.55, 0.75, 1),
      spec=1.0, spec_size=0.75, rim=0.4)
_toon('ANIME_GREEN_EYES', "Anime Eyes (Green)", _rgb(0.15, 0.65, 0.3), bands=2, shadow=(0.5, 0.6, 0.6, 1), spec=1.0,
      spec_size=0.85)
_toon('TOON_SLIME', "Toon Slime", _rgb(0.3, 0.85, 0.95), bands=2, shadow=(0.3, 0.45, 0.8, 1), spec=1.0,
      spec_size=0.8, rim=0.7)

# --- Game dev & utility ------------------------------------------------------------------------
U = 'GAMEDEV'
for _k, _l, _c in (('PROTO_ORANGE', "Prototype Grid (Orange)", (0.8, 0.28, 0.04)),
                   ('PROTO_GRAY', "Prototype Grid (Gray)", (0.32, 0.32, 0.32)),
                   ('PROTO_DARK', "Prototype Grid (Dark)", (0.06, 0.06, 0.065)),
                   ('PROTO_GREEN', "Prototype Grid (Green)", (0.12, 0.45, 0.1)),
                   ('PROTO_BLUE', "Prototype Grid (Blue)", (0.06, 0.2, 0.6)),
                   ('PROTO_PURPLE', "Prototype Grid (Purple)", (0.3, 0.08, 0.55))):
    _p(_k, _l, U, 'CUSTOM', dict(base_color=_c + (1,), roughness=0.6), procedural='grid',
       desc="Grey-box / level blockout grid: 1 m major and 25 cm minor lines on every face, stays in real scale")
_p('PROTO_GRID_2M', "Prototype Grid (2 m, Light)", U, 'CUSTOM', dict(base_color=_rgb(0.6, 0.6, 0.6), roughness=0.6),
   procedural='grid', params=dict(size=2.0, line=(0.15, 0.15, 0.15, 1)))
_p('UV_CHECKER', "UV Checker", U, 'CUSTOM', dict(base_color=_rgb(0.5, 0.5, 0.5), roughness=0.5), procedural='grid',
   params=dict(uv=True, cells=10.0), desc="Checks UV stretching and seams; the tint shows U (red) and V (green)")
_p('VERTEX_COLOR', "Vertex Color (PBR)", U, 'CUSTOM', dict(roughness=0.6), procedural='vertex_color',
   desc="Uses the mesh's active colour attribute as base colour (vertex paint, imported game models)")
_p('NORMAL_DEBUG', "Normal Debug (Unlit)", U, 'CUSTOM', dict(base_color=_rgb(0.5, 0.5, 1.0)),
   procedural='normal_debug', npr=True, desc="Shows world normals as colour: find flipped faces and shading errors")
_p('INVISIBLE', "Invisible (Collider)", U, 'CUSTOM', dict(base_color=_rgb(1, 1, 1)), procedural='invisible', npr=True,
   transparent=True, desc="Completely transparent: colliders, blockers, helper objects")
_p('HOLDOUT', "Holdout (Matte Cutout)", U, 'CUSTOM', dict(base_color=_rgb(0, 0, 0)), procedural='holdout', npr=True,
   desc="Cuts the object out of the render as transparent alpha (compositing, AR)")
_p('BLOCKOUT_WHITE', "Blockout White (Matte)", U, 'CUSTOM', dict(base_color=_rgb(0.7, 0.7, 0.7), roughness=0.8),
   desc="Neutral matte material for blockouts and lighting tests")
_p('COLLISION_DEBUG', "Collision Debug (Red Glass)", U, 'CUSTOM', dict(base_color=_rgb(1.0, 0.1, 0.05),
   roughness=0.4, transmission=0.85, ior=1.05, emission_color=_rgb(1.0, 0.05, 0.02), emission_strength=0.3),
   transparent=True, desc="See-through red for collision / trigger volumes")
_p('TRIGGER_DEBUG', "Trigger Volume (Green Glass)", U, 'CUSTOM', dict(base_color=_rgb(0.1, 1.0, 0.2), roughness=0.4,
   transmission=0.85, ior=1.05, emission_color=_rgb(0.05, 1.0, 0.1), emission_strength=0.3), transparent=True)


# ---------------------------------------------------------------------------
# Node building helpers
# ---------------------------------------------------------------------------

class TreeBuilder:
    """Small helper that adds nodes/links without touching existing ones."""

    def __init__(self, mat):
        self.mat = mat
        self.tree = utils.ensure_node_tree(mat)
        self.nodes = self.tree.nodes
        self.links = self.tree.links

    def node(self, idname, location, **props):
        node = self.nodes.new(idname)
        node.location = location
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def link(self, from_socket, to_socket):
        if from_socket is not None and to_socket is not None:
            self.links.new(from_socket, to_socket)

    def feed(self, value, to_socket):
        """Link a socket or set a constant default value."""
        if to_socket is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.link(value, to_socket)
        else:
            to_socket.default_value = value

    @staticmethod
    def inp(node, name, value=None):
        sock = node.inputs.get(name)
        if sock is not None and value is not None:
            sock.default_value = value
        return sock

    def ramp(self, location, stops, interpolation='LINEAR'):
        node = self.node('ShaderNodeValToRGB', location)
        node.color_ramp.interpolation = interpolation
        elements = node.color_ramp.elements
        while len(elements) > 1:
            elements.remove(elements[-1])
        elements[0].position, elements[0].color = stops[0]
        for pos, color in stops[1:]:
            el = elements.new(pos)
            el.color = color
        return node

    def coord(self, location, output="Object"):
        tc = self.node('ShaderNodeTexCoord', location)
        return tc.outputs.get(output) or tc.outputs[0]

    def math(self, op, a, b=0.0, location=(0, 0), clamp=False):
        node = self.node('ShaderNodeMath', location, operation=op, use_clamp=clamp)
        self.feed(a, node.inputs[0])
        self.feed(b, node.inputs[1])
        return node.outputs[0]

    def mix(self, blend, fac, a, b, location=(0, 0)):
        """Colour mix (ShaderNodeMix in RGBA mode) -> output socket."""
        node = self.node('ShaderNodeMix', location)
        node.data_type = 'RGBA'
        node.blend_type = blend
        fac_in = next(s for s in node.inputs if s.type == 'VALUE' and s.name == "Factor")
        colors = [s for s in node.inputs if s.type == 'RGBA']
        self.feed(fac, fac_in)
        self.feed(a, colors[0])
        self.feed(b, colors[1])
        return next(s for s in node.outputs if s.type == 'RGBA')

    def rgb(self, color, location, label="Color"):
        node = self.node('ShaderNodeRGB', location)
        node.outputs[0].default_value = color
        node.label = label
        return node.outputs[0]

    def noise(self, vec, location, scale=5.0, detail=2.0, roughness=0.5, distortion=0.0):
        node = self.node('ShaderNodeTexNoise', location)
        self.inp(node, "Scale", scale)
        self.inp(node, "Detail", detail)
        self.inp(node, "Roughness", roughness)
        self.inp(node, "Distortion", distortion)
        self.link(vec, node.inputs["Vector"])
        return node

    def voronoi(self, vec, location, scale=5.0, feature='F1', randomness=1.0):
        node = self.node('ShaderNodeTexVoronoi', location)
        node.feature = feature
        self.inp(node, "Scale", scale)
        self.inp(node, "Randomness", randomness)
        self.link(vec, node.inputs["Vector"])
        return node

    def bump(self, height, strength, location, target, distance=None):
        node = self.node('ShaderNodeBump', location)
        self.inp(node, "Strength", strength)
        if distance is not None:
            self.inp(node, "Distance", distance)
        self.link(height, node.inputs["Height"])
        self.link(node.outputs["Normal"], target)
        return node

    def shade_value(self, location, normal=None):
        """Diffuse lighting -> Shader to RGB -> luminance value socket (EEVEE)."""
        x, y = location
        diffuse = self.node('ShaderNodeBsdfDiffuse', (x - 400, y))
        self.inp(diffuse, "Color", (1, 1, 1, 1))
        if normal is not None:
            self.link(normal, diffuse.inputs.get("Normal"))
        s2rgb = self.node('ShaderNodeShaderToRGB', (x - 200, y))
        self.link(diffuse.outputs[0], s2rgb.inputs[0])
        bw = self.node('ShaderNodeRGBToBW', (x, y))
        self.link(s2rgb.outputs["Color"], bw.inputs[0])
        return bw.outputs[0]

    def spec_value(self, location, roughness=0.15):
        x, y = location
        glossy = self.node('ShaderNodeBsdfGlossy', (x - 400, y))
        self.inp(glossy, "Color", (1, 1, 1, 1))
        self.inp(glossy, "Roughness", roughness)
        s2rgb = self.node('ShaderNodeShaderToRGB', (x - 200, y))
        self.link(glossy.outputs[0], s2rgb.inputs[0])
        bw = self.node('ShaderNodeRGBToBW', (x, y))
        self.link(s2rgb.outputs["Color"], bw.inputs[0])
        return bw.outputs[0]

    def replace_surface(self, ctx, shader_socket):
        """Remove the Principled BSDF and drive the output with our own shader."""
        principled = ctx["principled"]
        if principled is not None:
            self.nodes.remove(principled)
            ctx["principled"] = None
        self.link(shader_socket, ctx["output"].inputs["Surface"])


def _sock(ctx, key):
    return utils.find_socket(ctx["principled"], key)


def _base(ctx, default=(0.8, 0.8, 0.8, 1)):
    return tuple(ctx["values"].get("base_color", default))


def _scale(color, f):
    return (color[0] * f, color[1] * f, color[2] * f, 1.0)


def _tint(a, b):
    return (a[0] * b[0], a[1] * b[1], a[2] * b[2], 1.0)


# ---------------------------------------------------------------------------
# Physically based procedural builders (keep the Principled BSDF)
# ---------------------------------------------------------------------------

def _build_brushed(b, ctx, params):
    vec = b.coord((-1100, 0))
    mapping = b.node('ShaderNodeMapping', (-900, 0))
    b.inp(mapping, "Scale", (1.0, 1.0, 80.0))
    b.link(vec, mapping.inputs["Vector"])
    noise = b.noise(mapping.outputs["Vector"], (-700, 0), scale=6.0, detail=8.0)
    r = ctx["values"].get("roughness", 0.3)
    ramp = b.ramp((-450, 0), [(0.35, _scale((1, 1, 1, 1), r * 0.7)), (0.65, _scale((1, 1, 1, 1), r * 1.3))])
    b.link(noise.outputs["Fac"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'roughness'))


def _build_wood(b, ctx, params):
    dark = params.get("dark", (0.12, 0.05, 0.02, 1))
    light = params.get("light", (0.45, 0.24, 0.11, 1))
    vec = b.coord((-1200, 0))
    mapping = b.node('ShaderNodeMapping', (-1000, 0))
    b.inp(mapping, "Location", (0.37, 0.81, 0.0))  # move the pith off-centre
    b.inp(mapping, "Scale", (1.0, 1.0, 0.25))
    b.link(vec, mapping.inputs["Vector"])
    wave = b.node('ShaderNodeTexWave', (-780, 100))
    wave.wave_type = 'RINGS'
    wave.rings_direction = 'Z'
    b.inp(wave, "Scale", params.get("scale", 2.5))
    b.inp(wave, "Distortion", 6.0)
    b.inp(wave, "Detail", 3.0)
    b.link(mapping.outputs["Vector"], wave.inputs["Vector"])
    ramp = b.ramp((-520, 150), [(0.0, dark), (1.0, light)])
    b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
    # fibres: noise stretched along the trunk axis (Z) -> fine grain lines and pores
    fmap = b.node('ShaderNodeMapping', (-1000, -300))
    b.inp(fmap, "Scale", (90.0, 90.0, 1.5))
    b.link(vec, fmap.inputs["Vector"])
    fibre = b.noise(fmap.outputs["Vector"], (-780, -300), scale=3.0, detail=6.0, roughness=0.7)
    col = b.mix('MULTIPLY', 0.35, ramp.outputs["Color"], fibre.outputs["Fac"], (-300, 150))
    b.link(col, _sock(ctx, 'base_color'))
    r = ctx["values"].get("roughness", 0.5)
    rough = b.math('MULTIPLY_ADD', fibre.outputs["Fac"], r * 0.4, (-300, -50), clamp=True)
    b.feed(r * 0.8, rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    height = b.math('MULTIPLY_ADD', fibre.outputs["Fac"], 0.3, (-520, -300))
    b.link(wave.outputs["Fac"], height.node.inputs[2])
    b.bump(height, params.get("bump", 0.08), (-250, -300), _sock(ctx, 'normal'))


def _build_concrete(b, ctx, params):
    c1 = params.get("c1", (0.3, 0.3, 0.29, 1))
    c2 = params.get("c2", (0.55, 0.55, 0.53, 1))
    vec = b.coord((-1000, 0))
    scale = params.get("scale", 25.0)
    noise = b.noise(vec, (-780, 100), scale=scale, detail=12.0, roughness=0.65)
    ramp = b.ramp((-520, 150), [(0.3, c1), (0.75, c2)])
    b.link(noise.outputs["Fac"], ramp.inputs["Fac"])
    stains = b.noise(vec, (-780, 350), scale=0.8, detail=4.0)
    stain_ramp = b.ramp((-520, 400), [(0.35, (0.82, 0.82, 0.82, 1)), (0.65, (1, 1, 1, 1))])
    b.link(stains.outputs["Fac"], stain_ramp.inputs["Fac"])
    col = b.mix('MULTIPLY', 1.0, ramp.outputs["Color"], stain_ramp.outputs["Color"], (-300, 250))
    height = noise.outputs["Fac"]
    pores = params.get("pores", 0.0)
    if pores:
        vor = b.voronoi(vec, (-780, -350), scale=scale * 6.0)
        hole = b.math('LESS_THAN', vor.outputs["Distance"], 0.1 + pores * 0.25, (-560, -350))
        col = b.mix('MIX', hole, col, _scale(c1, 0.55), (-150, 250))
        height = b.math('MULTIPLY_ADD', hole, -0.6, (-400, -300))
        b.link(noise.outputs["Fac"], height.node.inputs[2])
    b.link(col, _sock(ctx, 'base_color'))
    b.bump(height, params.get("bump", 0.3), (-250, -250), _sock(ctx, 'normal'))


def _build_speckle(b, ctx, params):
    """Granite / asphalt / sand: fine voronoi speckles over noise."""
    vec = b.coord((-1100, 0))
    vor = b.voronoi(vec, (-850, 150), scale=params.get("scale", 60.0))
    noise = b.noise(vec, (-850, -150), scale=params.get("scale", 60.0) * 0.2, detail=6.0)
    mixed = b.mix('MIX', 0.5, vor.outputs["Color"], noise.outputs["Fac"], (-620, 50))
    bw = b.node('ShaderNodeRGBToBW', (-460, 50))
    b.link(mixed, bw.inputs[0])
    ramp = b.ramp((-300, 150), [(0.25, params.get("c1", (0.1, 0.1, 0.1, 1))),
                                (0.75, params.get("c2", (0.7, 0.7, 0.7, 1)))])
    b.link(bw.outputs[0], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'base_color'))
    b.bump(bw.outputs[0], params.get("bump", 0.1), (-250, -300), _sock(ctx, 'normal'))


def _build_marble(b, ctx, params):
    base = params.get("base", (0.92, 0.92, 0.9, 1))
    vein = params.get("vein", (0.35, 0.35, 0.36, 1))
    vec = b.coord((-1000, 0))
    wave = b.node('ShaderNodeTexWave', (-780, 100))
    b.inp(wave, "Scale", 1.5)
    b.inp(wave, "Distortion", 14.0)
    b.inp(wave, "Detail", 10.0)
    b.inp(wave, "Detail Roughness", 0.7)
    b.link(vec, wave.inputs["Vector"])
    ramp = b.ramp((-520, 150), [(0.0, vein), (0.12, base)])
    b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
    fine = b.node('ShaderNodeTexWave', (-780, -200))
    b.inp(fine, "Scale", 4.0)
    b.inp(fine, "Distortion", 22.0)
    b.inp(fine, "Detail", 12.0)
    b.inp(fine, "Detail Roughness", 0.75)
    b.link(vec, fine.inputs["Vector"])
    fine_mask = b.ramp((-520, -200), [(0.0, (0.45, 0.45, 0.45, 1)), (0.05, (0, 0, 0, 1))])
    b.link(fine.outputs["Fac"], fine_mask.inputs["Fac"])
    col = b.mix('MIX', fine_mask.outputs["Color"], ramp.outputs["Color"], vein, (-300, 150))
    b.link(col, _sock(ctx, 'base_color'))


def _build_fabric(b, ctx, params):
    vec = b.coord((-1100, 0), "UV")
    scale = params.get("scale", 120.0)
    wave_x = b.node('ShaderNodeTexWave', (-800, 100))
    wave_y = b.node('ShaderNodeTexWave', (-800, -150))
    wave_y.bands_direction = 'Y'
    for w in (wave_x, wave_y):
        b.inp(w, "Scale", scale)
        b.inp(w, "Distortion", 0.0)
        b.link(vec, w.inputs["Vector"])
    weave = b.math('MULTIPLY', wave_x.outputs["Fac"], wave_y.outputs["Fac"], (-560, 0))
    b.bump(weave, params.get("bump", 0.25), (-300, -200), _sock(ctx, 'normal'))
    base = _base(ctx)
    shade = b.math('MULTIPLY_ADD', weave, params.get("gaps", 0.35), (-450, 200), clamp=True)
    b.feed(1.0 - params.get("gaps", 0.35), shade.node.inputs[2])
    col = b.mix('MULTIPLY', 1.0, base, shade, (-250, 200))
    if params.get("flecks"):
        vor = b.voronoi(b.coord((-800, 400)), (-600, 400), scale=180.0)
        col = b.mix('OVERLAY', 0.5, col, vor.outputs["Color"], (-100, 250))
    b.link(col, _sock(ctx, 'base_color'))


def _build_leather(b, ctx, params):
    vec = b.coord((-1000, 0))
    vor = b.voronoi(vec, (-780, 0), scale=60.0)
    b.bump(vor.outputs["Distance"], 0.18, (-300, -200), _sock(ctx, 'normal'))
    r = ctx["values"].get("roughness", 0.55)
    ramp = b.ramp((-520, 150), [(0.0, _scale((1, 1, 1, 1), r * 0.8)), (1.0, _scale((1, 1, 1, 1), min(1.0, r * 1.2)))])
    b.link(vor.outputs["Distance"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'roughness'))


def _build_water(b, ctx, params):
    vec = b.coord((-1000, 0))
    noise = b.noise(vec, (-780, 0), scale=params.get("scale", 4.0), detail=6.0)
    b.bump(noise.outputs["Fac"], params.get("bump", 0.2), (-300, -200), _sock(ctx, 'normal'))


def _build_rust(b, ctx, params):
    """Mask based rust / patina over a metal: mask drives colour, metallic and roughness."""
    vec = b.coord((-1300, 0))
    noise = b.noise(vec, (-1100, 0), scale=4.0, detail=12.0, roughness=0.7)
    amount = params.get("amount", 0.5)
    mask = b.ramp((-880, 0), [(max(0.0, 0.62 - amount * 0.3), (0, 0, 0, 1)),
                              (min(1.0, 0.68 - amount * 0.3 + 0.08), (1, 1, 1, 1))])
    b.link(noise.outputs["Fac"], mask.inputs["Fac"])
    detail = b.noise(vec, (-1100, -300), scale=40.0, detail=4.0)
    rust_col = b.mix('MIX', detail.outputs["Fac"], params.get("rust", (0.3, 0.1, 0.03, 1)),
                     params.get("rust2", (0.5, 0.2, 0.06, 1)), (-650, 250))
    col = b.mix('MIX', mask.outputs["Color"], _base(ctx), rust_col, (-420, 250))
    b.link(col, _sock(ctx, 'base_color'))
    metal = b.math('SUBTRACT', 1.0, mask.outputs["Color"], (-420, 0), clamp=True)
    b.link(metal, _sock(ctx, 'metallic'))
    rough = b.math('MULTIPLY_ADD', mask.outputs["Color"], 0.55, (-420, -150), clamp=True)
    b.feed(ctx["values"].get("roughness", 0.35), rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    b.bump(detail.outputs["Fac"], 0.15, (-250, -350), _sock(ctx, 'normal'))


def _build_hammered(b, ctx, params):
    """Round dents: hammered metal, orange peel, casing textures (scale/depth in metres)."""
    vec = b.coord((-900, 0))
    vor = b.voronoi(vec, (-700, -100), scale=params.get("scale", 12.0), feature='SMOOTH_F1')
    if "depth" in params:
        b.bump(vor.outputs["Distance"], 1.0, (-300, -250), _sock(ctx, 'normal'), distance=params["depth"])
    else:
        b.bump(vor.outputs["Distance"], 0.35, (-300, -250), _sock(ctx, 'normal'))


def _build_galvanized(b, ctx, params):
    vec = b.coord((-1000, 0))
    vor = b.voronoi(vec, (-780, 0), scale=8.0)
    ramp = b.ramp((-520, 0), [(0.0, (0.25, 0.25, 0.25, 1)), (1.0, (0.45, 0.45, 0.45, 1))])
    bw = b.node('ShaderNodeRGBToBW', (-650, 0))
    b.link(vor.outputs["Color"], bw.inputs[0])
    b.link(bw.outputs[0], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'roughness'))


def _build_flakes(b, ctx, params):
    vec = b.coord((-1000, 0))
    vor = b.voronoi(vec, (-780, -150), scale=900.0)
    bump = b.node('ShaderNodeBump', (-400, -250))
    b.inp(bump, "Strength", 0.12)
    bw = b.node('ShaderNodeRGBToBW', (-600, -150))
    b.link(vor.outputs["Color"], bw.inputs[0])
    b.link(bw.outputs[0], bump.inputs["Height"])
    b.link(bump.outputs["Normal"], _sock(ctx, 'normal'))  # coat keeps its own smooth normal


def _build_carbon(b, ctx, params):
    vec = b.coord((-1100, 0), "UV")
    mapping = b.node('ShaderNodeMapping', (-900, 0))
    b.inp(mapping, "Rotation", (0.0, 0.0, 0.785398))
    b.link(vec, mapping.inputs["Vector"])
    checker = b.node('ShaderNodeTexChecker', (-700, 100))
    b.inp(checker, "Scale", 60.0)
    b.inp(checker, "Color1", (0.03, 0.03, 0.035, 1))
    b.inp(checker, "Color2", (0.08, 0.08, 0.09, 1))
    b.link(mapping.outputs["Vector"], checker.inputs["Vector"])
    b.link(checker.outputs["Color"], _sock(ctx, 'base_color'))
    b.bump(checker.outputs["Fac"], 0.1, (-350, -250), _sock(ctx, 'normal'))


def _build_brick(b, ctx, params):
    vec = _box_coords(b, (-1000, 0))
    brick = b.node('ShaderNodeTexBrick', (-750, 100))
    b.inp(brick, "Color1", (0.45, 0.12, 0.06, 1))
    b.inp(brick, "Color2", (0.3, 0.08, 0.04, 1))
    b.inp(brick, "Mortar", (0.55, 0.53, 0.5, 1))
    b.inp(brick, "Scale", 4.0)
    b.inp(brick, "Mortar Size", 0.02)
    b.link(vec, brick.inputs["Vector"])
    noise = b.noise(vec, (-750, -250), scale=30.0, detail=6.0)
    col = b.mix('MULTIPLY', 0.35, brick.outputs["Color"], noise.outputs["Color"], (-450, 150))
    b.link(col, _sock(ctx, 'base_color'))
    height = b.math('SUBTRACT', 1.0, brick.outputs["Fac"], (-450, -150))
    b.bump(height, 0.6, (-250, -300), _sock(ctx, 'normal'))


def _build_terrazzo(b, ctx, params):
    vec = b.coord((-1100, 0))
    vor = b.voronoi(vec, (-850, 100), scale=18.0)
    chips = b.math('LESS_THAN', vor.outputs["Distance"], 0.28, (-620, 0))
    col = b.mix('MIX', chips, (0.85, 0.84, 0.8, 1), vor.outputs["Color"], (-400, 150))
    b.link(col, _sock(ctx, 'base_color'))


def _build_veins(b, ctx, params):
    """Turquoise / jade: soft colour variation with dark matrix veins."""
    vec = b.coord((-1200, 0))
    noise = b.noise(vec, (-1000, 150), scale=params.get("scale", 3.0), detail=8.0)
    col = b.ramp((-760, 200), [(0.3, params.get("c1", (0.1, 0.6, 0.6, 1))),
                               (0.7, params.get("c2", (0.25, 0.78, 0.72, 1)))])
    b.link(noise.outputs["Fac"], col.inputs["Fac"])
    if "line" in params:
        vor = b.voronoi(vec, (-1000, -150), scale=params.get("scale", 3.0) * 2.5, feature='DISTANCE_TO_EDGE')
        line = b.math('LESS_THAN', vor.outputs["Distance"], 0.025, (-760, -100))
        final = b.mix('MIX', line, col.outputs["Color"], params["line"], (-500, 150))
        b.bump(line, 0.2, (-300, -250), _sock(ctx, 'normal'))
        if params.get("glow"):
            b.link(b.mix('MULTIPLY', 1.0, params["line"], line, (-500, -50)), _sock(ctx, 'emission_color'))
            strength = _sock(ctx, 'emission_strength')
            if strength is not None:
                strength.default_value = params["glow"]
    else:
        final = col.outputs["Color"]
    b.link(final, _sock(ctx, 'base_color'))


def _build_lapis(b, ctx, params):
    vec = b.coord((-1200, 0))
    noise = b.noise(vec, (-1000, 150), scale=5.0, detail=8.0)
    col = b.ramp((-760, 200), [(0.3, (0.02, 0.05, 0.35, 1)), (0.7, (0.08, 0.18, 0.65, 1))])
    b.link(noise.outputs["Fac"], col.inputs["Fac"])
    vor = b.voronoi(vec, (-1000, -150), scale=80.0)
    flecks = b.math('LESS_THAN', vor.outputs["Distance"], 0.08, (-760, -100))
    final = b.mix('MIX', flecks, col.outputs["Color"], (0.9, 0.7, 0.3, 1), (-500, 150))
    b.link(final, _sock(ctx, 'base_color'))
    b.link(flecks, _sock(ctx, 'metallic'))


def _build_malachite(b, ctx, params):
    vec = b.coord((-1100, 0))
    wave = b.node('ShaderNodeTexWave', (-850, 100))
    wave.wave_type = 'RINGS'
    b.inp(wave, "Scale", 4.0)
    b.inp(wave, "Distortion", 8.0)
    b.inp(wave, "Detail", 4.0)
    b.link(vec, wave.inputs["Vector"])
    ramp = b.ramp((-600, 150), [(0.0, (0.0, 0.12, 0.05, 1)), (0.5, (0.05, 0.45, 0.2, 1)),
                                (1.0, (0.2, 0.7, 0.4, 1))])
    b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'base_color'))


def _build_opal(b, ctx, params):
    vec = b.coord((-1100, 0))
    vor = b.voronoi(vec, (-850, 150), scale=10.0)
    fire = b.mix('MIX', 0.25, _base(ctx), vor.outputs["Color"], (-500, 150))
    b.link(fire, _sock(ctx, 'base_color'))


def _build_stained(b, ctx, params):
    vec = b.coord((-1100, 0))
    vor = b.voronoi(vec, (-850, 150), scale=4.0)
    edge = b.voronoi(vec, (-850, -150), scale=4.0, feature='DISTANCE_TO_EDGE')
    lead = b.math('LESS_THAN', edge.outputs["Distance"], 0.03, (-620, -100))
    col = b.mix('MIX', lead, vor.outputs["Color"], (0.02, 0.02, 0.02, 1), (-420, 150))
    b.link(col, _sock(ctx, 'base_color'))
    trans = b.math('SUBTRACT', 1.0, lead, (-420, -100))
    b.link(trans, _sock(ctx, 'transmission'))


def _build_ice(b, ctx, params):
    vec = b.coord((-1000, 0))
    noise = b.noise(vec, (-780, 0), scale=6.0, detail=10.0, distortion=1.5)
    b.bump(noise.outputs["Fac"], 0.25, (-300, -200), _sock(ctx, 'normal'))
    ramp = b.ramp((-520, 150), [(0.4, (0.03, 0.03, 0.03, 1)), (0.7, (0.2, 0.2, 0.2, 1))])
    b.link(noise.outputs["Fac"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'roughness'))


def _build_skin(b, ctx, params):
    vec = b.coord((-1000, 0))
    noise = b.noise(vec, (-780, -150), scale=250.0, detail=4.0)
    b.bump(noise.outputs["Fac"], 0.05, (-300, -250), _sock(ctx, 'normal'))
    sss = _sock(ctx, 'subsurface_radius')
    if sss is not None and not sss.is_linked:
        sss.default_value = (1.0, 0.35, 0.2)


def _build_lava(b, ctx, params):
    vec = b.coord((-1200, 0))
    noise = b.noise(vec, (-1000, 0), scale=params.get("scale", 3.0), detail=10.0, distortion=0.6)
    vor = b.voronoi(vec, (-1000, -300), scale=params.get("scale", 3.0) * 1.33, feature='DISTANCE_TO_EDGE')
    cracks = b.ramp((-760, -250), [(0.0, (1, 1, 1, 1)), (0.08, (0, 0, 0, 1))])
    b.link(vor.outputs["Distance"], cracks.inputs["Fac"])
    heat = b.mix('SCREEN', 0.6, noise.outputs["Fac"], cracks.outputs["Color"], (-560, -50))
    glow = b.ramp((-380, 150), [(0.45, params.get("c1", (0.02, 0.01, 0.01, 1))),
                                (0.6, params.get("c2", (0.8, 0.1, 0.0, 1))),
                                (0.85, params.get("c3", (1.0, 0.6, 0.1, 1)))])
    bw = b.node('ShaderNodeRGBToBW', (-420, -50))
    b.link(heat, bw.inputs[0])
    b.link(bw.outputs[0], glow.inputs["Fac"])
    b.link(glow.outputs["Color"], _sock(ctx, 'base_color'))
    b.link(glow.outputs["Color"], _sock(ctx, 'emission_color'))
    strength = _sock(ctx, 'emission_strength')
    if strength is not None:
        strength.default_value = params.get("strength", 6.0)
    b.bump(bw.outputs[0], 0.3, (-200, -350), _sock(ctx, 'normal'))


def _build_plasma(b, ctx, params):
    vec = b.coord((-1000, 0))
    noise = b.noise(vec, (-780, 0), scale=2.5, detail=8.0, distortion=3.0)
    ramp = b.ramp((-520, 100), [(0.35, params.get("c1", (0.1, 0.0, 0.4, 1))),
                                (0.55, params.get("c2", (0.6, 0.1, 1.0, 1))),
                                (0.75, params.get("c3", (1, 0.8, 1, 1)))])
    b.link(noise.outputs["Fac"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'emission_color'))
    strength = _sock(ctx, 'emission_strength')
    if strength is not None:
        strength.default_value = params.get("strength", 12.0)


def _build_scifi(b, ctx, params):
    vec = _box_coords(b, (-1100, 0))
    brick = b.node('ShaderNodeTexBrick', (-850, 0))
    b.inp(brick, "Scale", params.get("scale", 3.0))
    b.inp(brick, "Mortar Size", params.get("mortar", 0.01))
    b.inp(brick, "Color1", (1, 1, 1, 1))
    b.inp(brick, "Color2", (1, 1, 1, 1))
    b.inp(brick, "Mortar", (0, 0, 0, 1))
    if params.get("square"):
        brick.offset = 0.0
        b.inp(brick, "Brick Width", 0.5)
        b.inp(brick, "Row Height", 0.5)
    b.link(vec, brick.inputs["Vector"])
    lines = brick.outputs["Fac"]  # 1 in the mortar = the grooves between panels
    if params.get("flat"):  # LED pixels: the cells glow, the grid is dark
        lines = b.math('SUBTRACT', 1.0, lines, (-600, -100))
    glow = b.mix('MULTIPLY', 1.0, params.get("color", (0.1, 0.7, 1.0, 1)), lines, (-400, -100))
    b.link(glow, _sock(ctx, 'emission_color'))
    strength = _sock(ctx, 'emission_strength')
    if strength is not None:
        strength.default_value = params.get("strength", 8.0)
    if not params.get("flat"):
        groove = b.math('SUBTRACT', 1.0, brick.outputs["Fac"], (-450, -350))
        b.bump(groove, 0.4, (-250, -350), _sock(ctx, 'normal'))


def _build_clay(b, ctx, params):
    """Hand-made clay: soft fingerprint-like noise bump."""
    vec = b.coord((-1100, 0))
    noise = b.noise(vec, (-850, -100), scale=35.0, detail=3.0, roughness=0.4)
    dents = b.voronoi(vec, (-850, -350), scale=6.0, feature='SMOOTH_F1')
    height = b.math('ADD', noise.outputs["Fac"], dents.outputs["Distance"], (-600, -200))
    b.bump(height, params.get("bump", 0.06), (-350, -300), _sock(ctx, 'normal'))


# ---------------------------------------------------------------------------
# Stylized / NPR builders (replace the Principled BSDF)
# ---------------------------------------------------------------------------

def _build_toon(b, ctx, params):
    base = _base(ctx)
    shadow = params.get("shadow", (0.45, 0.42, 0.55, 1))
    bands = params.get("bands", 2)
    threshold = params.get("threshold", 0.5)
    soft = params.get("softness", 0.0)
    light = b.shade_value((-1100, 200))
    if params.get("paint"):  # brush-like, uneven terminator
        stroke = b.noise(b.coord((-1500, 450)), (-1300, 450), scale=9.0, detail=3.0, distortion=1.5)
        centered = b.math('SUBTRACT', stroke.outputs["Fac"], 0.5, (-1150, 450))
        painted = b.math('MULTIPLY_ADD', centered, params["paint"] * 2.0, (-950, 350), clamp=True)
        b.link(light, painted.node.inputs[2])
        light = painted
    if bands == 0:  # soft gradient toon
        ramp = b.ramp((-850, 200), [(0.2, shadow), (0.7, (1, 1, 1, 1))], 'EASE')
    elif bands == 3:
        mid = tuple((s + 1.0) * 0.5 for s in shadow[:3]) + (1.0,)
        ramp = b.ramp((-850, 200), [(0.0, shadow), (threshold * 0.5, mid), (threshold * 1.1, (1, 1, 1, 1))],
                      'CONSTANT')
    elif soft > 0:
        ramp = b.ramp((-850, 200), [(threshold - soft, shadow), (threshold + soft, (1, 1, 1, 1))], 'LINEAR')
    else:
        ramp = b.ramp((-850, 200), [(0.0, shadow), (threshold, (1, 1, 1, 1))], 'CONSTANT')
    ramp.label = "Toon Bands"
    b.link(light, ramp.inputs["Fac"])
    color = b.mix('MULTIPLY', 1.0, ramp.outputs["Color"], b.rgb(base, (-850, -50), "Base Color"), (-600, 150))
    x = -400
    if params.get("spec"):
        spec = b.spec_value((-850, -250), roughness=0.2)
        spec_ramp = b.ramp((-600, -250), [(0.0, (0, 0, 0, 1)), (params.get("spec_size", 0.7), (1, 1, 1, 1))],
                           'CONSTANT')
        spec_ramp.label = "Highlight"
        b.link(spec, spec_ramp.inputs["Fac"])
        color = b.mix('ADD', params["spec"], color, spec_ramp.outputs["Color"], (x, 100))
        x += 180
    if params.get("rim"):
        lw = b.node('ShaderNodeLayerWeight', (-850, -500))
        b.inp(lw, "Blend", 0.35)
        rim_ramp = b.ramp((-600, -500), [(0.0, (0, 0, 0, 1)), (0.55, (1, 1, 1, 1))], 'CONSTANT')
        rim_ramp.label = "Rim Light"
        b.link(lw.outputs["Facing"], rim_ramp.inputs["Fac"])
        rim_lit = b.math('MULTIPLY', rim_ramp.outputs["Color"], light, (-400, -450))
        rim_amt = b.math('MULTIPLY', rim_lit, params["rim"], (-250, -450))
        color = b.mix('SCREEN', rim_amt, color, (1, 1, 1, 1), (x, 0))
        x += 180
    emit = b.node('ShaderNodeEmission', (x + 50, 100))
    b.link(color, emit.inputs["Color"])
    b.inp(emit, "Strength", 1.0)
    b.replace_surface(ctx, emit.outputs[0])


def _build_noir(b, ctx, params):
    threshold = params.get("threshold", 0.4)
    light = b.shade_value((-1100, 200))
    if params.get("spec"):
        spec = b.spec_value((-1100, -100), roughness=0.15)
        light = b.math('ADD', light, b.math('GREATER_THAN', spec, 0.6, (-900, -100)), (-850, 100), clamp=True)
    if params.get("grain"):
        win = b.coord((-1300, -350), "Window")
        grain = b.noise(win, (-1100, -350), scale=600.0, detail=0.0)
        centered = b.math('SUBTRACT', grain.outputs["Fac"], 0.5, (-900, -350))
        grained = b.math('MULTIPLY_ADD', centered, params["grain"], (-700, 0))
        b.link(light, grained.node.inputs[2])
        light = grained
    levels = params.get("levels", 2)
    dark = params.get("dark", (0, 0, 0, 1))
    bright = params.get("light", (1, 1, 1, 1))
    if levels == 3:
        mid = tuple(d * 0.6 + l_ * 0.4 for d, l_ in zip(dark[:3], bright[:3])) + (1.0,)
        stops = [(0.0, dark), (threshold * 0.6, mid), (threshold * 1.5, bright)]
    else:
        stops = [(0.0, dark), (threshold, bright)]
    ramp = b.ramp((-500, 150), stops, 'CONSTANT')
    ramp.label = "Noir Levels"
    b.link(light, ramp.inputs["Fac"])
    color = ramp.outputs["Color"]
    if params.get("tint"):
        color = b.mix('MULTIPLY', 1.0, color, b.rgb(_base(ctx), (-500, -150), "Accent Color"), (-250, 100))
    emit = b.node('ShaderNodeEmission', (0, 100))
    b.link(color, emit.inputs["Color"])
    b.replace_surface(ctx, emit.outputs[0])


def _build_halftone(b, ctx, params):
    base = _base(ctx)
    light = b.shade_value((-1200, 250))
    win = b.coord((-1400, -150), "Window")
    mapping = b.node('ShaderNodeMapping', (-1200, -150))
    b.inp(mapping, "Scale", (1.6, 0.9, 1.0))
    b.link(win, mapping.inputs["Vector"])
    dots = b.voronoi(mapping.outputs["Vector"], (-1000, -150), scale=params.get("dots", 45.0), randomness=0.0)
    darkness = b.math('SUBTRACT', 1.0, light, (-1000, 150), clamp=True)
    radius = b.math('MULTIPLY', darkness, 0.75, (-820, 150))
    ink = b.math('LESS_THAN', dots.outputs["Distance"], radius, (-650, 0))
    flat = b.ramp((-820, 400), [(0.0, (0.55, 0.55, 0.6, 1)), (0.15, (1, 1, 1, 1))], 'CONSTANT')
    b.link(light, flat.inputs["Fac"])
    lit = b.mix('MULTIPLY', 1.0, flat.outputs["Color"], b.rgb(base, (-820, 600), "Base Color"), (-600, 400))
    color = b.mix('MIX', ink, lit, params.get("ink", (0.03, 0.03, 0.05, 1)), (-400, 200))
    emit = b.node('ShaderNodeEmission', (-180, 200))
    b.link(color, emit.inputs["Color"])
    b.replace_surface(ctx, emit.outputs[0])


def _build_hatching(b, ctx, params):
    base = _base(ctx)
    light = b.shade_value((-1200, 250))
    win = b.coord((-1400, -150), "Window")
    mapping = b.node('ShaderNodeMapping', (-1200, -150))
    b.inp(mapping, "Scale", (1.6, 0.9, 1.0))
    b.link(win, mapping.inputs["Vector"])
    wave = b.node('ShaderNodeTexWave', (-1000, -150))
    wave.bands_direction = 'DIAGONAL'
    b.inp(wave, "Scale", params.get("lines", 22.0))
    b.inp(wave, "Distortion", 0.0)
    b.inp(wave, "Detail", 0.0)
    b.link(mapping.outputs["Vector"], wave.inputs["Vector"])
    darkness = b.math('SUBTRACT', 1.0, light, (-1000, 150), clamp=True)
    darkness = b.math('POWER', darkness, 1.6, (-880, 150))
    lines = b.math('LESS_THAN', wave.outputs["Fac"], darkness, (-750, 0))
    color = b.mix('MIX', lines, b.rgb(base, (-750, 300), "Paper Color"), params.get("ink", (0.12, 0.12, 0.15, 1)),
                  (-500, 150))
    emit = b.node('ShaderNodeEmission', (-280, 150))
    b.link(color, emit.inputs["Color"])
    b.replace_surface(ctx, emit.outputs[0])


def _build_outline(b, ctx, params):
    geo = b.node('ShaderNodeNewGeometry', (-600, 200))
    transparent = b.node('ShaderNodeBsdfTransparent', (-400, 100))
    emit = b.node('ShaderNodeEmission', (-400, -50))
    b.inp(emit, "Color", _base(ctx))
    mix = b.node('ShaderNodeMixShader', (-150, 50))
    b.link(geo.outputs["Backfacing"], mix.inputs[0])
    b.link(transparent.outputs[0], mix.inputs[1])
    b.link(emit.outputs[0], mix.inputs[2])
    b.replace_surface(ctx, mix.outputs[0])
    ctx["mat"].use_backface_culling = False


def _build_flat(b, ctx, params):
    emit = b.node('ShaderNodeEmission', (-250, 0))
    b.link(b.rgb(_base(ctx), (-450, 0), "Base Color"), emit.inputs["Color"])
    b.replace_surface(ctx, emit.outputs[0])


def _build_wireframe(b, ctx, params):
    wire = b.node('ShaderNodeWireframe', (-650, 200))
    wire.use_pixel_size = True
    b.inp(wire, "Size", params.get("width", 1.5))
    surface = b.node('ShaderNodeBsdfDiffuse', (-650, 0))
    b.inp(surface, "Color", _base(ctx))
    line = b.node('ShaderNodeEmission', (-650, -150))
    b.inp(line, "Color", params.get("line", (0.1, 0.9, 1.0, 1)))
    b.inp(line, "Strength", params.get("strength", 4.0))
    mix = b.node('ShaderNodeMixShader', (-350, 50))
    b.link(wire.outputs[0], mix.inputs[0])
    b.link(surface.outputs[0], mix.inputs[1])
    b.link(line.outputs[0], mix.inputs[2])
    b.replace_surface(ctx, mix.outputs[0])


def _fresnel_glow(b, ctx, power, strength, lines=False):
    lw = b.node('ShaderNodeLayerWeight', (-1100, 200))
    b.inp(lw, "Blend", 0.5)  # linear facing ratio
    fac = b.math('POWER', lw.outputs["Facing"], power, (-900, 200))
    if lines:
        vec = b.coord((-1100, -150))
        wave = b.node('ShaderNodeTexWave', (-900, -150))
        wave.bands_direction = 'Z'
        b.inp(wave, "Scale", 6.0)
        b.inp(wave, "Distortion", 0.0)
        b.link(vec, wave.inputs["Vector"])
        sharp = b.math('GREATER_THAN', wave.outputs["Fac"], 0.85, (-800, -150))
        scan = b.math('MULTIPLY', sharp, 0.35, (-700, -150))
        fac = b.math('ADD', fac, scan, (-650, 100), clamp=True)
    emit = b.node('ShaderNodeEmission', (-500, 0))
    b.inp(emit, "Color", _base(ctx))
    b.inp(emit, "Strength", strength)
    transparent = b.node('ShaderNodeBsdfTransparent', (-500, 150))
    mix = b.node('ShaderNodeMixShader', (-250, 50))
    b.link(fac, mix.inputs[0])
    b.link(transparent.outputs[0], mix.inputs[1])
    b.link(emit.outputs[0], mix.inputs[2])
    b.replace_surface(ctx, mix.outputs[0])


def _build_hologram(b, ctx, params):
    _fresnel_glow(b, ctx, 2.0, 3.0, lines=True)


def _build_forcefield(b, ctx, params):
    _fresnel_glow(b, ctx, 3.0, 6.0)


def _build_xray(b, ctx, params):
    _fresnel_glow(b, ctx, 1.5, 2.0)


# ---------------------------------------------------------------------------
# Extended builders
# ---------------------------------------------------------------------------

def _scratch_lines(b, vec, location, rotation, scale, stretch, width):
    """Continuous thin lines: the 0.5 iso-contour of a stretched noise field."""
    x, y = location
    rot = b.node('ShaderNodeMapping', (x - 180, y))  # rotate first, then stretch: random directions
    b.inp(rot, "Rotation", rotation)
    b.link(vec, rot.inputs["Vector"])
    squash = b.node('ShaderNodeMapping', (x, y))
    b.inp(squash, "Scale", (1.0, 1.0, stretch))
    b.link(rot.outputs["Vector"], squash.inputs["Vector"])
    noise = b.noise(squash.outputs["Vector"], (x + 180, y), scale=scale, detail=1.0, roughness=0.4)
    dist = b.math('ABSOLUTE', b.math('SUBTRACT', noise.outputs["Fac"], 0.5, (x + 360, y)), 0.0, (x + 480, y))
    line = b.ramp((x + 600, y), [(0.0, (1, 1, 1, 1)), (width, (0, 0, 0, 1))])
    b.link(dist, line.inputs["Fac"])
    return line.outputs["Color"]


def _build_scratches(b, ctx, params):
    vec = b.coord((-1700, 0))
    amount = params.get("amount", 0.5)
    a = _scratch_lines(b, vec, (-1700, 300), (0.9, 1.3, 0.4), 7.0, 0.12, 0.003 + amount * 0.002)
    c = _scratch_lines(b, vec, (-1700, 0), (2.1, 0.4, 1.7), 11.0, 0.08, 0.002 + amount * 0.002)
    lines = b.math('MAXIMUM', a, c, (-900, 150))
    breakup = b.noise(vec, (-1100, -250), scale=3.0, detail=2.0)  # scratches come in patches
    patches = b.ramp((-900, -250), [(0.45 - amount * 0.1, (0, 0, 0, 1)), (0.6 - amount * 0.1, (1, 1, 1, 1))])
    b.link(breakup.outputs["Fac"], patches.inputs["Fac"])
    scratches = b.math('MULTIPLY', lines, patches.outputs["Color"], (-700, 100))
    r = ctx["values"].get("roughness", 0.25)
    rough = b.math('MULTIPLY_ADD', scratches, 0.35, (-500, 100), clamp=True)
    b.feed(r, rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    lighter = b.mix('MIX', b.math('MULTIPLY', scratches, 0.35, (-500, 350)), _base(ctx),
                    _scale(_base(ctx), 1.15), (-300, 300))
    b.link(lighter, _sock(ctx, 'base_color'))
    dent = b.math('SUBTRACT', 1.0, scratches, (-500, -150))
    b.bump(dent, 1.0, (-300, -200), _sock(ctx, 'normal'), distance=0.0006)


def _build_damascus(b, ctx, params):
    vec = b.coord((-1100, 0))
    wave = b.node('ShaderNodeTexWave', (-880, 100))
    wave.bands_direction = 'Z'
    wave.wave_profile = 'SIN'
    b.inp(wave, "Scale", params.get("scale", 6.0))
    b.inp(wave, "Distortion", params.get("distortion", 5.0))
    b.inp(wave, "Detail", 3.0)
    b.inp(wave, "Detail Scale", 1.2)
    b.inp(wave, "Detail Roughness", 0.6)
    b.link(vec, wave.inputs["Vector"])
    base = _base(ctx)
    ramp = b.ramp((-620, 150), [(0.0, _scale(base, 0.3)), (0.45, _scale(base, 0.35)), (0.55, base),
                                (1.0, base)])
    b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'base_color'))
    r = ctx["values"].get("roughness", 0.25)
    rough = b.ramp((-620, -150), [(0.45, (r * 1.6,) * 3 + (1,)), (0.55, (r * 0.8,) * 3 + (1,))])
    b.link(wave.outputs["Fac"], rough.inputs["Fac"])
    b.link(rough.outputs["Color"], _sock(ctx, 'roughness'))


def _build_ridges(b, ctx, params):
    """Parallel ridges: print layers, corduroy, reeded glass, corrugated sheet (depth in metres)."""
    vec = b.coord((-1000, 0))
    wave = b.node('ShaderNodeTexWave', (-780, 0))
    wave.bands_direction = params.get("axis", 'Z')
    wave.wave_profile = params.get("profile", 'SIN')
    b.inp(wave, "Scale", params.get("scale", 50.0))
    b.inp(wave, "Distortion", params.get("distortion", 0.0))
    b.inp(wave, "Detail", 0.0)
    b.link(vec, wave.inputs["Vector"])
    b.bump(wave.outputs["Fac"], 1.0, (-400, -200), _sock(ctx, 'normal'), distance=params.get("depth", 0.001))
    if params.get("shade"):
        shade = b.math('MULTIPLY_ADD', wave.outputs["Fac"], params["shade"], (-500, 200), clamp=True)
        b.feed(1.0 - params["shade"], shade.node.inputs[2])
        b.link(b.mix('MULTIPLY', 1.0, _base(ctx), shade, (-300, 200)), _sock(ctx, 'base_color'))


def _build_bands(b, ctx, params):
    """Layered colour bands: agate, tiger's eye, sandstone strata, apple skin."""
    vec = b.coord((-1100, 0))
    wave = b.node('ShaderNodeTexWave', (-880, 100))
    wave.wave_type = params.get("type", 'BANDS')
    if wave.wave_type == 'BANDS':
        wave.bands_direction = params.get("axis", 'Z')
    b.inp(wave, "Scale", params.get("scale", 3.0))
    b.inp(wave, "Distortion", params.get("distortion", 5.0))
    b.inp(wave, "Detail", 6.0)
    b.inp(wave, "Detail Roughness", 0.6)
    b.link(vec, wave.inputs["Vector"])
    ramp = b.ramp((-620, 150), params.get("stops", [(0.0, (0.2, 0.2, 0.2, 1)), (1.0, (0.8, 0.8, 0.8, 1))]))
    b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
    b.link(ramp.outputs["Color"], _sock(ctx, 'base_color'))
    if params.get("bump"):
        b.bump(wave.outputs["Fac"], params["bump"], (-350, -250), _sock(ctx, 'normal'))


def _build_cracks(b, ctx, params):
    """Cell cracks: cobblestone, dried earth, crackle glaze, charred wood, croc skin, gold leaf."""
    vec = b.coord((-1500, 0))
    if params.get("stretch"):
        mapping = b.node('ShaderNodeMapping', (-1300, 0))
        b.inp(mapping, "Scale", params["stretch"])
        b.link(vec, mapping.inputs["Vector"])
        vec = mapping.outputs["Vector"]
    scale = params.get("scale", 5.0)
    warp = b.noise(vec, (-1300, -250), scale=scale * 0.8, detail=4.0)
    warped = b.mix('LINEAR_LIGHT', 0.12, vec, warp.outputs["Color"], (-1100, -100))
    edges = b.voronoi(warped, (-900, -150), scale=scale, feature='DISTANCE_TO_EDGE')
    crack = b.ramp((-700, -150), [(0.0, (1, 1, 1, 1)), (params.get("width", 0.05), (0, 0, 0, 1))])
    b.link(edges.outputs["Distance"], crack.inputs["Fac"])
    tone = b.noise(vec, (-900, 250), scale=scale * 3.0, detail=8.0)
    surface = b.ramp((-700, 250), [(0.3, params.get("c1", (0.3, 0.3, 0.3, 1))),
                                   (0.7, params.get("c2", (0.5, 0.5, 0.5, 1)))])
    b.link(tone.outputs["Fac"], surface.inputs["Fac"])
    col = surface.outputs["Color"]
    if params.get("cells"):
        cells = b.voronoi(warped, (-900, 500), scale=scale)
        cell_bw = b.node('ShaderNodeRGBToBW', (-700, 500))
        b.link(cells.outputs["Color"], cell_bw.inputs[0])
        col = b.mix('OVERLAY', params["cells"], col, cell_bw.outputs[0], (-500, 350))
    col = b.mix('MIX', crack.outputs["Color"], col, params.get("crack", (0.02, 0.02, 0.02, 1)), (-350, 200))
    b.link(col, _sock(ctx, 'base_color'))
    height = b.math('MULTIPLY_ADD', tone.outputs["Fac"], 0.15, (-300, -250))
    b.link(b.math('SUBTRACT', 1.0, crack.outputs["Color"], (-450, -400)), height.node.inputs[2])
    b.bump(height, params.get("bump", 0.5), (-150, -300), _sock(ctx, 'normal'))


def _build_bark(b, ctx, params):
    vec = b.coord((-1300, 0))
    mapping = b.node('ShaderNodeMapping', (-1100, 0))
    b.inp(mapping, "Scale", params.get("stretch", (5.0, 5.0, 0.7)))
    b.link(vec, mapping.inputs["Vector"])
    warp = b.noise(mapping.outputs["Vector"], (-900, -250), scale=3.0, detail=6.0)
    warped = b.mix('LINEAR_LIGHT', 0.2, mapping.outputs["Vector"], warp.outputs["Color"], (-750, -100))
    vor = b.voronoi(warped, (-600, -100), scale=3.0, feature='DISTANCE_TO_EDGE')
    ridge = b.ramp((-420, -100), [(0.0, (0, 0, 0, 1)), (0.25, (1, 1, 1, 1))])
    b.link(vor.outputs["Distance"], ridge.inputs["Fac"])
    col = b.mix('MIX', ridge.outputs["Color"], params.get("c1", (0.05, 0.035, 0.025, 1)),
                params.get("c2", (0.28, 0.2, 0.14, 1)), (-250, 150))
    col = b.mix('MULTIPLY', 0.4, col, warp.outputs["Fac"], (-100, 150))
    b.link(col, _sock(ctx, 'base_color'))
    b.bump(ridge.outputs["Color"], 1.0, (-150, -250), _sock(ctx, 'normal'), distance=params.get("depth", 0.02))


def _build_iridescent(b, ctx, params):
    """Thin-film interference: soap bubbles, oil slicks, heat tint, labradorite, pearlescent paint."""
    sock = _sock(ctx, 'thin_film_thickness')  # None in Blender versions without thin film
    vec = b.coord((-1100, 0))
    noise = b.noise(vec, (-900, 0), scale=params.get("scale", 1.5), detail=3.0,
                    distortion=params.get("swirl", 2.0))
    mask = None
    if params.get("patches"):  # only in some areas (labradorescence)
        patch = b.noise(vec, (-900, -250), scale=params.get("scale", 1.5) * 0.7, detail=2.0)
        mask_ramp = b.ramp((-700, -250), [(0.45, (0, 0, 0, 1)), (0.6, (1, 1, 1, 1))])
        b.link(patch.outputs["Fac"], mask_ramp.inputs["Fac"])
        mask = mask_ramp.outputs["Color"]
    colors = params.get("colors")
    if colors:
        rainbow = b.ramp((-700, 300), colors, 'EASE')
        rainbow.label = "Iridescent Colours"
        b.link(noise.outputs["Fac"], rainbow.inputs["Fac"])
        if params.get("tint"):
            fac = params["tint"] if mask is None else b.math('MULTIPLY', mask, params["tint"], (-500, 450))
            b.link(b.mix('MIX', fac, _base(ctx), rainbow.outputs["Color"], (-300, 400)), _sock(ctx, 'base_color'))
        if params.get("spec"):
            b.link(rainbow.outputs["Color"], _sock(ctx, 'specular_tint'))
    if params.get("film", True) and sock is not None:
        low, high = params.get("low", 200.0), params.get("high", 700.0)
        thick = b.math('MULTIPLY_ADD', noise.outputs["Fac"], high - low, (-700, 0))
        b.feed(low, thick.node.inputs[2])
        if mask is not None:
            thick = b.math('MULTIPLY', thick, mask, (-500, -100))
        b.link(thick, sock)


def _build_chipped(b, ctx, params):
    """Paint (or leather finish) worn through to the layer below."""
    vec = b.coord((-1300, 0))
    noise = b.noise(vec, (-1100, 0), scale=params.get("scale", 3.0), detail=14.0, roughness=0.72)
    t = 0.68 - params.get("amount", 0.4) * 0.25
    mask = b.ramp((-880, 0), [(t, (0, 0, 0, 1)), (t + 0.015, (1, 1, 1, 1))])  # 1 = bare under-layer
    b.link(noise.outputs["Fac"], mask.inputs["Fac"])
    under = params.get("under", (0.531, 0.512, 0.496, 1))
    col = b.mix('MIX', mask.outputs["Color"], _base(ctx), under, (-600, 250))
    b.link(col, _sock(ctx, 'base_color'))
    if params.get("metal", True):
        b.link(mask.outputs["Color"], _sock(ctx, 'metallic'))
    r = ctx["values"].get("roughness", 0.45)
    rough = b.math('MULTIPLY_ADD', mask.outputs["Color"], params.get("under_rough", 0.3) - r, (-600, 0),
                   clamp=True)
    b.feed(r, rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    paint = b.math('SUBTRACT', 1.0, mask.outputs["Color"], (-600, -250))
    b.bump(paint, 1.0, (-350, -300), _sock(ctx, 'normal'), distance=0.0008)


def _build_tiles(b, ctx, params):
    vec = _box_coords(b, (-1100, 0))
    brick = b.node('ShaderNodeTexBrick', (-850, 100))
    brick.offset = params.get("offset", 0.0)
    b.inp(brick, "Color1", params.get("c1", (0.85, 0.85, 0.83, 1)))
    b.inp(brick, "Color2", params.get("c2", (0.8, 0.8, 0.78, 1)))
    b.inp(brick, "Mortar", params.get("grout", (0.5, 0.5, 0.48, 1)))
    b.inp(brick, "Scale", params.get("scale", 6.0))
    b.inp(brick, "Mortar Size", params.get("grout_size", 0.015))
    b.inp(brick, "Mortar Smooth", 0.3)
    b.inp(brick, "Brick Width", params.get("width", 0.5))
    b.inp(brick, "Row Height", params.get("height", 0.5))
    b.link(vec, brick.inputs["Vector"])
    col = brick.outputs["Color"]
    if params.get("checker"):  # alternate tiles take a second colour (diner floors)
        cells = b.node('ShaderNodeMapping', (-850, 400))
        b.inp(cells, "Scale", (params.get("scale", 6.0) / params.get("width", 0.5),
                               params.get("scale", 6.0) / params.get("height", 0.5), 0.0))
        b.link(vec, cells.inputs["Vector"])
        par = _parity(b, cells.outputs["Vector"], (-700, 450))
        odd = b.math('MULTIPLY', par, b.math('SUBTRACT', 1.0, brick.outputs["Fac"], (-450, 300)), (-300, 350))
        col = b.mix('MIX', odd, col, params["checker"], (-200, 250))
    b.link(col, _sock(ctx, 'base_color'))
    r = ctx["values"].get("roughness", 0.1)
    rough = b.math('MULTIPLY_ADD', brick.outputs["Fac"], 0.9 - r, (-550, -100), clamp=True)
    b.feed(r, rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    height = b.math('SUBTRACT', 1.0, brick.outputs["Fac"], (-550, -300))
    b.bump(height, 1.0, (-300, -300), _sock(ctx, 'normal'), distance=0.004)


def _as_color(value):
    """A socket stays a socket; a float or 3/4 tuple becomes an RGBA tuple for colour mixing."""
    if isinstance(value, bpy.types.NodeSocket):
        return value
    if isinstance(value, (tuple, list)):
        return tuple(value[:3]) + (1.0,)
    return (value, value, value, 1.0)


def _parity(b, vec, location):
    """0/1 alternating per integer XY cell (checkerboard without the Z axis)."""
    x, y = location
    sep = b.node('ShaderNodeSeparateXYZ', (x, y))
    b.link(vec, sep.inputs[0])
    fx = b.math('FLOOR', sep.outputs[0], 0.0, (x + 160, y + 70))
    fy = b.math('FLOOR', sep.outputs[1], 0.0, (x + 160, y - 70))
    total = b.math('ADD', fx, fy, (x + 320, y))
    return b.math('ABSOLUTE', b.math('MODULO', total, 2.0, (x + 480, y)), 0.0, (x + 640, y))


def _vmath(b, op, a, location, value=None):
    node = b.node('ShaderNodeVectorMath', location, operation=op)
    b.link(a, node.inputs[0])
    if value is not None:
        if op == 'SCALE':
            b.inp(node, "Scale", value)
        else:
            node.inputs[1].default_value = value
    return node


def _box_coords(b, location):
    """Object coordinates folded onto the face plane (box mapping): floors and ceilings use XY,
    walls facing Y use XZ and walls facing X use YZ, so bricks, boards and tiles sit upright on walls."""
    x, y = location
    tc = b.node('ShaderNodeTexCoord', (x - 1000, y))
    pos = b.node('ShaderNodeSeparateXYZ', (x - 820, y + 200))
    b.link(tc.outputs["Object"], pos.inputs[0])
    nrm = b.node('ShaderNodeSeparateXYZ', (x - 820, y - 200))
    b.link(tc.outputs["Normal"], nrm.inputs[0])
    ax = b.math('ABSOLUTE', nrm.outputs[0], 0.0, (x - 660, y - 120))
    ay = b.math('ABSOLUTE', nrm.outputs[1], 0.0, (x - 660, y - 220))
    az = b.math('ABSOLUTE', nrm.outputs[2], 0.0, (x - 660, y - 320))
    floor = b.math('GREATER_THAN', az, 0.7071, (x - 500, y - 320))
    facex = b.math('GREATER_THAN', ax, ay, (x - 500, y - 170))
    wall_u = b.math('MULTIPLY_ADD', b.math('SUBTRACT', pos.outputs[1], pos.outputs[0], (x - 500, y + 100)), facex,
                    (x - 340, y + 100))
    b.link(pos.outputs[0], wall_u.node.inputs[2])
    u = b.math('MULTIPLY_ADD', b.math('SUBTRACT', pos.outputs[0], wall_u, (x - 200, y + 150)), floor,
               (x - 60, y + 150))
    b.link(wall_u, u.node.inputs[2])
    v = b.math('MULTIPLY_ADD', b.math('SUBTRACT', pos.outputs[1], pos.outputs[2], (x - 340, y - 50)), floor,
               (x - 200, y - 50))
    b.link(pos.outputs[2], v.node.inputs[2])
    comb = b.node('ShaderNodeCombineXYZ', (x + 80, y))
    comb.label = "Box Mapping"
    b.link(u, comb.inputs[0])
    b.link(v, comb.inputs[1])
    return comb.outputs[0]


def _build_planks(b, ctx, params):
    """Wood floorboards, decking, crates: every board gets its own grain, tone and a dark gap."""
    vec = _box_coords(b, (-1900, 0))
    brick = b.node('ShaderNodeTexBrick', (-1650, 350))
    brick.label = "Boards"
    brick.offset = params.get("offset", 0.37)
    brick.offset_frequency = 1
    b.inp(brick, "Color1", (0, 0, 0, 1))
    b.inp(brick, "Color2", (1, 1, 1, 1))
    b.inp(brick, "Mortar", (0, 0, 0, 1))
    b.inp(brick, "Scale", 1.0)
    b.inp(brick, "Mortar Size", params.get("gap", 0.003))
    b.inp(brick, "Mortar Smooth", 0.25)
    b.inp(brick, "Brick Width", params.get("length", 1.8))
    b.inp(brick, "Row Height", params.get("width", 0.18))
    b.link(vec, brick.inputs["Vector"])
    board = b.node('ShaderNodeRGBToBW', (-1450, 350))  # random 0..1 per board
    b.link(brick.outputs["Color"], board.inputs[0])
    shift = b.node('ShaderNodeVectorMath', (-1450, 0), operation='MULTIPLY_ADD')
    b.link(board.outputs[0], shift.inputs[0])
    shift.inputs[1].default_value = (17.3, 9.1, 5.7)
    b.link(vec, shift.inputs[2])
    wave = b.node('ShaderNodeTexWave', (-1200, 200))
    wave.wave_type = 'RINGS'
    wave.rings_direction = 'X'  # boards run along X: long grain lines
    b.inp(wave, "Scale", params.get("ring_scale", 3.0))
    b.inp(wave, "Distortion", params.get("distortion", 5.0))
    b.inp(wave, "Detail", 3.0)
    b.link(shift.outputs["Vector"], wave.inputs["Vector"])
    dark = params.get("dark", (0.2, 0.1, 0.04, 1))
    light = params.get("light", (0.55, 0.33, 0.15, 1))
    ramp = b.ramp((-1000, 250), [(0.0, dark), (1.0, light)])
    b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
    fmap = b.node('ShaderNodeMapping', (-1200, -150))
    b.inp(fmap, "Scale", (1.5, 90.0, 90.0))
    b.link(shift.outputs["Vector"], fmap.inputs["Vector"])
    fibre = b.noise(fmap.outputs["Vector"], (-1000, -150), scale=3.0, detail=6.0, roughness=0.7)
    col = b.mix('MULTIPLY', 0.35, ramp.outputs["Color"], fibre.outputs["Fac"], (-780, 250))
    variation = params.get("variation", 0.35)
    tone = b.math('MULTIPLY_ADD', board.outputs[0], variation, (-780, 450), clamp=True)
    b.feed(1.0 - variation * 0.5, tone.node.inputs[2])
    col = b.mix('MULTIPLY', 1.0, col, tone, (-600, 300))
    col = b.mix('MIX', brick.outputs["Fac"], col, params.get("gap_color", _scale(dark, 0.25)), (-420, 300))
    b.link(col, _sock(ctx, 'base_color'))
    r = ctx["values"].get("roughness", 0.5)
    grain_rough = b.math('MULTIPLY_ADD', fibre.outputs["Fac"], r * 0.35, (-780, -350), clamp=True)
    b.feed(r * 0.82, grain_rough.node.inputs[2])
    rough = b.math('MULTIPLY_ADD', brick.outputs["Fac"], 0.9, (-600, -350), clamp=True)  # rough gaps
    b.link(grain_rough, rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    surface = b.math('SUBTRACT', 1.0, brick.outputs["Fac"], (-780, -700))
    height = b.math('MULTIPLY_ADD', fibre.outputs["Fac"], params.get("grain_depth", 0.06), (-600, -700))
    b.link(surface, height.node.inputs[2])
    b.bump(height, 1.0, (-400, -700), _sock(ctx, 'normal'), distance=params.get("depth", 0.002))


def _build_tread(b, ctx, params):
    """Tread / diamond plate, knurling, studded rubber, perforated leather (depth in metres)."""
    vec = _box_coords(b, (-2100, 0))
    flat = b.node('ShaderNodeMapping', (-1950, 0))
    b.inp(flat, "Scale", (1.0, 1.0, 0.0))
    b.link(vec, flat.inputs["Vector"])
    grid = _vmath(b, 'SCALE', flat.outputs["Vector"], (-1780, 0), params.get("scale", 12.0))
    cell = _vmath(b, 'FRACTION', grid.outputs["Vector"], (-1600, 0))
    centred = _vmath(b, 'SUBTRACT', cell.outputs["Vector"], (-1420, 0), (0.5, 0.5, 0.0))
    half = params.get("size", (0.42, 0.09))
    shapes = []
    for i, angle in enumerate((0.785398, -0.785398)):
        y = 250 - i * 320
        rot = b.node('ShaderNodeMapping', (-1240, y))
        b.inp(rot, "Rotation", (0.0, 0.0, angle))
        b.link(centred.outputs["Vector"], rot.inputs["Vector"])
        squash = b.node('ShaderNodeMapping', (-1060, y))
        b.inp(squash, "Scale", (1.0 / half[0], 1.0 / half[1], 0.0))
        b.link(rot.outputs["Vector"], squash.inputs["Vector"])
        length = _vmath(b, 'LENGTH', squash.outputs["Vector"], (-880, y))
        profile = b.ramp((-700, y), [(params.get("edge", 0.6), (1, 1, 1, 1)), (1.0, (0, 0, 0, 1))])
        b.link(length.outputs["Value"], profile.inputs["Fac"])
        shapes.append(profile.outputs["Color"])
    if params.get("alternate", True):
        par = _parity(b, grid.outputs["Vector"], (-1240, -700))
        shape = b.mix('MIX', par, shapes[0], shapes[1], (-450, 100))
    else:
        shape = shapes[0]
    base = _base(ctx)
    r = ctx["values"].get("roughness", 0.35)
    if params.get("holes"):
        col = b.mix('MIX', shape, base, params.get("hole", (0.005, 0.005, 0.005, 1)), (-250, 250))
        height = b.math('SUBTRACT', 1.0, shape, (-250, -250))
        rough = b.math('MULTIPLY_ADD', shape, 0.3, (-250, 0), clamp=True)
    else:
        worn = b.math('MULTIPLY', shape, params.get("polish", 0.5), (-450, 300))
        col = b.mix('MIX', worn, base, _scale(base, 1.25), (-250, 250))
        height = shape
        rough = b.math('MULTIPLY_ADD', shape, -0.45 * r, (-250, 0), clamp=True)
    b.feed(r, rough.node.inputs[2])
    b.link(col, _sock(ctx, 'base_color'))
    b.link(rough, _sock(ctx, 'roughness'))
    b.bump(height, 1.0, (-100, -300), _sock(ctx, 'normal'), distance=params.get("depth", 0.0015))


def _build_camo(b, ctx, params):
    """Camouflage: hard-edged noise blobs layered colour over colour; pixel=True gives digital camo."""
    vec = b.coord((-1500, 0))
    if params.get("pixel"):
        snap = _vmath(b, 'SNAP', vec, (-1350, 0), (params["pixel"],) * 3)
        vec = snap.outputs["Vector"]
    colors = params["colors"]
    thresholds = params.get("thresholds", (0.47, 0.53, 0.58, 0.62))
    scale = params.get("scale", 1.5)
    col = colors[0]
    for i, color in enumerate(colors[1:]):
        y = 450 - i * 280
        shift = b.node('ShaderNodeMapping', (-1200, y))
        b.inp(shift, "Location", (i * 7.31, i * 3.17, i * 5.53))
        b.link(vec, shift.inputs["Vector"])
        n = b.noise(shift.outputs["Vector"], (-1020, y), scale=scale * (1.0 + 0.3 * i),
                    detail=params.get("detail", 2.0), roughness=0.5, distortion=params.get("distortion", 0.3))
        mask = b.ramp((-840, y), [(0.0, (0, 0, 0, 1)), (thresholds[i], (1, 1, 1, 1))], 'CONSTANT')
        b.link(n.outputs["Fac"], mask.inputs["Fac"])
        col = b.mix('MIX', mask.outputs["Color"], col, color, (-600, y))
    b.link(col, _sock(ctx, 'base_color'))
    if params.get("weave"):
        wx = b.node('ShaderNodeTexWave', (-840, -700))
        wy = b.node('ShaderNodeTexWave', (-840, -950))
        wy.bands_direction = 'Y'
        for w in (wx, wy):
            b.inp(w, "Scale", params["weave"])
            b.inp(w, "Distortion", 0.0)
            b.link(b.coord((-1020, -800)), w.inputs["Vector"])
        weave = b.math('MULTIPLY', wx.outputs["Fac"], wy.outputs["Fac"], (-600, -800))
        b.bump(weave, 0.25, (-400, -800), _sock(ctx, 'normal'))


def _build_stripes(b, ctx, params):
    """Two-colour stripes: hazard markings, road paint, awnings, wallpaper."""
    vec = _box_coords(b, (-1300, 0))
    rot = b.node('ShaderNodeMapping', (-1150, 0))
    b.inp(rot, "Rotation", (0.0, 0.0, params.get("angle", 0.785398)))
    b.link(vec, rot.inputs["Vector"])
    wave = b.node('ShaderNodeTexWave', (-950, 0))
    wave.bands_direction = 'X'
    wave.wave_profile = 'SAW'
    b.inp(wave, "Scale", params.get("scale", 3.0))
    b.inp(wave, "Distortion", 0.0)
    b.inp(wave, "Detail", 0.0)
    b.link(rot.outputs["Vector"], wave.inputs["Vector"])
    mask = b.math('GREATER_THAN', wave.outputs["Fac"], params.get("ratio", 0.5), (-750, 0))
    col = b.mix('MIX', mask, params.get("c1", (0.9, 0.62, 0.02, 1)), params.get("c2", (0.015, 0.015, 0.015, 1)),
                (-550, 150))
    b.link(col, _sock(ctx, 'base_color'))
    if params.get("ridge"):
        b.bump(mask, 1.0, (-400, -200), _sock(ctx, 'normal'), distance=params["ridge"])


def _build_grid(b, ctx, params):
    """Prototype / grey-box grid in real metres on every face, or a UV checker (uv=True)."""
    base = _base(ctx)
    tc = b.node('ShaderNodeTexCoord', (-2100, 0))
    if params.get("uv"):
        checker = b.node('ShaderNodeTexChecker', (-1500, 200))
        b.inp(checker, "Scale", params.get("cells", 8.0))
        b.inp(checker, "Color1", params.get("c1", (0.12, 0.12, 0.13, 1)))
        b.inp(checker, "Color2", params.get("c2", (0.8, 0.8, 0.8, 1)))
        b.link(tc.outputs["UV"], checker.inputs["Vector"])
        col = b.mix('OVERLAY', 0.6, checker.outputs["Color"], tc.outputs["UV"], (-1200, 200))
        b.link(col, _sock(ctx, 'base_color'))
        return
    vec, nrm = tc.outputs["Object"], tc.outputs["Normal"]
    size = params.get("size", 1.0)
    checker = b.node('ShaderNodeTexChecker', (-1500, 600))
    b.inp(checker, "Scale", 1.0 / size)
    b.inp(checker, "Color1", (1, 1, 1, 1))
    b.inp(checker, "Color2", (0, 0, 0, 1))
    b.link(vec, checker.inputs["Vector"])
    col = b.mix('MIX', checker.outputs["Fac"], base, _scale(base, params.get("alt", 0.86)), (-500, 500))
    facing = _vmath(b, 'ABSOLUTE', nrm, (-1950, -600))  # hide only the axis the face points along
    facing = _vmath(b, 'SCALE', facing.outputs["Vector"], (-1800, -600), 1000.0)
    facing = _vmath(b, 'SUBTRACT', facing.outputs["Vector"], (-1650, -600), (577.0, 577.0, 577.0))
    facing = _vmath(b, 'MAXIMUM', facing.outputs["Vector"], (-1500, -600), (0.0, 0.0, 0.0))
    line = params.get("line", (0.92, 0.92, 0.9, 1))
    for i, (cell, width, strength) in enumerate(((size / 4.0, 0.01, 0.6), (size, 0.022, 1.0))):
        y = 200 - i * 450
        g = _vmath(b, 'SCALE', vec, (-1800, y), 1.0 / cell)
        g = _vmath(b, 'ADD', g.outputs["Vector"], (-1640, y), (0.5, 0.5, 0.5))
        g = _vmath(b, 'FRACTION', g.outputs["Vector"], (-1480, y))
        g = _vmath(b, 'SUBTRACT', g.outputs["Vector"], (-1320, y), (0.5, 0.5, 0.5))
        g = _vmath(b, 'ABSOLUTE', g.outputs["Vector"], (-1160, y))
        away = b.node('ShaderNodeVectorMath', (-1000, y), operation='ADD')
        b.link(g.outputs["Vector"], away.inputs[0])
        b.link(facing.outputs["Vector"], away.inputs[1])
        sep = b.node('ShaderNodeSeparateXYZ', (-840, y))
        b.link(away.outputs["Vector"], sep.inputs[0])
        nearest = b.math('MINIMUM', b.math('MINIMUM', sep.outputs[0], sep.outputs[1], (-680, y)), sep.outputs[2],
                         (-540, y))
        mask = b.math('LESS_THAN', nearest, width / cell, (-400, y))
        col = b.mix('MIX', b.math('MULTIPLY', mask, strength, (-300, y - 120)), col, line, (-200, y + 200))
    b.link(col, _sock(ctx, 'base_color'))


def _build_layered(b, ctx, params):
    """A base procedural with moss / snow / sand / dust / rust settled on it (facing=1: on top faces)."""
    base = params.get("base")
    if base:
        PROCEDURALS[base](b, ctx, dict(params.get("base_params") or {}))
    vec = b.coord((-2100, -1000))
    geo = b.node('ShaderNodeNewGeometry', (-2100, -1300))
    up = b.node('ShaderNodeSeparateXYZ', (-1900, -1300))
    b.link(geo.outputs["Normal"], up.inputs[0])
    facing = params.get("facing", 1.0)
    amount = params.get("amount", 0.5)
    n = b.noise(vec, (-1900, -1000), scale=params.get("scale", 2.0), detail=8.0, roughness=0.62)
    value = b.math('MULTIPLY_ADD', up.outputs["Z"], facing, (-1700, -1150))
    b.link(n.outputs["Fac"], value.node.inputs[2])
    t = 0.5 + facing * (1.0 - 2.0 * amount) + (0.5 - amount) * 0.4
    t = min(0.97, max(0.02, t))
    mask = b.ramp((-1500, -1150), [(t, (0, 0, 0, 1)), (min(1.0, t + params.get("soft", 0.08)), (1, 1, 1, 1))])
    mask.label = params.get("label", "Cover Mask")
    b.link(value, mask.inputs["Fac"])
    cover = mask.outputs["Color"]
    fine = b.noise(vec, (-1700, -1500), scale=params.get("detail_scale", 25.0), detail=6.0, roughness=0.6)
    tone = b.ramp((-1500, -1500), [(0.3, params.get("c1", (0.05, 0.14, 0.02, 1))),
                                   (0.7, params.get("c2", (0.16, 0.3, 0.05, 1)))])
    b.link(fine.outputs["Fac"], tone.inputs["Fac"])
    col_sock = _sock(ctx, 'base_color')
    b.link(b.mix('MIX', cover, _as_color(_upstream(col_sock)), tone.outputs["Color"], (-1000, -1000)), col_sock)
    rough_sock = _sock(ctx, 'roughness')
    cr = params.get("rough", 0.9)
    b.link(b.mix('MIX', cover, _as_color(_upstream(rough_sock)), (cr, cr, cr, 1.0), (-1000, -1200)), rough_sock)
    keep = b.math('SUBTRACT', 1.0, cover, (-1200, -1350))
    met_sock = _sock(ctx, 'metallic')
    if met_sock is not None and (met_sock.is_linked or met_sock.default_value > 0.0):
        b.link(b.math('MULTIPLY', _upstream(met_sock), keep, (-1000, -1400)), met_sock)
    coat_sock = _sock(ctx, 'coat_weight')
    if coat_sock is not None and (coat_sock.is_linked or coat_sock.default_value > 0.0):
        b.link(b.math('MULTIPLY', _upstream(coat_sock), keep, (-1000, -1500)), coat_sock)
    if params.get("sheen"):
        sheen_sock = _sock(ctx, 'sheen')
        if sheen_sock is not None:
            b.link(b.math('MULTIPLY', cover, params["sheen"], (-1000, -1600)), sheen_sock)
    normal_sock = _sock(ctx, 'normal')
    if normal_sock is not None:
        thick = b.math('MULTIPLY_ADD', fine.outputs["Fac"], 0.5, (-1200, -1750))
        b.feed(0.5, thick.node.inputs[2])
        height = b.math('MULTIPLY', cover, thick, (-1000, -1750))
        bump = b.node('ShaderNodeBump', (-800, -1750))
        bump.label = "Cover Thickness"
        b.inp(bump, "Strength", 1.0)
        b.inp(bump, "Distance", params.get("thickness", 0.01))
        b.link(height, bump.inputs["Height"])
        if normal_sock.is_linked:
            b.link(normal_sock.links[0].from_socket, bump.inputs["Normal"])
        b.link(bump.outputs["Normal"], normal_sock)


def _build_pebbles(b, ctx, params):
    """Ground with embedded stones or leaves: dirt paths, riverbeds, gravel, forest floor (depth in metres)."""
    vec = b.coord((-1700, 0))
    scale = params.get("scale", 6.0)
    warp = b.noise(vec, (-1500, -350), scale=scale * 0.5, detail=3.0)
    warped = b.mix('LINEAR_LIGHT', params.get("warp", 0.15), vec, warp.outputs["Color"], (-1300, -250))
    vor = b.voronoi(warped, (-1100, -250), scale=scale)
    size = params.get("size", 0.35)
    stone = b.ramp((-900, -250), [(size * 0.55, (1, 1, 1, 1)), (size, (0, 0, 0, 1))], 'EASE')
    stone.label = "Stones"
    b.link(vor.outputs["Distance"], stone.inputs["Fac"])
    if params.get("density", 1.0) < 1.0:  # leave some cells empty
        pick = b.node('ShaderNodeSeparateColor', (-1000, -500))
        b.link(vor.outputs["Color"], pick.inputs[0])
        keep = b.math('LESS_THAN', pick.outputs[1], params["density"], (-850, -500))
        stones = b.math('MULTIPLY', stone.outputs["Color"], keep, (-700, -350))
    else:
        stones = stone.outputs["Color"]
    g = b.noise(vec, (-1100, 300), scale=scale * 2.5, detail=10.0, roughness=0.65)
    ground = b.ramp((-900, 300), [(0.3, params.get("c1", (0.1, 0.07, 0.045, 1))),
                                  (0.7, params.get("c2", (0.24, 0.17, 0.11, 1)))])
    b.link(g.outputs["Fac"], ground.inputs["Fac"])
    bw = b.node('ShaderNodeRGBToBW', (-900, 0))
    b.link(vor.outputs["Color"], bw.inputs[0])
    stone_col = b.ramp((-750, 0), [(0.0, params.get("s1", (0.2, 0.19, 0.18, 1))),
                                   (1.0, params.get("s2", (0.52, 0.5, 0.46, 1)))])
    b.link(bw.outputs[0], stone_col.inputs["Fac"])
    stone_grain = b.mix('MULTIPLY', 0.25, stone_col.outputs["Color"], g.outputs["Fac"], (-550, 0))
    col = b.mix('MIX', stones, ground.outputs["Color"], stone_grain, (-400, 200))
    b.link(col, _sock(ctx, 'base_color'))
    r = ctx["values"].get("roughness", 0.9)
    rough = b.math('MULTIPLY_ADD', stones, params.get("stone_rough", r * 0.75) - r, (-400, -150), clamp=True)
    b.feed(r, rough.node.inputs[2])
    b.link(rough, _sock(ctx, 'roughness'))
    height = b.math('MULTIPLY_ADD', g.outputs["Fac"], 0.15, (-400, -400))
    b.link(stones, height.node.inputs[2])
    b.bump(height, 1.0, (-200, -400), _sock(ctx, 'normal'), distance=params.get("depth", 0.02))


def _build_plaid(b, ctx, params):
    """Tartan / flannel: the same colour stripes along X and Y crossing over a woven texture."""
    vec = _box_coords(b, (-1500, 0))
    stripes = []
    for i, axis in enumerate(('X', 'Y')):
        wave = b.node('ShaderNodeTexWave', (-1200, 300 - i * 300))
        wave.bands_direction = axis
        wave.wave_profile = 'SAW'
        b.inp(wave, "Scale", params.get("scale", 4.0))
        b.inp(wave, "Distortion", 0.0)
        b.inp(wave, "Detail", 0.0)
        b.link(vec, wave.inputs["Vector"])
        ramp = b.ramp((-1000, 300 - i * 300), params["stops"], 'CONSTANT')
        b.link(wave.outputs["Fac"], ramp.inputs["Fac"])
        stripes.append(ramp.outputs["Color"])
    col = b.mix('MIX', 0.5, stripes[0], stripes[1], (-750, 200))
    waves = []
    for axis in ('X', 'Y'):
        w = b.node('ShaderNodeTexWave', (-1000, -400 - len(waves) * 250))
        w.bands_direction = axis
        b.inp(w, "Scale", params.get("weave", 110.0))
        b.inp(w, "Distortion", 0.0)
        b.link(vec, w.inputs["Vector"])
        waves.append(w.outputs["Fac"])
    weave = b.math('MULTIPLY', waves[0], waves[1], (-750, -450))
    shade = b.math('MULTIPLY_ADD', weave, 0.3, (-600, -100), clamp=True)
    b.feed(0.7, shade.node.inputs[2])
    col = b.mix('MULTIPLY', 1.0, col, shade, (-450, 200))
    b.link(col, _sock(ctx, 'base_color'))
    b.bump(weave, params.get("bump", 0.06), (-400, -450), _sock(ctx, 'normal'))


def _build_vertex_color(b, ctx, params):
    """Base colour from the mesh's active colour attribute (vertex paint, imported game assets)."""
    attr = b.node('ShaderNodeVertexColor', (-450, 150))
    attr.label = "Active Color Attribute"
    b.link(attr.outputs["Color"], _sock(ctx, 'base_color'))


def _build_normal_debug(b, ctx, params):
    """Unlit normal visualisation: world normals mapped to RGB (R=X, G=Y, B=Z)."""
    geo = b.node('ShaderNodeNewGeometry', (-800, 0))
    remap = b.node('ShaderNodeVectorMath', (-600, 0), operation='MULTIPLY_ADD')
    b.link(geo.outputs["Normal"], remap.inputs[0])
    remap.inputs[1].default_value = (0.5, 0.5, 0.5)
    remap.inputs[2].default_value = (0.5, 0.5, 0.5)
    emit = b.node('ShaderNodeEmission', (-400, 0))
    b.link(remap.outputs["Vector"], emit.inputs["Color"])
    b.replace_surface(ctx, emit.outputs[0])


def _build_invisible(b, ctx, params):
    """Fully transparent surface (colliders, blockers, helper geometry)."""
    clear = b.node('ShaderNodeBsdfTransparent', (-300, 0))
    b.inp(clear, "Color", (1, 1, 1, 1))
    b.replace_surface(ctx, clear.outputs[0])


def _build_holdout(b, ctx, params):
    """Cuts the object out of the render as alpha (compositing, AR, matte objects)."""
    hold = b.node('ShaderNodeHoldout', (-300, 0))
    b.replace_surface(ctx, hold.outputs[0])


# ---------------------------------------------------------------------------
# Surface finish layer: what separates a "CG" preset from a believable one.
# Real surfaces are never uniform: roughness breaks up, fingerprints and smudges
# collect, there is micro-surface detail and slight colour variation.
# ---------------------------------------------------------------------------

#            roughness breakup, smudges, micro-normal tilt, micro scale, colour variation
FINISH_PROFILES = {
    'metal': (0.35, 0.08, 0.03, 60.0, 0.03),
    'plastic': (0.3, 0.06, 0.02, 80.0, 0.03),
    'wood': (0.2, 0.0, 0.0, 0.0, 0.06),
    'stone': (0.25, 0.0, 0.0, 0.0, 0.07),
    'gem': (0.0, 0.025, 0.0, 0.0, 0.0),
    'glass': (0.0, 0.035, 0.01, 1.5, 0.0),
    'fabric': (0.1, 0.0, 0.0, 0.0, 0.06),
    'organic': (0.25, 0.0, 0.0, 0.0, 0.06),
    'glaze': (0.25, 0.04, 0.01, 40.0, 0.025),
}
GROUP_FINISH = {'METALS': 'metal', 'PLASTICS': 'plastic', 'WOOD': 'wood', 'STONE': 'stone', 'GEMS': 'gem',
                'GLASS': 'glass', 'FABRIC': 'fabric', 'ORGANIC': 'organic', 'CERAMIC': 'glaze'}


def _upstream(sock):
    """What currently drives a socket: the linked output socket or its constant value."""
    if sock.is_linked:
        return sock.links[0].from_socket
    value = sock.default_value
    return tuple(value) if hasattr(value, "__len__") else value


def apply_finish(b, ctx, kind):
    profile = FINISH_PROFILES.get(kind)
    principled = ctx.get("principled")
    if profile is None or principled is None:
        return
    breakup, smudge, tilt, micro_scale, colvar = profile
    before = set(b.nodes)
    vec = b.coord((-2300, 0))
    r0 = ctx["values"].get("roughness", 0.5)

    rough_sock = _sock(ctx, 'roughness')
    if rough_sock is not None and (breakup or smudge):
        value = _upstream(rough_sock)
        if breakup:
            n = b.noise(vec, (-2100, 350), scale=2.5, detail=8.0, roughness=0.6)
            centered = b.math('SUBTRACT', n.outputs["Fac"], 0.5, (-1900, 350))
            amp = max(0.03, r0 * breakup)
            value_new = b.math('MULTIPLY_ADD', centered, amp * 2.0, (-1700, 350), clamp=True)
            b.feed(value, value_new.node.inputs[2])
            value = value_new
        if smudge:
            sm = b.noise(vec, (-2100, 100), scale=1.4, detail=3.0, distortion=0.8)
            mask = b.ramp((-1900, 100), [(0.56, (0, 0, 0, 1)), (0.74, (1, 1, 1, 1))])
            mask.label = "Smudges"
            b.link(sm.outputs["Fac"], mask.inputs["Fac"])
            value_new = b.math('MULTIPLY_ADD', mask.outputs["Color"], smudge, (-1550, 200), clamp=True)
            b.feed(value, value_new.node.inputs[2])
            value = value_new
        b.feed(value, rough_sock)

    normal_sock = _sock(ctx, 'normal')
    if tilt and normal_sock is not None:
        m = b.noise(vec, (-2100, -200), scale=micro_scale, detail=4.0)
        bump = b.node('ShaderNodeBump', (-1700, -200))
        bump.label = "Micro Surface"
        b.inp(bump, "Strength", 1.0)
        b.inp(bump, "Distance", tilt / micro_scale)
        b.link(m.outputs["Fac"], bump.inputs["Height"])
        existing = normal_sock.links[0].from_node if normal_sock.is_linked else None
        if existing is None:
            b.link(bump.outputs["Normal"], normal_sock)
        elif existing.bl_idname == 'ShaderNodeBump' and not existing.inputs["Normal"].is_linked:
            b.link(bump.outputs["Normal"], existing.inputs["Normal"])  # chain below the material's own bump

    col_sock = _sock(ctx, 'base_color')
    if colvar and col_sock is not None:
        source = _upstream(col_sock)
        n = b.noise(vec, (-2100, -450), scale=1.2, detail=3.0)
        val = b.math('MULTIPLY_ADD', n.outputs["Fac"], colvar * 2.0, (-1900, -450))
        b.feed(1.0 - colvar, val.node.inputs[2])
        hsv = b.node('ShaderNodeHueSaturation', (-1700, -450))
        hsv.label = "Colour Variation"
        b.feed(val, hsv.inputs["Value"])
        b.feed(source, hsv.inputs["Color"])
        b.link(hsv.outputs["Color"], col_sock)

    frame = b.node('NodeFrame', (-2350, 500))
    frame.label = "Surface Finish"
    for node in set(b.nodes) - before:
        if node is not frame:
            node.parent = frame


PROCEDURALS = {
    'brushed': _build_brushed, 'wood': _build_wood, 'concrete': _build_concrete, 'speckle': _build_speckle,
    'marble': _build_marble, 'fabric': _build_fabric, 'leather': _build_leather, 'water': _build_water,
    'rust': _build_rust, 'hammered': _build_hammered, 'galvanized': _build_galvanized, 'flakes': _build_flakes,
    'carbon': _build_carbon, 'brick': _build_brick, 'terrazzo': _build_terrazzo, 'veins': _build_veins,
    'lapis': _build_lapis, 'malachite': _build_malachite, 'opal': _build_opal, 'stained': _build_stained,
    'ice': _build_ice, 'skin': _build_skin, 'lava': _build_lava, 'plasma': _build_plasma, 'scifi': _build_scifi,
    'clay': _build_clay, 'toon': _build_toon, 'noir': _build_noir, 'halftone': _build_halftone,
    'hatching': _build_hatching, 'outline': _build_outline, 'flat': _build_flat, 'wireframe': _build_wireframe,
    'hologram': _build_hologram, 'forcefield': _build_forcefield, 'xray': _build_xray,
    'scratches': _build_scratches, 'damascus': _build_damascus, 'ridges': _build_ridges, 'bands': _build_bands,
    'cracks': _build_cracks, 'bark': _build_bark, 'iridescent': _build_iridescent, 'chipped': _build_chipped,
    'tiles': _build_tiles, 'planks': _build_planks, 'tread': _build_tread, 'camo': _build_camo,
    'stripes': _build_stripes, 'grid': _build_grid, 'layered': _build_layered, 'pebbles': _build_pebbles,
    'plaid': _build_plaid, 'vertex_color': _build_vertex_color, 'normal_debug': _build_normal_debug,
    'invisible': _build_invisible, 'holdout': _build_holdout,
}


# ---------------------------------------------------------------------------
# Creation
# ---------------------------------------------------------------------------

def new_principled_material(name):
    """Create a material with exactly one Principled BSDF + Material Output."""
    mat = bpy.data.materials.new(name)
    tree = utils.ensure_node_tree(mat)
    principled = next((n for n in tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    output = utils.get_output_node(tree)
    if principled is None or output is None:
        tree.nodes.clear()
        output = tree.nodes.new('ShaderNodeOutputMaterial')
        output.location = (300, 0)
        principled = tree.nodes.new('ShaderNodeBsdfPrincipled')
        principled.location = (0, 0)
        tree.links.new(principled.outputs[0], output.inputs['Surface'])
    if not utils.PRINCIPLED_INPUTS:
        utils.PRINCIPLED_INPUTS.update(s.name for s in principled.inputs)
    return mat, principled, output


def apply_values(mat, principled, values):
    for key, value in values.items():
        utils.set_socket(principled, key, value)
    base = values.get("base_color")
    if base is not None:
        mat.diffuse_color = tuple(base[:3]) + (1.0,)
    if "metallic" in values:
        mat.metallic = values["metallic"]
    if "roughness" in values:
        mat.roughness = values["roughness"]


def preset_tooltip(key):
    preset = PRESETS.get(key)
    if preset is None:
        return ""
    text = preset.get("desc") or f"Create a new '{preset['label']}' material"
    return f"{preset['label']} ({GROUP_LABELS.get(preset['group'], '')}): {text}"


def create_preset_material(key, name=None):
    preset = PRESETS[key]
    mat, principled, output = new_principled_material(name or preset["label"])
    apply_values(mat, principled, preset["values"])
    builder = preset.get("procedural")
    ctx = dict(mat=mat, principled=principled, output=output, values=preset["values"])
    if builder:
        PROCEDURALS[builder](TreeBuilder(mat), ctx, dict(preset.get("params") or {}))
    if not preset.get("npr"):
        apply_finish(TreeBuilder(mat), ctx, preset.get("finish", GROUP_FINISH.get(preset["group"])))
    if preset.get("transparent"):
        utils.set_blend_transparent(mat, True)
    mat.amm.category_id = preset["category"]
    if preset.get("npr"):
        mat.amm.tags = "stylized, npr" + (", eevee" if preset.get("eevee") else "")
    mat.amm.uid = utils.new_uid()
    return mat


def search_presets(group='ALL', text=""):
    """Preset keys matching a group and a search text (label, key, group)."""
    text = text.strip().lower()
    result = []
    for key, preset in PRESETS.items():
        if text:
            hay = f"{preset['label']} {key} {GROUP_LABELS.get(preset['group'], '')} {preset['category']}".lower()
            if not all(word in hay for word in text.split()):
                continue
        elif group != 'ALL' and preset["group"] != group:
            continue
        result.append(key)
    return result
