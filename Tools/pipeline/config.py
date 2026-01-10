from __future__ import annotations
from dataclasses import dataclass
from typing import Literal
from pathlib import Path

# File types to scan for
TEXTURE_EXTENSIONS = (
    ".png",
    ".tga",
    ".jpg",
    ".jpeg",
    ".exr",
    ".tif",
    ".tiff",
)

ColorIntent = Literal["color", "data"]

@dataclass(frozen=True)
class MapTypeConfig:
    goal_suffix: str                  
    synonyms: tuple[str, ...]         
    color_intent: ColorIntent          
    
@dataclass(frozen=True)
class PackProfile:
    name: str
    output_suffix: str
    channels: dict[str, str]  # channel -> map_type (by key in MAP_TYPES)

PACK_PROFILES = {
    "unreal_orm": PackProfile(
        name="unreal_orm",
        output_suffix="_ORM",
        channels={
            "R": "ao",
            "G": "rough",
            "B": "metal",
        },
    ),
}

""" DATA MAP """

MAP_TYPES: dict[str, MapTypeConfig] = {
    "basecolor": MapTypeConfig(
        goal_suffix="_BaseColor",
        synonyms=("bc", "basecolor", "base_color", "albedo", "diffuse", "color"),
        color_intent="color",
    ),
    "emissive": MapTypeConfig(
        goal_suffix="_Emissive",
        synonyms=("emissive", "emit", "glow"),
        color_intent="color",
    ),
    "normal": MapTypeConfig(
        goal_suffix="_Normal",
        synonyms=("normal", "normals", "nrm"),
        color_intent="data",
    ),
    "rough": MapTypeConfig(
        goal_suffix="_Roughness",
        synonyms=("rough", "roughness"),
        color_intent="data",
    ),
    "metal": MapTypeConfig(
        goal_suffix="_Metalness",
        synonyms=("metal", "metallic", "metalness"),
        color_intent="data",
    ),
    "ao": MapTypeConfig(
        goal_suffix="_AO",
        synonyms=("ao", "ambientocclusion", "ambient_occlusion"),
        color_intent="data",
    ),
    "height": MapTypeConfig(
        goal_suffix="_Height",
        synonyms=("height", "disp", "displacement"),
        color_intent="data",
    ),
    "mask": MapTypeConfig(
        goal_suffix="_Mask",
        synonyms=("mask", "opacity", "opacitymask"),
        color_intent="data",
    ),
    "packed_orm": MapTypeConfig(
        goal_suffix="_ORM",
        synonyms=("orm", "occlusionroughnessmetallic"),
        color_intent="data",
    ),
}

""" SPLIT UP LISTS """

# canonical suffix per logical map type
GOAL_SUFFIXES = {
    map_name: cfg.goal_suffix
    for map_name, cfg in MAP_TYPES.items()
}

# synonyms per logical map type
MAP_TYPE_SYNONYMS = {
    map_name: cfg.synonyms
    for map_name, cfg in MAP_TYPES.items()
}

# color intent by logical map type
MAP_COLOR_INTENT = {
    map_name: cfg.color_intent
    for map_name, cfg in MAP_TYPES.items()
}

# optional: color intent by suffix (canonical suffix -> "color"/"data")
COLOR_INTENT_BY_SUFFIX = {
    cfg.goal_suffix: cfg.color_intent
    for cfg in MAP_TYPES.values()
}


LOG_PATH_ABSOLUTE = "E:\\3D\\LumaFlow\\Tools\\log_main.json"

TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "_template"

DEFAULT_UNREAL_TEMPLATE = TEMPLATES_ROOT / "unreal" / "5.6" / "template_ue_proj"

DEFAULT_UNITY_TEMPLATE = TEMPLATES_ROOT / "unity" / "6.2" / "template_unity_proj"