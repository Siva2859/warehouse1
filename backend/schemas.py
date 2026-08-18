from datetime import datetime
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field, EmailStr, field_validator

# --- User & Auth Schemas ---
class UserLogin(BaseModel):
    username_or_email: str
    password: str

class UserResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None
    notification_critical_stockout: bool = True
    notification_orders_at_risk: bool = True
    notification_exception_alerts: bool = True
    notification_daily_summary: bool = False

    class Config:
        from_attributes = True

class UserProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    notification_critical_stockout: Optional[bool] = None
    notification_orders_at_risk: Optional[bool] = None
    notification_exception_alerts: Optional[bool] = None
    notification_daily_summary: Optional[bool] = None

class UserPasswordChange(BaseModel):
    current_password: str
    new_password: str

class UserCreateAdmin(BaseModel):
    first_name: str
    last_name: str
    username: str
    email: str
    password: str
    role: str = "OPERATOR" # ADMIN, MANAGER, OPERATOR, VIEWER

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Activity Log Schemas ---
class ActivityLogResponse(BaseModel):
    id: int
    action_type: str
    description: str
    order_id: Optional[int] = None
    inventory_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Inventory Transaction Schemas ---
class InventoryTransactionResponse(BaseModel):
    id: int
    inventory_id: int
    sku: str
    transaction_type: str
    quantity_change: int
    stock_before: int
    stock_after: int
    order_id: Optional[int] = None
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    created_at: datetime
    reason: Optional[str] = None

    class Config:
        from_attributes = True


# --- Inventory Schemas ---
class InventoryBase(BaseModel):
    sku: str
    product_name: str
    category: str
    location: str
    stock: int = 0
    reserved: int = 0
    reorder_level: int = 10
    reorder_quantity: int = 20
    price: float = 0.0

class InventoryCreate(InventoryBase):
    pass

class InventoryUpdate(BaseModel):
    product_name: Optional[str] = None
    category: Optional[str] = None
    location: Optional[str] = None
    stock: Optional[int] = None
    reorder_level: Optional[int] = None
    reorder_quantity: Optional[int] = None
    price: Optional[float] = None

class InventoryReplenish(BaseModel):
    quantity: int = Field(gt=0, description="Quantity of units to add to stock")
    note: Optional[str] = None

class InventoryResponse(InventoryBase):
    id: int
    available_stock: int
    status: str
    updated_at: datetime

    class Config:
        from_attributes = True

class ReorderRecommendation(BaseModel):
    inventory_id: int
    sku: str
    product_name: str
    category: str
    location: str
    current_stock: int
    reserved: int
    available_stock: int
    reorder_level: int
    recommended_reorder_qty: int
    urgency: str # CRITICAL, WARNING
    recommendation_text: str


# --- Order Item Schemas ---
class OrderItemBase(BaseModel):
    inventory_id: int
    quantity: int = Field(gt=0, description="Quantity must be greater than 0")

class OrderItemCreate(OrderItemBase):
    pass

class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    inventory_id: int
    quantity: int
    allocated_quantity: int
    sku: Optional[str] = None
    product_name: Optional[str] = None
    location: Optional[str] = None
    price: Optional[float] = None
    available_stock: Optional[int] = None

    class Config:
        from_attributes = True


# --- Order Schemas ---
class OrderBase(BaseModel):
    order_number: str
    customer_name: str
    priority: str = "NORMAL" # URGENT, HIGH, NORMAL, LOW
    due_date: datetime
    notes: Optional[str] = None

class OrderCreate(OrderBase):
    items: List[OrderItemCreate]

    @field_validator('items')
    def validate_items_not_empty(cls, v):
        if not v or len(v) == 0:
            raise ValueError("Order must contain at least one item")
        return v

class OrderUpdate(BaseModel):
    priority: Optional[str] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None


# --- Decision Intelligence & Scoring Schemas ---
class ScoreFactor(BaseModel):
    factor: str
    points: int
    detail: str

class DetailedDecisionScore(BaseModel):
    total_score: int
    priority_level: str
    due_urgency_label: str
    inventory_status_label: str
    exception_risk_label: str
    factors: List[ScoreFactor] = []
    summary: str

class NextBestAction(BaseModel):
    action_key: str
    title: str
    action_label: str
    action_type: str # ALLOCATE, ADVANCE, REPLENISH, RESOLVE, DISPATCH, NONE
    urgency: str # CRITICAL, HIGH, NORMAL, LOW
    why_explanation: str
    recommended_step: str
    expected_impact: str
    is_executable: bool = True
    endpoint: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None

class DecisionImpact(BaseModel):
    before_state: Dict[str, Any]
    action_taken: str
    after_state: Dict[str, Any]
    impact_summary: str
    risk_reduction: str

class PickingRouteDetail(BaseModel):
    locations: List[str]
    zones_count: int
    recommended_sequence: List[str]
    unoptimized_distance_meters: float
    optimized_distance_meters: float
    distance_saved_meters: float
    distance_saved_pct: float
    estimated_pick_time_minutes: float
    route_preview: str
    explanation: str

class HealthScoreComponent(BaseModel):
    score: int
    weight: int
    detail: str

class WarehouseHealthScore(BaseModel):
    overall_score: int
    status: str # EXCELLENT, HEALTHY, WARNING, CRITICAL, NO DATA
    status_color: str
    components: Dict[str, HealthScoreComponent]
    primary_recommendation: str
    last_calculated: Optional[str] = None


# --- Copilot & Warehouse Layout Schemas ---
class CopilotQueryRequest(BaseModel):
    query: str
    context_order_id: Optional[int] = None

