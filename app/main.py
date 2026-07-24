"""Standalone integration harness; production apps may include only the router."""

from fastapi import FastAPI

from app.routers.health_screening import router as health_screening_router


app = FastAPI(
    title="Health Screening Record Classification Logic",
    version="1.0.0",
    description=(
        "Official-rule-based national health-screening classification. "
        "This service does not diagnose or prescribe."
    ),
)
app.include_router(health_screening_router)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {"status": "ok"}
