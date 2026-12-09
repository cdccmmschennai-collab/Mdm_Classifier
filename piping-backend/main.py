"""Piping Standard backend (FastAPI + PostgreSQL), single file.
Run:  uvicorn main:app --reload --port 8000     API docs:  http://localhost:8000/docs
"""
import os, secrets, datetime as dt
from contextlib import asynccontextmanager
from typing import Literal

import bcrypt, jwt
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import Date, ForeignKey, Numeric, String, create_engine, func, select, text
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            relationship, selectinload, sessionmaker)
from lov import router as lov_router
from material_code import router as mc_router

# ---------- configuration (.env) ----------
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise SystemExit("DATABASE_URL is missing. Copy .env.example to .env and fill it in.")
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_hex(32)
    print("WARNING: SECRET_KEY not set; users will be logged out on every restart.")
ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin12345")
if ADMIN_PASSWORD == "admin12345":
    print("WARNING: using the default admin password. Set ADMIN_PASSWORD in .env.")
ORIGINS = os.getenv("CORS_ORIGINS", "http://127.0.0.1:5500,http://localhost:5500").split(",")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

# ---------- database tables ----------
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20))

class NominalSize(Base):
    __tablename__ = "nominal_sizes"
    id: Mapped[int] = mapped_column(primary_key=True)
    nps: Mapped[str] = mapped_column(String(10), unique=True)
    od_mm: Mapped[float] = mapped_column(Numeric(6, 1))
    walls: Mapped[list["PipeWall"]] = relationship(cascade="all, delete-orphan")

class PipeWall(Base):
    __tablename__ = "pipe_walls"
    size_id: Mapped[int] = mapped_column(ForeignKey("nominal_sizes.id"), primary_key=True)
    schedule: Mapped[str] = mapped_column(String(10), primary_key=True)
    wall_mm: Mapped[float] = mapped_column(Numeric(5, 2))

class Material(Base):
    __tablename__ = "materials"
    id: Mapped[int] = mapped_column(primary_key=True)
    grade: Mapped[str] = mapped_column(String(60), unique=True)
    type: Mapped[str] = mapped_column(String(60))
    category: Mapped[str] = mapped_column(String(40))
    standard: Mapped[str] = mapped_column(String(40))
    temp_range: Mapped[str] = mapped_column(String(40))

class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    tag: Mapped[str] = mapped_column(String(30), unique=True)
    description: Mapped[str] = mapped_column(String(120))

class WorkOrder(Base):
    __tablename__ = "work_orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"))
    task: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(10), default="open")
    due_date: Mapped[dt.date] = mapped_column(Date)
    asset: Mapped[Asset] = relationship()

# ---------- sample data, loaded only into empty tables ----------
PIPES = [("1/2", 21.3, 2.77, 3.73, 4.78), ("3/4", 26.7, 2.87, 3.91, 5.56), ("1", 33.4, 3.38, 4.55, 6.35),
         ("1-1/2", 48.3, 3.68, 5.08, 7.14), ("2", 60.3, 3.91, 5.54, 8.74), ("3", 88.9, 5.49, 7.62, 11.13),
         ("4", 114.3, 6.02, 8.56, 13.49), ("6", 168.3, 7.11, 10.97, 18.26), ("8", 219.1, 8.18, 12.70, 23.01),
         ("10", 273.1, 9.27, 15.09, 28.58), ("12", 323.9, 10.31, 17.48, 33.32)]
MATERIALS = [("ASTM A106 Gr.B", "Pipe, seamless", "Carbon steel", "ASME B36.10M", "-29 to 427 °C"),
             ("ASTM A333 Gr.6", "Pipe, seamless", "Low temp CS", "ASME B36.10M", "-46 to 345 °C"),
             ("ASTM A312 TP304L", "Pipe, seamless", "Stainless steel", "ASME B36.19M", "-196 to 454 °C"),
             ("ASTM A312 TP316L", "Pipe, seamless", "Stainless steel", "ASME B36.19M", "-196 to 454 °C"),
             ("ASTM A335 P11", "Pipe, seamless", "Alloy steel", "ASME B36.10M", "-29 to 593 °C"),
             ("ASTM A105", "Flange, forged", "Carbon steel", "ASME B16.5", "-29 to 427 °C"),
             ("ASTM A234 WPB", "Fitting, butt weld", "Carbon steel", "ASME B16.9", "-29 to 427 °C"),
             ("ASTM A182 F316L", "Flange, forged", "Stainless steel", "ASME B16.5", "-196 to 454 °C"),
             ("ASTM A216 WCB", "Valve body, cast", "Carbon steel", "ASME B16.34", "-29 to 427 °C")]
