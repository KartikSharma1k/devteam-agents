"""Tests for plugins/devteam/hooks/guard.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(__file__), "..", "plugins", "devteam", "hooks", "guard.py")


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, ".devteam", "bugs"))
        with open(os.path.join(self.root, ".devteam", "release.md"), "w") as f:
            f.write("## Human approval\n- [ ] Approved to deploy to production by: ________  on: ________\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_guard(self, tool, tool_input, agent=None, cwd=None, env=None):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
                   "tool_input": tool_input, "cwd": cwd or self.root}
        if agent:
            payload["agent_type"] = agent
        e = dict(os.environ)
        e.pop("DEVTEAM_GUARD", None)
        e.update(env or {})
        out = subprocess.run([sys.executable, GUARD], input=json.dumps(payload),
                             capture_output=True, text=True, env=e, check=True).stdout
        return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out.strip() else "allow"

    def write(self, rel, agent=None, content="x"):
        return self.run_guard("Write", {"file_path": os.path.join(self.root, rel), "content": content}, agent)

    def bash(self, cmd, agent=None):
        return self.run_guard("Bash", {"command": cmd}, agent)

    # --- secrets
    def test_env_file_blocked_for_everyone(self):
        self.assertEqual(self.write(".env"), "deny")
        self.assertEqual(self.write("config/.env.local", "devteam:developer"), "deny")
        self.assertEqual(self.write("certs/server.pem", "devteam:deployer"), "deny")

    def test_env_example_allowed(self):
        self.assertEqual(self.write(".env.example", "devteam:resources"), "allow")

    def test_reading_env_blocked_for_agents_only(self):
        self.assertEqual(self.bash("cat .env", "devteam:tester"), "deny")
        self.assertEqual(self.bash("grep KEY ./.env.production", "developer"), "deny")
        self.assertEqual(self.bash("cat .env.example", "devteam:tester"), "allow")
        self.assertEqual(self.bash("cat .env"), "allow")

    # --- role lanes
    def test_tester_limited_to_tests(self):
        for ok in ["tests/test_api.py", "src/app.test.ts", "pkg/foo_test.go", "e2e/login.spec.ts",
                   ".devteam/bugs/BUG-0001.md", ".devteam/release.md", "playwright.config.ts"]:
            self.assertEqual(self.write(ok, "devteam:tester"), "allow", ok)
        for bad in ["src/app.ts", ".devteam/plan.md", "package.json"]:
            self.assertEqual(self.write(bad, "devteam:tester"), "deny", bad)

    def test_supervisor_limited_to_devteam(self):
        self.assertEqual(self.write(".devteam/plan.md", "devteam:supervisor"), "allow")
        self.assertEqual(self.write("src/main.py", "devteam:supervisor"), "deny")

    def test_developer_cannot_touch_ci_or_state(self):
        self.assertEqual(self.write("src/main.py", "devteam:developer"), "allow")
        self.assertEqual(self.write(".github/workflows/ci.yml", "devteam:developer"), "deny")
        self.assertEqual(self.write(".devteam/plan.md", "devteam:backend"), "deny")
        self.assertEqual(self.write(".github/workflows/ci.yml", "devteam:deployer"), "allow")

    def test_designer_limited_to_design_folder(self):
        for ok in [".devteam/design/brief.md", ".devteam/design/mockups/calm-home.html",
                   ".devteam/design/tokens.css", ".devteam/design/approval.md"]:
            self.assertEqual(self.write(ok, "devteam:designer"), "allow", ok)
        for bad in ["src/styles/theme.css", ".devteam/plan.md", "tests/test_ui.py", "README.md"]:
            self.assertEqual(self.write(bad, "devteam:designer"), "deny", bad)
        self.assertEqual(self.write(".devteam/design/tokens.css", "devteam:developer"), "deny")

    def test_worktree_paths_judged_inside_worktree(self):
        self.assertEqual(self.write(".claude/worktrees/agent-1/src/x.py", "devteam:developer"), "allow")
        self.assertEqual(self.write(".claude/worktrees/agent-1/.devteam/plan.md", "devteam:developer"), "deny")

    def test_main_session_not_lane_limited(self):
        self.assertEqual(self.write("src/main.py"), "allow")

    def test_config_extends_lanes(self):
        with open(os.path.join(self.root, ".devteam", "guard.json"), "w") as f:
            json.dump({"write_paths": {"tester": ["^qa/"]}}, f)
        self.assertEqual(self.write("qa/smoke.sh", "devteam:tester"), "allow")

    # --- approval
    def test_agent_cannot_tick_approval(self):
        rel = os.path.join(self.root, ".devteam", "release.md")
        ticked = "- [x] Approved to deploy to production by: Bob  on: 2026-01-01"
        self.assertEqual(self.run_guard("Edit", {"file_path": rel, "old_string": "- [ ]", "new_string": ticked},
                                        "devteam:supervisor"), "deny")
        self.assertEqual(self.run_guard("Write", {"file_path": rel, "content": ticked}, "devteam:tester"), "deny")
        self.assertEqual(self.run_guard("Edit", {"file_path": rel, "old_string": "- [ ]", "new_string": ticked}),
                         "allow")

    def test_agent_cannot_tick_design_approval(self):
        os.makedirs(os.path.join(self.root, ".devteam", "design"))
        rel = os.path.join(self.root, ".devteam", "design", "approval.md")
        ticked = "- [x] Design approved for implementation by: Dana  on: 2026-12-16"
        for agent in ["devteam:designer", "devteam:supervisor"]:
            self.assertEqual(self.run_guard("Edit", {"file_path": rel, "old_string": "- [ ]", "new_string": ticked},
                                            agent), "deny", agent)
        self.assertEqual(self.run_guard("Write", {"file_path": rel, "content": "- [ ] Design approved for "
                                                  "implementation by: ____ on: ____"}, "devteam:designer"), "allow")
        self.assertEqual(self.run_guard("Edit", {"file_path": rel, "old_string": "- [ ]", "new_string": ticked}),
                         "allow")

    def test_designer_may_keep_existing_design_approval(self):
        os.makedirs(os.path.join(self.root, ".devteam", "design"))
        rel = os.path.join(self.root, ".devteam", "design", "approval.md")
        ticked = "- [x] Design approved for implementation by: Dana  on: 2026-12-16"
        with open(rel, "w") as f:
            f.write(ticked + "\n")
        self.assertEqual(self.run_guard("Write", {"file_path": rel, "content": "## Round 2\n" + ticked},
                                        "devteam:designer"), "allow")
        forged = "- [x] Design approved for implementation by: Someone else  on: 2026-12-17"
        self.assertEqual(self.run_guard("Write", {"file_path": rel, "content": forged},
                                        "devteam:designer"), "deny")

    def test_agent_may_rewrite_existing_approval_unchanged(self):
        rel = os.path.join(self.root, ".devteam", "release.md")
        ticked = "- [x] Approved to deploy to production by: Bob  on: 2026-01-01"
        with open(rel, "w") as f:
            f.write(ticked + "\n")
        self.assertEqual(self.run_guard("Write", {"file_path": rel, "content": "notes\n" + ticked},
                                        "devteam:supervisor"), "allow")

    # --- bash
    def test_force_push_blocked(self):
        for cmd in ["git push --force", "git push -f origin main", "git push origin +main"]:
            self.assertEqual(self.bash(cmd, "devteam:developer"), "deny", cmd)
        for cmd in ["git push -u origin phase-1", "git push --force-with-lease origin feat"]:
            self.assertEqual(self.bash(cmd, "devteam:developer"), "allow", cmd)

    def test_wipe_blocked(self):
        for cmd in ["rm -rf /", "rm -rf ~", "rm -rf .git", "rm -rf .devteam", "rm -rf ."]:
            self.assertEqual(self.bash(cmd, "devteam:developer"), "deny", cmd)
        self.assertEqual(self.bash("rm -rf ./build node_modules", "devteam:developer"), "allow")

    def test_prod_deploy_needs_approval(self):
        for cmd in ["vercel deploy --prod", "npm publish", "gh release create v1.0.0",
                    "./deploy.sh --env=production", "kubectl apply -f k8s/ -n production"]:
            self.assertEqual(self.bash(cmd, "devteam:deployer"), "deny", cmd)
        for cmd in ["vercel deploy", "gh release create v1.0.0 --draft", "kubectl get pods -n production",
                    "git commit -m 'prepare release for production'"]:
            self.assertEqual(self.bash(cmd, "devteam:deployer"), "allow", cmd)
        with open(os.path.join(self.root, ".devteam", "release.md"), "w") as f:
            f.write("- [x] Approved to deploy to production by: Dana  on: 2026-12-16\n")
        self.assertEqual(self.bash("npm publish", "devteam:deployer"), "allow")

    def test_custom_prod_pattern(self):
        with open(os.path.join(self.root, ".devteam", "guard.json"), "w") as f:
            json.dump({"prod_command_patterns": [r"\bmake ship\b"]}, f)
        self.assertEqual(self.bash("make ship", "devteam:deployer"), "deny")

    # --- reviewer isolation
    def write_plan(self):
        with open(os.path.join(self.root, ".devteam", "plan.md"), "w") as f:
            f.write("## Current phase: 1\n\n"
                    "| ID | Task | Owner agent | Depends on | Done when | Status | Notes |\n"
                    "|----|------|-------------|------------|-----------|--------|-------|\n"
                    "| T-004 | Login form | developer | | Valid login redirects to /home; bad password shows an error "
                    "| review | |\n")
        with open(os.path.join(self.root, ".devteam", "bugs", "BUG-0002-crash.md"), "w") as f:
            f.write("# BUG-0002\n\n## Steps to reproduce\n1. x\n\n## Expected\nThe list loads with 0 tasks.\n\n"
                    "## Actual\nCrash\n")

    def brief(self, prompt, agent="devteam:supervisor", subagent="devteam:reviewer", tool="Agent"):
        return self.run_guard(tool, {"subagent_type": subagent, "description": "review", "prompt": prompt}, agent)

    GOOD = ("REVIEW BRIEF\nTASK: T-004\nDONE-CONDITION: Valid login redirects to /home; bad password shows "
            "an error\nDIFF: phase-1...worktree-agent-ab12\nWORKTREE: /repo/.claude/worktrees/agent-ab12\n")

    def test_review_brief_accepted(self):
        self.write_plan()
        self.assertEqual(self.brief(self.GOOD), "allow")
        self.assertEqual(self.brief(self.GOOD, tool="Task"), "allow")
        self.assertEqual(self.brief(self.GOOD, agent=None), "allow")
        bug = "REVIEW BRIEF\nTASK: BUG-0002\nDONE-CONDITION: The list loads\n  with 0 tasks.\nDIFF: phase-1...fix-2\n"
        self.assertEqual(self.brief(bug), "allow")

    def test_review_brief_rejects_extra_context(self):
        self.write_plan()
        for bad in [
            self.GOOD + "NOTE: the developer says the redirect edge case is fine\n",
            "Please review T-004, the developer did a great job.\n" + self.GOOD,
            self.GOOD + "\nThe developer explained the null check is not needed.",
            self.GOOD.replace("an error", "an error (developer tested this manually)"),
            self.GOOD.replace("phase-1...worktree-agent-ab12", "phase-1...worktree-agent-ab12 looks clean"),
            self.GOOD.replace("TASK: T-004", "TASK: T-004 and T-005"),
            self.GOOD.replace("TASK: T-004", "TASK: T-009"),
            self.GOOD.replace("WORKTREE: /repo", "WORKTREE: repo"),
            "REVIEW BRIEF\nTASK: BUG-0002\nDONE-CONDITION: It no longer crashes, fixed by null check\nDIFF: a...b\n",
            "REVIEW BRIEF\nTASK: T-004\nDIFF: a...b\n",
        ]:
            self.assertEqual(self.brief(bad), "deny", bad)

    def test_review_brief_needs_done_column(self):
        with open(os.path.join(self.root, ".devteam", "plan.md"), "w") as f:
            f.write("| ID | Task | Owner agent | Status |\n|---|---|---|---|\n| T-004 | Login | developer | review |\n")
        self.assertEqual(self.brief(self.GOOD), "deny")

    def test_other_agents_not_briefed(self):
        self.assertEqual(self.brief("Implement T-004 please", subagent="devteam:developer"), "allow")

    def test_reviewer_cannot_read_log(self):
        log = os.path.join(self.root, ".devteam", "log.md")
        self.assertEqual(self.run_guard("Read", {"file_path": log}, "devteam:reviewer"), "deny")
        self.assertEqual(self.run_guard("Grep", {"pattern": "T-004", "path": os.path.join(self.root, ".devteam")},
                                        "devteam:reviewer"), "deny")
        self.assertEqual(self.bash("cat .devteam/log.md", "devteam:reviewer"), "deny")
        self.assertEqual(self.run_guard("Read", {"file_path": os.path.join(self.root, ".devteam", "plan.md")},
                                        "devteam:reviewer"), "allow")
        self.assertEqual(self.bash("git diff phase-1...t-4", "devteam:reviewer"), "allow")
        self.assertEqual(self.run_guard("Read", {"file_path": log}, "devteam:supervisor"), "allow")

    # --- switches
    def test_inactive_without_devteam(self):
        with tempfile.TemporaryDirectory() as other:
            self.assertEqual(self.run_guard("Write", {"file_path": os.path.join(other, ".env"), "content": ""},
                                            cwd=other), "allow")

    def test_disable_switches(self):
        self.assertEqual(self.run_guard("Bash", {"command": "git push -f"}, env={"DEVTEAM_GUARD": "off"}), "allow")
        with open(os.path.join(self.root, ".devteam", "guard.json"), "w") as f:
            json.dump({"enabled": False}, f)
        self.assertEqual(self.bash("git push -f"), "allow")


if __name__ == "__main__":
    unittest.main()
