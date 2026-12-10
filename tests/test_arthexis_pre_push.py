import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "scripts/gway/arthexis-pre-push"
INSTALLER = ROOT / "bin/install-arthexis-git-hook"
EMAIL = "12345+test-user@users.noreply.github.com"
URL = "https://github.com/arthexis/hook-test.git"
ZERO = "0" * 40


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args], text=True, stderr=subprocess.PIPE
    ).strip()


def commit(repo, email):
    git(repo, "-c", f"user.email={email}", "commit", "--allow-empty", "-qm", "test commit")
    return git(repo, "rev-parse", "HEAD")


def test_hook_excludes_live_remote_history_and_blocks_new_mismatch(tmp_path):
    repo = tmp_path / "local"
    bare = tmp_path / "destination.git"
    repo.mkdir()
    bare.mkdir()
    git(repo, "init", "-q")
    git(bare, "init", "-q", "--bare")
    git(repo, "config", "user.name", "Hook test")
    git(repo, "config", f"url.{bare}.insteadOf", URL)
    base = commit(repo, EMAIL)
    git(repo, "push", "-q", str(bare), f"{base}:refs/heads/topic")
    collaborator = commit(repo, "collaborator@example.invalid")
    git(repo, "push", "-q", str(bare), f"{collaborator}:refs/heads/main")
    good = commit(repo, EMAIL)
    bad = commit(repo, "private@example.invalid")
    git(repo, "update-ref", "refs/remotes/origin/stale", bad)

    hook = tmp_path / "pre-push"
    shutil.copy2(HOOK, hook)
    hook.with_name("expected-email").write_text(EMAIL + "\n")

    def check(local, old, status, target=URL):
        result = subprocess.run(
            [str(hook), "origin", target], cwd=repo, text=True, capture_output=True,
            input=f"refs/heads/topic {local} refs/heads/topic {old}\n",
        )
        assert result.returncode == status, result.stderr
        assert "@example.invalid" not in result.stderr
        return result.stderr

    check(good, base, 0)
    check(good, ZERO, 0)
    assert bad[:12] in check(bad, base, 1)
    check(bad, ZERO, 1)
    check(bad, base, 0, "https://github.com/other/hook-test.git")
    check(ZERO, base, 0)
    git(repo, "-c", f"user.email={EMAIL}", "tag", "-am", "published", "published", bad)
    git(repo, "push", "-q", str(bare), "refs/tags/published")
    check(bad, base, 0)
    git(repo, "config", "--unset", f"url.{bare}.insteadOf")
    git(repo, "config", f"url.{tmp_path / 'unreachable'}.insteadOf", URL)
    check(good, collaborator, 0)
    check(bad, collaborator, 1)


def test_bootstrap_installs_versioned_hook_and_preserves_identity(tmp_path):
    repo = tmp_path / "checkout"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Hook test")
    git(repo, "remote", "add", "origin", URL)
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    gh = fake_bin / "gh"
    gh.write_text(f"#!/bin/sh\nprintf '%s\\n' '{EMAIL}'\n")
    gh.chmod(0o755)
    env = dict(os.environ, HOME=str(tmp_path), PATH=f"{fake_bin}:{os.environ['PATH']}")

    def run(*args):
        subprocess.run([str(INSTALLER), *args, str(repo)], env=env, check=True)

    run("--bootstrap")
    shared = tmp_path / ".config/git/arthexis/pre-push"
    identity = shared.with_name("expected-email")
    assert shared.read_bytes() == HOOK.read_bytes()
    assert identity.read_text().strip() == EMAIL
    assert identity.stat().st_mode & 0o777 == 0o600
    assert (repo / ".git/hooks/pre-push").resolve() == shared
    git_config = ["git", "config", "--global", "user.email"]
    assert subprocess.check_output(git_config, env=env, text=True).strip() == EMAIL
    subprocess.run([*git_config, "kept@example.invalid"], env=env, check=True)
    gh.unlink()
    run("--bootstrap")
    assert subprocess.check_output(git_config, env=env, text=True).strip() == "kept@example.invalid"
    result = subprocess.run([str(INSTALLER), "--check", str(repo)], env=env,
                            text=True, capture_output=True)
    assert result.returncode == 1
    assert "author and committer email differs" in result.stderr
    assert "kept@example.invalid" not in result.stderr
    git(repo, "config", "user.email", EMAIL)
    run("--check")
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()
    git(unrelated, "init", "-q")
    git(unrelated, "remote", "add", "origin", "https://github.com/other/repo.git")
    commit(repo, EMAIL)
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-q", "--detach", str(linked))
    directory_audit = subprocess.check_output(
        [str(INSTALLER), "--check-directory", str(tmp_path)], env=env, text=True,
    )
    assert directory_audit.splitlines() == [f"{repo}: installed", f"{linked}: installed"]
    git(repo, "config", "extensions.worktreeConfig", "true")
    git(linked, "config", "--worktree", "user.email", "override@example.invalid")
    result = subprocess.run(
        [str(INSTALLER), "--check-directory", str(tmp_path)], env=env,
        text=True, capture_output=True,
    )
    assert result.returncode == 1
    assert result.stdout.splitlines() == [f"{repo}: installed"]
    assert f"{linked}: Git author and committer email differs" in result.stderr
    assert "override@example.invalid" not in result.stderr
    identity.unlink()
    for invalid in (None, "invalid@example.invalid"):
        if invalid:
            identity.write_text(invalid)
        result = subprocess.run(
            [str(INSTALLER), "--check", str(repo)], env=env,
            text=True, capture_output=True,
        )
        assert result.returncode == 1
        assert "identity is missing or invalid" in result.stderr
        assert "invalid@example.invalid" not in result.stderr
