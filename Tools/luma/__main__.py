from __future__ import annotations

import argparse
from pathlib import Path

from pipeline.project_initialize import init_project
from pipeline.rename import rename_folder
from pipeline.packing import pack_folder
from pipeline.diagnostics import diagnose_textures
from pipeline.config import PACK_PROFILES

BANNER = r"""
┌───────────────────────────────────────────────┐
│                   LumaFlow                    │
│      cross-DCC PBR pipeline & initializer     │
│   maya · houdini · painter · designer · md    │
│        zbrush · unreal · unity · more         │
└───────────────────────────────────────────────┘
"""


def cmd_init_project(args: argparse.Namespace) -> None:
    project_root = init_project(
        name=args.name,
        root=args.root,
        tools=args.tools,
        engine=args.engine,
        pbr_profile=args.pbr_profile,
        default_texture_res=args.tex_res,
        color_space=args.color_space,
        unreal_version=args.unreal_version,
        unity_version=args.unity_version,
    )
    print(f"[LumaFlow] Project created at: {project_root}")


def cmd_rename(args: argparse.Namespace) -> None:
    folder = Path(args.folder)
    rename_folder(folder, dry_run=args.dry_run)


def cmd_pack(args: argparse.Namespace) -> None:
    folder = Path(args.folder)
    pack_folder(folder, profile_name=args.profile, dry_run=args.dry_run)


def cmd_diagnose(args: argparse.Namespace) -> None:
    folder = Path(args.folder)
    diagnose_textures(folder, profile_name=args.profile)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="luma",
        description=(BANNER),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ---- init-project ----------------------------------------------------
    p_init = subparsers.add_parser(
        "init-project",
        help="Initialize a new project with folders + project_config.json",
    )
    p_init.add_argument("--name", required=True, help="Project name (folder name).")
    p_init.add_argument("--root", required=True, help="Root directory to create the project in.")
    p_init.add_argument(
        "--tools",
        nargs="+",
        default=["maya", "unreal", "painter"],
        help=(
            "Tools to set up. "
            "Supported: maya, unreal, unity, painter, designer, marvelous, zbrush, houdini"
        ),
    )
    p_init.add_argument(
        "--engine",
        default="unreal",
        help="Target engine (unreal, unity, offline, ...).",
    )
    p_init.add_argument(
        "--pbr-profile",
        default="unreal_orm",
        help="Default PBR profile for this project.",
    )
    p_init.add_argument(
        "--tex-res",
        type=int,
        default=2048,
        help="Default texture resolution (e.g. 2048).",
    )
    p_init.add_argument(
        "--color-space",
        default="aces_1.3",
        help="Default color space (e.g. aces_1.3, srgb).",
    )
    p_init.add_argument(
        "--unreal-version",
        help="Optional Unreal Engine version (e.g. 5.6).",
    )
    p_init.add_argument(
        "--unity-version",
        help="Optional Unity version (e.g. 2022.3.10f1).",
    )
    p_init.set_defaults(func=cmd_init_project)

    # ---- rename ----------------------------------------------------------
    p_rename = subparsers.add_parser(
        "rename",
        help="Normalize texture filenames to canonical suffixes.",
    )
    p_rename.add_argument(
        "-f", "--folder",
        required=True,
        help="Folder containing textures to rename.",
    )
    p_rename.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned renames but do not change files.",
    )
    p_rename.set_defaults(func=cmd_rename)

    # ---- pack ------------------------------------------------------------
    profile_choices = list(PACK_PROFILES.keys())

    p_pack = subparsers.add_parser(
        "pack",
        help="Pack PBR textures (AO/Rough/Metal/etc.) according to a profile.",
    )
    p_pack.add_argument(
        "-f", "--folder",
        required=True,
        help="Folder containing textures to pack.",
    )
    p_pack.add_argument(
        "--profile",
        default="unreal_orm",
        choices=profile_choices,
        help=f"Pack profile to use (default: unreal_orm). "
             f"Available: {', '.join(profile_choices)}",
    )
    p_pack.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned packs but do not write files.",
    )
    p_pack.set_defaults(func=cmd_pack)

    # ---- diagnose --------------------------------------------------------
    p_diag = subparsers.add_parser(
        "diagnose",
        help="Analyze a texture folder for missing maps, size mismatches and unknown names.",
    )
    p_diag.add_argument(
        "-f", "--folder",
        required=True,
        help="Folder containing textures to diagnose.",
    )
    p_diag.add_argument(
        "--profile",
        default="unreal_orm",
        choices=profile_choices,
        help="Pack profile whose map requirements will be checked.",
    )
    p_diag.set_defaults(func=cmd_diagnose)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