ASSETS = [("P-101", "Feed pump"), ("V-210", "Gate valve"), ("L-3301", '6" line'), ("E-120", "Cooler")]
ORDERS = [("P-101", "Replace mechanical seal", "open", "2026-12-03"), ("V-210", "Gland repacking", "open", "2026-11-27"),
          ("L-3301", "Wall thickness survey", "done", "2026-11-24"), ("E-120", "Gasket replacement", "open", "2026-12-10")]

def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()

def seed(db: Session):
    if not db.scalar(select(func.count(User.id))):
        db.add(User(username=ADMIN_USER, password_hash=hash_pw(ADMIN_PASSWORD), role="Admin"))
    if not db.scalar(select(func.count(NominalSize.id))):
        for nps, od, a, b, c in PIPES:
            db.add(NominalSize(nps=nps, od_mm=od, walls=[PipeWall(schedule="SCH 40", wall_mm=a),
                   PipeWall(schedule="SCH 80", wall_mm=b), PipeWall(schedule="SCH 160", wall_mm=c)]))
    if not db.scalar(select(func.count(Material.id))):
        db.add_all(Material(grade=g, type=t, category=c, standard=s, temp_range=r) for g, t, c, s, r in MATERIALS)
    if not db.scalar(select(func.count(Asset.id))):
        db.add_all(Asset(tag=t, description=d) for t, d in ASSETS)
        db.flush()
        for tag, task, st, due in ORDERS:
            a = db.scalar(select(Asset).where(Asset.tag == tag))
            db.add(WorkOrder(asset_id=a.id, task=task, status=st, due_date=dt.date.fromisoformat(due)))
    db.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)      # creates missing tables
    with SessionLocal() as db:
        seed(db)
    yield

app = FastAPI(title="Piping Standard API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"], allow_headers=["*"])
# ---------- security ----------
def get_db():
    with SessionLocal() as db:
        yield db

bearer = HTTPBearer()

def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)) -> User:
    try:
        data = jwt.decode(cred.credentials, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")
    user = db.scalar(select(User).where(User.username == data["sub"]))
    if not user:
        raise HTTPException(401, "User not found")
    return user

def require(*roles: str):
    def check(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "Your role is not allowed to do this")
        return user
    return check

# ---------- request bodies ----------
class LoginIn(BaseModel):
    username: str
    password: str

class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)
    role: Literal["Admin", "Planner", "Engineer", "Viewer"]

class WorkOrderIn(BaseModel):
    asset_tag: str
    task: str = Field(min_length=3, max_length=200)
    due_date: dt.date

class StatusIn(BaseModel):
    status: Literal["open", "done"]

def wo_out(o: WorkOrder) -> dict:
    late = o.status == "open" and o.due_date < dt.date.today()
    return {"id": f"WO-{1000 + o.id}", "asset": f"{o.asset.tag} {o.asset.description}", "task": o.task,
            "st": "late" if late else o.status, "due": o.due_date.isoformat()}

# ---------- API routes ----------
api = APIRouter(prefix="/api")

@api.get("/health")
def health():
    return {"status": "ok"}

@api.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.username == body.username))
    if not u or not bcrypt.checkpw(body.password.encode(), u.password_hash.encode()):
        raise HTTPException(401, "Wrong username or password")
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)
    token = jwt.encode({"sub": u.username, "role": u.role, "exp": exp}, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "user": {"name": u.username, "role": u.role}}

@api.post("/users", status_code=201)
def create_user(body: UserIn, db: Session = Depends(get_db), _: User = Depends(require("Admin"))):
    if db.scalar(select(User).where(User.username == body.username)):
        raise HTTPException(409, "Username already exists")
    db.add(User(username=body.username, password_hash=hash_pw(body.password), role=body.role))
    db.commit()
    return {"username": body.username, "role": body.role}

@api.get("/pipes")
def pipes(db: Session = Depends(get_db), _: User = Depends(current_user)):
    rows = db.scalars(select(NominalSize).options(selectinload(NominalSize.walls)).order_by(NominalSize.od_mm)).all()
    return [{"nps": r.nps, "od_mm": float(r.od_mm),
             **{w.schedule.replace("SCH ", "sch"): float(w.wall_mm) for w in r.walls}} for r in rows]

@api.get("/materials")
def materials(db: Session = Depends(get_db), _: User = Depends(current_user)):
    return [{"grade": m.grade, "type": m.type, "cat": m.category, "std": m.standard, "temp": m.temp_range}
            for m in db.scalars(select(Material).order_by(Material.id))]

