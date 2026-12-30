#!/usr/bin/env python3
"""Install dotclaude config into Claude Code or Google Antigravity.

Claude Code supports user scope (the default, ~/.claude) and project scope
(a project's own .claude directory). Antigravity installs the repository-owned
plugin files into ~/.gemini/config/plugins/migrated-settings. The Antigravity
mode never manages local MCP config, account state, or personal memory; extra
files already in that plugin directory are preserved.

This script, scripts/validate_repo.py, tests/, docs/, and the Antigravity source
are repository tooling/config respectively. Only the Claude and Antigravity
plugin source trees, templates, and explicitly listed support scripts are
installed. settings.json remains special: it is merged, never replaced.

Usage:
    python3 scripts/install.py                                  # Claude user scope
    python3 scripts/install.py --mode project --target ~/repo
    python3 scripts/install.py --mode antigravity [--dry-run]
    python3 scripts/install.py --mode antigravity --copy
    python3 scripts/install.py --mode antigravity --uninstall
    python3 scripts/install.py --force                          # overwrite managed conflicts

Antigravity files are installed individually. --uninstall removes only
unchanged files from this repository and leaves local plugin extras in place.
"""
from __future__ import annotations

import argparse
import filecmp
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# settings.json is NOT in this list — it's merged, not linked/copied, by
# merge_settings_json() below, because a user's existing settings.json
# routinely carries unrelated content (their own hooks, theme, MCP config)
# that a whole-file overwrite would destroy. See
# docs/decisions/0003-shipped-config-is-portable.md.
#
# (source path relative to REPO_ROOT, dest path relative to the install target)
USER_SCOPE_ENTRIES = [
    ("CLAUDE.md", "CLAUDE.md"),
    (".github/pull_request_template.md", "templates/pull_request_template.md"),
    (".github/ISSUE_TEMPLATE/bug_report.yml", "templates/ISSUE_TEMPLATE/bug_report.yml"),
    (".github/ISSUE_TEMPLATE/feature_request.yml", "templates/ISSUE_TEMPLATE/feature_request.yml"),
    (".github/ISSUE_TEMPLATE/config.yml", "templates/ISSUE_TEMPLATE/config.yml"),
    ("scripts/session_cost.py", "dotclaude-scripts/scripts/session_cost.py"),
    ("config/pricing.json", "dotclaude-scripts/config/pricing.json"),
    ("config/budgets.json", "dotclaude-scripts/config/budgets.json"),
    # Not under dotclaude-scripts/: the Voice section of CLAUDE.md runs it by
    # this exact path. macOS-only; fails closed ("not connected") elsewhere.
    ("scripts/headset-connected.sh", "scripts/headset-connected.sh"),
]

# Project scope only installs the parts a project itself needs/can use
# (no personal templates/scripts — those stay at user scope).
PROJECT_SCOPE_ENTRIES = [
    ("CLAUDE.md", "CLAUDE.md"),
]

# Antigravity is installed as a global plugin. Keep MCP configuration out of
# this list because server commands and credentials are machine-local; the
# installer merges only repo-owned plugin files and preserves local extras.
ANTIGRAVITY_FILE_ENTRIES = [
    ("antigravity/plugin.json", "plugin.json"),
]

ANTIGRAVITY_DIR_ENTRIES = [
    ("antigravity/agents", "agents"),
    ("antigravity/rules", "rules"),
    ("antigravity/skills", "skills"),
]

DIR_ENTRIES = [
    # (source dir relative to REPO_ROOT, dest dir relative to target, scopes)
    (".claude/agents", "agents", ("user", "project")),
    (".claude/commands", "commands", ("user", "project")),
    (".claude/skills", "skills", ("user", "project")),
]


class Action:
    def __init__(self, src: Path, dst: Path, kind: str, notes: list[str] | None = None):
        self.src = src
        self.dst = dst
        self.kind = kind  # "linked" | "copied" | "skipped-exists" | "would-<kind>" | "removed" | "merged" | "unchanged"
        self.notes = notes or []

    def __str__(self) -> str:
        lines = [f"{self.kind}: {self.dst}"]
        lines += [f"  note: {note}" for note in self.notes]
        return "\n".join(lines)


def _same_content(src: Path, dst: Path) -> bool:
    if dst.is_symlink():
        try:
            return dst.resolve() == src.resolve()
        except OSError:
            return False
    if src.is_dir() or dst.is_dir():
        return False
    return filecmp.cmp(src, dst, shallow=False)


