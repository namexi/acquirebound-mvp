import hashlib
import json
from typing import Any

from pydantic import BaseModel

from db import Database
from errors import BrokerError, ErrorCode
from ir import AcquisitionEffect


def canonical_json(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


class Ledger:
    def __init__(self, database: Database) -> None:
        self.database = database

    def record_request(self, effect: AcquisitionEffect) -> str:
        serialized = canonical_json(effect)
        digest = canonical_digest(effect)
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    "INSERT INTO requests(request_id, effect_json, digest) VALUES (?, ?, ?)",
                    (effect.request_id, serialized, digest),
                )
                connection.execute(
                    "INSERT INTO events(request_id, kind, payload_json) VALUES (?, ?, ?)",
                    (effect.request_id, "request", serialized),
                )
        except Exception as exc:
            raise BrokerError(ErrorCode.LEDGER_FAILURE, "could not record request") from exc
        return digest

    def record_decision(self, request_id: str, allowed: bool, reason: str) -> None:
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    "INSERT INTO decisions(request_id, allowed, reason) VALUES (?, ?, ?)",
                    (request_id, int(allowed), reason),
                )
                connection.execute(
                    "INSERT INTO events(request_id, kind, payload_json) VALUES (?, ?, ?)",
                    (request_id, "decision", canonical_json({"allowed": allowed, "reason": reason})),
                )
        except Exception as exc:
            raise BrokerError(ErrorCode.LEDGER_FAILURE, "could not record decision") from exc

    def record_execution(self, request_id: str, result: Any) -> None:
        serialized = canonical_json(result)
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    "INSERT INTO executions(request_id, result_json) VALUES (?, ?)",
                    (request_id, serialized),
                )
                connection.execute(
                    "INSERT INTO events(request_id, kind, payload_json) VALUES (?, ?, ?)",
                    (request_id, "execution", serialized),
                )
        except Exception as exc:
            raise BrokerError(ErrorCode.LEDGER_FAILURE, "could not record execution") from exc
