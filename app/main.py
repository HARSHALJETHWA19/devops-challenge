import os
import time

import psycopg2
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram, make_asgi_app

app = FastAPI(title="Fluid AI DevOps Challenge", version="1.0.0")

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "path"],
)

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "appdb")
DB_USER = os.getenv("DB_USER", "appuser")
DB_PASSWORD = os.getenv("DB_PASSWORD", "apppassword")


@app.middleware("http")
async def metrics_middleware(request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start

    REQUEST_COUNT.labels(
        request.method, request.url.path, response.status_code
    ).inc()
    REQUEST_LATENCY.labels(
        request.method, request.url.path
    ).observe(duration)

    return response


@app.get("/")
def root():
    return {
        "message": "Hello from Fluid AI Kubernetes Challenge",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    # Liveness: only verifies that the application process is alive.
    return {"status": "healthy"}


@app.get("/ready")
def ready():
    # Readiness: verifies that the application can reach its dependency.
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            connect_timeout=2,
        )
        conn.close()
        return {"status": "ready", "database": "reachable"}
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"database unavailable: {exc}",
        )


@app.get("/db-check")
def db_check():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            connect_timeout=2,
        )
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()[0]
        conn.close()
        return {"database": "connected", "result": result}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))


metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)
