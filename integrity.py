import hashlib
import json
from pathlib import Path
import re
import sys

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
        
def compare_snapshots(baseline, current):
    results = {}

    for path in sorted(baseline.keys() | current.keys()):
        if path not in current:
            results[path] = "MISSING"
        elif path not in baseline:
            results[path] = "ADDED"
        elif baseline[path] != current[path]:
            results[path] = "MODIFIED"
        else:
            results[path] = "OK"
    return results

def verify_snapshot(folder, manifest):
    with open(manifest, "r", encoding="utf-8") as file:
        baseline = json.load(file)
    if not isinstance(baseline, dict):
        raise ValueError(f"Manifest must be a JSON object.")
    for path, digest in baseline.items():
        if not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            raise ValueError(f"Invalid SHA-256 hash for {path!r}.")
        baseline[path] = digest.lower()
    current = build_snapshot(folder)
    return compare_snapshots(baseline, current)

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Check file integrity")
    commands = parser.add_subparsers(dest="command", required=True)
    
    snapshot_parser = commands.add_parser("snapshot", help="Save SHA-256 hashes for a directory")
    snapshot_parser.add_argument("folder", help="Directory to scan")
    snapshot_parser.add_argument("--output", required=True, help="Output JSON file")
    
    verify_parser = commands.add_parser("verify", help="Compare a directory against a saved snapshot")
    verify_parser.add_argument("folder", help="Directory to check")
    verify_parser.add_argument("--manifest", required=True, help="Baseline JSON file")
    
    args = parser.parse_args()
    
    if args.command == "snapshot":
        save_snapshot(args.folder, args.output)
        print(f"Snapshot saved to {args.output}")
        return 0

    elif args.command == "verify":
        try:
            results = verify_snapshot(args.folder, args.manifest)
        except (OSError, ValueError) as e:
            print(f"Error: {e}", file=sys.stderr)
            return 2
        for path, status in results.items():
            print(f"{path}: {status}")

        return 1 if any(status != "OK" for status in results.values()) else 0

if __name__ == "__main__":
    raise SystemExit(main())