import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import install  # noqa: E402


class InstallOneTest(unittest.TestCase):
    def test_symlinks_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "CLAUDE.md"
            src = REPO_ROOT / "CLAUDE.md"
            action = install.install_one(src, dst, use_copy=False, force=False, dry_run=False)
            self.assertEqual(action.kind, "linked")
            self.assertTrue(dst.is_symlink())
            self.assertEqual(dst.resolve(), src.resolve())

    def test_copies_when_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "CLAUDE.md"
            src = REPO_ROOT / "CLAUDE.md"
            action = install.install_one(src, dst, use_copy=True, force=False, dry_run=False)
            self.assertEqual(action.kind, "copied")
            self.assertFalse(dst.is_symlink())
            self.assertEqual(dst.read_text(), src.read_text())

    def test_skips_existing_different_content_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "CLAUDE.md"
            dst.write_text("pre-existing, unrelated content\n")
            src = REPO_ROOT / "CLAUDE.md"
            action = install.install_one(src, dst, use_copy=True, force=False, dry_run=False)
            self.assertEqual(action.kind, "skipped-exists")
            self.assertEqual(dst.read_text(), "pre-existing, unrelated content\n")

    def test_force_overwrites_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "CLAUDE.md"
            dst.write_text("pre-existing, unrelated content\n")
            src = REPO_ROOT / "CLAUDE.md"
            action = install.install_one(src, dst, use_copy=True, force=True, dry_run=False)
            self.assertEqual(action.kind, "copied")
            self.assertEqual(dst.read_text(), src.read_text())

    def test_already_installed_is_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "CLAUDE.md"
            src = REPO_ROOT / "CLAUDE.md"
            install.install_one(src, dst, use_copy=True, force=False, dry_run=False)
            action = install.install_one(src, dst, use_copy=True, force=False, dry_run=False)
            self.assertEqual(action.kind, "already-installed")

    def test_dry_run_makes_no_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "CLAUDE.md"
            src = REPO_ROOT / "CLAUDE.md"
            action = install.install_one(src, dst, use_copy=True, force=False, dry_run=True)
            self.assertEqual(action.kind, "would-copied")
            self.assertFalse(dst.exists())


class DirEntriesTest(unittest.TestCase):
    def test_installs_each_agent_individually_without_clobbering_siblings(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "agents").mkdir(parents=True)
            unrelated = target / "agents" / "my-own-agent.md"
            unrelated.write_text("not from dotclaude\n")

            actions = install.install_dir_entries(target, "user", use_copy=True, force=False, dry_run=False)

            self.assertTrue(any(a.kind == "copied" for a in actions))
            self.assertEqual(unrelated.read_text(), "not from dotclaude\n")
            self.assertTrue((target / "agents" / "planner.md").is_file())
            self.assertTrue((target / "skills" / "testing-mindset" / "SKILL.md").is_file())


class FileEntriesTest(unittest.TestCase):
    def test_user_scope_installs_templates_and_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            install.install_file_entries(target, "user", use_copy=True, force=False, dry_run=False)

            self.assertTrue((target / "CLAUDE.md").is_file())
            self.assertFalse((target / "settings.json").exists())  # merged separately, not linked/copied
            self.assertTrue((target / "templates" / "pull_request_template.md").is_file())
            self.assertTrue((target / "dotclaude-scripts" / "scripts" / "session_cost.py").is_file())
            self.assertTrue((target / "dotclaude-scripts" / "config" / "pricing.json").is_file())

    def test_user_scope_installs_executable_headset_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            install.install_file_entries(target, "user", use_copy=True, force=False, dry_run=False)

            installed = target / "scripts" / "headset-connected.sh"
            self.assertTrue(installed.is_file())
            self.assertTrue(os.access(installed, os.X_OK))
            self.assertEqual(installed.read_bytes(), (REPO_ROOT / "scripts" / "headset-connected.sh").read_bytes())

    def test_symlinked_headset_script_is_executable(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            install.install_file_entries(target, "user", use_copy=False, force=False, dry_run=False)

            link = target / "scripts" / "headset-connected.sh"
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), (REPO_ROOT / "scripts" / "headset-connected.sh").resolve())
            self.assertTrue(os.access(link, os.X_OK))

    def test_project_scope_installs_only_claude_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            install.install_file_entries(target, "project", use_copy=True, force=False, dry_run=False)

            self.assertTrue((target / "CLAUDE.md").is_file())
            self.assertFalse((target / "templates").exists())
            self.assertFalse((target / "dotclaude-scripts").exists())
            self.assertFalse((target / "scripts").exists())


