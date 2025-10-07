from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal, Dict
import uuid
from datetime import datetime, timezone

# ========== ENV & DB SETUP ==========
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# App and API router (K8s ingress requires /api prefix)
app = FastAPI()
api = APIRouter(prefix="/api")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ========== HELPERS ==========
USERS = ["admin", "shruti", "annagha"]

TaskPriority = Literal['low', 'medium', 'high']
TaskStatus = Literal['pending', 'done', 'deleted']
MeetingStatus = Literal['scheduled', 'attended', 'missed']


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def normalize_user(u: str) -> str:
    v = (u or '').strip().lower()
    if v not in USERS:
        raise HTTPException(status_code=400, detail=f"Invalid user: {u}")
    return v


def validate_time_str(t: str) -> str:
    # Accept HH:MM
    try:
        hh, mm = t.split(':')
        hh_i, mm_i = int(hh), int(mm)
        if hh_i < 0 or hh_i > 23 or mm_i < 0 or mm_i > 59:
            raise ValueError
        return f"{hh_i:02d}:{mm_i:02d}"
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid time format (HH:MM) -> {t}")


def validate_date_str(d: str) -> str:
    # Accept YYYY-MM-DD
    try:
        datetime.fromisoformat(d)
        if len(d) != 10:
            # Ensure date only, not datetime
            raise ValueError
        return d
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid date format (YYYY-MM-DD) -> {d}")


# ========== MODELS ==========
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: str = Field(default_factory=now_iso)


class StatusCheckCreate(BaseModel):
    client_name: str


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = ""
    assigned_to: Literal['Shruti', 'Annagha']
    date: str  # YYYY-MM-DD
    priority: TaskPriority = 'medium'


class Task(TaskBase):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: TaskStatus = 'pending'
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assigned_to: Optional[Literal['Shruti', 'Annagha']] = None
    date: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None


class MeetingBase(BaseModel):
    title: str
    agenda: Optional[str] = ""
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    end_time: str    # HH:MM
    participants: List[Literal['Shruti', 'Annagha', 'Admin']]


class Meeting(MeetingBase):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: MeetingStatus = 'scheduled'
    attendance: Dict[str, Literal['attended', 'missed', 'pending']] = Field(default_factory=dict)
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    agenda: Optional[str] = None
    date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    participants: Optional[List[Literal['Shruti', 'Annagha', 'Admin']]] = None
    status: Optional[MeetingStatus] = None


# ========== TRANSFORMS ==========

def prepare_task_for_mongo(data: dict) -> dict:
    d = data.copy()
    # Normalize assigned_to to lowercase for storage
    assigned_ui = d.get('assigned_to')
    if assigned_ui:
        d['assigned_to'] = assigned_ui.lower()
    d['date'] = validate_date_str(d['date'])
    d['priority'] = d.get('priority', 'medium')
    d['status'] = d.get('status', 'pending')
    d['updated_at'] = now_iso()
    if 'created_at' not in d:
        d['created_at'] = now_iso()
    return d


def parse_task_from_mongo(item: dict) -> dict:
    if not item:
        return item
    # Convert back assigned_to to display case
    if 'assigned_to' in item and isinstance(item['assigned_to'], str):
        item['assigned_to'] = item['assigned_to'].capitalize()
    return item


def prepare_meeting_for_mongo(data: dict) -> dict:
    d = data.copy()
    d['date'] = validate_date_str(d['date'])
    d['start_time'] = validate_time_str(d['start_time'])
    d['end_time'] = validate_time_str(d['end_time'])
    if d['end_time'] <= d['start_time']:
        raise HTTPException(status_code=400, detail="end_time must be after start_time")
    # Normalize participants to lowercase for storage
    parts = d.get('participants', [])
    d['participants'] = [p.lower() for p in parts]
    d['status'] = d.get('status', 'scheduled')
    # Initialize attendance map as pending for participants if not present
    if 'attendance' not in d or not d['attendance']:
        d['attendance'] = {p: 'pending' for p in d['participants'] if p in ['shruti', 'annagha', 'admin']}
    d['updated_at'] = now_iso()
    if 'created_at' not in d:
        d['created_at'] = now_iso()
    return d


