#!/usr/bin/env python3
"""Create a deterministic, read-only inventory of an Agent Skill."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Iterable


TEXT_EXTENSIONS = {
    ".css",
    ".csv",
    ".html",
    ".ini",
    ".js",
    ".json",
    ".jsx",
    ".md",
    ".mjs",
    ".py",
    ".sh",
    ".svg",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".xml",
    ".yaml",
    ".yml",
}
SECRET_NAME_RE = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|secret|private[_-]?key)"
)
SECRET_ASSIGNMENT_RE = re.compile(
    r"""(?ix)
    \b(api[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|secret|private[_-]?key)
    \b(\s*[:=]\s*)(["']?)([^\s"'`,;}]+)\3
    """
)
URL_RE = re.compile(r"https?://[^\s<>()\"']+")
ENV_RE = re.compile(
    r"(?:\$\{?([A-Z][A-Z0-9_]{2,})\}?"
    r"|os\.environ\[['\"]([^'\"]+)['\"]\]"
    r"|os\.environ\.get\(['\"]([^'\"]+)['\"])"
)
IMPORT_RE = re.compile(
    r"(?m)^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+)|require\(['\"]([^'\"]+)['\"]\))"
)
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
BACKTICK_PATH_RE = re.compile(
    r"`((?:\.{0,2}/)?(?:[\w.-]+/)+[\w.@+,-]+(?:\.[A-Za-z0-9]+)?)`"
)
COMMAND_RE = re.compile(
    r"(?m)^\s*(?:[$>]\s*)?"
    r"((?:python3?|node|npm|npx|pnpm|yarn|pip3?|uv|bash|sh|zsh|curl|wget|git|docker|"
    r"make|cargo|go|ruby|bundle|java|mvn|gradle)\b[^\n]*)"
)
HEADING_RE = re.compile(r"(?m)^(#{1,6})\s+(.+?)\s*$")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspect an Agent Skill without executing its code."
    )
    parser.add_argument("target", help="Skill directory or SKILL.md path")
    parser.add_argument("--output", "-o", help="Write JSON to this path; defaults to stdout")
    parser.add_argument("--max-files", type=int, default=300)
    parser.add_argument("--max-total-bytes", type=int, default=2_000_000)
    parser.add_argument("--max-text-bytes", type=int, default=160_000)
    return parser.parse_args()


def fail(message: str) -> "NoReturn":
    print(f"inspect_skill: {message}", file=sys.stderr)
    raise SystemExit(2)


def resolve_root(target_text: str) -> tuple[Path, Path]:
    raw_target = Path(target_text).expanduser()
    if raw_target.is_symlink():
        fail("the target itself is a symlink; provide the real Skill path")
    target = raw_target.resolve(strict=True)
    if target.is_file():
        if target.name != "SKILL.md":
            fail("a file target must be named SKILL.md")
        return target.parent, target
    if not target.is_dir():
        fail("target is not a directory or SKILL.md")

    direct = target / "SKILL.md"
    if direct.is_file() and not direct.is_symlink():
        return target, direct

    candidates: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(target, followlinks=False):
        dirnames[:] = sorted(
            name for name in dirnames if not Path(dirpath, name).is_symlink()
        )
        if "SKILL.md" in filenames:
            candidate = Path(dirpath, "SKILL.md")
            if not candidate.is_symlink():
                candidates.append(candidate)
    if not candidates:
        fail("no SKILL.md found")
    if len(candidates) > 1:
        listed = ", ".join(str(path.relative_to(target)) for path in candidates[:8])
        fail(f"multiple Skill roots found: {listed}")
    return candidates[0].parent, candidates[0]


def iter_entries(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(dirnames)
        for dirname in list(dirnames):
            path = Path(dirpath, dirname)
            if path.is_symlink():
                yield path
                dirnames.remove(dirname)
        for filename in sorted(filenames):
            yield Path(dirpath, filename)


def file_kind(relative: str) -> str:
    if relative == "SKILL.md":
        return "instruction"
    top = relative.split("/", 1)[0]
    return {
        "scripts": "script",
        "references": "reference",
        "assets": "asset",
        "agents": "metadata",
    }.get(top, "other")


def safe_text_file(path: Path, size: int) -> bool:
    if path.name == "SKILL.md":
        return True
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        return False
    if size == 0:
        return True
    try:
        with path.open("rb") as handle:
            sample = handle.read(min(size, 4096))
        return b"\x00" not in sample
    except OSError:
        return False


def read_limited(path: Path, max_bytes: int) -> tuple[str, bool, int]:
    with path.open("rb") as handle:
        raw = handle.read(max_bytes + 1)
    truncated = len(raw) > max_bytes
    raw = raw[:max_bytes]
    text = raw.decode("utf-8", errors="replace")
    return text, truncated, len(raw)


def redact(text: str) -> tuple[str, int]:
    count = 0

    def replacement(match: re.Match[str]) -> str:
        nonlocal count
        count += 1
        return f"{match.group(1)}{match.group(2)}[redacted]"

    return SECRET_ASSIGNMENT_RE.sub(replacement, text), count


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    result: dict[str, str] = {}
    body: list[str] = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        body.append(line)

    index = 0
    while index < len(body):
        line = body[index]
        if (
            not line.strip()
            or line.lstrip().startswith("#")
            or line[:1].isspace()
            or ":" not in line
        ):
            index += 1
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if not key or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            index += 1
            continue
        if value in {"|", "|-", ">", ">-"}:
            folded = value.startswith(">")
            block: list[str] = []
            index += 1
            while index < len(body):
                block_line = body[index]
                if block_line and not block_line[:1].isspace():
                    break
                block.append(block_line.strip())
                index += 1
            value = " ".join(part for part in block if part) if folded else "\n".join(block)
        else:
            index += 1
        result[key] = "[redacted]" if SECRET_NAME_RE.search(key) else value
    return result


def unique_strings(values: Iterable[str], limit: int = 60) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        cleaned = value.strip().rstrip(".,;:")
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
        if len(result) >= limit:
            break
    return result


def extract_facts(text: str) -> dict[str, Any]:
    env_vars = []
    for match in ENV_RE.finditer(text):
        env_vars.append(match.group(1) or match.group(2) or match.group(3))

    imports = []
    for match in IMPORT_RE.finditer(text):
        chunk = next((group for group in match.groups() if group), "")
        imports.extend(part.strip() for part in chunk.split(","))

    links = [match.group(1).split("#", 1)[0] for match in MARKDOWN_LINK_RE.finditer(text)]
    local_links = [
        link
        for link in links
        if link
        and not link.startswith(("http://", "https://", "mailto:", "#", "data:"))
    ]
    return {
        "headings": [
            {"level": len(match.group(1)), "text": match.group(2).strip()}
            for match in HEADING_RE.finditer(text)
        ][:80],
        "urls": unique_strings(URL_RE.findall(text)),
        "local_references": unique_strings(
            [*local_links, *BACKTICK_PATH_RE.findall(text)]
        ),
        "environment_variables": unique_strings(env_vars),
        "imports": unique_strings(imports),
        "commands": unique_strings(match.group(1) for match in COMMAND_RE.finditer(text)),
    }


def inspect(args: argparse.Namespace) -> dict[str, Any]:
    root, skill_file = resolve_root(args.target)
    root_real = root.resolve()
    files: list[dict[str, Any]] = []
    symlinks: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    limits: list[str] = []
    discovered = 0
    read_count = 0
    total_size = 0
    bytes_read = 0
    secrets_redacted = 0
    budget_exhausted = False

    for path in iter_entries(root):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            symlinks.append({"path": relative, "reason": "symlink not followed"})
            continue

        discovered += 1
        if discovered > args.max_files:
            limits.append(f"file count limit reached at {args.max_files}")
            break

        try:
            stat = path.stat()
        except OSError as exc:
            errors.append({"path": relative, "error": str(exc)})
            continue
        if not path.is_file():
            continue

        size = stat.st_size
        total_size += size
        item: dict[str, Any] = {
            "path": relative,
            "kind": file_kind(relative),
            "extension": path.suffix.lower(),
            "size_bytes": size,
            "read_status": "listed",
        }

        if not safe_text_file(path, size):
            item["read_status"] = "binary_or_unsupported"
            files.append(item)
            continue

        if budget_exhausted or bytes_read >= args.max_total_bytes:
            budget_exhausted = True
            item["read_status"] = "skipped_total_budget"
            files.append(item)
            continue

        allowance = min(args.max_text_bytes, args.max_total_bytes - bytes_read)
        if allowance <= 0:
            budget_exhausted = True
            item["read_status"] = "skipped_total_budget"
            files.append(item)
            continue

        try:
            text, truncated, consumed = read_limited(path, allowance)
        except OSError as exc:
            item["read_status"] = "read_error"
            item["error"] = str(exc)
            errors.append({"path": relative, "error": str(exc)})
            files.append(item)
            continue

        text, redaction_count = redact(text)
        secrets_redacted += redaction_count
        bytes_read += consumed
        read_count += 1
        encoded = text.encode("utf-8")
        item.update(
            {
                "read_status": "sampled" if truncated else "read",
                "bytes_read": consumed,
                "line_count_sampled": len(text.splitlines()),
                "sha256_sample": hashlib.sha256(encoded).hexdigest(),
                "facts": extract_facts(text),
            }
        )
        if path == skill_file:
            item["frontmatter"] = parse_frontmatter(text)
        if truncated:
            item["note"] = f"content truncated at {allowance} bytes"
        files.append(item)

    if budget_exhausted:
        limits.append(f"total text read limit reached at {args.max_total_bytes} bytes")

    files.sort(key=lambda item: item["path"])
    symlinks.sort(key=lambda item: item["path"])
    skipped = sum(
        item["read_status"] not in {"read", "sampled"} for item in files
    ) + len(symlinks)
    return {
        "schema_version": 1,
        "mode": "static_read_only",
        "root": str(root_real),
        "skill_file": skill_file.relative_to(root).as_posix(),
        "safety": {
            "executed_target_code": False,
            "followed_symlinks": False,
            "installed_dependencies": False,
            "secrets_redacted": secrets_redacted,
        },
        "coverage": {
            "files_discovered": discovered,
            "files_listed": len(files),
            "files_read_or_sampled": read_count,
            "files_skipped": skipped,
            "total_file_bytes": total_size,
            "bytes_read": bytes_read,
            "limits": limits,
            "errors": errors,
        },
        "symlinks": symlinks,
        "files": files,
    }


def main() -> None:
    args = parse_args()
    if args.max_files < 1 or args.max_total_bytes < 1 or args.max_text_bytes < 1:
        fail("all limits must be positive integers")
    result = inspect(args)
    output = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        destination = Path(args.output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)


if __name__ == "__main__":
    main()
