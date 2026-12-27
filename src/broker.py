from typing import Any

from errors import BrokerError, ErrorCode
from executor import Executor
from ir import AcquisitionEffect
from ledger import Ledger
from policy import SafeRho


class AcquisitionBroker:
    def __init__(self, policy: SafeRho, ledger: Ledger, executor: Executor) -> None:
        self.policy = policy
        self.ledger = ledger
        self.executor = executor

    def acquire(self, effect: AcquisitionEffect) -> dict[str, Any]:
        self.ledger.record_request(effect)
        try:
            self.policy.authorize(effect)
        except BrokerError as exc:
            if exc.code != ErrorCode.POLICY_DENIED:
                raise
            self.ledger.record_decision(effect.request_id, False, str(exc))
            raise
        self.ledger.record_decision(effect.request_id, True, "authorized")
        try:
            result = self.executor.execute(effect)
        except BrokerError:
            raise
        except Exception as exc:
            raise BrokerError(ErrorCode.EXECUTION_FAILED, "executor failed") from exc
        self.ledger.record_execution(effect.request_id, result)
        return result
