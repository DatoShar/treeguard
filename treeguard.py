"""Record and compare SHA-256 manifests of directory contents."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

VERSION = 1


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def scan(root: Path, excluded: Path) -> dict[str, str]:
    if not root.is_dir():
        raise ValueError("root must be a directory")
    root = root.resolve()
    excluded = excluded.resolve()
    result = {}
    def fail(error):
        raise error
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if d != ".git" and not (base / d).is_symlink())
        for name in sorted(files):
            path = base / name
            if path.is_symlink() or path == excluded:
                continue
            if not stat.S_ISREG(path.stat().st_mode):
                continue
            result[path.relative_to(root).as_posix()] = digest(path)
    return result


def compare(old: dict, new: dict) -> dict:
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
    }


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != VERSION or not isinstance(data.get("files"), dict):
        raise ValueError("unsupported manifest")
    files = data["files"]
    if any(not isinstance(k, str) or not isinstance(v, str) or len(v) != 64 or any(c not in "0123456789abcdef" for c in v) for k, v in files.items()):
        raise ValueError("invalid file hashes")
    return files


def save(path: Path, files: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
        tmp = Path(f.name)
        try:
            json.dump({"version": VERSION, "files": files}, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["snapshot", "check"])
    p.add_argument("root", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("--force", action="store_true", help="overwrite an existing snapshot")
    a = p.parse_args(argv)
    try:
        if a.command == "snapshot":
            if a.manifest.exists() and not a.force:
                raise ValueError("manifest exists; use --force to replace")
            files = scan(a.root, a.manifest)
            save(a.manifest, files)
            print(f"Recorded {len(files)} files")
            return 0
        differences = compare(load(a.manifest), scan(a.root, a.manifest))
        for kind, names in differences.items():
            for name in names:
                print(f"{kind:7} {name!r}")
        if not any(differences.values()):
            print("No differences")
            return 0
        return 1
    except (OSError, ValueError) as exc:
        print(f"treeguard: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
