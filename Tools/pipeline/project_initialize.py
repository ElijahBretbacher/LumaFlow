# Tools/pipeline/project_init.py
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional
import json
import shutil
from datetime import datetime

from .config import TEMPLATES_ROOT, DEFAULT_UNREAL_TEMPLATE, DEFAULT_UNITY_TEMPLATE

@dataclass
class ProjectConfig:
    name: str
    root: str                   # root folder path
    tools: List[str]            # ["maya", "unreal", "painter"]
    pbr_profile: str            # e.g. "unreal_orm"
    default_texture_res: int    # e.g. 2048, 4096
    color_space: str            # e.g. "aces_1.3" or "srgb"
    created_at: str
    unreal_version: Optional[str] = None
    unity_version: Optional[str] = None


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _setup_designer(project_root: Path) -> None:
    designer_root = project_root / "designer"
    _ensure_dir(designer_root / "projects")
    _ensure_dir(designer_root / "graphs")
    _ensure_dir(designer_root / "exports")


def _setup_marvelous(project_root: Path) -> None:
    mv_root = project_root / "marvelous"
    _ensure_dir(mv_root / "projects")
    _ensure_dir(mv_root / "cache")
    _ensure_dir(mv_root / "exports")


def _setup_zbrush(project_root: Path) -> None:
    zb_root = project_root / "zbrush"
    _ensure_dir(zb_root / "projects")
    _ensure_dir(zb_root / "exports")


def _setup_houdini(project_root: Path) -> None:
    h_root = project_root / "houdini"
    _ensure_dir(h_root / "hip")
    _ensure_dir(h_root / "hda")
    _ensure_dir(h_root / "cache")


def _create_common_folders(project_root: Path) -> None:
    _ensure_dir(project_root / "assets" / "props")
    _ensure_dir(project_root / "assets" / "characters")
    _ensure_dir(project_root / "assets" / "environment")

    _ensure_dir(project_root / "textures" / "sources")
    _ensure_dir(project_root / "textures" / "painter_exports")
    _ensure_dir(project_root / "textures" / "engine_ready")


def _setup_maya_project(project_root: Path, project_name: str) -> None:
    maya_root = project_root / "maya"
    _ensure_dir(maya_root / "scenes")
    _ensure_dir(maya_root / "sourceimages")
    _ensure_dir(maya_root / "images")
    _ensure_dir(maya_root / "cache")

    workspace = maya_root / "workspace.mel"
    if not workspace.exists():
        workspace.write_text(
            f'// Maya workspace for {project_name}\n'
            'workspace -fr "images" "images";\n'
            'workspace -fr "scenes" "scenes";\n'
            'workspace -fr "sourceImages" "sourceimages";\n'
            'workspace -fr "cache" "cache";\n',
            encoding="utf-8"
        )


def _setup_unreal_project(project_root: Path, project_name: str, unreal_version="") -> None:
    unreal_root = project_root / "unreal"
    _ensure_dir(unreal_root)

    template_project = TEMPLATES_ROOT / "unreal" #/ "template_ue5_6"
    if not unreal_version == "":
        template_project = template_project / unreal_version / "template_ue_proj"
    else:
        # default to 5.6
        template_project = DEFAULT_UNREAL_TEMPLATE
        
    if not template_project.is_dir():
        print(f"[LOG] Lookup Directory: {template_project}")
        print("[WARN] Unreal template not found. Creating placeholder folder instead.")
        _ensure_dir(unreal_root / project_name)
        return

    target_project_root = unreal_root / project_name
    if target_project_root.exists():
        print(f"[INFO] Unreal project folder already exists: {target_project_root}")
    else:
        shutil.copytree(template_project, target_project_root)

    # rename .uproject file
    for uproj in target_project_root.glob("*.uproject"):
        new_uproj = target_project_root / f"{project_name}.uproject"
        if uproj.name != new_uproj.name:
            uproj.rename(new_uproj)
        break
    
def _setup_unity_project(
project_root: Path,
project_name: str,
unity_version="",
) -> None:
    unity_root = project_root / "unity"
    _ensure_dir(unity_root)

    template_project = TEMPLATES_ROOT / "unity"
    if not unity_version == "":
        template_project = template_project / unity_version / "template_unity_proj"
    else:
        # default to 6.2
        template_project = DEFAULT_UNITY_TEMPLATE
        
    if not template_project.is_dir():
        print("[WARN] Unity template not found. Creating placeholder folder instead.")
        _ensure_dir(unity_root / project_name)
        return

    target_project_root = unity_root / project_name
    if target_project_root.exists():
        print(f"[INFO] Unity project folder already exists: {target_project_root}")
    else:
        shutil.copytree(template_project, target_project_root)



def _setup_painter_folders(project_root: Path) -> None:
    painter_root = project_root / "painter"
    _ensure_dir(painter_root / "projects")
    _ensure_dir(painter_root / "exports")


def init_project(
    name: str,
    root: str | Path,
    tools: list[str],
    engine: str,
    pbr_profile: str = "unreal_orm",
    default_texture_res: int = 2048,
    color_space: str = "aces_1.3",
    unreal_version: str = "",
    unity_version: str = "",
) -> Path:
    root_path = Path(root)
    project_root = root_path / name
    project_root.mkdir(parents=True, exist_ok=True)

    print(f"[INIT] Creating project at: {project_root}")

    # common dirs (assets, textures, ...)
    _create_common_folders(project_root)

    # Maya
    if "maya" in tools:
        print("[INIT] Setting up Maya project structure...")
        _setup_maya_project(project_root, name)

    # Unreal
    if "unreal" in tools:
        print(f"[INIT] Setting up Unreal project (version={unreal_version})...")
        _setup_unreal_project(project_root, name, unreal_version=unreal_version)

    # Unity
    if "unity" in tools:
        print(f"[INIT] Setting up Unity project (version={unity_version})...")
        _setup_unity_project(project_root, name, unity_version=unity_version)

    # Painter
    if "painter" in tools:
        print("[INIT] Setting up Substance Painter folders...")
        _setup_painter_folders(project_root)

    # Designer
    if "designer" in tools:
        print("[INIT] Setting up Substance Designer folders...")
        _setup_designer(project_root)

    # Marvelous Designer
    if "marvelous" in tools:
        print("[INIT] Setting up Marvelous Designer folders...")
        _setup_marvelous(project_root)

    # ZBrush
    if "zbrush" in tools:
        print("[INIT] Setting up ZBrush folders...")
        _setup_zbrush(project_root)

    # Houdini
    if "houdini" in tools:
        print("[INIT] Setting up Houdini folders...")
        _setup_houdini(project_root)

    cfg = ProjectConfig(
        name=name,
        root=str(project_root),
        tools=tools,
        pbr_profile=pbr_profile,
        default_texture_res=default_texture_res,
        color_space=color_space,
        unreal_version=unreal_version,
        unity_version=unity_version,
        created_at=datetime.now().isoformat(timespec="seconds"),
    )

    config_path = project_root / "project_config.json"
    with config_path.open("w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2)

    print("[INIT] Wrote project_config.json")
    return project_root