class MergeSettingsJsonTest(unittest.TestCase):
    def _src(self):
        return REPO_ROOT / ".claude" / "settings.json"

    def test_creates_file_with_permissions_statusline_model_when_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            action = install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual(action.kind, "merged")
            data = json.loads(dst.read_text())
            self.assertIn("permissions", data)
            self.assertIn("statusLine", data)
            self.assertIn("model", data)

    def test_preserves_foreign_keys_like_hooks_and_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text(json.dumps({
                "hooks": {"PreToolUse": [{"matcher": "", "hooks": [{"type": "command", "command": "/some/other/hook.sh"}]}]},
                "theme": "dark",
            }))
            install.merge_settings_json(self._src(), dst, dry_run=False)
            data = json.loads(dst.read_text())
            self.assertEqual(data["theme"], "dark")
            self.assertEqual(data["hooks"]["PreToolUse"][0]["hooks"][0]["command"], "/some/other/hook.sh")
            self.assertIn("permissions", data)

    def test_does_not_overwrite_existing_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text(json.dumps({"model": "claude-sonnet-5"}))
            install.merge_settings_json(self._src(), dst, dry_run=False)
            data = json.loads(dst.read_text())
            self.assertEqual(data["model"], "claude-sonnet-5")

    def test_does_not_overwrite_existing_statusline_but_notes_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text(json.dumps({"statusLine": {"type": "command", "command": "my-own-statusline.sh"}}))
            action = install.merge_settings_json(self._src(), dst, dry_run=False)
            data = json.loads(dst.read_text())
            self.assertEqual(data["statusLine"]["command"], "my-own-statusline.sh")
            self.assertTrue(any("statusLine" in note for note in action.notes))

    def test_unions_permission_lists_without_duplicating_existing_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text(json.dumps({"permissions": {"allow": ["Read", "Bash(my-own-tool:*)"]}}))
            install.merge_settings_json(self._src(), dst, dry_run=False)
            data = json.loads(dst.read_text())
            self.assertIn("Bash(my-own-tool:*)", data["permissions"]["allow"])
            self.assertEqual(data["permissions"]["allow"].count("Read"), 1)
            self.assertIn("Edit", data["permissions"]["allow"])  # from dotclaude's defaults

    def test_is_idempotent_on_second_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            install.merge_settings_json(self._src(), dst, dry_run=False)
            first = dst.read_text()
            action = install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual(action.kind, "unchanged")
            self.assertEqual(dst.read_text(), first)

    def test_dry_run_makes_no_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            action = install.merge_settings_json(self._src(), dst, dry_run=True)
            self.assertEqual(action.kind, "would-merge")
            self.assertFalse(dst.exists())

    def test_malformed_json_raises_and_leaves_file_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text("{ not json")
            with self.assertRaises(ValueError):
                install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual(dst.read_text(), "{ not json")
            self.assertFalse((Path(tmp) / "settings.json.bak").exists())

    def test_non_object_permissions_raises_and_leaves_file_untouched(self):
        for bad in ('{"permissions": []}', '{"permissions": {"allow": "Read"}}'):
            with tempfile.TemporaryDirectory() as tmp:
                dst = Path(tmp) / "settings.json"
                dst.write_text(bad)
                with self.assertRaises(ValueError):
                    install.merge_settings_json(self._src(), dst, dry_run=False)
                self.assertEqual(dst.read_text(), bad)

    def test_keeps_previous_version_as_bak_when_merging(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            original = json.dumps({"theme": "dark"})
            dst.write_text(original)
            install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual((Path(tmp) / "settings.json.bak").read_text(), original)
            self.assertEqual(json.loads(dst.read_text())["theme"], "dark")

    def test_no_bak_and_no_temp_files_when_nothing_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            install.merge_settings_json(self._src(), dst, dry_run=False)
            install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["settings.json"])

    def test_bak_holds_only_the_latest_previous_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text(json.dumps({"a": 1}))
            install.merge_settings_json(self._src(), dst, dry_run=False)
            edited = json.loads(dst.read_text())
            edited["b"] = 2
            edited["permissions"]["allow"].remove(edited["permissions"]["allow"][0])
            dst.write_text(json.dumps(edited))
            install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual(json.loads((Path(tmp) / "settings.json.bak").read_text()), edited)

    def test_new_file_is_world_readable_not_0600(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            install.merge_settings_json(self._src(), dst, dry_run=False)
            self.assertEqual(dst.stat().st_mode & 0o777, 0o644)

    def test_dangling_symlink_is_refused_without_creating_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / "settings.json"
            link.symlink_to(Path(tmp) / "missing_dir" / "real.json")
            with self.assertRaises(ValueError):
                install.merge_settings_json(self._src(), link, dry_run=False)
            self.assertFalse((Path(tmp) / "missing_dir").exists())

    def test_dry_run_reports_would_merge_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "settings.json"
            dst.write_text(json.dumps({"theme": "dark"}))
            action = install.merge_settings_json(self._src(), dst, dry_run=True)
            self.assertEqual(action.kind, "would-merge")
            self.assertEqual(json.loads(dst.read_text()), {"theme": "dark"})
            self.assertFalse((Path(tmp) / "settings.json.bak").exists())

    def test_main_reports_os_errors_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "settings.json").mkdir()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--target", str(target), "--copy"])
            self.assertEqual(code, 1)

    def test_writes_through_a_symlinked_settings_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real.json"
            real.write_text(json.dumps({"theme": "dark"}))
            link = Path(tmp) / "settings.json"
            link.symlink_to(real)
            install.merge_settings_json(self._src(), link, dry_run=False)
            self.assertTrue(link.is_symlink())
            self.assertIn("permissions", json.loads(real.read_text()))

    def test_main_reports_malformed_settings_and_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "settings.json").write_text("{ nope")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--target", str(target), "--copy"])
            self.assertEqual(code, 1)
            self.assertEqual((target / "settings.json").read_text(), "{ nope")

    def test_project_scope_does_not_install_settings_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            actions = install.install_settings_json(target, "project", dry_run=False)
            self.assertEqual(actions, [])
            self.assertFalse((target / "settings.json").exists())


