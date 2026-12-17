from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.core.config import settings
from app.database.connection import engine
from app.ml.model_loader import load_model
from app.routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = load_model(settings.model_path)
    yield
    app.state.model = None

app = FastAPI(title="CrediScore API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()], allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])
app.include_router(router)

@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "unavailable"
    return {"status": "ok" if database == "ok" else "degraded", "database": database}

@app.get("/api/v1/health")
def api_health():
    return health()

@app.get("/api/v1/health/model")
def model_health():
    ready = getattr(app.state, "model", None) is not None
    return {"available": ready, "reason": None if ready else "Model artifact is missing or failed startup validation; inspect API logs."}
