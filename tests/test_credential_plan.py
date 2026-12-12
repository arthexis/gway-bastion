from dataclasses import asdict

import pytest

from credential_plan import Destination, preview


@pytest.fixture
def request_metadata():
    return {
        "schema": 1, "request_id": "a" * 32, "node": "fixture-node",
        "service": "fixture-service", "purpose": "outbound-mail",
        "operation": "provision",
    }


@pytest.fixture
def catalog():
    dest = Destination("fixture-node", "fixture-service", "outbound-mail",
                       "scoped-service-identity")
    return {(dest.node, dest.service, dest.purpose): dest}


def test_exact_preview(request_metadata, catalog):
    result = preview(request_metadata, catalog)
    assert result.state == "preview-only"
    assert set(asdict(result)) == {"request_id", "destination", "operation", "state"}
    assert result.destination.provider == "scoped-service-identity"


@pytest.mark.parametrize("changes", [
    {"node": "unknown"}, {"service": "other"}, {"purpose": "other"},
    {"node": "user@host"}, {"service": "../etc"}, {"schema": True},
    {"schema": 2}, {"request_id": "bad"}, {"operation": "export"},
    {"destination_path": "/tmp/example"}, {"secret": "synthetic"},
    {"approval": True}, {"command": "fixture"},
])
def test_rejects_unregistered_or_extra_metadata(request_metadata, catalog, changes):
    with pytest.raises(ValueError):
        preview({**request_metadata, **changes}, catalog)


def test_no_provider_fallback(request_metadata, catalog):
    dest = Destination("fixture-node", "fixture-service", "outbound-mail", "unknown")
    with pytest.raises(ValueError):
        preview(request_metadata, {next(iter(catalog)): dest})


def test_lifecycle_preview_only(request_metadata, catalog):
    for op in ("rotate", "revoke"):
        result = preview({**request_metadata, "operation": op}, catalog)
        assert result.operation == op and result.state == "preview-only"
