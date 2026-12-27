import pytest
from hypothesis import given, strategies as st
from pydantic import ValidationError

from broker import AcquisitionBroker
from db import Database
from errors import BrokerError, ErrorCode
from executor import FakeDockerExecutor
from ir import AcquisitionEffect
from ledger import Ledger, canonical_digest
from policy import SafeRho


@given(st.text(min_size=1), st.lists(st.text(min_size=1), min_size=1, max_size=8))
def test_canonical_digest_is_stable(request_id, argv):
    effect = AcquisitionEffect(
        request_id=request_id,
        source_domain="mcp",
        target_domain="docker",
        relation="acquire",
        operation="execute",
        argv=tuple(argv),
    )
    assert canonical_digest(effect) == canonical_digest(effect.model_dump(mode="json"))


def test_closed_ir_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        AcquisitionEffect(
            request_id="r1", source_domain="mcp", target_domain="docker",
            relation="acquire", operation="execute", argv=("echo",), extra="nope",
        )


def test_denied_effect_is_ledgered_and_never_executed(tmp_path):
    executor = FakeDockerExecutor()
    ledger = Ledger(Database(tmp_path / "ledger.db"))
    broker = AcquisitionBroker(SafeRho(frozenset(), {"mcp": "docker"}), ledger, executor)
    effect = AcquisitionEffect(
        request_id="denied", source_domain="mcp", target_domain="docker",
        relation="acquire", operation="execute", argv=("echo",),
    )
    with pytest.raises(BrokerError) as error:
        broker.acquire(effect)
    assert error.value.code == ErrorCode.POLICY_DENIED
    assert not executor.calls
