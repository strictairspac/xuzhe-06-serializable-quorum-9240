from fastapi import APIRouter, Depends, HTTPException, Query

from src.database import cache, dependencies_ready, worker_key
from src.repositories.audit import list_audits
from src.security.access import is_admin
from src.services.profile import describe


router = APIRouter(tags=["service"])


@router.get("/health")
def health():
    try:
        dependencies_ready()
        worker_online = bool(cache.get(worker_key))
    except Exception as error:
        raise HTTPException(503, "A service dependency is unavailable") from error
    return {"status": "ready", "worker_online": worker_online}


@router.get("/api/profile")
def profile():
    return describe()


@router.get("/api/audit", dependencies=[Depends(is_admin)])
def audit(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return {"items": list_audits(limit, offset), "limit": limit, "offset": offset}
