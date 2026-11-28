import logging
import signal
import threading
import time

from src.database import cache, engine, worker_key
from src.domain.sandbox import sweep_leftovers
from src.services.execution import execute_next


logger = logging.getLogger(__name__)

SWEEP_INTERVAL_S = 5.0


def main():
    stopping = threading.Event()

    def stop(_signal, _frame):
        stopping.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    def heartbeat():
        while not stopping.is_set():
            try:
                cache.set(worker_key, "online", ex=12)
            except Exception:
                logger.exception("Heartbeat unavailable")
            stopping.wait(2)

    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()
    # Sweep once at startup (covers tables orphaned by a previous crash) and
    # then between executions, never while this worker is mid-run itself.
    last_sweep = time.monotonic() - SWEEP_INTERVAL_S
    try:
        while not stopping.is_set():
            if time.monotonic() - last_sweep >= SWEEP_INTERVAL_S:
                last_sweep = time.monotonic()
                try:
                    dropped = sweep_leftovers(engine)
                    if dropped:
                        logger.info("Dropped %d leftover experiment table(s)", len(dropped))
                except Exception:
                    logger.exception("Experiment table sweep failed")
            try:
                active = execute_next()
            except Exception:
                logger.exception("Retrying execution loop after service error")
                active = False
            if not active:
                stopping.wait(0.35)
    finally:
        thread.join(timeout=3)
        try:
            cache.delete(worker_key)
        except Exception:
            logger.exception("Heartbeat will expire automatically")


if __name__ == "__main__":
    main()
