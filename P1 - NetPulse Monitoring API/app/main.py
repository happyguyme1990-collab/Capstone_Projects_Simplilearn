from fastapi import FastAPI

from app.routes.devices import router

app = FastAPI(title="NetPulse Network Monitoring API", version="1.0.0")
app.include_router(router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
