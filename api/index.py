from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI(title="WarehouseIQ Standalone Demo")

@app.get("/health")
def health():
    return {"status": "HEALTHY", "mode": "DEMO"}

@app.get("/")
def root():
    return RedirectResponse(url="/dashboard.html")
