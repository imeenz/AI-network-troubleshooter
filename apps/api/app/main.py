from fastapi import FastAPI
from sqlalchemy import text

from app.db.session import AsyncSessionLocal
from app.routes.diagnostics import router as diagnostics_router
from app.routes.investigations import router as investigations_router
from app.routes.remediation import router as remediation_router


app = FastAPI(
    title="AI Network Troubleshooter",
    description="AI-powered network investigation and remediation platform",
    version="0.1.0",
)

app.include_router(diagnostics_router)
app.include_router(investigations_router)
app.include_router(remediation_router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "ai-network-troubleshooter-api",
    }


@app.get("/health/db")
async def database_health_check():
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT 1"))
        value = result.scalar_one()

    return {
        "status": "healthy",
        "database": "postgresql",
        "test": value,
    }