class AntigravityInstallTest(unittest.TestCase):
    def test_antigravity_mode_copies_repo_plugin_and_preserves_local_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            local_memory = target / "skills" / "owner-memory" / "SKILL.md"
            local_memory.parent.mkdir(parents=True)
            local_memory.write_text("private memory stays local\n")
            local_mcp = target / "mcp_config.json"
            local_mcp.write_text('{"mcpServers":{"local":{}}}\n')
            local_skill = target / "skills" / "third-party" / "SKILL.md"
            local_skill.parent.mkdir(parents=True)
            local_skill.write_text("unmanaged skill\n")

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--mode", "antigravity", "--target", str(target), "--copy"])

            self.assertEqual(code, 0)
            self.assertTrue((target / "plugin.json").is_file())
            self.assertTrue((target / "agents" / "planner.md").is_file())
            self.assertTrue((target / "rules" / "google-only.md").is_file())
            self.assertTrue((target / "skills" / "auto" / "SKILL.md").is_file())
            self.assertEqual(local_memory.read_text(), "private memory stays local\n")
            self.assertEqual(local_mcp.read_text(), '{"mcpServers":{"local":{}}}\n')
            self.assertEqual(local_skill.read_text(), "unmanaged skill\n")

    def test_antigravity_default_symlinks_repo_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--mode", "antigravity", "--target", str(target)])
            self.assertEqual(code, 0)
            manifest = target / "plugin.json"
            skill = target / "skills" / "auto" / "SKILL.md"
            self.assertTrue(manifest.is_symlink())
            self.assertTrue(skill.is_symlink())
            self.assertEqual(manifest.resolve(), REPO_ROOT / "antigravity" / "plugin.json")
            self.assertEqual(skill.resolve(), REPO_ROOT / "antigravity" / "skills" / "auto" / "SKILL.md")

    def test_antigravity_switches_between_identical_copy_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(install.main(["--mode", "antigravity", "--target", str(target), "--copy"]), 0)
            manifest = target / "plugin.json"
            self.assertFalse(manifest.is_symlink())

            # Dry-run reports conversion without changing the copy.
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(install.main(["--mode", "antigravity", "--target", str(target), "--dry-run"]), 0)
            self.assertFalse(manifest.is_symlink())

            # Switching identical copies to symlinks succeeds without --force.
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(install.main(["--mode", "antigravity", "--target", str(target)]), 0)
            self.assertTrue(manifest.is_symlink())
            self.assertEqual(manifest.resolve(), REPO_ROOT / "antigravity" / "plugin.json")

            # Switching symlinks back to copies with --copy also succeeds.
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(install.main(["--mode", "antigravity", "--target", str(target), "--copy"]), 0)
            self.assertFalse(manifest.is_symlink())
            self.assertEqual(manifest.read_bytes(), (REPO_ROOT / "antigravity" / "plugin.json").read_bytes())

    def test_antigravity_conflict_is_preserved_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            target.mkdir()
            manifest = target / "plugin.json"
            manifest.write_text("user-owned plugin manifest\n")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--mode", "antigravity", "--target", str(target), "--copy"])
            self.assertEqual(code, 1)
            self.assertEqual(manifest.read_text(), "user-owned plugin manifest\n")

    def test_antigravity_dry_run_does_not_create_target_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--mode", "antigravity", "--target", str(target), "--copy", "--dry-run"])
            self.assertEqual(code, 0)
            self.assertFalse(target.exists())

    def test_antigravity_force_updates_only_repo_managed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            managed = target / "skills" / "auto" / "SKILL.md"
            managed.parent.mkdir(parents=True)
            managed.write_text("old local copy\n")
            local_memory = target / "skills" / "owner-memory" / "SKILL.md"
            local_memory.parent.mkdir(parents=True)
            local_memory.write_text("private memory\n")

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--mode", "antigravity", "--target", str(target), "--copy", "--force"])

            self.assertEqual(code, 0)
            self.assertIn("Google-only", managed.read_text())
            self.assertEqual(local_memory.read_text(), "private memory\n")

    def test_antigravity_uninstall_removes_only_unchanged_repo_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "migrated-settings"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(install.main(["--mode", "antigravity", "--target", str(target), "--copy"]), 0)
            local_memory = target / "skills" / "owner-memory" / "SKILL.md"
            local_memory.parent.mkdir(parents=True)
            local_memory.write_text("private memory\n")
            local_mcp = target / "mcp_config.json"
            local_mcp.write_text("local MCP config\n")
            extra = target / "skills" / "auto" / "local-note.md"
            extra.write_text("keep this local file\n")
            (target / "skills" / "auto" / "SKILL.md").write_text("user-edited skill\n")

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = install.main(["--mode", "antigravity", "--target", str(target), "--uninstall"])

            self.assertEqual(code, 0)
            self.assertFalse((target / "plugin.json").exists())
            self.assertTrue(local_memory.exists())
            self.assertTrue(local_mcp.exists())
            self.assertEqual(extra.read_text(), "keep this local file\n")
            self.assertEqual((target / "skills" / "auto" / "SKILL.md").read_text(), "user-edited skill\n")
            self.assertTrue(target.exists())

    def test_antigravity_default_target(self):
        self.assertEqual(
            install.default_target("antigravity"),
            Path.home() / ".gemini" / "config" / "plugins" / "migrated-settings",
        )

    def test_install_never_destroys_source_through_symlinked_ancestor_or_self_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_dir = root / "repo" / "antigravity" / "skills" / "auto"
            src_dir.mkdir(parents=True)
            src = src_dir / "SKILL.md"
            src.write_text("source content\n")

            # Ancestor directory is a symlink pointing to the repo's own skill dir.
            target_parent = root / "plugin" / "skills"
            target_parent.mkdir(parents=True)
            (target_parent / "auto").symlink_to(src_dir)
            dst_via_ancestor = target_parent / "auto" / "SKILL.md"

            for use_copy in (False, True):
                for force in (False, True):
                    action = install.install_one(
                        src, dst_via_ancestor, use_copy=use_copy, force=force, dry_run=False
                    )
                    self.assertEqual(action.kind, "skipped-exists")
                    self.assertTrue(src.exists())
                    self.assertFalse(src.is_symlink())
                    self.assertEqual(src.read_text(), "source content\n")

            # Self-target: dst is literally src itself.
            action = install.install_one(src, src, use_copy=False, force=True, dry_run=False)
            self.assertEqual(action.kind, "skipped-exists")
            self.assertTrue(src.exists())
            self.assertFalse(src.is_symlink())
            self.assertEqual(src.read_text(), "source content\n")

    def test_uninstall_antigravity_never_deletes_source_through_symlinked_ancestor_or_self_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_repo = root / "repo"
            src_manifest = fake_repo / "antigravity" / "plugin.json"
            src_skill = fake_repo / "antigravity" / "skills" / "auto" / "SKILL.md"
            src_skill.parent.mkdir(parents=True)
            src_manifest.write_text('{"name":"demo"}\n')
            src_skill.write_text("source skill\n")

            # Case 1: --target points directly at fake_repo/antigravity
            original_root = install.REPO_ROOT
            install.REPO_ROOT = fake_repo
            try:
                actions = install.uninstall_antigravity(fake_repo / "antigravity")
                self.assertTrue(all(a.kind == "skipped-not-ours" for a in actions))
                self.assertTrue(src_manifest.exists())
                self.assertTrue(src_skill.exists())

                # Case 2: ancestor directory target/skills/auto is a symlink to fake_repo/antigravity/skills/auto
                plugin = root / "plugin"
                (plugin / "skills").mkdir(parents=True)
                (plugin / "skills" / "auto").symlink_to(src_skill.parent)
                actions = install.uninstall_antigravity(plugin)
                self.assertEqual([a.kind for a in actions], ["skipped-not-ours"])
                self.assertTrue(src_skill.exists())
                self.assertEqual(src_skill.read_text(), "source skill\n")
            finally:
                install.REPO_ROOT = original_root

    def test_antigravity_install_skips_pycache_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_repo = root / "repo"
            skill_dir = fake_repo / "antigravity" / "skills" / "demo"
            (skill_dir / "scripts" / "__pycache__").mkdir(parents=True)
            (fake_repo / "antigravity" / "plugin.json").write_text('{"name":"demo"}\n')
            (skill_dir / "SKILL.md").write_text("---\nname: demo\ndescription: d\n---\n")
            (skill_dir / "scripts" / "tool.py").write_text("print('ok')\n")
            (skill_dir / "scripts" / "__pycache__" / "tool.cpython-314.pyc").write_bytes(b"pyc")
            target = root / "plugin"

            original_root = install.REPO_ROOT
            install.REPO_ROOT = fake_repo
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    code = install.main(["--mode", "antigravity", "--target", str(target), "--copy"])
                self.assertEqual(code, 0)
                self.assertTrue((target / "skills" / "demo" / "scripts" / "tool.py").is_file())
                self.assertFalse((target / "skills" / "demo" / "scripts" / "__pycache__").exists())
            finally:
                install.REPO_ROOT = original_root


class UninstallTest(unittest.TestCase):
    def test_removes_unmodified_installed_files_but_not_edited_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            install.install_file_entries(target, "user", use_copy=True, force=False, dry_run=False)
            install.install_dir_entries(target, "user", use_copy=True, force=False, dry_run=False)

            # Simulate the user hand-editing one installed file after the fact.
            (target / "CLAUDE.md").write_text("edited by hand\n")

            actions = install.uninstall(target, "user")
            kinds = {str(a.dst): a.kind for a in actions}

            self.assertEqual(kinds[str(target / "CLAUDE.md")], "skipped-not-ours")
            self.assertTrue((target / "CLAUDE.md").exists())
            self.assertEqual(kinds[str(target / "templates" / "pull_request_template.md")], "removed")

    def test_never_touches_settings_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            install.install_settings_json(target, "user", dry_run=False)
            before = (target / "settings.json").read_text()

            actions = install.uninstall(target, "user")

            self.assertEqual((target / "settings.json").read_text(), before)
            left_as_is = [a for a in actions if str(a.dst) == str(target / "settings.json")]
            self.assertEqual(len(left_as_is), 1)
            self.assertEqual(left_as_is[0].kind, "left-as-is")


if __name__ == "__main__":
    unittest.main()
