"""
lov.py  --  FastAPI router that feeds every dropdown in pipe_metallic_mdm_v5.html

The page calls:   GET /api/lov     (header: Authorization: Bearer <token>)
and expects JSON: { "f-nps": [ {"value":..., "label":...}, ... ], "f-spec": [...], ... }
"""
import os
import re

#import psycopg2
#import psycopg2.extras
from fastapi import APIRouter, Depends

# >>> EDIT THIS LINE: import the function your login code already uses to check the JWT <<<


router = APIRouter(prefix="/api", tags=["lov"])

# >>> EDIT: your PostgreSQL connection string (or set the DATABASE_URL environment variable) <<<
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:sathee28@localhost:5432/pipe_metallic")
DATABASE_URL = DATABASE_URL.replace("postgresql+psycopg2://", "postgresql://")

def query(sql: str):
    """Run one SELECT and return a list of dict rows."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            return cur.fetchall()
    finally:
        conn.close()


def simple(table: str, label_col: str = "label"):
    """value = code, label = text column, in the order the rows were loaded."""
    rows = query(f"SELECT code, {label_col} AS label FROM {table} ORDER BY id")
    return [{"value": r["code"], "label": r["label"] or r["code"]} for r in rows]


def schedule_key(code: str):
    """Order: SCH 10, 20, 30, 40 ... 160, XXS, then the S-series (10S, 40S, 80S)."""
    m = re.search(r"(\d+)(S?)", code)
    if not m:                                   # XXS and similar
        return (1, 0, code)
    return (2 if m.group(2) else 0, int(m.group(1)), code)


@router.get("/lov")
def get_lov():
    lov = {}

    # ---- size ---------------------------------------------------------
    rows = query("SELECT nps_label FROM nps_size ORDER BY nps_inch")
    lov["f-nps"] = [{"value": r["nps_label"], "label": r["nps_label"]} for r in rows]

    codes = [r["code"] for r in query("SELECT code FROM schedule")]
    lov["f-sch"] = [{"value": c, "label": c} for c in sorted(codes, key=schedule_key)]

    # ---- material -----------------------------------------------------
    lov["f-mat"] = simple("material_category")

    rows = query("SELECT code, title, group_label, group_mat FROM material_spec ORDER BY id")
    lov["f-spec"] = [
        {"value": r["code"], "label": r["title"] or r["code"],
         "group": r["group_label"], "mat": r["group_mat"]}
        for r in rows
    ]

    # ---- manufacture --------------------------------------------------
    lov["f-mfg"]     = simple("mfg_process")
    lov["f-end"]     = simple("end_finish")
    lov["f-lentype"] = simple("length_type")
    lov["f-ht"]      = simple("heat_treatment")

    # ---- standards and service ---------------------------------------
    lov["f-dstd"]    = simple("design_standard", "title")
    lov["f-dimstd"]  = simple("dimension_standard", "title")
    lov["f-psl"]     = simple("psl_level")
    lov["f-svc"]     = simple("service")
    lov["f-cert"]    = simple("cert_type")

    rows = query("SELECT code, label FROM test WHERE is_supplementary ORDER BY id")
    lov["f-test-add"] = [{"value": r["code"], "label": r["label"]} for r in rows]

    # ---- coating and lining ------------------------------------------
    lov["f-coat"] = simple("coating")
    #lov["f-cstd"] = simple("coating_standard")
    lov["f-lin"]  = simple("lining")

    return lov
