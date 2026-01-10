# Tools/packer/init_project_cli.py
import argparse
from pathlib import Path

from pipeline.project_initialize import init_project


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize a new project with folder structure and config."
    )
    parser.add_argument(
        "--name", "-n",
        required=True,
        help="Project name (folder will be created with this name).",
    )
    parser.add_argument(
        "--root", "-r",
        required=True,
        help="Root directory where the project folder should be created.",
    )
    parser.add_argument(
        "--tools", "-t",
        nargs="+",
        default=["maya", "unreal", "painter"],
        help=(
            "Tools to prepare for. "
            "Supported: maya, unreal, unity, painter, designer, marvelous, "
            "zbrush, houdini"
        ),
    )
    parser.add_argument(
        "--pbr-profile", "-p",
        default="unreal_orm",
        help="Name of the PBR profile used by your texture tools.",
    )
    parser.add_argument(
        "--tex-res", "-tr",
        type=int,
        default=2048,
        help="Default texture resolution (e.g. 2048).",
    )
    parser.add_argument(
        "--color-space", "-cp",
        default="aces_1.3",
        help="Default color space (e.g. aces_1.3, srgb).",
    )
    
    parser.add_argument("--unreal-version", "-uev", help="Optional Unreal Engine version (e.g. 5.6).")
    parser.add_argument("--unity-version", "-uv", help="Optional Unity version (e.g. 2022.3.10f1).")


    args = parser.parse_args()

    project_root = init_project(
        name=args.name,
        root=args.root,
        tools=args.tools,
        engine="",
        pbr_profile=args.pbr_profile,
        default_texture_res=args.tex_res,
        color_space=args.color_space,
        unreal_version=args.unreal_version,
        unity_version=args.unity_version,
    )

    print(f"[INIT] Done. Project at: {project_root}")


if __name__ == "__main__":
    main()