class CopilotQueryResponse(BaseModel):
    query: str
    answer: str
    intent: str
    data_used: Optional[str] = None
    recommended_action: Optional[str] = None
    expected_impact: Optional[str] = None
    key_metrics: Optional[Dict[str, Any]] = None
    suggested_actions: List[str] = []
    data_source: str = "WarehouseIQ Decision Engine"

class WarehouseBinInfo(BaseModel):
    bin_location: str
    zone: str
    sku: Optional[str] = None
    product_name: Optional[str] = None
    stock: int = 0
    reserved: int = 0
    available_stock: int = 0
    reorder_level: int = 0
    status: str = "EMPTY" # HEALTHY, LOW_STOCK, OUT_OF_STOCK, EMPTY

class WarehouseZoneLayout(BaseModel):
    zone: str
    title: str
    total_bins: int
    bins: List[WarehouseBinInfo]


# --- Order Response Enhancements ---
class OrderResponse(OrderBase):
    id: int
    status: str
    total_amount: float
    priority_score: int
    priority_reason: str
    created_at: datetime
    updated_at: datetime
    item_count: Optional[int] = 0
    allocated_item_count: Optional[int] = 0
    is_fully_allocated: Optional[bool] = False

    class Config:
        from_attributes = True

class OrderDetailResponse(OrderResponse):
    items: List[OrderItemResponse] = []
    exceptions: List[Any] = []
    smart_recommendation: Optional[str] = None
    smart_decision: Optional[str] = None
    decision_score_details: Optional[DetailedDecisionScore] = None
    next_best_action: Optional[NextBestAction] = None
    decision_impact: Optional[DecisionImpact] = None
    activity_timeline: List[ActivityLogResponse] = []
    picking_route: Optional[PickingRouteDetail] = None

class AllocationResult(BaseModel):
    order_id: int
    order_number: str
    status: str
    decision: str
    total_required: int
    total_allocated: int
    total_shortage: int
    is_fully_allocated: bool
    recommendation: str
    reason: str
    items: List[Dict[str, Any]]
    decision_impact: Optional[DecisionImpact] = None
    next_best_action: Optional[NextBestAction] = None


# --- Exception Schemas ---
class WarehouseExceptionBase(BaseModel):
    order_id: Optional[int] = None
    inventory_id: Optional[int] = None
    type: str # DAMAGED_ITEM, MISSING_ITEM, SHORTAGE, LOCATION_MISMATCH, QUALITY_FAILURE
    description: str
    severity: str = "MEDIUM" # CRITICAL, HIGH, MEDIUM, LOW
    recommended_action: str

class WarehouseExceptionCreate(BaseModel):
    order_id: Optional[int] = None
    inventory_id: Optional[int] = None
    type: str
    description: str
    severity: Optional[str] = "MEDIUM"

class WarehouseExceptionResolve(BaseModel):
    resolution_type: str = "APPLY_RECOMMENDED" # APPLY_RECOMMENDED, REALLOCATE, CANCEL_ITEM, MANUAL_OVERRIDE
    resolution_notes: str

class WarehouseExceptionResponse(WarehouseExceptionBase):
    id: int
    status: str
    resolution_notes: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None
    order_number: Optional[str] = None
    sku: Optional[str] = None
    product_name: Optional[str] = None

    class Config:
        from_attributes = True


# --- Smart Action Center & Dashboard Schemas ---
class SmartActionItem(BaseModel):
    id: str
    category: str # ALLOCATION, REORDER, BOTTLENECK, EXCEPTION, PICKING, DISPATCH
    severity: str # CRITICAL, WARNING, INFO
    title: str
    description: str
    reason: str
    action_label: str
    action_type: str # ALLOCATE, REORDER, ADVANCE, RESOLVE, VIEW_ORDER, VIEW_OPERATIONS
    target_id: Optional[int] = None
    target_sku: Optional[str] = None
    situation: Optional[str] = None
    analysis: Optional[str] = None
    decision: Optional[str] = None
    impact: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None

class DashboardStats(BaseModel):
    total_orders: int
    pending_orders: int
    orders_at_risk: int
    orders_ready_dispatch: int
    low_stock_count: int
    out_of_stock_count: int
    healthy_stock_count: int
    open_exceptions_count: int
    fulfillment_rate: float
    current_bottleneck_stage: str
    bottleneck_severity: str
    bottleneck_recommendation: str
    health_score: Optional[WarehouseHealthScore] = None
    is_demo_active: bool = False

class BottleneckReport(BaseModel):
    current_bottleneck: str
    severity: str # CRITICAL, WARNING, HEALTHY
    stage_counts: Dict[str, int]
    backlog_percentages: Dict[str, float]
    recommendation: str
    reason: str
    affected_orders: List[Dict[str, Any]] = []

class PickingQueueItem(BaseModel):
    order_id: int
    order_number: str
    priority: str
    priority_score: int
    due_date: datetime
    item_count: int
    locations: List[str]
    suggested_sequence: int
    route_preview: str
    zones_count: int = 1
    unoptimized_distance_meters: float = 40.0
    optimized_distance_meters: float = 26.0
    distance_saved_meters: float = 14.0
    estimated_pick_time_minutes: float = 3.0

class KanbanCard(BaseModel):
    id: int
    order_number: str
    customer_name: str
    priority: str
    priority_score: int
    status: str
    due_date: datetime
    total_amount: float
    total_items: int
    allocated_items: int
    locations: List[str]
    has_exception: bool = False
    exception_summary: Optional[str] = None
    next_action_label: Optional[str] = None

class KanbanColumn(BaseModel):
    stage: str
    title: str
    count: int
    cards: List[KanbanCard]
