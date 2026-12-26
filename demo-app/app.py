from fastapi import FastAPI, HTTPException, status

app = FastAPI(title="AegisOps Sample Target Service", version="1.0.0")

state = {
    "healthy": True,
    "reason": "nominal",
}


@app.get("/health")
def health():
    if not state["healthy"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service degraded: {state['reason']}",
        )
    return {"status": "healthy", "service": "sample-payment-api"}


@app.post("/simulate/crash")
def simulate_crash(reason: str = "database_connection_pool_exhausted"):
    """Inject a controlled failure so AegisOps AI can detect, diagnose, and recover."""
    state["healthy"] = False
    state["reason"] = reason
    return {"status": "crashed", "reason": reason}


@app.post("/simulate/recover")
def simulate_recover():
    """Restore healthy state."""
    state["healthy"] = True
    state["reason"] = "nominal"
    return {"status": "recovered"}
