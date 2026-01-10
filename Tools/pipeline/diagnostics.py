# Tools/pipeline/diagnostics.py
from __future__ import annotations
from pathlib import Path
from typing import Optional
import re

from PIL import Image

from .config import TEXTURE_EXTENSIONS, MAP_TYPES, PACK_PROFILES, PackProfile


UDIM_REGEX = re.compile(r"([._])(\d{4})$")  # e.g. Rock_ao.1001 or Rock_ao_1001


def _split_udim(stem: str) -> tuple[str, str]:
    """
    Split <stem> into (base, udim_part) where udim_part includes separator,
    e.g. 'Rock_ao.1001' -> ('Rock_ao', '.1001')
         'Rock_ao_1001' -> ('Rock_ao', '_1001')
    If no UDIM, returns (stem, "").
    """
    m = UDIM_REGEX.search(stem)
    if not m:
        return stem, ""
    new_stem = stem[: m.start()]
    udim_part = m.group(0)  # including separator
    return new_stem, udim_part


def _find_map_type_for_stem(stem: str) -> Optional[str]:
    lower = stem.lower()
    for map_type, cfg in MAP_TYPES.items():
        suf = cfg.goal_suffix.lower()
        if lower.endswith(suf):
            return map_type
    return None


def diagnose_textures(folder: str | Path, profile_name: str = "unreal_orm") -> None:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(f"{folder_path} is not a directory")

    if profile_name not in PACK_PROFILES:
        raise ValueError(
            f"Unknown pack profile: {profile_name!r}. "
            f"Available: {', '.join(PACK_PROFILES.keys())}"
        )

    profile: PackProfile = PACK_PROFILES[profile_name]
    required_map_types = set(profile.channels.values())

    print(f"[DIAGNOSE] Folder:  {folder_path}")
    print(f"[DIAGNOSE] Profile: {profile.name} (channels={profile.channels})")

    # --- scan folder and build groups + unknown files ---------------------
    groups: dict[tuple[str, str], dict[str, Path]] = {}
    unknown_files: list[Path] = []

    for path in folder_path.iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXTURE_EXTENSIONS:
            continue

        stem = path.stem
        stem_no_udim, udim_part = _split_udim(stem)
        map_type = _find_map_type_for_stem(stem_no_udim)

        if map_type is None:
            # Filename doesn't match any canonical suffix -> warn later
            unknown_files.append(path)
            continue

        cfg = MAP_TYPES[map_type]
        # remove canonical suffix from the stem to get base_name
        base_name = stem_no_udim[: -len(cfg.goal_suffix)]
        base_name = base_name.rstrip("_-. ")
        if not base_name:
            # Weird case: just skip instead of crashing
            unknown_files.append(path)
            continue

        key = (base_name, udim_part)
        groups.setdefault(key, {})[map_type] = path

    total_groups = len(groups)
    ok_groups = 0

    # (base_name, udim_part, missing_types, existing_maps)
    groups_missing: list[tuple[str, str, list[str], dict[str, Path]]] = []
    # (group_label, map_type -> (path, size))
    groups_size_mismatch: list[tuple[str, dict[str, tuple[Path, tuple[int, int]]]]] = []

    # --- analyze each group -----------------------------------------------
    for (base_name, udim_part), maps in groups.items():
        group_label = f"{base_name}{udim_part}"

        # 1) missing maps (per profile)
        missing_types = [mt for mt in required_map_types if mt not in maps]

        # 2) resolution consistency
        size_info: dict[str, tuple[Path, tuple[int, int]]] = {}
        sizes_seen: set[tuple[int, int]] = set()

        for mt, tex_path in maps.items():
            try:
                with Image.open(tex_path) as img:
                    size = img.size
            except Exception:
                # If we can't open it, treat as a weird "size"
                size = (-1, -1)
            size_info[mt] = (tex_path, size)
            sizes_seen.add(size)

        has_size_mismatch = len({s for s in sizes_seen if s != (-1, -1)}) > 1
        if has_size_mismatch:
            groups_size_mismatch.append((group_label, size_info))

        if missing_types:
            groups_missing.append((base_name, udim_part, missing_types, maps))

        if not missing_types and not has_size_mismatch:
            ok_groups += 1

    # --- summary ----------------------------------------------------------
    print("\n[SUMMARY]")
    print(f"  Asset groups analyzed:      {total_groups}")
    print(f"  OK groups:                  {ok_groups}")
    print(f"  Groups with missing maps:   {len(groups_missing)}")
    print(f"  Groups with size mismatches:{len(groups_size_mismatch)}")
    print(f"  Unknown-suffix files:       {len(unknown_files)}")

    # --- details: missing maps with expected paths ------------------------
    if groups_missing:
        print("\n[DETAILS] Missing maps (expected paths):")
        for base_name, udim_part, missing_types, maps in groups_missing:
            group_label = f"{base_name}{udim_part}"
            # Guess extension from one existing map in this group, fallback to .png
            example_ext = (
                next(iter(maps.values())).suffix.lower() if maps else ".png"
            )
            for mt in missing_types:
                canonical_suffix = MAP_TYPES[mt].goal_suffix
                expected_name = f"{base_name}{canonical_suffix}{udim_part}{example_ext}"
                expected_path = folder_path / expected_name
                print(f"  {group_label}: missing '{mt}' -> {expected_path}")

    # --- details: size mismatches -----------------------------------------
    if groups_size_mismatch:
        print("\n[DETAILS] Size mismatches:")
        for group_label, size_info in groups_size_mismatch:
            print(f"  {group_label}:")
            for mt, (tex_path, size) in size_info.items():
                w, h = size
                print(f"    {mt:<8} {w}x{h}  ({tex_path})")

    # --- details: unknown-suffix files ------------------------------------
    if unknown_files:
        print("\n[DETAILS] Files with unknown / unsupported suffixes:")
        for path in unknown_files:
            print(f"  {path}")
