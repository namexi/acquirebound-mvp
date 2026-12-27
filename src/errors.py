from enum import StrEnum


class ErrorCode(StrEnum):
    INVALID_EFFECT = "AB-001"
    POLICY_DENIED = "AB-002"
    EXECUTION_FAILED = "AB-003"
    LEDGER_FAILURE = "AB-004"


class BrokerError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")
