# GWAY Bastion Security

Physical bastion-key verification and SSH/USB helper scripts for GWAY boxes.

This repository packages the guard surface that should remain outside the
Arthexis application repository: verified USB-key presence checks, SSH agent
refresh units, and redacted udev/systemd templates. GitHub rulesets, rather
than this Pi, enforce repository publication policy.

## Contents

- `scripts/gway/bastion-*`: verifier, require wrapper, remote auth, token repo,
  and USB refresh helpers.
- `bin/`: installed command snapshots used on this host.
- `config/systemd/gway/bastion/`: SSH agent and USB refresh units.
- `config/pam.d/`: opt-in SSH PAM integration templates; they are staged but
  never installed or activated by `deploy.sh`.
- `config/udev/rules.d/`: redacted bastion USB refresh rule.
- `docs/`: operations notes and man pages.
  See [production SSH routing](docs/production-ssh-routing.md) for Watchtower
  and the customer charger server.
- `tests/`: syntax and redaction checks.

The dead-man/recording-retention feature was a candidate for this split, but no
current source or installed unit was present on this host during the split. Keep
that as a later import only if the source is found and can be redacted.

## Local Git identity hook

On an operator workstation, run `bin/install-arthexis-git-hook --bootstrap`
from this checkout to install the versioned hook and enable it here. On first
setup, the installer uses the authenticated `gh` account to derive its GitHub
noreply address. An existing configured identity is reused. Bootstrap sets
Git's global email if it is unset and preserves an existing global email.
The shared hook lives at `~/.config/git/arthexis/pre-push`.

Use the installer for new Arthexis checkouts or to check existing ones.

```bash
bin/install-arthexis-git-hook --clone https://github.com/arthexis/gway-bastion.git /path/to/checkout
bin/install-arthexis-git-hook /path/to/existing-checkout
bin/install-arthexis-git-hook --check /path/to/checkout
bin/install-arthexis-git-hook --check-directory /path/to/Repos
```

The installer uses Git's configured hook location and preserves an existing
pre-push hook. Running the installer again checks the existing link. The
`--check` audit also verifies Git's effective author and committer emails.
The directory audit checks direct child Arthexis checkouts and linked
worktrees, ignoring repositories with no Arthexis push remote.

## Validation

CI runs Bash syntax and warning-level ShellCheck checks on the staged shell
scripts and deployment entry point. Run the repository tests locally with:

```bash
PYTHONPATH=. python3 -m pytest tests
```

Do not commit `unlock.pass`, encrypted or plaintext private keys, GitHub tokens,
USB mount payloads, or machine-specific serial selectors.
