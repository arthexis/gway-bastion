#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v ansible-playbook >/dev/null || { echo "ansible-playbook is required" >&2; exit 1; }
command -v git >/dev/null || { echo "git is required" >&2; exit 1; }
sha="$(git rev-parse HEAD)"
[[ "$sha" =~ ^[a-f0-9]{40}$ ]] || { echo "invalid revision" >&2; exit 1; }
# Stage immutable source snapshots only. Never install over active Bastion helpers,
# touch SSH/USB secrets, alter sudoers/udev, or restart services.
requested_root="${BASTION_INSTALL_ROOT:-/opt/gway-bastion}"
case "$requested_root" in
  /*) ;;
  *) echo "BASTION_INSTALL_ROOT must be absolute" >&2; exit 1 ;;
esac
root="$(realpath -m -- "$requested_root")"
[[ "$root" != "/" && "$root" != "/home" && "$root" != "/etc" && "$root" != "/usr" ]] || { echo "unsafe installation root" >&2; exit 1; }
args=()
if [[ "$requested_root" == "/opt/gway-bastion" ]]; then
  [[ "$root" == "$requested_root" ]] || { echo "unsafe installation root" >&2; exit 1; }
  args+=(--become)
fi
extra_vars="$(python3 -c 'import json,sys; print(json.dumps(dict(bastion_install_root=sys.argv[1], bastion_revision=sys.argv[2])))' "$root" "$sha")"
source_dir="$(mktemp -d)"
trap 'find "$source_dir" -depth -delete' EXIT
git archive "$sha" | tar -x -C "$source_dir"
ansible-playbook -i localhost, -c local "${args[@]}" "$source_dir/ansible/install.yml" \
  -e "$extra_vars"
echo "Bastion staged at $root/releases/$sha (NOT activated)"
