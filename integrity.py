import hashlib
import json
from pathlib import Path

def hash_file(path):
    sha256 = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def build_snapshot(folder):
    root = Path(folder)
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")
    
    snapshot_data = {}
    
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not path.is_file():
            continue
        relative_path = path.relative_to(root).as_posix()
        snapshot_data[relative_path] = hash_file(path)

    return snapshot_data

def save_snapshot(folder, output_file):
    snapshot = build_snapshot(folder)
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, indent=2)
        f.write('\n')
        
def main():
    import argparse

    parser = argparse.ArgumentParser(description="Check file integrity")
    commands = parser.add_subparsers(dest="command", required=True)
    
    snapshot_parser = commands.add_parser("snapshot", help="Save SHA-256 hashes for a directory")
    snapshot_parser.add_argument("folder", help="Directory to scan")
    snapshot_parser.add_argument("--output", help="Output JSON file")

    args = parser.parse_args()
    
    if args.command == "snapshot":
        save_snapshot(args.folder, args.output)
        print(f"Snapshot saved to {args.output}")

if __name__ == "__main__":
    main()