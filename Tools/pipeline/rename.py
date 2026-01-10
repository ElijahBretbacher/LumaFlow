# Tools/pipeline/naming.py
from __future__ import annotations
from pathlib import Path
import re
from typing import Optional
import json

from .config import TEXTURE_EXTENSIONS, MAP_TYPES

from .log_utils import *

def _get_map_type(stem: str) -> Optional[str]:
    # Return canonical map type key ('ao', 'rough', 'metal', etc.) or None.
    lower = stem.lower()
    for map_name, cfg in MAP_TYPES.items():
        for token in cfg.synonyms:
            if token in lower:
                return map_name
    return None


def _split_base_and_token(stem: str, map_type: str) -> tuple[str, str]:
    lower = stem.lower()
    for map_name, cfg in MAP_TYPES.items():
        for token in cfg.synonyms:
            idx = lower.find(token)
            if idx != -1:
                base = stem[:idx].rstrip("_-. ")
                return base, stem[idx:]
    return stem, ""


UDIM_REGEX = re.compile(r"([._])(\d{4})$")  # e.g. Rock_AO.1001 or Rock_AO_1001

def _extract_udim(stem: str) -> tuple[str, str]:
    m = UDIM_REGEX.search(stem)
    if m:
        sep = m.group(1)
        udim = m.group(2)
        new_stem = stem[: m.start()]
        return new_stem, f"{sep}{udim}"
    return stem, ""


def rename_folder(folder: str | Path, dry_run: bool = False) -> None:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(f"{folder_path} is not a directory")

    print(f"[RENAMER] Scanning: {folder_path}")

    for path in folder_path.iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXTURE_EXTENSIONS:
            continue

        stem = path.stem  # filename without extension
        original_stem = stem

        # Pull off UDIM if present
        stem, udim_part = _extract_udim(stem)

        map_type = _get_map_type(stem)
        if map_type is None:
            # Not a recognized map – skip
            continue

        base, _token = _split_base_and_token(stem, map_type)
        if not base:
            # If we somehow only had the token, leave it alone
            continue
        
        cfg = MAP_TYPES[map_type]

        canonical_suffix = cfg.goal_suffix
        new_stem = f"{base}{canonical_suffix}{udim_part}"
        new_name = new_stem + path.suffix.lower()
        new_path = path.with_name(new_name)

        if new_path == path:
            # Already canonical
            continue

        if new_path.exists():
            print(f"  [SKIP] {path.name} -> {new_name} (target already exists)")
            continue

        if dry_run:
            print(f"  [DRY RUN] {path.name} -> {new_name}")
        else:
            print(f"  [RENAME] {path.name} -> {new_name}")
            path.rename(new_path)