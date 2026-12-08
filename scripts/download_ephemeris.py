"""Download and verify official Swiss Ephemeris data files (1800-2400 CE).

Downloads `sepl_18.se1`, `semo_18.se1`, and `seas_18.se1` into `data/ephe/`,
skips existing files, prints sizes and SHA-256 hashes, and verifies every file
against `data/ephe/CHECKSUMS.txt`.

Usage:
    uv run python scripts/download_ephemeris.py
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

EPHE_FILES: Tuple[str, ...] = ("sepl_18.se1", "semo_18.se1", "seas_18.se1")

OFFICIAL_MIRRORS: Tuple[str, ...] = (
    "https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/{filename}",
    "https://www.astro.com/ftp/swisseph/ephe/{filename}",
)


def sha256_file(path: Path) -> Tuple[int, str]:
    """Return `(size_bytes, sha256_hex)` for a file."""
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
            size += len(chunk)
    return size, h.hexdigest()


def print_manual_instructions(ephe_dir: Path, failed_files: List[str]) -> None:
    """Print cross-platform manual download instructions when network fails."""
    print("\n=== MANUAL DOWNLOAD REQUIRED ===", file=sys.stderr)
    print(
        f"Network download failed for: {', '.join(failed_files)}\n"
        f"Download each file from one of the official Swiss Ephemeris mirrors "
        f"and place them into:\n  {ephe_dir} (resolved: {ephe_dir.resolve()})\n",
        file=sys.stderr,
    )
    for fname in failed_files:
        print(f"  - {fname}:", file=sys.stderr)
        for tmpl in OFFICIAL_MIRRORS:
            print(f"      {tmpl.format(filename=fname)}", file=sys.stderr)
    print(
        "\nAfter copying the files into that folder, re-run:\n"
        "  uv run python scripts/download_ephemeris.py",
        file=sys.stderr,
    )


def download_file(filename: str, dest: Path, timeout: float = 30.0) -> None:
    """Download `filename` from official mirrors to `dest` atomically."""
    tmp_path = dest.with_suffix(dest.suffix + ".tmp")
    last_err: Exception | None = None
    for tmpl in OFFICIAL_MIRRORS:
        url = tmpl.format(filename=filename)
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "astro-market-ephemeris-downloader/1.0"},
        )
        try:
            print(f"[GET]  {filename} <- {url}")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if getattr(resp, "status", 200) >= 400:
                    raise RuntimeError(f"HTTP {resp.status} from {url}")
                data = resp.read()
            if not data:
                raise RuntimeError(f"Empty response from {url}")
            tmp_path.write_bytes(data)
            tmp_path.replace(dest)
            return
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, RuntimeError) as exc:
            last_err = exc
            print(f"[WARN] Mirror failed ({url}): {exc}", file=sys.stderr)
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
    raise RuntimeError(f"All official mirrors failed for {filename}: {last_err}")


def parse_checksums(checksums_path: Path) -> Dict[str, str]:
    """Parse `<sha256>  <filename>` entries from CHECKSUMS.txt."""
    expected: Dict[str, str] = {}
    for line in checksums_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) < 2:
            continue
        digest, fname = parts[0].lower(), Path(parts[-1]).name
        expected[fname] = digest
    return expected


def write_checksums(checksums_path: Path, results: Dict[str, Tuple[int, str]]) -> None:
    """Write standard sha256sum-compatible CHECKSUMS.txt."""
    lines = [
        "# Swiss Ephemeris data file SHA-256 checksums (1800-2400 CE: sepl_18, semo_18, seas_18)",
        "# Source: https://github.com/aloistr/swisseph/tree/master/ephe",
    ]
    for fname in EPHE_FILES:
        _, digest = results[fname]
        lines.append(f"{digest}  {fname}")
    checksums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download and verify official Swiss Ephemeris .se1 files (1800-2400)."
    )
    parser.add_argument(
        "--ephe-dir",
        type=Path,
        default=Path(os.getenv("EPHE_PATH", "data/ephe")),
        help="Target ephemeris directory (default: EPHE_PATH env or data/ephe)",
    )
    parser.add_argument(
        "--write-checksums",
        action="store_true",
        help="Write/refresh data/ephe/CHECKSUMS.txt from present files instead of verifying against it.",
    )
    args = parser.parse_args()

    ephe_dir: Path = args.ephe_dir
    ephe_dir.mkdir(parents=True, exist_ok=True)
    checksums_path = ephe_dir / "CHECKSUMS.txt"

    failed_files: List[str] = []
    results: Dict[str, Tuple[int, str]] = {}

    for fname in EPHE_FILES:
        dest = ephe_dir / fname
        if dest.exists() and dest.is_file() and dest.stat().st_size > 0:
            size, digest = sha256_file(dest)
            results[fname] = (size, digest)
            print(f"[SKIP] {fname} (already exists) | size={size} bytes | sha256={digest}")
            continue

        try:
            download_file(fname, dest)
            size, digest = sha256_file(dest)
            results[fname] = (size, digest)
            print(f"[OK]   {fname} | size={size} bytes | sha256={digest}")
        except Exception as exc:
            print(f"[FAIL] {fname}: {exc}", file=sys.stderr)
            failed_files.append(fname)

    if failed_files:
        print_manual_instructions(ephe_dir, failed_files)
        return 1

    if args.write_checksums:
        write_checksums(checksums_path, results)
        print(f"[OK]   Wrote {checksums_path}")
        return 0

    if not checksums_path.exists():
        print(
            f"[FAIL] Missing checksum manifest '{checksums_path}'. "
            "Restore CHECKSUMS.txt from git or run with --write-checksums.",
            file=sys.stderr,
        )
        return 1

    expected = parse_checksums(checksums_path)
    mismatches = 0
    for fname in EPHE_FILES:
        size, actual = results[fname]
        exp = expected.get(fname)
        if not exp:
            print(f"[FAIL] {fname}: missing entry in {checksums_path}", file=sys.stderr)
            mismatches += 1
        elif actual != exp:
            print(
                f"[FAIL] {fname}: SHA-256 mismatch!\n"
                f"       expected={exp}\n"
                f"       actual  ={actual}",
                file=sys.stderr,
            )
            mismatches += 1
        else:
            print(f"[VERIFIED] {fname} | size={size} bytes | sha256={actual}")

    if mismatches:
        return 1

    print(f"All {len(EPHE_FILES)} Swiss Ephemeris files verified against {checksums_path}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
