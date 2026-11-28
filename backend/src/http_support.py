import logging
from uuid import uuid4

from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError


logger = logging.getLogger(__name__)
MAX_REQUEST_BYTES = 512 * 1024


async def request_metadata(request, call_next):
    request_id = str(uuid4())
    length = request.headers.get("content-length")
    if length is not None and (not length.isdecimal() or len(length) > 9):
        reply = JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)
    elif length and int(length) > MAX_REQUEST_BYTES:
        reply = JSONResponse({"detail": "Request exceeds 512 KiB"}, status_code=413)
    else:
        reply = await call_next(request)
    reply.headers["X-Request-ID"] = request_id
    reply.headers["Cache-Control"] = "no-store"
    return reply


async def database_error(request, error: SQLAlchemyError):
    logger.error("Database error on %s", request.url.path, exc_info=error)
    return JSONResponse({"detail": "Database operation unavailable"}, status_code=503)
