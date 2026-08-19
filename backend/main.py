import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, FileResponse

try:
    from .database import engine, Base, SessionLocal
    from .auth import seed_default_admin
    from .routers import (
        auth,
        dashboard,
        inventory,
        orders,
        operations,
        exceptions,
        analytics,
        system,
        simulation,
        copilot
    )
except (ImportError, ValueError):
    from backend.database import engine, Base, SessionLocal
    from backend.auth import seed_default_admin
    from backend.routers import (
        auth,
        dashboard,
        inventory,
        orders,
        operations,
        exceptions,
        analytics,
        system,
        simulation,
        copilot
    )

app = FastAPI(
    title="WarehouseIQ — Smart Warehouse Operations & Order Fulfillment System",
    description="Intelligent operations dashboard with deterministic decision engine for smart stock allocation, picking optimization, and bottleneck resolution.",
    version="1.0.0"
)

@app.on_event("startup")
def on_startup():
    """Ensure database tables and admin user are initialized on app startup."""
    try:
        Base.metadata.create_all(bind=engine)
        seed_default_admin()

        # If running on Vercel and DB is freshly initialized with 0 orders, auto-seed demo data
        if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"):
            try:
                try:
                    from .models import Order
                    from .seed_data import seed_database
                except (ImportError, ValueError):
                    from backend.models import Order
                    from backend.seed_data import seed_database

                db = SessionLocal()
                try:
                    if db.query(Order).count() == 0:
                        seed_database(db)
                except Exception as e:
                    print(f"[WarehouseIQ] Vercel auto-seed note: {e}")
                finally:
                    db.close()
            except Exception as e:
                print(f"[WarehouseIQ] Vercel startup seed note: {e}")

    except Exception as e:
        print(f"[WarehouseIQ] Startup initialization note: {e}")

# Environment-based CORS Configuration
cors_origins_env = os.environ.get("CORS_ORIGINS")
if cors_origins_env:
    allowed_origins = [o.strip() for o in cors_origins_env.split(",") if o.strip()]
else:
    allowed_origins = [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://localhost:3000"
    ]

allow_credentials = False if allowed_origins == ["*"] else True

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Production Standard Health Check Endpoint (Public)
@app.get("/health")
def health():
    return {
        "status": "ok"
    }

# Include API Routers
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(inventory.router)
app.include_router(orders.router)
app.include_router(operations.router)
app.include_router(exceptions.router)
app.include_router(analytics.router)
app.include_router(system.router)
app.include_router(simulation.router)
app.include_router(copilot.router)

# Mount Frontend static files
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")

if os.path.exists(FRONTEND_DIR):
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")

    @app.get("/")
    def root_redirect():
        return RedirectResponse(url="/dashboard.html")

    @app.get("/{page_name}.html")
    def serve_html_page(page_name: str):
        page_path = os.path.join(FRONTEND_DIR, f"{page_name}.html")
        if os.path.exists(page_path):
            return FileResponse(page_path)
        return RedirectResponse(url="/dashboard.html")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")
    uvicorn.run("backend.main:app", host=host, port=port, reload=False)
