#!/usr/bin/env python3
"""Extract a Skill ZIP into a new directory after strict safety checks."""

from __future__ import annotations

import argparse
import json
import shutil
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


CHUNK_SIZE = 1024 * 1024


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Safely extract an untrusted Skill ZIP without running its contents."
    )
    parser.add_argument("archive", help="ZIP file to inspect and extract")
    parser.add_argument("destination", help="New directory to create")
    parser.add_argument("--max-files", type=int, default=500)
    parser.add_argument("--max-file-bytes", type=int, default=20_000_000)
    parser.add_argument("--max-total-bytes", type=int, default=100_000_000)
    parser.add_argument("--max-compression-ratio", type=float, default=100.0)
    return parser.parse_args()


def fail(message: str) -> "NoReturn":
    print(f"extract_skill_zip: {message}", file=sys.stderr)
    raise SystemExit(2)


def normalized_member(info: zipfile.ZipInfo) -> tuple[PurePosixPath, bool]:
    name = info.filename
    if not name or "\x00" in name:
        fail("archive contains an empty or invalid member name")
    if "\\" in name:
        fail(f"archive member uses a backslash path: {name!r}")
    if name.startswith(("/", "//")):
        fail(f"archive member uses an absolute path: {name!r}")

    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        fail(f"archive member escapes or ambiguously addresses the destination: {name!r}")
    if path.parts and ":" in path.parts[0]:
        fail(f"archive member uses a drive-qualified path: {name!r}")

    unix_mode = (info.external_attr >> 16) & 0xFFFF
    file_type = stat.S_IFMT(unix_mode)
    is_directory = info.is_dir() or name.endswith("/")
    allowed_type = file_type in {0, stat.S_IFREG} or (
        is_directory and file_type in {0, stat.S_IFDIR}
    )
    if not allowed_type:
        fail(f"archive member is a link or special file: {name!r}")
    if info.flag_bits & 0x1:
        fail(f"archive member is encrypted: {name!r}")
    return path, is_directory


def inspect_archive(
    archive: Path,
    *,
    max_files: int,
    max_file_bytes: int,
    max_total_bytes: int,
    max_compression_ratio: float,
) -> list[tuple[zipfile.ZipInfo, PurePosixPath, bool]]:
    try:
        handle = zipfile.ZipFile(archive)
    except (OSError, zipfile.BadZipFile) as exc:
        fail(f"cannot open a valid ZIP archive: {exc}")

    entries: list[tuple[zipfile.ZipInfo, PurePosixPath, bool]] = []
    seen: set[str] = set()
    file_count = 0
    total_size = 0
    try:
        for info in handle.infolist():
            path, is_directory = normalized_member(info)
            key = path.as_posix().casefold()
            if key in seen:
                fail(f"archive contains duplicate or case-colliding paths: {info.filename!r}")
            seen.add(key)

            if not is_directory:
                file_count += 1
                if file_count > max_files:
                    fail(f"archive exceeds the file-count limit of {max_files}")
                if info.file_size > max_file_bytes:
                    fail(
                        f"archive member exceeds the per-file limit of "
                        f"{max_file_bytes} bytes: {info.filename!r}"
                    )
                total_size += info.file_size
                if total_size > max_total_bytes:
                    fail(f"archive exceeds the total expanded limit of {max_total_bytes} bytes")
                ratio = info.file_size / max(1, info.compress_size)
                if ratio > max_compression_ratio:
                    fail(
                        f"archive member exceeds the compression-ratio limit of "
                        f"{max_compression_ratio:g}: {info.filename!r}"
                    )
            entries.append((info, path, is_directory))
    finally:
        handle.close()
    return entries


def extract(
    archive: Path,
    destination: Path,
    entries: list[tuple[zipfile.ZipInfo, PurePosixPath, bool]],
    max_file_bytes: int,
) -> dict[str, Any]:
    parent = destination.parent.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        fail("destination must not already exist")

    temporary = Path(tempfile.mkdtemp(prefix=f".{destination.name}-", dir=parent))
    files_written = 0
    bytes_written = 0
    try:
        with zipfile.ZipFile(archive) as handle:
            for info, relative, is_directory in entries:
                target = temporary.joinpath(*relative.parts)
                if is_directory:
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                target.parent.mkdir(parents=True, exist_ok=True)
                written = 0
                with handle.open(info, "r") as source, target.open("xb") as output:
                    while True:
                        chunk = source.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > info.file_size or written > max_file_bytes:
                            fail(f"archive member expanded beyond its declared safe size: {info.filename!r}")
                        output.write(chunk)
                if written != info.file_size:
                    fail(f"archive member size changed while extracting: {info.filename!r}")
                files_written += 1
                bytes_written += written
        temporary.replace(destination)
    except BaseException:
        shutil.rmtree(temporary, ignore_errors=True)
        raise

    return {
        "mode": "safe_zip_extract",
        "archive": str(archive),
        "destination": str(destination.resolve()),
        "files_written": files_written,
        "bytes_written": bytes_written,
        "executed_target_code": False,
        "followed_symlinks": False,
        "installed_dependencies": False,
    }


def main() -> None:
    args = parse_args()
    if (
        args.max_files < 1
        or args.max_file_bytes < 1
        or args.max_total_bytes < 1
        or args.max_compression_ratio <= 0
    ):
        fail("all limits must be positive")

    archive = Path(args.archive).expanduser().resolve(strict=True)
    destination = Path(args.destination).expanduser()
    if archive.suffix.lower() != ".zip":
        fail("only ZIP archives are accepted")
    if not archive.is_file():
        fail("archive is not a file")

    entries = inspect_archive(
        archive,
        max_files=args.max_files,
        max_file_bytes=args.max_file_bytes,
        max_total_bytes=args.max_total_bytes,
        max_compression_ratio=args.max_compression_ratio,
    )
    result = extract(archive, destination, entries, args.max_file_bytes)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
