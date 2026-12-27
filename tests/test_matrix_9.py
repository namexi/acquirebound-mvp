import pytest

from broker import AcquisitionBroker
from db import Database
from executor import FakeDockerExecutor
from ir import AcquisitionEffect
from ledger import Ledger
from policy import SafeRho


@pytest.mark.parametrize("source", ["mcp", "local", "remote"])
@pytest.mark.parametrize("operation", ["execute", "read", "write"])
def test_nine_effect_domain_combinations(tmp_path, source, operation):
    relation = (source, "acquire", "docker")
    policy = SafeRho(frozenset({relation}), {source: "docker"})
    executor = FakeDockerExecutor()
    broker = AcquisitionBroker(policy, Ledger(Database(tmp_path / "ledger.db")), executor)
    kwargs = {"argv": ("echo", "ok")} if operation == "execute" else {"path": "/sample.txt"}
    if operation == "write":
        kwargs["content"] = "sample"
    effect = AcquisitionEffect(
        request_id=f"{source}-{operation}",
        source_domain=source,
        target_domain="docker",
        relation="acquire",
        operation=operation,
        **kwargs,
    )
    if operation == "read":
        executor.files["/sample.txt"] = "sample"
    result = broker.acquire(effect)
    assert result
    assert executor.calls == [effect.request_id]
