"""
material_code.py  --  12-digit material code generator for the Pipe Metallic MDM

Code layout (set once here, numbers come from the code_no columns in the database):
   digits 1-2   specification     material_spec.code_no
   digits 3-4   grade (per spec)  grade.code_no            ("00" if the spec has no grades)
   digits 5-6   NPS               nps_size.code_no
   digits 7-8   schedule          schedule.code_no
   digit  9     manufacturing     mfg_process.code_no
   digit  10    end finish        end_finish.code_no
   digits 11-12 service           service.code_no

Endpoints
   POST /api/material-code/generate        build the code from the dropdown values (writes nothing)
   POST /api/material-code/save            build the code and add the item to the catalogue
   GET  /api/material-code/{code}/decode   12 digits -> dropdown values
   GET  /api/material-code/search?q=0102   catalogue items whose code starts with q
"""
import re
from typing import Optional

import psycopg2
import psycopg2.errors
import psycopg2.extras
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from lov import DATABASE_URL          # same connection string as lov.py

router = APIRouter(prefix="/api/material-code", tags=["material-code"])


class Selection(BaseModel):
    spec: Optional[str] = None
    grade: Optional[str] = None
    nps: Optional[str] = None
    schedule: Optional[str] = None
    mfg: Optional[str] = None
    end: Optional[str] = None
    svc: Optional[str] = None
    design_standard: Optional[str] = None      # only used for the lock / warn rules


def _cursor():
    conn = psycopg2.connect(DATABASE_URL)
    return conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


def _one(cur, sql, params=()):
    cur.execute(sql, params)
    return cur.fetchone()


def _pad(n, width):
    return str(n).zfill(width)


# --------------------------------------------------------------------------
# core: turn the selections into a code (or a list of reasons why not)
# --------------------------------------------------------------------------
def build(cur, sel: Selection):
    errors, warnings = [], []
    v = {k: (getattr(sel, k) or None) for k in ("spec", "grade", "nps", "schedule", "mfg", "end", "svc")}

    spec = grade = nps = sch = mfg = end = svc = None
    grade_na = False                                   # spec has no grades -> "00"

    if v["spec"]:
        spec = _one(cur, "SELECT id, code, title, code_no FROM material_spec WHERE code=%s", (v["spec"],))
        if not spec:
            errors.append("Unknown specification '%s'." % v["spec"])
    if spec:
        n = _one(cur, "SELECT COUNT(*) AS n FROM grade WHERE spec_id=%s", (spec["id"],))["n"]
        grade_na = (n == 0)
        if v["grade"] and not grade_na:
            grade = _one(cur, "SELECT id, code, code_no FROM grade WHERE spec_id=%s AND code=%s",
                         (spec["id"], v["grade"]))
            if not grade:
                errors.append("Grade '%s' is not listed under %s." % (v["grade"], spec["code"]))
    if v["nps"]:
        nps = _one(cur, "SELECT id, nps_label, code_no FROM nps_size WHERE nps_label=%s", (v["nps"],))
        if not nps:
            errors.append("Unknown NPS '%s'." % v["nps"])
    if v["schedule"]:
        sch = _one(cur, "SELECT id, code, code_no, is_s_series FROM schedule WHERE code=%s", (v["schedule"],))
        if not sch:
            errors.append("Unknown schedule '%s'." % v["schedule"])
    if v["mfg"]:
        mfg = _one(cur, "SELECT id, code, code_no FROM mfg_process WHERE code=%s", (v["mfg"],))
        if not mfg:
            errors.append("Unknown manufacturing process '%s'." % v["mfg"])
    if v["end"]:
        end = _one(cur, "SELECT id, code, code_no FROM end_finish WHERE code=%s", (v["end"],))
        if not end:
            errors.append("Unknown end finish '%s'." % v["end"])
    if v["svc"]:
        svc = _one(cur, "SELECT id, code, code_no FROM service WHERE code=%s", (v["svc"],))
        if not svc:
            errors.append("Unknown service '%s'." % v["svc"])

    # ---- rules from the database ----------------------------------------
    design = None
    if sel.design_standard:
        design = _one(cur, "SELECT id, code FROM design_standard WHERE code=%s", (sel.design_standard,))
        if not design:
            errors.append("Unknown design standard '%s'." % sel.design_standard)
        elif spec:
            for r in _all(cur, """SELECT rule_type, message FROM spec_design_rule
                                  WHERE spec_id=%s AND design_id=%s""", (spec["id"], design["id"])):
                (errors if r["rule_type"] == "lock" else warnings).append(r["message"])
    if spec and sch and sch["is_s_series"]:
        is_cs = _one(cur, """SELECT 1 AS x FROM spec_group_member m JOIN spec_group g ON g.id = m.group_id
                             WHERE g.code='CS' AND m.spec_id=%s""", (spec["id"],))
        if is_cs:
            errors.append("%s is an S-series schedule (stainless, B36.19M) and cannot be used with the carbon steel spec %s."
                          % (sch["code"], spec["code"]))

    # ---- the six digit pairs ---------------------------------------------
    def two(row):
        return _pad(row["code_no"], 2) if row else "__"

    if spec and grade_na:
        grade_digits, grade_text = "00", "not applicable"
    else:
        grade_digits, grade_text = two(grade), (grade["code"] if grade else None)

    pairs = [
        {"pos": "1-2",   "name": "Specification", "digits": two(spec),  "text": spec["code"] if spec else None},
        {"pos": "3-4",   "name": "Grade",         "digits": grade_digits, "text": grade_text},
        {"pos": "5-6",   "name": "NPS",           "digits": two(nps),   "text": nps["nps_label"] if nps else None},
        {"pos": "7-8",   "name": "Schedule",      "digits": two(sch),   "text": sch["code"] if sch else None},
        {"pos": "9-10",  "name": "Process + end",
         "digits": (str(mfg["code_no"]) if mfg else "_") + (str(end["code_no"]) if end else "_"),
         "text": " + ".join(x["code"] for x in (mfg, end) if x) or None},
        {"pos": "11-12", "name": "Service",       "digits": two(svc),   "text": svc["code"] if svc else None},
    ]

    complete = all("_" not in p["digits"] for p in pairs) and not errors
    code = "".join(p["digits"] for p in pairs) if complete else None

    item = None
    short_desc = None
    if complete:
        short_desc = " ".join(x for x in [nps["nps_label"], "PIPE", spec["code"],
                                          grade["code"] if grade else None,
                                          sch["code"], mfg["code"], end["code"]] if x)
        item = _one(cur, "SELECT item_code, short_desc FROM pipe_item WHERE material_code=%s", (code,))

    return {
        "complete": complete, "code": code, "pairs": pairs,
        "errors": errors, "warnings": warnings,
        "exists": bool(item), "item": item, "short_desc": short_desc,
        "_ids": {"spec": spec, "grade": grade, "nps": nps, "sch": sch, "mfg": mfg,
                 "end": end, "svc": svc, "design": design},
    }


