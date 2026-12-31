import json
import time
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from fastapi.responses import JSONResponse
from backend import auth, analytics, investigations

app = FastAPI(title="YieldGuard", version="1.0", lifespan=auth.startup)
app.include_router(auth.router)
app.include_router(analytics.router)
app.include_router(investigations.router)


def error(request, status, message):
    return JSONResponse({"error": message, "request_id": request.state.rid}, status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return error(request, 422, exc.errors()[0]["msg"])


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return error(request, exc.status_code, exc.detail)


@app.middleware("http")
async def log(request: Request, call_next):
    start = time.perf_counter()
    request.state.rid = str(uuid4())
    log = {"request_id": request.state.rid, "method": request.method, "path": request.url.path}
    try:
        response = await call_next(request)
    except Exception as exc:
        log["exception"] = type(exc).__name__
        response = error(request, 500, "Unexpected server error")
    response.headers["X-Request-ID"] = request.state.rid
    print(
        json.dumps(
            dict(
                **log,
                status=response.status_code,
                ms=round((time.perf_counter() - start) * 1000, 2),
            )
        ),
        flush=True,
    )
    return response


@app.get("/health")
def health(db: auth.DB) -> dict[str, str]:
    db.execute("SELECT 1")
    return {"status": "ok"}
