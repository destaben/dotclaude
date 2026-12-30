import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_repo  # noqa: E402


def build_minimal_valid_repo(root: Path) -> None:
    (root / ".claude" / "agents").mkdir(parents=True)
    (root / ".claude" / "commands").mkdir(parents=True)
    (root / ".claude" / "skills" / "demo-skill").mkdir(parents=True)

    (root / ".claude" / "agents" / "planner.md").write_text(
        "---\nname: planner\ndescription: plans things\n---\nBody.\n"
    )
    (root / ".claude" / "commands" / "plan.md").write_text(
        "---\ndescription: runs planner\n---\nBody.\n"
    )
    (root / ".claude" / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: a demo\n---\nBody.\n"
    )
    (root / ".claude" / "settings.json").write_text(json.dumps({"permissions": {}}))
    (root / "CLAUDE.md").write_text("\n".join(f"line {i}" for i in range(10)))
    (root / "README.md").write_text(
        "# Title\n\n<!-- pipeline:start -->\n```mermaid\nflowchart TD\n"
        "A[/plan/] --> B[planner]\n```\n<!-- pipeline:end -->\n"
    )


def build_antigravity_plugin(root: Path, *, trigger="always_on") -> None:
    plugin = root / "antigravity"
    (plugin / "agents").mkdir(parents=True)
    (plugin / "rules").mkdir()
    (plugin / "skills" / "demo-skill").mkdir(parents=True)
    (plugin / "plugin.json").write_text(json.dumps({
        "name": "migrated-settings",
        "displayName": "Google-only profile",
        "version": "1.0.0",
        "description": "A portable Antigravity plugin.",
    }))
    (plugin / "agents" / "planner.md").write_text(
        """---
name: planner
description: read-only planner
subagent: true
mainAgent: false
tools: [read_file]
---
Plan.
"""
    )
    (plugin / "rules" / "google-only.md").write_text(
        f"""---
trigger: {trigger}
description: Google-only rules
---
Use Gemini.
"""
    )
    (plugin / "skills" / "demo-skill" / "SKILL.md").write_text(
        """---
name: demo-skill
description: a portable skill
---
Do the task.
"""
    )


def build_opencode_ladder(root: Path, rungs=None) -> None:
    """Write a minimal valid OpenCode delegation ladder under `opencode/`."""
    if rungs is None:
        rungs = [
            ("ladder-1-deepseek", "opencode/deepseek-v4.1-flash-free"),
            ("ladder-2-hy4", "opencode/hy4-flash-free"),
        ]
    agents = root / "opencode" / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    for stem, model in rungs:
        (agents / f"{stem}.md").write_text(
            f"---\ndescription: rung {stem}\nmode: subagent\nmodel: {model}\n---\nDo the task.\n"
        )
    body = "\n".join(f"- `{stem}`" for stem, _ in rungs)
    (root / "opencode" / "delegation-ladder.md").write_text(f"# Ladder\n\n{body}\n")


