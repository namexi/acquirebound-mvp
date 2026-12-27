import hashlib
import json
from dataclasses import asdict, is_dataclass
from typing import Any

from pydantic import BaseModel

from db import Database
from errors import BrokerError, ErrorCode
from ir import AcquisitionEffect


def canonical_json(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    elif is_dataclass(value):
        value = asdict(value)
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

    def record_policy(self, policy_id: str, policy: Any) -> str:
        serialized = canonical_json(policy)
        digest = canonical_digest(policy)
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    "INSERT INTO policies(policy_id, digest, policy_json) VALUES (?, ?, ?)",
                    (policy_id, digest, serialized),
                )
        except Exception as exc:
            raise BrokerError(ErrorCode.LEDGER_FAILURE, "could not record policy") from exc
        return digest

    def record_artifact(self, artifact_id: str, request_id: str, metadata: Any) -> str:
        serialized = canonical_json(metadata)
        digest = canonical_digest(metadata)
        try:
            with self.database.transaction() as connection:
                connection.execute(
                    "INSERT INTO artifacts(artifact_id, request_id, digest, metadata_json) VALUES (?, ?, ?, ?)",
                    (artifact_id, request_id, digest, serialized),
                )
        except Exception as exc:
            raise BrokerError(ErrorCode.LEDGER_FAILURE, "could not record artifact") from exc
        return digest

    def get_request(self, request_id: str) -> dict[str, Any] | None:
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT request_id, effect_json, digest, created_at FROM requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_policy(self, policy_id: str) -> dict[str, Any] | None:
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT policy_id, digest, policy_json FROM policies WHERE policy_id = ?",
                (policy_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_artifacts(self, request_id: str) -> list[dict[str, Any]]:
        with self.database.transaction() as connection:
            rows = connection.execute(
                "SELECT artifact_id, request_id, digest, metadata_json FROM artifacts WHERE request_id = ? ORDER BY artifact_id",
                (request_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_events(self, request_id: str) -> list[dict[str, Any]]:
        with self.database.transaction() as connection:
            rows = connection.execute(
                "SELECT sequence, request_id, kind, payload_json, created_at FROM events WHERE request_id = ? ORDER BY sequence",
                (request_id,),
            ).fetchall()
        return [dict(row) for row in rows]
