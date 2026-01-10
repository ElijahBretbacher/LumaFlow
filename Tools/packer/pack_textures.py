# packer/pack_textures.py
import argparse
from pathlib import Path
from pipeline import pack_folder  # or from pipeline.packing import pack_folder

def main():
    parser = argparse.ArgumentParser(
        description="Pack textures into channels according to a profile."
    )
    parser.add_argument(
        "-i", "--input",
        required=True,
        help="Folder containing textures to scan."
    )
    parser.add_argument(
        "--profile", "-p", 
        default="unreal_orm",
        help="Pack profile name (e.g. unreal_orm)."
    )
    parser.add_argument(
        "--dry-run", "-dr",
        action="store_true",
        help="Don't write files, just print actions."
    )

    args = parser.parse_args()
    folder = Path(args.input)
    pack_folder(folder, profile_name=args.profile, dry_run=args.dry_run)

if __name__ == "__main__":
    main()
