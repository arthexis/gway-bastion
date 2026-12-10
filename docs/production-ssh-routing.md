# Production SSH routing

Start host-level work from the operator workstation using direct OpenSSH and
the existing SSH configuration.

| Target | Direct SSH |
| --- | --- |
| Watchtower at `gelectriic.com` | `ssh gelectriic.com` |
| Customer charger server at `customer.gelectriic.com` | `ssh customer.gelectriic.com` |

If the workstation defines the `ocpp-abb-1` alias, verify that it resolves to
`customer.gelectriic.com` with `ssh -G ocpp-abb-1` before using it. Verify the
remote host and the service in scope before making changes.

If SSH disconnects, wait briefly and retry. If direct access remains blocked,
report the failure and use an established, authorized SSH fallback. For the
customer charger server, the Bastion fallback is
`usb-ssh customer.gelectriic.com`.

Use Agent Ops or GWAY Remote when the task explicitly calls for that interface
or concerns how the interface itself works.

## Read-only smoke check

Run `bin/check-production-routes` from the operator workstation. It checks
both SSH destinations and the selected services, then verifies the public
Watchtower authentication response and customer Reports login redirect and
snapshot access control. It uses strict SSH host-key checking, discards HTTP
response bodies, and exits with a failure status if any check fails.
It retries an SSH connection failure once after a short delay. An inactive
service is reported immediately.