@api.get("/assets")
def assets(db: Session = Depends(get_db), _: User = Depends(current_user)):
    return [{"tag": a.tag, "description": a.description} for a in db.scalars(select(Asset).order_by(Asset.tag))]

@api.get("/work-orders")
def work_orders(db: Session = Depends(get_db), _: User = Depends(current_user)):
    rows = db.scalars(select(WorkOrder).options(selectinload(WorkOrder.asset)).order_by(WorkOrder.id.desc()).limit(50))
    return [wo_out(o) for o in rows]

@api.post("/work-orders", status_code=201)
def add_work_order(body: WorkOrderIn, db: Session = Depends(get_db), _: User = Depends(require("Admin", "Planner"))):
    asset = db.scalar(select(Asset).where(Asset.tag == body.asset_tag))
    if not asset:
        raise HTTPException(404, f"Asset {body.asset_tag} not found")
    o = WorkOrder(asset_id=asset.id, task=body.task, due_date=body.due_date)
    db.add(o); db.commit(); db.refresh(o)
    return wo_out(o)

@api.patch("/work-orders/{wo_id}/status")
def set_status(wo_id: int, body: StatusIn, db: Session = Depends(get_db), _: User = Depends(require("Admin", "Planner"))):
    o = db.get(WorkOrder, wo_id - 1000)       # "WO-1042" -> send 1042
    if not o:
        raise HTTPException(404, "Work order not found")
    o.status = body.status
    db.commit()
    return wo_out(o)

@api.get("/stats")
def stats(db: Session = Depends(get_db), _: User = Depends(current_user)):
    n = lambda q: db.scalar(q) or 0
    return {"assets": n(select(func.count(Asset.id))), "pipe_sizes": n(select(func.count(NominalSize.id))),
            "materials": n(select(func.count(Material.id))),
            "open_work_orders": n(select(func.count(WorkOrder.id)).where(WorkOrder.status != "done"))}

# ---------- dropdown lists for the Pipe Metallic MDM page ----------
# Reads the pipe_metallic_* tables (schema + seed + ui_order). One list per dropdown id.
LOV_SQL = """
SELECT 'f-nps' AS select_id, nps_label::text AS value, nps_label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM nps_size
UNION ALL
SELECT 'f-sch' AS select_id, code::text AS value, code::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM schedule
UNION ALL
SELECT 'f-lentype' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM length_type
UNION ALL
SELECT 'f-mat' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM material_category
UNION ALL
SELECT 'f-spec' AS select_id, code::text AS value, title::text AS label, group_label AS group_label, group_mat AS group_mat, sort_order FROM material_spec
UNION ALL
SELECT 'f-mfg' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM mfg_process
UNION ALL
SELECT 'f-ht' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM heat_treatment
UNION ALL
SELECT 'f-end' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM end_finish
UNION ALL
SELECT 'f-dstd' AS select_id, code::text AS value, title::text AS label, group_label AS group_label, NULL::text AS group_mat, sort_order FROM design_standard
UNION ALL
SELECT 'f-dimstd' AS select_id, code::text AS value, title::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM dimension_standard
UNION ALL
SELECT 'f-psl' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM psl_level
UNION ALL
SELECT 'f-svc' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM service
UNION ALL
SELECT 'f-test-add' AS select_id, code::text AS value, label::text AS label, group_label AS group_label, NULL::text AS group_mat, sort_order FROM test WHERE is_supplementary
UNION ALL
SELECT 'f-cert' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM cert_type
UNION ALL
SELECT 'f-coat' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM coating
UNION ALL
SELECT 'f-cstd' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM coating_standard
UNION ALL
SELECT 'f-lin' AS select_id, code::text AS value, label::text AS label, NULL::text AS group_label, NULL::text AS group_mat, sort_order FROM lining
ORDER BY select_id, sort_order
"""

@api.get("/lov")
def lov(db: Session = Depends(get_db), _: User = Depends(current_user)):
    out = {}
    for r in db.execute(text(LOV_SQL)).mappings():
        item = {"value": r["value"], "label": r["label"]}
        if r["group_label"]:
            item["group"] = r["group_label"]
        if r["group_mat"]:
            item["mat"] = r["group_mat"]
        out.setdefault(r["select_id"], []).append(item)
    return out

app.include_router(api)
app.include_router(lov_router, dependencies=[Depends(current_user)])
app.include_router(mc_router, dependencies=[Depends(current_user)])
