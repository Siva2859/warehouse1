from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..seed_data import clear_database, seed_database
from ..models import User
from ..auth import require_roles

router = APIRouter(prefix="/api/system", tags=["System"])


@router.post("/reset-demo")
@router.post("/clear-workspace")
def reset_workspace_database(
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
):
    """
    Clears the workspace database to a clean initial state.
    Restricted strictly to ADMIN users. Unauthenticated requests return 401. Non-admin requests return 403.
    """
    clear_database(db)
    return {
        "success": True,
        "message": "WarehouseIQ workspace has been cleared to a clean initial state."
    }


@router.post("/seed-demo")
def seed_demo_database(
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
):
    """
    Helper to seed demo scenario data on demand.
    Restricted strictly to ADMIN users. Unauthenticated requests return 401. Non-admin requests return 403.
    """
    seed_database(db)
    return {
        "success": True,
        "message": "WarehouseIQ demo data seeded successfully."
    }


@router.get("/health")
def healthcheck():
    """
    Unauthenticated system health check for monitoring and load balancing.
    """
    return {
        "status": "ok"
    }