def parse_meeting_from_mongo(item: dict) -> dict:
    if not item:
        return item
    # Convert participants to display case
    if 'participants' in item:
        item['participants'] = [p.capitalize() for p in item['participants']]
    # Attendance keys to display case
    if 'attendance' in item and isinstance(item['attendance'], dict):
        item['attendance'] = {k.capitalize(): v for k, v in item['attendance'].items()}
    return item


# ========== ROOT & HEALTH ==========
@api.get("/")
async def root():
    return {"message": "TaskSync API ready"}


@api.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_obj = StatusCheck(client_name=input.client_name)
    await db.status_checks.insert_one(status_obj.model_dump())
    return status_obj


@api.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**sc) for sc in status_checks]


# ========== TASKS ==========
@api.post("/tasks", response_model=Task)
async def create_task(payload: TaskBase):
    data = payload.model_dump()
    # Validate fields
    validate_date_str(data['date'])
    if data['assigned_to'] not in ['Shruti', 'Annagha']:
        raise HTTPException(status_code=400, detail="assigned_to must be Shruti or Annagha")
    if data.get('priority') not in ['low', 'medium', 'high']:
        raise HTTPException(status_code=400, detail="priority must be low|medium|high")

    task = Task(**data)
    doc = prepare_task_for_mongo(task.model_dump())
    await db.tasks.insert_one(doc)
    return Task(**parse_task_from_mongo(doc))


@api.get("/tasks", response_model=List[Task])
async def list_tasks(date: Optional[str] = None, assigned_to: Optional[str] = None, status: Optional[str] = None):
    query = {}
    if date:
        query['date'] = validate_date_str(date)
    if assigned_to:
        at = assigned_to.strip().lower()
        if at not in ['shruti', 'annagha']:
            raise HTTPException(status_code=400, detail="assigned_to must be shruti|annagha")
        query['assigned_to'] = at
    if status:
        if status not in ['pending', 'done', 'deleted']:
            raise HTTPException(status_code=400, detail="status must be pending|done|deleted")
        query['status'] = status
    items = await db.tasks.find(query, {'_id': 0}).sort('created_at', -1).to_list(1000)
    return [Task(**parse_task_from_mongo(i)) for i in items]