def _is_installed_as(src: Path, dst: Path, *, use_copy: bool) -> bool:
    if use_copy:
        if dst.is_symlink() or src.is_dir() or dst.is_dir():
            return False
        return filecmp.cmp(src, dst, shallow=False)
    if not dst.is_symlink():
        return False
    try:
        return dst.resolve() == src.resolve()
    except OSError:
        return False


def _targets_source_entry(src: Path, dst: Path) -> bool:
    """True when modifying or removing dst would touch src itself (e.g. --target
    points at the source tree or an ancestor directory of dst symlinks into it)."""
    try:
        src_real = src.resolve()
        src_entry = src.parent.resolve() / src.name
        dst_entry = dst.parent.resolve() / dst.name
    except OSError:
        return False
    if dst_entry in (src_real, src_entry):
        return True
    if not dst.is_symlink() and dst.exists():
        try:
            return os.path.samefile(src, dst)
        except OSError:
            return False
    return False


def install_one(src: Path, dst: Path, *, use_copy: bool, force: bool, dry_run: bool) -> Action:
    verb = "copied" if use_copy else "linked"
    if _targets_source_entry(src, dst):
        return Action(
            src,
            dst,
            "skipped-exists",
            notes=["destination resolves to the repository source; left untouched"],
        )
    if dst.exists() or dst.is_symlink():
        if _is_installed_as(src, dst, use_copy=use_copy):
            return Action(src, dst, "already-installed")
        if not force and not _same_content(src, dst):
            return Action(src, dst, "skipped-exists")
        if not dry_run:
            if dst.is_dir() and not dst.is_symlink():
                shutil.rmtree(dst)
            else:
                dst.unlink()

    if dry_run:
        return Action(src, dst, f"would-{verb}")

    dst.parent.mkdir(parents=True, exist_ok=True)
    if use_copy:
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    else:
        dst.symlink_to(src.resolve(), target_is_directory=src.is_dir())
    return Action(src, dst, verb)


def _load_json_or_empty(path: Path) -> dict:
    """Missing file -> {}. Anything unreadable raises ValueError naming the
    file, so a malformed settings.json is never mistaken for an empty one and
    overwritten."""
    if not path.is_file():
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON ({e}); left untouched, fix it and re-run") from e
    if not isinstance(data, dict):
        raise ValueError(f"{path} must hold a JSON object at the top level; left untouched")
    return data


def _check_permissions_shape(path: Path, data: dict) -> None:
    """Refuse to merge into a permissions block we'd corrupt."""
    perms = data.get("permissions")
    if perms is None:
        return
    if not isinstance(perms, dict):
        raise ValueError(f"{path}: 'permissions' must be an object; left untouched")
    for key in ("allow", "deny"):
        if key in perms and not isinstance(perms[key], list):
            raise ValueError(f"{path}: 'permissions.{key}' must be a list; left untouched")


