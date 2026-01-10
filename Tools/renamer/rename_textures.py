# Tools/packer/rename_maps.py
import argparse
from pathlib import Path

from pipeline import rename_folder


def main():
    parser = argparse.ArgumentParser(
        description="Rename texture maps to a canonical naming scheme."
    )
    parser.add_argument(
        "-i", "--input",
        type=str,
        required=True,
        help="Folder containing textures to rename."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only print planned renames, do not actually rename files."
    )

    args = parser.parse_args()
    folder = Path(args.input)
    rename_folder(folder, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
