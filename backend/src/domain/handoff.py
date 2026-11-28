def coverage(posts: list[str], minimum: int) -> dict:
    return {
        "active_posts": posts,
        "active_observers": len(posts),
        "minimum_observers": minimum,
        "shortfall": max(minimum - len(posts), 0),
        "meets_floor": len(posts) >= minimum,
    }


def decision(repeatable: dict, serial: dict) -> str:
    if not repeatable["coverage_before_retry"]["meets_floor"] and serial["final_coverage"]["meets_floor"]:
        return "send_repeatable_read_shortfall_to_dispatch"
    if any(outcome["decision"] == "insufficient_coverage" for outcome in serial["retry_decisions"]):
        return "reject_withdrawal_after_refresh"
    return "coverage_preserved"
