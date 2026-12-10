import os
from pathlib import Path
import subprocess

CHECK = Path(__file__).resolve().parents[1] / "bin/check-production-routes"


def test_smoke_check_reports_failures_and_continues(tmp_path):
    ssh = tmp_path / "ssh"
    ssh.write_text("""#!/usr/bin/env bash
if [[ $1 == -G ]]; then
    if [[ $2 == ocpp-abb-1 ]]; then
        printf 'hostname %s\n' "${CUSTOMER_HOST:-customer.gelectriic.com}"
    else
        printf 'hostname gelectriic.com\n'
    fi
else
    printf '%s\n' "$*" >> "$SSH_CALLS"
    if [[ $* == *nginx.service && $(grep -c nginx.service "$SSH_CALLS") == 1 ]]; then
        case "${FIRST_WATCHTOWER_EXIT:-0}" in
            3|255) exit "$FIRST_WATCHTOWER_EXIT" ;;
        esac
    fi
    printf 'test-host\nactive\n'
fi
""")
    curl = tmp_path / "curl"
    curl.write_text("""#!/usr/bin/env bash
case "${!#}" in
    */api/v1/health) printf '401 ' ;;
    */api/snapshot) printf '403 ' ;;
    */login) printf '200 ' ;;
    */) printf '303 %s' "${LOGIN_REDIRECT:-https://customer.gelectriic.com/login}" ;;
    *) exit 2 ;;
esac
""")
    for command in (ssh, curl):
        command.chmod(0o755)
    calls = tmp_path / "ssh_calls"
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}", SSH_CALLS=str(calls))

    result = subprocess.run([str(CHECK)], env=env, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("  OK ") == 6
    assert "StrictHostKeyChecking=yes" in calls.read_text()

    for initial_status, expected_status, attempts in (("255", 0, 2), ("3", 1, 1)):
        calls.write_text("")
        result = subprocess.run(
            [str(CHECK)], env=dict(env, FIRST_WATCHTOWER_EXIT=initial_status),
            text=True, capture_output=True,
        )
        assert result.returncode == expected_status, result.stderr
        assert calls.read_text().count("nginx.service") == attempts
        assert ("retrying after connection failure" in result.stderr) == (attempts == 2)

    calls.write_text("")
    env.update(CUSTOMER_HOST="unexpected.invalid", LOGIN_REDIRECT="https://unexpected.invalid/login")
    result = subprocess.run([str(CHECK)], env=env, text=True, capture_output=True)
    assert result.returncode == 1
    assert "SSH ocpp-abb-1  FAIL (unexpected destination)" in result.stderr
    assert "ocpp-csms.service" not in calls.read_text()
    assert "HTTPS https://customer.gelectriic.com/  FAIL" in result.stderr
    assert "unexpected.invalid" not in result.stderr
    assert "HTTPS https://customer.gelectriic.com/api/snapshot  OK" in result.stdout
