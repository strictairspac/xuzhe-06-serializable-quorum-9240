from sqlalchemy import Engine

from src.domain.handoff import coverage, decision
from src.domain.inputs import Payload
from src.domain.isolation import REPEATABLE_READ, SERIALIZABLE, overlap, retry
from src.domain.sandbox import active_posts, sandbox


def _exercise(db: Engine, payload: Payload, isolation: str) -> dict:
    minimum = payload.minimum_observers
    with sandbox(db, payload.roster) as table:
        first_attempts = overlap(db, table, isolation, payload.withdrawal_posts, minimum)
        before_retry = coverage(active_posts(db, table), minimum)
        retries = [
            retry(db, table, attempt["post"], minimum)
            for attempt in first_attempts
            if attempt["decision"] == "serialization_failure"
        ]
        final = coverage(active_posts(db, table), minimum)
    return {
        "first_attempts": first_attempts,
        "coverage_before_retry": before_retry,
        "retry_decisions": retries,
        "final_coverage": final,
    }


def compute(payload: Payload, db: Engine) -> dict:
    repeatable = _exercise(db, payload, REPEATABLE_READ)
    serial = _exercise(db, payload, SERIALIZABLE)
    return {
        "relay": payload.relay,
        "repeatable_read": repeatable,
        "serializable": serial,
        "dispatch_decision": decision(repeatable, serial),
    }