class ValidateRepoTest(unittest.TestCase):
    def test_minimal_valid_repo_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            errors = validate_repo.run_all_checks(root)
            self.assertEqual(errors, [])

    def test_hooks_key_in_settings_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "settings.json").write_text(json.dumps({"hooks": {}}))
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("hooks" in e for e in errors))

    def test_claude_md_over_150_lines_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / "CLAUDE.md").write_text("\n".join(f"line {i}" for i in range(200)))
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("CLAUDE.md" in e and "150" in e for e in errors))

    def test_missing_frontmatter_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "agents" / "planner.md").write_text("No frontmatter here.\n")
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("missing frontmatter" in e for e in errors))

    def test_readme_missing_pipeline_markers_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / "README.md").write_text("# Title\n\nNo pipeline here.\n")
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("pipeline markers" in e for e in errors))

    def test_email_address_in_tracked_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / "CLAUDE.md").write_text("Contact: someone@example.com\n")
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("email address" in e for e in errors))

    def test_absolute_home_path_in_tracked_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / "CLAUDE.md").write_text("See /Users/alice/projects/secret for details.\n")
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("absolute home path" in e for e in errors))

    def test_placeholder_home_path_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / "CLAUDE.md").write_text("Install into /Users/you/.claude/ for user scope.\n")
            errors = validate_repo.run_all_checks(root)
            self.assertEqual(errors, [])

    def test_settings_local_json_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "settings.local.json").write_text(
                json.dumps({"email": "secret@example.com"})
            )
            errors = validate_repo.run_all_checks(root)
            self.assertEqual(errors, [])

    def _release_md(self, titles):
        body = "\n".join(f"{i}. **{t}.** Do it." for i, t in enumerate(titles, start=1))
        return "---\ndescription: release\n---\n" + body + "\n"

    def test_release_steps_in_order_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "commands" / "release.md").write_text(self._release_md(
                ["Full test suite", "Bug hunter", "Severity routing", "Documenter", "Commit and PR"]))
            (root / "README.md").write_text(
                "# T\n\n<!-- pipeline:start -->\n```mermaid\nflowchart TD\n"
                "A[/plan/] --> B[planner]\nA --> C[/release/]\n```\n<!-- pipeline:end -->\n")
            self.assertEqual(validate_repo.run_all_checks(root), [])

    def test_release_step_title_without_trailing_period_still_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            titles = ["Full test suite", "Bug hunter", "Severity routing", "Documenter", "Commit and PR"]
            body = "\n".join(f"{i}. **{t}** — do it." for i, t in enumerate(titles, start=1))
            (root / ".claude" / "commands" / "release.md").write_text("---\ndescription: r\n---\n" + body + "\n")
            (root / "README.md").write_text(
                "# T\n\n<!-- pipeline:start -->\n```mermaid\nflowchart TD\n"
                "A[/plan/] --> B[planner]\nA --> C[/release/]\n```\n<!-- pipeline:end -->\n")
            self.assertEqual(validate_repo.run_all_checks(root), [])

    def test_release_steps_reordered_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "commands" / "release.md").write_text(self._release_md(
                ["Full test suite", "Documenter", "Bug hunter", "Severity routing", "Commit and PR"]))
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("release.md: steps must be" in e for e in errors))

    def test_release_step_missing_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "commands" / "release.md").write_text(self._release_md(
                ["Full test suite", "Bug hunter", "Severity routing", "Commit and PR"]))
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("release.md: steps must be" in e for e in errors))

    def test_repo_without_release_command_is_not_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            self.assertEqual(validate_repo.run_all_checks(root), [])

    def test_this_repo_phrase_in_agent_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "agents" / "planner.md").write_text(
                "---\nname: planner\ndescription: plans things\n---\n"
                "This repo always writes plans to docs/plans/.\n"
            )
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("repo-specific reference" in e for e in errors))

    def test_a_repo_specific_reference_in_a_skill_template_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            templates = root / ".claude" / "skills" / "demo" / "templates"
            templates.mkdir(parents=True, exist_ok=True)
            (templates / "handoff.md").write_text("This repo keeps plans in docs/plans/.\n")
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("templates/handoff.md" in e and "repo-specific reference" in e for e in errors), errors)

    def test_a_mention_of_the_repos_own_ci_job_in_a_skill_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            skill = root / ".claude" / "skills" / "demo"
            skill.mkdir(parents=True, exist_ok=True)
            (skill / "SKILL.md").write_text(
                "---\nname: demo\ndescription: a demo skill\n---\nThe docs-check job runs this.\n"
            )
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("repo-specific reference 'docs-check'" in e for e in errors), errors)

    def test_docs_decisions_reference_in_skill_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "skills" / "demo-skill" / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: a demo\n---\n"
                "See docs/decisions/0001-example.md for why.\n"
            )
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("docs/decisions/" in e for e in errors))

    def test_this_repo_phrase_in_pr_template_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".github").mkdir(parents=True)
            (root / ".github" / "pull_request_template.md").write_text(
                "Link a decision record from this repo if relevant.\n"
            )
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("pull_request_template.md" in e for e in errors))

    def test_generic_agent_body_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            (root / ".claude" / "agents" / "planner.md").write_text(
                "---\nname: planner\ndescription: plans things\n---\n"
                "Write the plan to the current project's plans folder if it has one.\n"
            )
            errors = validate_repo.run_all_checks(root)
            self.assertEqual(errors, [])

    def test_repo_without_opencode_dir_is_not_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            self.assertFalse((root / "opencode").exists())
            self.assertEqual(validate_repo.run_all_checks(root), [])

    def test_valid_opencode_ladder_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            build_opencode_ladder(root)
            self.assertEqual(validate_repo.run_all_checks(root), [])

    def test_opencode_agent_missing_model_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            build_opencode_ladder(root)
            (root / "opencode" / "agents" / "ladder-1-deepseek.md").write_text(
                "---\ndescription: rung one\nmode: subagent\n---\nDo the task.\n"
            )
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("ladder-1-deepseek.md" in e and "model" in e for e in errors), errors)

    def test_opencode_ladder_missing_a_rung_name_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            build_opencode_ladder(root)
            (root / "opencode" / "delegation-ladder.md").write_text("# Ladder\n\n- `ladder-1-deepseek`\n")
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("does not mention rung 'ladder-2-hy4'" in e for e in errors), errors)

    def test_opencode_agent_on_ollama_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            build_opencode_ladder(root, rungs=[("ladder-1-deepseek", "ollama/qwen3:4b")])
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("local provider 'ollama'" in e for e in errors), errors)

    def _ladder_errors(self, rungs=None, mutate=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_minimal_valid_repo(root)
            build_opencode_ladder(root, rungs=rungs)
            if mutate:
                mutate(root)
            return validate_repo.run_all_checks(root)

    def _write_rung(self, root, text):
        (root / "opencode" / "agents" / "ladder-1-deepseek.md").write_text(text)

    def test_opencode_agent_with_empty_model_fails(self):
        errors = self._ladder_errors(
            mutate=lambda r: self._write_rung(r, "---\ndescription: d\nmode: subagent\nmodel:\n---\nx\n"))
        self.assertTrue(any("'model' is empty" in e for e in errors), errors)

    def test_opencode_agent_must_be_a_subagent(self):
        errors = self._ladder_errors(
            mutate=lambda r: self._write_rung(r, "---\ndescription: d\nmode: primary\nmodel: opencode/x\n---\nx\n"))
        self.assertTrue(any("'mode' must be 'subagent'" in e for e in errors), errors)

    def test_opencode_agent_model_needs_provider_and_name(self):
        for bad in ("deepseek", "opencode/", "/deepseek"):
            errors = self._ladder_errors(
                mutate=lambda r, bad=bad: self._write_rung(
                    r, f"---\ndescription: d\nmode: subagent\nmodel: {bad}\n---\nx\n"))
            self.assertTrue(any("provider/model form" in e for e in errors), (bad, errors))

    def test_opencode_agents_without_the_policy_file_fail(self):
        errors = self._ladder_errors(
            mutate=lambda r: (r / "opencode" / "delegation-ladder.md").unlink())
        self.assertTrue(any("delegation-ladder.md is missing" in e for e in errors), errors)

    def test_opencode_local_provider_check_ignores_case_and_quotes(self):
        for model in ("Ollama/qwen3:4b", '"ollama/qwen3:4b"', "llamacpp/x"):
            errors = self._ladder_errors(
                mutate=lambda r, model=model: self._write_rung(
                    r, f"---\ndescription: d\nmode: subagent\nmodel: {model}\n---\nx\n"))
            self.assertTrue(any("local provider" in e for e in errors), (model, errors))

    def test_opencode_quoted_frontmatter_values_are_accepted(self):
        errors = self._ladder_errors(
            mutate=lambda r: self._write_rung(
                r, '---\ndescription: d\nmode: "subagent"\nmodel: "opencode/deepseek-v4.1-flash-free"\n---\nx\n'))
        self.assertEqual(errors, [])

    def test_shipped_council_files_are_valid_and_agnostic(self):
        names = [
            "council-contrarian", "council-first-principles", "council-visionary",
            "council-outsider", "council-executor", "council-chair",
        ]
        agents_dir = REPO_ROOT / ".claude" / "agents"
        for name in names:
            text = (agents_dir / f"{name}.md").read_text(encoding="utf-8")
            fm = text.split("---", 2)[1]
            self.assertIn(f"name: {name}", fm)
            self.assertRegex(fm, r"model: (haiku|sonnet)")
            self.assertRegex(fm, r"effort: (low|medium)")
            self.assertNotIn("Edit", fm)
            self.assertNotIn("Write", fm)
            self.assertNotIn("Bash", fm)
        self.assertEqual(validate_repo.run_all_checks(REPO_ROOT), [])

    def test_outsider_has_no_search_tools(self):
        text = (REPO_ROOT / ".claude" / "agents" / "council-outsider.md").read_text(encoding="utf-8")
        tools = [l for l in text.split("---", 2)[1].splitlines() if l.startswith("tools:")]
        self.assertEqual(tools, ["tools: Read"])

    def test_council_spawn_budget_matches_fallback(self):
        budgets = json.loads((REPO_ROOT / "config" / "budgets.json").read_text(encoding="utf-8"))
        n = budgets["subagent_spawn_warning"]
        self.assertGreaterEqual(n, 6)  # a full council is 6 calls
        skill = (REPO_ROOT / ".claude" / "skills" / "token-budget" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"{n} subagent spawns", skill)

    def test_shipped_files_reference_skills_by_name_not_path(self):
        for sub in ("agents", "commands"):
            for path in (REPO_ROOT / ".claude" / sub).glob("*.md"):
                self.assertNotIn(".claude/skills/", path.read_text(encoding="utf-8"), path.name)


class ValidateAntigravityPluginTest(unittest.TestCase):
    def _repo(self, trigger="always_on"):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        build_minimal_valid_repo(root)
        build_antigravity_plugin(root, trigger=trigger)
        self.addCleanup(tmp.cleanup)
        return root

    def test_valid_antigravity_plugin_passes(self):
        root = self._repo()
        self.assertEqual(validate_repo.run_all_checks(root), [])

    def test_invalid_rule_trigger_fails(self):
        root = self._repo(trigger="alwaysOn")
        errors = validate_repo.run_all_checks(root)
        self.assertTrue(any("Antigravity rule" in e and "trigger" in e for e in errors), errors)

    def test_active_plugin_cannot_run_claude_cli(self):
        root = self._repo()
        skill = root / "antigravity" / "skills" / "demo-skill" / "SKILL.md"
        skill.write_text(skill.read_text() + "\nRun claude -p for evaluation.\n")
        errors = validate_repo.run_all_checks(root)
        self.assertTrue(any("must not invoke the Claude CLI" in e for e in errors), errors)

    def test_non_object_plugin_manifest_fails_without_crashing(self):
        for raw in ("[]", "null", '"string"'):
            root = self._repo()
            (root / "antigravity" / "plugin.json").write_text(raw)
            errors = validate_repo.run_all_checks(root)
            self.assertTrue(any("JSON object" in e for e in errors), (raw, errors))

    def test_antigravity_skill_directory_missing_skill_md_fails(self):
        root = self._repo()
        broken = root / "antigravity" / "skills" / "broken-skill"
        broken.mkdir(parents=True)
        (broken / "notes.md").write_text("no SKILL.md here\n")
        errors = validate_repo.run_all_checks(root)
        self.assertTrue(any("broken-skill: missing SKILL.md" in e for e in errors), errors)

    def test_shell_scripts_and_templates_are_scanned_for_secrets_and_paths(self):
        root = self._repo()
        script = root / "antigravity" / "skills" / "demo-skill" / "helper.sh"
        script.write_text("#!/bin/sh\necho /home/alice/secret\n")
        errors = validate_repo.run_all_checks(root)
        self.assertTrue(any("helper.sh" in e and "absolute home path" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
