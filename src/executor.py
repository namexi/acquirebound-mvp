from typing import Any, Protocol

from errors import BrokerError, ErrorCode
from ir import AcquisitionEffect


class Executor(Protocol):
    def execute(self, effect: AcquisitionEffect) -> dict[str, Any]: ...


class FakeDockerExecutor:
    """Deterministic in-memory stand-in for the Docker execution boundary."""

    def __init__(self) -> None:
        self.files: dict[str, str] = {}
        self.calls: list[str] = []

    def execute(self, effect: AcquisitionEffect) -> dict[str, Any]:
        self.calls.append(effect.request_id)
        if effect.operation == "execute":
            return {"exit_code": 0, "stdout": " ".join(effect.argv)}
        if effect.operation == "read":
            if effect.path not in self.files:
                raise BrokerError(ErrorCode.EXECUTION_FAILED, "file does not exist")
            return {"content": self.files[effect.path]}
        assert effect.path is not None and effect.content is not None
        self.files[effect.path] = effect.content
        return {"written": effect.path}


class RealDockerExecutor:
    """Execute an argv tuple in an already-running Docker container."""

    def __init__(self, container_id: str) -> None:
        try:
            import docker
        except ImportError as exc:
            raise RuntimeError("install acquirebound-mvp[docker] to use RealDockerExecutor") from exc
        self._container = docker.from_env().containers.get(container_id)

    def execute(self, effect: AcquisitionEffect) -> dict[str, Any]:
        if effect.operation != "execute":
            raise BrokerError(ErrorCode.EXECUTION_FAILED, "real executor currently supports execute only")
        result = self._container.exec_run(list(effect.argv), demux=True)
        stdout, stderr = result.output or (b"", b"")
        return {
            "exit_code": result.exit_code,
            "stdout": stdout.decode("utf-8", errors="replace"),
            "stderr": stderr.decode("utf-8", errors="replace"),
        }
