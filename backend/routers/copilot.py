from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import CopilotQueryRequest, CopilotQueryResponse
from ..decision_engine import answer_copilot_query

router = APIRouter(prefix="/api/copilot", tags=["Copilot"])

@router.post("/query", response_model=CopilotQueryResponse)
def query_warehouse_copilot(payload: CopilotQueryRequest, db: Session = Depends(get_db)):
    """
    Explainable Warehouse Copilot endpoint:
    Answers operational queries deterministically using the WarehouseIQ Decision Engine.
    """
    res = answer_copilot_query(payload.query, db, context_order_id=payload.context_order_id)
    return CopilotQueryResponse(**res)