def _write_json_atomically(dst: Path, data: dict) -> None:
    """Write data to dst via a temp file in the same directory and os.replace,
    so a crash mid-write can't leave a truncated file. Keeps the previous
    version as '<name>.bak' (one generation: each changed merge replaces it),
    preserves its mode, and writes through a symlink instead of replacing it.
    Crash-safe, not safe against another process writing the file in the same
    instant."""
    real = dst
    if dst.is_symlink():
        real = dst.resolve()
        if not real.exists():
            raise ValueError(f"{dst} is a symlink to a missing file ({real}); left untouched")
    real.parent.mkdir(parents=True, exist_ok=True)
    existed = real.is_file()
    if existed:
        shutil.copy2(real, real.with_name(real.name + ".bak"))
    fd, tmp_name = tempfile.mkstemp(dir=real.parent, prefix=real.name + ".", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        if existed:
            shutil.copymode(real, tmp)
        else:
            os.chmod(tmp, 0o644)  # mkstemp makes it 0600
        os.replace(tmp, real)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def merge_settings_json(src: Path, dst: Path, *, dry_run: bool) -> Action:
    """Merge dotclaude's permissions/statusLine/model defaults into an
    existing settings.json, without ever touching keys it doesn't own
    (hooks, theme, mcpServers, or anything else already there).

    - permissions.allow / permissions.deny: union — add dotclaude's entries
      if missing, never remove or reorder what's already there.
    - statusLine: set only if entirely absent. If something else is already
      configured, leave it and note the mismatch instead of guessing.
    - model: set only if entirely absent — an existing choice always wins.

    Raises ValueError, writing nothing, if the existing file is not valid
    JSON or its permissions block has an unexpected shape. A changed file is
    written atomically and the previous version kept as settings.json.bak.
    """
    original = _load_json_or_empty(dst)
    _check_permissions_shape(dst, original)
    merged = json.loads(json.dumps(original))  # deep copy, so `original` stays the baseline
    src_data = _load_json_or_empty(src)
    notes: list[str] = []

    src_perms = src_data.get("permissions", {})
    if src_perms:
        dst_perms = merged.setdefault("permissions", {})
        for key in ("allow", "deny"):
            for item in src_perms.get(key, []):
                dst_list = dst_perms.setdefault(key, [])
                if item not in dst_list:
                    dst_list.append(item)

    if "statusLine" in src_data:
        if "statusLine" not in merged:
            merged["statusLine"] = src_data["statusLine"]
        elif merged["statusLine"] != src_data["statusLine"]:
            notes.append(
                "statusLine is already set to something else — dotclaude's default "
                "statusLine (session cost) was not applied. See .claude/settings.json "
                "in the dotclaude repo if you want it."
            )

    if "model" in src_data and "model" not in merged:
        merged["model"] = src_data["model"]

    changed = merged != original
    if not changed:
        return Action(src, dst, "unchanged", notes=notes)
    if dry_run:
        return Action(src, dst, "would-merge", notes=notes)

    _write_json_atomically(dst, merged)
    return Action(src, dst, "merged", notes=notes)


def install_settings_json(target: Path, mode: str, *, dry_run: bool) -> list[Action]:
    if mode != "user":
        return []
    src = REPO_ROOT / ".claude" / "settings.json"
    if not src.is_file():
        return []
    return [merge_settings_json(src, target / "settings.json", dry_run=dry_run)]


def _iter_antigravity_files(src_dir: Path):
    """Yield repo-managed files under an Antigravity directory, skipping Python bytecode caches."""
    for path in sorted(src_dir.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
            continue
        yield path


def install_antigravity_tree_entries(
    target: Path, *, use_copy: bool, force: bool, dry_run: bool
) -> list[Action]:
    """Install repo-managed plugin files individually, preserving local extras."""
    actions = []
    for src_rel, dst_rel in ANTIGRAVITY_DIR_ENTRIES:
        src_dir = REPO_ROOT / src_rel
        if not src_dir.is_dir():
            continue
        for src in _iter_antigravity_files(src_dir):
            relative = src.relative_to(src_dir)
            actions.append(
                install_one(src, target / dst_rel / relative, use_copy=use_copy, force=force, dry_run=dry_run)
            )
    return actions


def install_dir_entries(target: Path, mode: str, *, use_copy: bool, force: bool, dry_run: bool) -> list[Action]:
    if mode == "antigravity":
        return install_antigravity_tree_entries(
            target, use_copy=use_copy, force=force, dry_run=dry_run
        )
    actions = []
    for src_rel, dst_rel, scopes in DIR_ENTRIES:
        if mode not in scopes:
            continue
        src_dir = REPO_ROOT / src_rel
        if not src_dir.is_dir():
            continue
        dst_dir = target / dst_rel
        # Install each child individually so we never clobber unrelated
        # content a user already has under ~/.claude/agents, etc.
        for child in sorted(src_dir.iterdir()):
            actions.append(install_one(child, dst_dir / child.name, use_copy=use_copy, force=force, dry_run=dry_run))
    return actions


def install_file_entries(target: Path, mode: str, *, use_copy: bool, force: bool, dry_run: bool) -> list[Action]:
    if mode == "antigravity":
        entries = ANTIGRAVITY_FILE_ENTRIES
    else:
        entries = USER_SCOPE_ENTRIES if mode == "user" else PROJECT_SCOPE_ENTRIES
    actions = []
    for src_rel, dst_rel in entries:
        src = REPO_ROOT / src_rel
        if not src.is_file():
            continue
        dst = target / dst_rel
        actions.append(install_one(src, dst, use_copy=use_copy, force=force, dry_run=dry_run))
    return actions


def uninstall_antigravity(target: Path) -> list[Action]:
    """Remove only unchanged repo-owned plugin files; preserve local extras."""
    actions = []
    sources: list[tuple[Path, Path]] = []
    for src_rel, dst_rel in ANTIGRAVITY_FILE_ENTRIES:
        src = REPO_ROOT / src_rel
        if src.is_file():
            sources.append((src, target / dst_rel))
    for src_rel, dst_rel in ANTIGRAVITY_DIR_ENTRIES:
        src_dir = REPO_ROOT / src_rel
        if not src_dir.is_dir():
            continue
        for src in _iter_antigravity_files(src_dir):
            sources.append((src, target / dst_rel / src.relative_to(src_dir)))

    cleanup_dirs = set()
    for src, dst in sources:
        if not (dst.exists() or dst.is_symlink()):
            continue
        if _targets_source_entry(src, dst) or not _same_content(src, dst):
            actions.append(Action(src, dst, "skipped-not-ours"))
            continue
        dst.unlink()
        actions.append(Action(src, dst, "removed"))
        for parent in dst.parents:
            if parent == target:
                break
            if target in parent.parents:
                cleanup_dirs.add(parent)

    # Remove only empty managed directories. Never remove the plugin root, which
    # can contain user-owned memory, MCP config, or third-party skills.
    for directory in sorted(cleanup_dirs, key=lambda p: len(p.parts), reverse=True):
        if directory == target or not directory.is_dir() or directory.is_symlink():
            continue
        try:
            directory.rmdir()
        except OSError:
            pass
    return actions


def uninstall(target: Path, mode: str) -> list[Action]:
    if mode == "antigravity":
        return uninstall_antigravity(target)
    actions = []
    entries = USER_SCOPE_ENTRIES if mode == "user" else PROJECT_SCOPE_ENTRIES
    paths = [target / dst_rel for _, dst_rel in entries]
    for _, dst_rel, scopes in DIR_ENTRIES:
        if mode not in scopes:
            continue
        dst_dir = target / dst_rel
        if dst_dir.is_dir():
            paths.extend(sorted(dst_dir.iterdir()))

    for path in paths:
        if not (path.exists() or path.is_symlink()):
            continue
        src_rel = _source_for(path, target, mode)
        if src_rel is None or _targets_source_entry(REPO_ROOT / src_rel, path) or not _same_content(REPO_ROOT / src_rel, path):
            # Don't remove something this installer didn't create / that was modified.
            actions.append(Action(REPO_ROOT, path, "skipped-not-ours"))
            continue
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
        actions.append(Action(REPO_ROOT, path, "removed"))

    settings_path = target / "settings.json"
    if mode == "user" and settings_path.is_file():
        actions.append(
            Action(
                REPO_ROOT,
                settings_path,
                "left-as-is",
                notes=[
                    "settings.json is merged, not linked/copied, so uninstall never removes it. "
                    "Remove the permissions/statusLine entries by hand if you want them gone."
                ],
            )
        )
    return actions


def _source_for(path: Path, target: Path, mode: str) -> str | None:
    rel = path.relative_to(target)
    entries = USER_SCOPE_ENTRIES if mode == "user" else PROJECT_SCOPE_ENTRIES
    for src_rel, dst_rel in entries:
        if Path(dst_rel) == rel:
            return src_rel
    for src_dir_rel, dst_dir_rel, scopes in DIR_ENTRIES:
        if mode not in scopes:
            continue
        try:
            child_name = rel.relative_to(dst_dir_rel)
        except ValueError:
            continue
        return str(Path(src_dir_rel) / child_name)
    return None


def default_target(mode: str) -> Path:
    if mode == "user":
        return Path.home() / ".claude"
    if mode == "antigravity":
        return Path.home() / ".gemini" / "config" / "plugins" / "migrated-settings"
    return Path.cwd() / ".claude"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["user", "project", "antigravity"], default="user")
    parser.add_argument("--target", type=Path, default=None, help="Override the install target directory")
    parser.add_argument("--copy", action="store_true", help="Copy files instead of symlinking (default: symlink)")
    parser.add_argument("--force", action="store_true", help="Overwrite files that differ from this repo's version")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen without changing anything")
    parser.add_argument("--uninstall", action="store_true", help="Remove what a prior run of this installer created")
    args = parser.parse_args(argv)

    target = args.target or default_target(args.mode)
    target = target.expanduser()

    if args.uninstall:
        actions = uninstall(target, args.mode)
    else:
        actions = install_file_entries(target, args.mode, use_copy=args.copy, force=args.force, dry_run=args.dry_run)
        actions += install_dir_entries(target, args.mode, use_copy=args.copy, force=args.force, dry_run=args.dry_run)
        try:
            actions += install_settings_json(target, args.mode, dry_run=args.dry_run)
        except (ValueError, OSError, RuntimeError) as e:
            for action in actions:
                print(action)
            print(f"\nERROR: settings.json was not merged: {e}", file=sys.stderr)
            return 1

    for action in actions:
        print(action)

    skipped = [a for a in actions if a.kind == "skipped-exists"]
    if skipped:
        print(
            f"\n{len(skipped)} file(s) already exist with different content and were skipped. "
            "Re-run with --force to overwrite them, or resolve manually.",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
