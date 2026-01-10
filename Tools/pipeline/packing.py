# pipeline/packing.py
from __future__ import annotations
from pathlib import Path
from typing import Optional
import re

from PIL import Image

from .config import TEXTURE_EXTENSIONS, MAP_TYPES, PACK_PROFILES, PackProfile

UDIM_REGEX = re.compile(r"([._])(\d{4})$")  # e.g. Rock_ao.1001 or Rock_ao_1001


def _split_udim(stem: str) -> tuple[str, str]:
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


def _load_gray(path: Path) -> Image.Image:
    img = Image.open(path)
    return img.convert("L")


def _collect_groups(folder: Path) -> dict[tuple[str, str], dict[str, Path]]:
    groups: dict[tuple[str, str], dict[str, Path]] = {}

    for path in folder.iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXTURE_EXTENSIONS:
            continue

        stem = path.stem  # filename without extension
        stem_no_udim, udim_part = _split_udim(stem)
        map_type = _find_map_type_for_stem(stem_no_udim)
        if map_type is None:
            continue

        # base_name = stem without canonical suffix
        cfg = MAP_TYPES[map_type]
        base_name = stem_no_udim[: -len(cfg.goal_suffix)]
        base_name = base_name.rstrip("_-. ")

        key = (base_name, udim_part)

        if not base_name:
            # if we somehow only had the suffix, skip
            continue

        slot = groups.setdefault(key, {})
        slot[map_type] = path

    return groups


def _pack_group(
    base_name: str,
    udim_part: str,
    maps: dict[str, Path],
    profile: PackProfile,
    folder: Path,
    dry_run: bool,
) -> None:
    """
    Pack the maps for a single (base_name, udim) group according to profile.
    """
    # Collect required map paths
    channel_images: dict[str, Image.Image] = {}
    first_size: Optional[tuple[int, int]] = None

    for channel, map_type in profile.channels.items():
        path = maps.get(map_type)
        if path is None:
            print(f"  [SKIP] {base_name}{udim_part}: missing map '{map_type}' for channel {channel}")
            return

        img = _load_gray(path)
        if first_size is None:
            first_size = img.size
        elif img.size != first_size:
            print(f"  [SKIP] {base_name}{udim_part}: size mismatch in maps")
            return

        channel_images[channel] = img

    # Build channel order
    available_channels = "".join(c for c in ["R", "G", "B", "A"] if c in profile.channels)
    if not available_channels:
        print(f"  [SKIP] {base_name}{udim_part}: no channels defined in profile")
        return

    # Assemble bands in correct order
    bands = []
    for c in available_channels:
        bands.append(channel_images[c])

    mode = "RGB" if "A" not in available_channels else "RGBA"
    packed = Image.merge(mode, bands)

    output_name = f"{base_name}{profile.output_suffix}{udim_part}.png"
    output_path = folder / output_name

    if dry_run:
        print(f"  [DRY RUN] Would write packed texture: {output_path.name}")
    else:
        packed.save(output_path)
        print(f"  [OK] Packed texture written: {output_path.name}")


def pack_folder(
    folder: str | Path,
    profile_name: str = "unreal_orm",
    dry_run: bool = False,
) -> None:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(f"{folder_path} is not a directory")

    if profile_name not in PACK_PROFILES:
        raise ValueError(f"Unknown pack profile: {profile_name!r}. "
                         f"Available: {', '.join(PACK_PROFILES.keys())}")

    profile = PACK_PROFILES[profile_name]

    print(f"[PBR PACKER] Folder: {folder_path}")
    print(f"[PBR PACKER] Profile: {profile.name} (channels={profile.channels})")

    groups = _collect_groups(folder_path)
    if not groups:
        print("[PBR PACKER] No matching textures found for packing.")
        return

    for (base_name, udim_part), maps in groups.items():
        print(f"\n[GROUP] {base_name}{udim_part}")
        _pack_group(base_name, udim_part, maps, profile, folder_path, dry_run=dry_run)
