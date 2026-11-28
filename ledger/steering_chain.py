from dataclasses import dataclass
import hashlib
import json
from typing import Any


@dataclass(frozen=True)
class SteeringEntry:
    seq: int
    prev_hash: str
    event: str
    payload_json: str
    entry_hash: str


def chain_digest(seq: int, prev_hash: str, event: str, payload_json: str) -> str:
    raw = f"{seq}|{prev_hash}|{event}|{payload_json}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class SteeringAuditChain:
    def __init__(self) -> None:
        self._items: list[SteeringEntry] = []

    def append(self, event: str, payload: dict[str, Any]) -> SteeringEntry:
        seq = len(self._items) + 1
        prev_hash = self._items[-1].entry_hash if self._items else "0" * 64
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        entry_hash = chain_digest(seq, prev_hash, event, payload_json)
        rec = SteeringEntry(
            seq=seq,
            prev_hash=prev_hash,
            event=event,
            payload_json=payload_json,
            entry_hash=entry_hash,
        )
        self._items.append(rec)
        return rec

    def verify(self) -> tuple[bool, str]:
        prev = "0" * 64
        for idx, rec in enumerate(self._items, start=1):
            if rec.seq != idx:
                return False, f"sequence gap at {idx}"
            if rec.prev_hash != prev:
                return False, f"prev_hash broken at seq {rec.seq}"
            expected = chain_digest(rec.seq, rec.prev_hash, rec.event, rec.payload_json)
            if expected != rec.entry_hash:
                return False, f"hash mismatch at seq {rec.seq}"
            prev = rec.entry_hash
        return True, "ok"

    def items(self) -> list[SteeringEntry]:
        return list(self._items)
