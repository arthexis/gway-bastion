"""Non-secret provisioning metadata; not an authorization or delivery service."""
from dataclasses import dataclass
import re

IDENTIFIER = re.compile(r"[a-z][a-z0-9-]{0,63}", re.ASCII)


@dataclass(frozen=True)
class Destination:
    node: str
    service: str
    purpose: str
    provider: str


@dataclass(frozen=True)
class Plan:
    request_id: str
    destination: Destination
    operation: str
    state: str = "preview-only"


def preview(request, catalog):
    """Return metadata only, with no I/O or credential-store dependency."""
    fields = {"schema", "request_id", "node", "service", "purpose", "operation"}
    if type(request) is not dict or set(request) != fields:
        raise ValueError("Invalid request shape")
    if type(request["schema"]) is not int or request["schema"] != 1:
        raise ValueError("Unsupported schema")
    rid = request["request_id"]
    if type(rid) is not str or re.fullmatch(r"[a-f0-9]{32}", rid) is None:
        raise ValueError("Invalid request identity")
    for field in ("node", "service", "purpose"):
        value = request[field]
        if type(value) is not str or not IDENTIFIER.fullmatch(value):
            raise ValueError("Invalid destination metadata")
    if request["operation"] not in ("provision", "rotate", "revoke"):
        raise ValueError("Unsupported operation")
    key = (request["node"], request["service"], request["purpose"])
    destination = catalog.get(key)
    if (not isinstance(destination, Destination)
            or key != (destination.node, destination.service, destination.purpose)
            or destination.provider != "scoped-service-identity"):
        raise ValueError("Destination not admitted")
    return Plan(rid, destination, request["operation"])
