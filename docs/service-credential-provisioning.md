# Controlled service credential provisioning

Status: phase 1, non-secret planning only. A plan is not an authorization,
delivery receipt, or permission to read a credential store.

## Boundary

GWay Bastion owns the operator trust boundary; GWay Remote may in future
expose approved, metadata-only operations. The destination service owns
its credential consumption. Prefer provider-issued service-specific
identities with narrow scope and revocation, using a supported secret
manager and independently authenticated destination. Do not expose the
bastion's unlock material, private keys, GitHub credentials or reusable
operator passwords to a generic distribution interface.

A request identifies a registered node, registered service and purpose,
an exact request ID, schema version and operation (provision, rotate or
revoke). Unknown combinations and unknown fields are rejected. The first
implementation is an offline pure function with synthetic catalog tests;
there is no production catalog, command execution, credential loading,
or transport. It cannot be used to move credentials.

## Subsequent design gates

- Independent owner authorization of an exact destination/service/purpose.
- Destination identity and provider scope validated before provisioning;
  no caller-selected hostname, filesystem path or shell command.
- Separate trusted provider data plane, with no secret material passing
  through the request, response, MCP tool, GitHub or audit logs.
- Explicit lifecycle, revocation and rotation; durable outcome evidence
  with no secret-derived digest; no automatic replay of uncertain writes.
- Verify transport, installation and service readiness in disposable
  fixtures before any independently approved production rollout.

The initial consumer under consideration is Arthexis outbound SMTP on
ocpp-abb-1. This phase does not change its configuration, authorize a
credential transfer or resolve Arthexis #729's live mail blocker.