def _all(cur, sql, params=()):
    cur.execute(sql, params)
    return cur.fetchall()


def _public(result):
    return {k: v for k, v in result.items() if not k.startswith("_")}


# --------------------------------------------------------------------------
@router.post("/generate")
def generate(sel: Selection):
    conn, cur = _cursor()
    try:
        return _public(build(cur, sel))
    finally:
        conn.close()


@router.post("/save")
def save(sel: Selection):
    conn, cur = _cursor()
    try:
        r = build(cur, sel)
        if not r["complete"]:
            raise HTTPException(422, detail={"errors": r["errors"] or ["Select every field that is part of the code."]})
        if r["exists"]:
            return dict(_public(r), created=False)
        ids = r["_ids"]
        try:
            cur.execute("""
                INSERT INTO pipe_item (item_code, material_code, spec_id, grade_id, grade_text, nps_id,
                                       schedule_id, process_id, end_id, service_id, design_id, short_desc)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (r["code"], r["code"], ids["spec"]["id"],
                 ids["grade"]["id"] if ids["grade"] else None,
                 ids["grade"]["code"] if ids["grade"] else None,
                 ids["nps"]["id"], ids["sch"]["id"], ids["mfg"]["id"], ids["end"]["id"],
                 ids["svc"]["id"], ids["design"]["id"] if ids["design"] else None, r["short_desc"]))
            conn.commit()
        except psycopg2.errors.UniqueViolation:        # someone saved the same code a moment ago
            conn.rollback()
            return dict(_public(build(cur, sel)), created=False)
        return dict(_public(build(cur, sel)), created=True)
    finally:
        conn.close()


@router.get("/search")
def search(q: str):
    if not re.fullmatch(r"\d{1,12}", q):
        raise HTTPException(422, "Search with 1 to 12 digits.")
    conn, cur = _cursor()
    try:
        return _all(cur, """SELECT material_code AS code, item_code, short_desc FROM pipe_item
                            WHERE material_code LIKE %s ORDER BY material_code LIMIT 50""", (q + "%",))
    finally:
        conn.close()


@router.get("/{code}/decode")
def decode(code: str):
    if not re.fullmatch(r"\d{12}", code):
        raise HTTPException(422, "A material code has exactly 12 digits.")
    spec_no, grade_no, nps_no, sch_no, mfg_no, end_no, svc_no = (
        int(code[0:2]), int(code[2:4]), int(code[4:6]), int(code[6:8]),
        int(code[8]), int(code[9]), int(code[10:12]))
    conn, cur = _cursor()
    try:
        problems = []
        spec = _one(cur, "SELECT id, code FROM material_spec WHERE code_no=%s", (spec_no,))
        if not spec:
            problems.append("No specification has number %02d." % spec_no)
        grade = None
        if spec and grade_no:
            grade = _one(cur, "SELECT code FROM grade WHERE spec_id=%s AND code_no=%s", (spec["id"], grade_no))
            if not grade:
                problems.append("%s has no grade number %02d." % (spec["code"], grade_no))
        nps = _one(cur, "SELECT nps_label FROM nps_size WHERE code_no=%s", (nps_no,))
        sch = _one(cur, "SELECT code FROM schedule WHERE code_no=%s", (sch_no,))
        mfg = _one(cur, "SELECT code FROM mfg_process WHERE code_no=%s", (mfg_no,))
        end = _one(cur, "SELECT code FROM end_finish WHERE code_no=%s", (end_no,))
        svc = _one(cur, "SELECT code FROM service WHERE code_no=%s", (svc_no,))
        for row, label, no in ((nps, "NPS", nps_no), (sch, "schedule", sch_no), (mfg, "manufacturing process", mfg_no),
                               (end, "end finish", end_no), (svc, "service", svc_no)):
            if not row:
                problems.append("No %s has number %02d." % (label, no))
        if problems:
            raise HTTPException(404, detail={"errors": problems})

        fields = {"spec": spec["code"], "grade": grade["code"] if grade else None, "nps": nps["nps_label"],
                  "schedule": sch["code"], "mfg": mfg["code"], "end": end["code"], "svc": svc["code"]}
        out = _public(build(cur, Selection(**fields)))
        out["fields"] = fields
        return out
    finally:
        conn.close()