@api.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: str, payload: TaskUpdate):
    existing = await db.tasks.find_one({"id": task_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if 'date' in updates:
        updates['date'] = validate_date_str(updates['date'])
    if 'assigned_to' in updates and updates['assigned_to']:
        if updates['assigned_to'] not in ['Shruti', 'Annagha']:
            raise HTTPException(status_code=400, detail="assigned_to must be Shruti or Annagha")
    if 'priority' in updates and updates['priority'] and updates['priority'] not in ['low', 'medium', 'high']:
        raise HTTPException(status_code=400, detail="priority must be low|medium|high")
    if 'status' in updates and updates['status'] and updates['status'] not in ['pending', 'done', 'deleted']:
        raise HTTPException(status_code=400, detail="status must be pending|done|deleted")

    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.tasks.update_one({"id": task_id}, {"$set": prepare_task_for_mongo(merged)})
    out = await db.tasks.find_one({"id": task_id}, {"_id": 0})
    return Task(**parse_task_from_mongo(out))


@api.post("/tasks/{task_id}/mark-done", response_model=Task)
async def mark_task_done(task_id: str):
    existing = await db.tasks.find_one({"id": task_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")
    existing['status'] = 'done'
    existing['updated_at'] = now_iso()
    await db.tasks.update_one({"id": task_id}, {"$set": existing})
    out = await db.tasks.find_one({"id": task_id}, {"_id": 0})
    return Task(**parse_task_from_mongo(out))


@api.post("/tasks/{task_id}/mark-deleted", response_model=Task)
async def mark_task_deleted(task_id: str):
    existing = await db.tasks.find_one({"id": task_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")
    existing['status'] = 'deleted'
    existing['updated_at'] = now_iso()
    await db.tasks.update_one({"id": task_id}, {"$set": existing})
    out = await db.tasks.find_one({"id": task_id}, {"_id": 0})
    return Task(**parse_task_from_mongo(out))


# ========== MEETINGS ==========
@api.post("/meetings", response_model=Meeting)
async def create_meeting(payload: MeetingBase):
    data = payload.model_dump()
    # validations
    data['date'] = validate_date_str(data['date'])
    data['start_time'] = validate_time_str(data['start_time'])
    data['end_time'] = validate_time_str(data['end_time'])
    if data['end_time'] <= data['start_time']:
        raise HTTPException(status_code=400, detail="end_time must be after start_time")
    # participants validation
    norm_parts = []
    for p in data['participants']:
        pl = p.strip().lower()
        if pl not in ['shruti', 'annagha', 'admin']:
            raise HTTPException(status_code=400, detail="participants must be any of Shruti, Annagha, Admin")
        norm_parts.append(pl)
    data['participants'] = norm_parts

    meeting = Meeting(**{**data, "participants": [p.capitalize() for p in norm_parts]})
    doc = prepare_meeting_for_mongo(meeting.model_dump())
    await db.meetings.insert_one(doc)
    return Meeting(**parse_meeting_from_mongo(doc))


@api.get("/meetings", response_model=List[Meeting])
async def list_meetings(date: Optional[str] = None, participant: Optional[str] = None, status: Optional[str] = None):
    query = {}
    if date:
        query['date'] = validate_date_str(date)
    if participant:
        pl = participant.strip().lower()
        if pl not in ['shruti', 'annagha', 'admin']:
            raise HTTPException(status_code=400, detail="participant must be shruti|annagha|admin")
        query['participants'] = {"$in": [pl]}
    if status:
        if status not in ['scheduled', 'attended', 'missed']:
            raise HTTPException(status_code=400, detail="status must be scheduled|attended|missed")
        query['status'] = status
    items = await db.meetings.find(query, {'_id': 0}).sort('start_time', 1).to_list(1000)
    return [Meeting(**parse_meeting_from_mongo(i)) for i in items]


@api.put("/meetings/{meeting_id}", response_model=Meeting)
async def update_meeting(meeting_id: str, payload: MeetingUpdate):
    existing = await db.meetings.find_one({"id": meeting_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meeting not found")

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if 'date' in updates:
        updates['date'] = validate_date_str(updates['date'])
    if 'start_time' in updates:
        updates['start_time'] = validate_time_str(updates['start_time'])
    if 'end_time' in updates:
        updates['end_time'] = validate_time_str(updates['end_time'])
    if 'participants' in updates and updates['participants'] is not None:
        norm_parts = []
        for p in updates['participants']:
            pl = p.strip().lower()
            if pl not in ['shruti', 'annagha', 'admin']:
                raise HTTPException(status_code=400, detail="participants must be any of Shruti, Annagha, Admin")
            norm_parts.append(pl)
        updates['participants'] = norm_parts
        # Reset attendance for new set to pending for unknowns
        new_att = {p: existing.get('attendance', {}).get(p, 'pending') for p in norm_parts}
        updates['attendance'] = new_att

    merged = {**existing, **updates}
    if merged.get('end_time') and merged.get('start_time') and merged['end_time'] <= merged['start_time']:
        raise HTTPException(status_code=400, detail="end_time must be after start_time")

    merged['updated_at'] = now_iso()
    await db.meetings.update_one({"id": meeting_id}, {"$set": prepare_meeting_for_mongo(merged)})
    out = await db.meetings.find_one({"id": meeting_id}, {"_id": 0})
    return Meeting(**parse_meeting_from_mongo(out))


@api.post("/meetings/{meeting_id}/mark-attended", response_model=Meeting)
async def mark_meeting_attended(meeting_id: str, user: Literal['Shruti', 'Annagha', 'Admin']):
    existing = await db.meetings.find_one({"id": meeting_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meeting not found")
    key = user.lower()
    if key not in existing.get('attendance', {}):
        raise HTTPException(status_code=400, detail="User is not a participant of this meeting")
    existing['attendance'][key] = 'attended'
    # Set overall status if all attended
    att_vals = list(existing['attendance'].values())
    if att_vals and all(v == 'attended' for v in att_vals):
        existing['status'] = 'attended'
    existing['updated_at'] = now_iso()
    await db.meetings.update_one({"id": meeting_id}, {"$set": existing})
    out = await db.meetings.find_one({"id": meeting_id}, {"_id": 0})
    return Meeting(**parse_meeting_from_mongo(out))


@api.post("/meetings/{meeting_id}/mark-missed", response_model=Meeting)
async def mark_meeting_missed(meeting_id: str, user: Literal['Shruti', 'Annagha', 'Admin']):
    existing = await db.meetings.find_one({"id": meeting_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meeting not found")
    key = user.lower()
    if key not in existing.get('attendance', {}):
        raise HTTPException(status_code=400, detail="User is not a participant of this meeting")
    existing['attendance'][key] = 'missed'
    existing['status'] = 'missed'
    existing['updated_at'] = now_iso()
    await db.meetings.update_one({"id": meeting_id}, {"$set": existing})
    out = await db.meetings.find_one({"id": meeting_id}, {"_id": 0})
    return Meeting(**parse_meeting_from_mongo(out))


@api.delete("/meetings/{meeting_id}")
async def delete_meeting(meeting_id: str):
    res = await db.meetings.delete_one({"id": meeting_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return {"ok": True}


# ========== SUMMARY ==========
class DaySummary(BaseModel):
    user: Literal['Shruti', 'Annagha']
    date: str
    pending_tasks: List[Task]
    completed_tasks: List[Task]
    deleted_tasks: List[Task]
    scheduled_meetings: List[Meeting]
    attended_meetings: List[Meeting]
    missed_meetings: List[Meeting]
    conflicts: List[Dict[str, str]]  # [{"meeting_a": id, "meeting_b": id}]


@api.get("/summary", response_model=DaySummary)
async def summary(user: Literal['Shruti', 'Annagha'], date: str):
    date = validate_date_str(date)
    u_l = user.lower()

    # Tasks grouped by status
    all_tasks = await db.tasks.find({"assigned_to": u_l, "date": date}, {'_id': 0}).to_list(1000)
    p = [Task(**parse_task_from_mongo(t)) for t in all_tasks if t.get('status') == 'pending']
    c = [Task(**parse_task_from_mongo(t)) for t in all_tasks if t.get('status') == 'done']
    d = [Task(**parse_task_from_mongo(t)) for t in all_tasks if t.get('status') == 'deleted']

    # Meetings by user
    all_meetings = await db.meetings.find({"participants": {"$in": [u_l]}, "date": date}, {'_id': 0}).sort('start_time', 1).to_list(1000)
    sched, attend, miss = [], [], []
    for m in all_meetings:
        att_map = m.get('attendance', {})
        status_for_user = att_map.get(u_l, 'pending')
        mm = Meeting(**parse_meeting_from_mongo(m))
        if status_for_user == 'attended':
            attend.append(mm)
        elif status_for_user == 'missed':
            miss.append(mm)
        else:
            sched.append(mm)

    # Conflicts detection among meetings for this user
    def to_minutes(t: str) -> int:
        hh, mm = [int(x) for x in t.split(':')]
        return hh * 60 + mm

    conflicts = []
    meetings_sorted = sorted(all_meetings, key=lambda x: x['start_time'])
    for i in range(len(meetings_sorted)):
        a = meetings_sorted[i]
        a_start, a_end = to_minutes(a['start_time']), to_minutes(a['end_time'])
        for j in range(i + 1, len(meetings_sorted)):
            b = meetings_sorted[j]
            b_start, b_end = to_minutes(b['start_time']), to_minutes(b['end_time'])
            if b_start < a_end and a_start < b_end:  # overlap
                conflicts.append({"meeting_a": a['id'], "meeting_b": b['id']})

    return DaySummary(
        user=user,
        date=date,
        pending_tasks=p,
        completed_tasks=c,
        deleted_tasks=d,
        scheduled_meetings=[Meeting(**parse_meeting_from_mongo(m)) for m in [x for x in all_meetings if x not in [am.model_dump() for am in attend + miss]] if m.get('attendance', {}).get(u_l, 'pending') == 'pending'],
        attended_meetings=attend,
        missed_meetings=miss,
        conflicts=conflicts,
    )


# Mount router
app.include_router(api)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
