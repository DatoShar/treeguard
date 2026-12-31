# Treeguard

A directory snapshot and integrity checker for comparing copies of notes, exports or source trees without relying on modification time.

```sh
python3 treeguard.py snapshot ./notes ./notes-manifest.json
python3 treeguard.py check ./notes ./notes-manifest.json
```

The manifest contains relative file paths and SHA-256 digests, sorted for readable diffs. A check reports additions, deletions and content changes; exit code 0 means unchanged, 1 means different, and 2 means an error. Snapshots refuse to overwrite existing manifests unless `--force` is supplied.

Requires Python 3.11+, no external packages.

## Tests

```sh
python3 -m unittest -v
```

Tests cover round-trip hashing, additions/removals/changes, symlink and .git exclusions, invalid manifests and exit codes.

## Limits

Files are read in chunks; the manifest does not store file contents, metadata or empty directories. Symlinks, special files and .git directories are skipped. This is not a backup tool or a signed tamper-proof record. Run against a stable directory; concurrent changes can affect results.

Initial implementation and tests were prepared with AI assistance.
