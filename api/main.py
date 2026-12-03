import os

import clickhouse_connect
import psycopg
import redis
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Platform API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:5175"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def postgres():
    return psycopg.connect(os.environ["DATABASE_URL"])


def clickhouse():
    return clickhouse_connect.get_client(
        host=os.environ["CLICKHOUSE_HOST"],
        port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
        username=os.environ["CLICKHOUSE_USER"],
        password=os.environ["CLICKHOUSE_PASSWORD"],
        database=os.environ["CLICKHOUSE_DATABASE"],
    )


def redis_client():
    return redis.from_url(os.environ["REDIS_URL"])


@app.get("/healthz")
def health():
    try:
        with postgres() as conn:
            conn.execute("SELECT 1")

        ch = clickhouse()
        ch.query("SELECT 1")
        ch.close()

        r = redis_client()
        r.ping()
        r.close()

        return {"status": "healthy"}
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="A dependency is unavailable",
        ) from exc


@app.get("/")
def root():
    return {"service": "platform-api", "status": "running"}


@app.get("/api/events")
def events():
    try:
        ch = clickhouse()
        result = ch.query(
            "SELECT tenant_id, event_name, event_time "
            "FROM events ORDER BY event_time DESC LIMIT 100"
        )
        ch.close()

        return [
            {
                "tenant_id": row[0],
                "event_name": row[1],
                "event_time": row[2].isoformat(),
            }
            for row in result.result_rows
        ]
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Unable to fetch events") from exc
