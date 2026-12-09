import os
import json
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg
from psycopg.rows import dict_row

import middleware as mw
class CatalogueItemIn(BaseModel):
    attributes: Dict[str, Any]
    short_description: Optional[str] = ""
    long_description: Optional[str] = ""

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/pipe_metallic",
)

app = FastAPI(
    title="Pipe Metallic MDM Backend",
    version="1.0.0",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://192.168.10.135:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register middleware class if middleware.py defines PipeRuleMiddleware
if hasattr(mw, "PipeRuleMiddleware"):
    app.add_middleware(mw.PipeRuleMiddleware)


SIMPLE_TABLES: dict[str, tuple[str, str]] = {
    "f-mat": ("material_category", "label"),
    "f-mfg": ("mfg_process", "label"),
    "f-end": ("end_finish", "label"),
    "f-lentype": ("length_type", "label"),
    "f-ht": ("heat_treatment", "label"),
    "f-dstd": ("design_standard", "title"),
    "f-dimstd": ("dimension_standard", "title"),
    "f-psl": ("psl_level", "label"),
    "f-svc": ("service", "label"),
    "f-cert": ("cert_type", "label"),
    "f-coat": ("coating", "label"),
    "f-cstd": ("coating_standard", "label"),
    "f-lin": ("lining", "label"),
}

# Maps frontend payload keys (or IDs) to (table_name, lookup_column, fk_column)
ATTRIBUTE_LOOKUP_MAP: dict[str, tuple[str, str, str]] = {
    "nps": ("nps_size", "nps_label", "nps_id"),
    "sch": ("schedule", "code", "schedule_id"),
    "mat": ("material_category", "code", "mat_category_id"),
    "spec": ("material_spec", "code", "mat_spec_id"),
    "mfg": ("mfg_process", "code", "mfg_process_id"),
    "end": ("end_finish", "code", "end_finish_id"),
    "lentype": ("length_type", "code", "length_type_id"),
    "ht": ("heat_treatment", "code", "heat_treatment_id"),
    "dstd": ("design_standard", "code", "design_std_id"),
    "dimstd": ("dimension_standard", "code", "dim_std_id"),
    "psl": ("psl_level", "code", "psl_id"),
    "svc": ("service", "code", "service_id"),
    "cert": ("cert_type", "code", "cert_id"),
    "test": ("test", "code", "test_id"),
    "coat": ("coating", "code", "coating_id"),
    "cstd": ("coating_standard", "code", "coating_std_id"),
    "lin": ("lining", "code", "lining_id"),
}


def db_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def _schedule_sort_key(code: str) -> tuple[int, int, str]:
    c = (code or "").strip().upper()
    if c.endswith("S"):
        digits = "".join(ch for ch in c if ch.isdigit())
        return (1, int(digits) if digits else 0, c)
    if c == "STD":
        return (2, 40, c)
    if c == "XS":
        return (2, 80, c)
    if c == "XXS":
        return (2, 160, c)
    digits = "".join(ch for ch in c if ch.isdigit())
    return (0, int(digits) if digits else 999, c)


def _fetch_simple_lov(table: str, label_col: str) -> list[dict[str, Any]]:
    rows = db_query(
        f"SELECT id, code, {label_col} AS label, mat_code FROM {table} ORDER BY id"
    )
    return [
        {
            "id": r["id"],
            "value": r["code"],
            "label": r["label"] or r["code"],
            "mat_code": r.get("mat_code"),
        }
        for r in rows
    ]


def _fetch_field_lov(field: str) -> list[dict[str, Any]]:
    if field == "f-nps":
        rows = db_query(
            "SELECT id, nps_label, mat_code FROM nps_size ORDER BY nps_inch"
        )
        return [
            {
                "id": r["id"],
                "value": r["nps_label"],
                "label": r["nps_label"],
                "mat_code": r.get("mat_code"),
            }
            for r in rows
        ]

    if field == "f-sch":
        rows = db_query("SELECT id, code, mat_code FROM schedule")
        sorted_rows = sorted(rows, key=lambda r: _schedule_sort_key(r["code"]))
        return [
            {
                "id": r["id"],
                "value": r["code"],
                "label": r["code"],
                "mat_code": r.get("mat_code"),
            }
            for r in sorted_rows
        ]

    if field == "f-spec":
        rows = db_query(
            "SELECT id, code, title, group_label, group_mat, mat_code "
            "FROM material_spec ORDER BY id"
        )
        return [
            {
                "id": r["id"],
                "value": r["code"],
                "label": r["title"] or r["code"],
                "group": r["group_label"],
                "mat": r["group_mat"],
                "mat_code": r.get("mat_code"),
            }
            for r in rows
        ]

    if field == "f-test-add":
        rows = db_query(
            "SELECT id, code, label, mat_code FROM test "
            "WHERE is_supplementary ORDER BY id"
        )
        return [
            {
                "id": r["id"],
                "value": r["code"],
                "label": r["label"],
                "mat_code": r.get("mat_code"),
            }
            for r in rows
        ]

    if field in SIMPLE_TABLES:
        table, label_col = SIMPLE_TABLES[field]
        return _fetch_simple_lov(table, label_col)

    raise HTTPException(status_code=404, detail=f"Unknown dropdown field: {field}")


def _build_all_lov() -> dict[str, list[dict[str, Any]]]:
    all_fields = ["f-nps", "f-sch", "f-spec", "f-test-add", *SIMPLE_TABLES.keys()]
    return {field: _fetch_field_lov(field) for field in all_fields}


def _resolve_foreign_keys(cur, payload_dict: dict[str, Any]) -> dict[str, int | None]:
    """Resolves either explicit *_id integers or string lookup codes into DB foreign keys."""
    fk_values: dict[str, int | None] = {}

    for key, (table, lookup_col, fk_col) in ATTRIBUTE_LOOKUP_MAP.items():
        explicit_id = payload_dict.get(fk_col)
        if explicit_id is not None:
            fk_values[fk_col] = int(explicit_id)
            continue

        raw_val = payload_dict.get(key)
        if raw_val is None or str(raw_val).strip() == "":
            fk_values[fk_col] = None
            continue

        cur.execute(
            f"SELECT id FROM {table} WHERE {lookup_col} = %s LIMIT 1",
            (str(raw_val).strip(),),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid value '{raw_val}' for '{key}' (table '{table}').",
            )
        fk_values[fk_col] = row["id"]

    return fk_values


def _run_middleware_evaluation(request: Request, payload_dict: dict[str, Any]) -> dict[str, Any]:
    if hasattr(request.state, "pipe_rules") and request.state.pipe_rules:
        return request.state.pipe_rules
    if hasattr(mw, "evaluate_pipe_rules"):
        return mw.evaluate_pipe_rules(payload_dict)
    if hasattr(mw, "evaluate"):
        return mw.evaluate(payload_dict)
    return {}



class PipeSelectionRequest(BaseModel):
    nps: str | None = None
    sch: str | None = None
    mat: str | None = None
    spec: str | None = None
    grade: str | None = None
    mfg: str | None = None
    end: str | None = None
    lentype: str | None = None
    ht: str | None = None
    dstd: str | None = None
    dimstd: str | None = None
    psl: str | None = None
    svc: str | None = "GEN"
    cert: str | None = None
    test: str | None = None
    coat: str | None = None
    cstd: str | None = None
    lin: str | None = None

    # Optional direct foreign keys
    nps_id: int | None = None
    schedule_id: int | None = None
    mat_category_id: int | None = None
    mat_spec_id: int | None = None
    mfg_process_id: int | None = None
    end_finish_id: int | None = None
    length_type_id: int | None = None
    heat_treatment_id: int | None = None
    design_std_id: int | None = None
    dim_std_id: int | None = None
    psl_id: int | None = None
    service_id: int | None = None
    cert_id: int | None = None
    test_id: int | None = None
    coating_id: int | None = None
    coating_std_id: int | None = None
    lining_id: int | None = None


@app.get("/api/health")
def health_check():
    try:
        db_query("SELECT 1 AS ok")
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unreachable: {exc}") from exc


@app.get("/api/lov")
def get_lov(field: str | None = Query(default=None)):
    try:
        if field:
            return _fetch_field_lov(field)
        return _build_all_lov()
    except HTTPException:
        raise
    except Exception as exc:
 
        raise HTTPException(status_code=500, detail=f"Failed to fetch LOV from DB: {exc}") from exc


@app.post("/api/items/evaluate")
def evaluate_selection(request: Request, payload: PipeSelectionRequest):
    data = payload.model_dump()
    rules = _run_middleware_evaluation(request, data)
    return {"input": data, "rules": rules}


@app.post("/api/material-codes")
def create_material_code(request: Request, payload: PipeSelectionRequest):
    data = payload.model_dump()
    rules = _run_middleware_evaluation(request, data)

    if rules.get("conflicts"):
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Engineering rule conflict detected.",
                "conflicts": rules["conflicts"],
                "warnings": rules.get("warnings", []),
            },
        )

    try:
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                fk_map = _resolve_foreign_keys(cur, data)
                cols = ", ".join(fk_map.keys())
                placeholders = ", ".join(f"%({k})s" for k in fk_map.keys())

                cur.execute(
                    f"""
                    INSERT INTO material_master ({cols})
                    VALUES ({placeholders})
                    RETURNING id, material_code, created_at
                    """,
                    fk_map,
                )
                saved_row = cur.fetchone()
            conn.commit()

        return {
            "saved": True,
            "material_code": saved_row["material_code"],
            "record": saved_row,
            "rules": rules,
        }
    except HTTPException:
        raise
    except psycopg.errors.UniqueViolation:
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                fk_map = _resolve_foreign_keys(cur, data)
                where_clause = " AND ".join(
                    f"{k} IS NOT DISTINCT FROM %({k})s" for k in fk_map.keys()
                )
                cur.execute(
                    f"SELECT id, material_code, created_at FROM material_master WHERE {where_clause} LIMIT 1",
                    fk_map,
                )
                existing = cur.fetchone()
        return {
            "saved": False,
            "duplicate": True,
            "material_code": existing["material_code"] if existing else None,
            "record": existing,
            "rules": rules,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save material code in database: {exc}",
        ) from exc


@app.get("/api/material-codes")
def list_material_codes(limit: int = Query(default=50, ge=1, le=500)):
    rows = db_query(
        "SELECT id, material_code, created_at "
        "FROM material_master ORDER BY id DESC LIMIT %s",
        (limit,),
    )
    return {"count": len(rows), "items": rows}

class CatalogueItemIn(BaseModel):
    attributes: dict[str, Any]
    short_description: Optional[str] = ""
    long_description: Optional[str] = ""

@app.post("/api/catalogue")
def save_catalogue_item(item: CatalogueItemIn):
    conn = None
    try:
        conn = psycopg.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            dbname=os.getenv("DB_NAME", "pipe_metallic"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
        )
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO catalogue_items (attributes, short_description, long_description)
                    VALUES (%s::jsonb, %s, %s)
                    RETURNING id
                    """,
                    (
                        json.dumps(item.attributes),
                        item.short_description,
                        item.long_description,
                    ),
                )
                row = cur.fetchone()
        return {"ok": True, "created": True, "id": row[0] if row else None}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save catalogue item: {exc}")
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", "8000")),
        reload=os.getenv("APP_RELOAD", "true").lower() == "true",
    )