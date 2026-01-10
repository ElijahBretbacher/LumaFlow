import os
import json
import subprocess
from pathlib import Path

import maya.cmds as cmds


def _find_luma_project_root_from_maya() -> Path | None:
    maya_root_str = cmds.workspace(q=True, rootDirectory=True)
    start = Path(maya_root_str).resolve()

    for candidate in [start] + list(start.parents):
        cfg_path = candidate / "project_config.json"
        if cfg_path.is_file():
            return candidate

    return None


def run_lumaflow_diagnose():
    """
    Run a LumaFlow diagnose pass for the current Maya project.
    """

    # 1) Find Luma project root (folder that holds project_config.json)
    proj_root = _find_luma_project_root_from_maya()
    if proj_root is None:
        cmds.warning(
            "LumaFlow: Could not find project_config.json by walking up from the "
            "current Maya workspace. Is this scene inside a Luma project?"
        )
        return

    # 2) Load project_config.json
    config_path = proj_root / "project_config.json"
    try:
        with config_path.open("r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception as e:
        cmds.warning(f"LumaFlow: Failed to read project_config.json: {e}")
        return
    
    
    paths_cfg = cfg.get("paths", {})
    tex_rel = paths_cfg.get("textures_engine_ready", "textures/engine_ready")

    textures_folder = (proj_root / tex_rel).resolve()
    if not textures_folder.is_dir():
        cmds.warning(f"LumaFlow: textures folder does not exist: {textures_folder}")
        return

    profile = cfg.get("pbr_profile", "unreal_orm")

    # 4) Locate LumaFlow Python + root via environment variables
    luma_python = os.environ.get("LUMA_PYTHON", "python")
    luma_root = os.environ.get("LUMA_ROOT", "")

    if not luma_root:
        cmds.warning("LumaFlow: LUMA_ROOT environment variable is not set.")
        return

    tools_dir = Path(luma_root).resolve()
    if not tools_dir.is_dir():
        cmds.warning(f"LumaFlow: LUMA_ROOT does not point to a valid folder: {tools_dir}")
        return

    # 5) Build subprocess env
    env = os.environ.copy()
    # Ensure LumaFlow's Tools folder is on PYTHONPATH so `python -m luma` works
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(tools_dir) + (os.pathsep + existing_pp if existing_pp else "")

    # 6) Run `luma diagnose`
    tex_arg = str(textures_folder)
    cmd_list = [
        luma_python,
        "-m", "luma",
        "diagnose",
        "-f", tex_arg,
        "--profile", profile,
    ]

    try:
        result = subprocess.run(
            cmd_list,
            cwd=str(tools_dir),
            env=env,
            capture_output=True,
            text=True,
        )
    except Exception as e:
        cmds.warning(f"LumaFlow [diagnose]: Failed to run command: {e}")
        return

    # Print stdout/stderr into Script Editor
    if result.stdout:
        print(f"\n[LumaFlow diagnose stdout]\n{result.stdout}")
    if result.stderr:
        print(f"\n[LumaFlow diagnose stderr]\n{result.stderr}")

    if result.returncode != 0:
        cmds.warning(f"LumaFlow [diagnose] exited with code {result.returncode}")


# Run immediately when you click the shelf button:
run_lumaflow_diagnose()
