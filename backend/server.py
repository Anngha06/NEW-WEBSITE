from fastapi import FastAPI, APIRouter, HTTPException, Query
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
USERS = ["admin", "shruti", "annagha", "laxman"]

TaskPriority = Literal['low', 'medium', 'high']
TaskStatus = Literal['pending', 'done', 'deleted']
MeetingStatus = Literal['scheduled', 'attended', 'missed']

# Collab enums
CollabType = Literal['Fest', 'Hackathon', 'Workshop', 'Placement Session', 'Tech Club', 'Normal Collab']
MoUStatus = Literal['Signed', 'In Discussion', 'Delayed (Institute Side)', 'Not Applicable']
StatusColorTag = Literal['Signed', 'Discussion', 'Delayed', 'Completed']
MonetaryStatus = Literal['Yes', 'No', 'Pending']
InstituteType = Literal['Tier-1', 'Tier-2', 'Private', 'Govt']

# Investor enums
InvestorStage = Literal['Reached Out', 'Call Done', 'Deck Shared', 'Follow-Up', 'In Negotiation', 'Closed']
InvestorType = Literal['Angel', 'VC', 'Incubator', 'CSR', 'Government']
StatusTag = Literal['Active', 'Pending', 'Inactive']

# Tech issue enums
IssueCategory = Literal['Frontend', 'Backend', 'UI/UX', 'GSAP Animation', 'Platform Logic', 'Dashboard', 'Integration']
IssuePriority = Literal['Low', 'Medium', 'High', 'Critical']
IssueStatus = Literal['Pending', 'In Progress', 'Resolved', 'Deferred']

# General task enums
GeneralCategory = Literal['Marketing', 'Content', 'Operations', 'Design', 'Finance', 'Miscellaneous']
GeneralStatus = Literal['To-Do', 'In Progress', 'Completed', 'On Hold']
GeneralPriority = Literal['Low', 'Medium', 'High']


INDIA_STATES = [
    'Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka','Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura','Uttar Pradesh','Uttarakhand','West Bengal','Delhi','Jammu and Kashmir','Ladakh','Puducherry','Chandigarh','Andaman and Nicobar','Dadra and Nagar Haveli and Daman and Diu','Lakshadweep']


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def validate_time_str(t: str) -> str:
    try:
        hh, mm = t.split(':')
        hh_i, mm_i = int(hh), int(mm)
        if hh_i < 0 or hh_i > 23 or mm_i < 0 or mm_i > 59:
            raise ValueError
        return f"{hh_i:02d}:{mm_i:02d}"
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid time format (HH:MM) -> {t}")


def validate_date_str(d: str) -> str:
    try:
        # Ensure date-only input
        dt = datetime.fromisoformat(d)
        if len(d) != 10:
            raise ValueError
        return d
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid date format (YYYY-MM-DD) -> {d}")


# ========== MODELS (StatusCheck, Tasks, Meetings remain) ==========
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
    date: str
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
    date: str
    start_time: str
    end_time: str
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


# ========== NEW MODELS ==========
class HistoryEntry(BaseModel):
    timestamp: str = Field(default_factory=now_iso)
    actor: Optional[str] = None
    action: Optional[str] = None
    note: Optional[str] = None


class Collaboration(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    institute_name: str
    event_name: Optional[str] = None
    collab_type: Optional[CollabType] = None
    event_start_date: Optional[str] = None
    event_end_date: Optional[str] = None
    event_link: Optional[str] = None
    poc_names: List[str] = []
    poc_contacts: Optional[str] = None
    designation_department: Optional[str] = None
    mou_status: Optional[MoUStatus] = None
    mou_link: Optional[str] = None
    deliverables_aceint: Optional[str] = None
    deliverables_institute: Optional[str] = None
    branding_done: bool = False
    collab_post_instagram_enabled: bool = False
    collab_post_instagram_url: Optional[str] = None
    collab_post_linkedin_enabled: bool = False
    collab_post_linkedin_url: Optional[str] = None
    monetary_involvement_status: Optional[MonetaryStatus] = None
    monetary_remarks: Optional[str] = None
    remarks: Optional[str] = None
    next_follow_up_date: Optional[str] = None
    proof_upload_links: List[str] = []
    testimonials: int = 0
    status_color_tag: Optional[StatusColorTag] = None
    assigned_owner: Optional[str] = None
    follow_up_history: List[HistoryEntry] = []
    institute_type: Optional[InstituteType] = None
    region_state: Optional[str] = None
    goodies_sent: bool = False
    credit_allocation_done: bool = False
    post_event_deliverables_pending: Optional[Literal['Testimonials','Photos','Certificates','None']] = None
    last_reminder_by: Optional[str] = None
    last_reminder_on: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class CollaborationUpdate(BaseModel):
    institute_name: Optional[str] = None
    event_name: Optional[str] = None
    collab_type: Optional[CollabType] = None
    event_start_date: Optional[str] = None
    event_end_date: Optional[str] = None
    event_link: Optional[str] = None
    poc_names: Optional[List[str]] = None
    poc_contacts: Optional[str] = None
    designation_department: Optional[str] = None
    mou_status: Optional[MoUStatus] = None
    mou_link: Optional[str] = None
    deliverables_aceint: Optional[str] = None
    deliverables_institute: Optional[str] = None
    branding_done: Optional[bool] = None
    collab_post_instagram_enabled: Optional[bool] = None
    collab_post_instagram_url: Optional[str] = None
    collab_post_linkedin_enabled: Optional[bool] = None
    collab_post_linkedin_url: Optional[str] = None
    monetary_involvement_status: Optional[MonetaryStatus] = None
    monetary_remarks: Optional[str] = None
    remarks: Optional[str] = None
    next_follow_up_date: Optional[str] = None
    proof_upload_links: Optional[List[str]] = None
    testimonials: Optional[int] = None
    status_color_tag: Optional[StatusColorTag] = None
    assigned_owner: Optional[str] = None
    follow_up_history: Optional[List[HistoryEntry]] = None
    institute_type: Optional[InstituteType] = None
    region_state: Optional[str] = None
    goodies_sent: Optional[bool] = None
    credit_allocation_done: Optional[bool] = None
    post_event_deliverables_pending: Optional[Literal['Testimonials','Photos','Certificates','None']] = None
    last_reminder_by: Optional[str] = None
    last_reminder_on: Optional[str] = None


class Investor(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    investor_name: str
    organization_name: Optional[str] = None
    link_url: Optional[str] = None
    contact_info: Optional[str] = None
    stage: Optional[InvestorStage] = None
    last_meeting_date: Optional[str] = None
    next_meeting_date: Optional[str] = None
    meeting_link_url: Optional[str] = None
    notes: Optional[str] = None
    documents_links: List[str] = []
    investor_type: Optional[InvestorType] = None
    investment_range_lakhs: Optional[float] = None
    status_tag: Optional[StatusTag] = None
    follow_up_history: List[HistoryEntry] = []
    owner: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class InvestorUpdate(BaseModel):
    investor_name: Optional[str] = None
    organization_name: Optional[str] = None
    link_url: Optional[str] = None
    contact_info: Optional[str] = None
    stage: Optional[InvestorStage] = None
    last_meeting_date: Optional[str] = None
    next_meeting_date: Optional[str] = None
    meeting_link_url: Optional[str] = None
    notes: Optional[str] = None
    documents_links: Optional[List[str]] = None
    investor_type: Optional[InvestorType] = None
    investment_range_lakhs: Optional[float] = None
    status_tag: Optional[StatusTag] = None
    follow_up_history: Optional[List[HistoryEntry]] = None
    owner: Optional[str] = None


class TechIssue(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    category: Optional[IssueCategory] = None
    description: Optional[str] = None
    priority: Optional[IssuePriority] = None
    assigned_dev: Optional[str] = None
    reported_by: Optional[str] = None
    status: Optional[IssueStatus] = None
    date_added: str = Field(default_factory=lambda: now_iso()[0:10])
    expected_resolution_date: Optional[str] = None
    proof_links: List[str] = []
    remarks: Optional[str] = None
    is_feature_request: bool = False
    integration_link: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class TechIssueUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[IssueCategory] = None
    description: Optional[str] = None
    priority: Optional[IssuePriority] = None
    assigned_dev: Optional[str] = None
    reported_by: Optional[str] = None
    status: Optional[IssueStatus] = None
    date_added: Optional[str] = None
    expected_resolution_date: Optional[str] = None
    proof_links: Optional[List[str]] = None
    remarks: Optional[str] = None
    is_feature_request: Optional[bool] = None
    integration_link: Optional[str] = None


class GeneralTask(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    category: Optional[GeneralCategory] = None
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[GeneralStatus] = None
    attachments_links: List[str] = []
    priority: Optional[GeneralPriority] = None
    remarks: Optional[str] = None
    completion_proof_link: Optional[str] = None
    recurring: bool = False
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class GeneralTaskUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[GeneralCategory] = None
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[GeneralStatus] = None
    attachments_links: Optional[List[str]] = None
    priority: Optional[GeneralPriority] = None
    remarks: Optional[str] = None
    completion_proof_link: Optional[str] = None
    recurring: Optional[bool] = None


# ========== TRANSFORMS ==========

def prepare_common(doc: dict) -> dict:
    d = doc.copy()
    d['updated_at'] = now_iso()
    if 'created_at' not in d:
        d['created_at'] = now_iso()
    return d


def prepare_task_for_mongo(data: dict) -> dict:
    d = data.copy()
    if d.get('assigned_to'):
        d['assigned_to'] = d['assigned_to'].lower()
    d['updated_at'] = now_iso()
    if 'created_at' not in d:
        d['created_at'] = now_iso()
    return d


def parse_task_from_mongo(item: dict) -> dict:
    if not item:
        return item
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
    d['participants'] = [p.lower() for p in d.get('participants', [])]
    d['status'] = d.get('status', 'scheduled')
    if 'attendance' not in d or not d['attendance']:
        d['attendance'] = {p: 'pending' for p in d['participants'] if p in ['shruti','annagha','admin']}
    d['updated_at'] = now_iso()
    if 'created_at' not in d:
        d['created_at'] = now_iso()
    return d


def parse_meeting_from_mongo(item: dict) -> dict:
    if not item:
        return item
    if 'participants' in item:
        item['participants'] = [p.capitalize() for p in item['participants']]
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
    if data['assigned_to'] not in ['Shruti','Annagha']:
        raise HTTPException(status_code=400, detail="assigned_to must be Shruti or Annagha")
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
        if at not in ['shruti','annagha']:
            raise HTTPException(status_code=400, detail="assigned_to must be shruti|annagha")
        query['assigned_to'] = at
    if status:
        if status not in ['pending','done','deleted']:
            raise HTTPException(status_code=400, detail="status must be pending|done|deleted")
        query['status'] = status
    items = await db.tasks.find(query, {'_id': 0}).sort('created_at', -1).to_list(1000)
    return [Task(**parse_task_from_mongo(i)) for i in items]


@api.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: str, payload: TaskUpdate):
    existing = await db.tasks.find_one({"id": task_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.tasks.update_one({"id": task_id}, {"$set": prepare_task_for_mongo(merged)})
    out = await db.tasks.find_one({"id": task_id}, {'_id': 0})
    return Task(**parse_task_from_mongo(out))


@api.post("/tasks/{task_id}/mark-done", response_model=Task)
async def mark_task_done(task_id: str):
    existing = await db.tasks.find_one({"id": task_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")
    existing['status'] = 'done'
    existing['updated_at'] = now_iso()
    await db.tasks.update_one({"id": task_id}, {"$set": existing})
    out = await db.tasks.find_one({"id": task_id}, {'_id': 0})
    return Task(**parse_task_from_mongo(out))


@api.post("/tasks/{task_id}/mark-deleted", response_model=Task)
async def mark_task_deleted(task_id: str):
    existing = await db.tasks.find_one({"id": task_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")
    existing['status'] = 'deleted'
    existing['updated_at'] = now_iso()
    await db.tasks.update_one({"id": task_id}, {"$set": existing})
    out = await db.tasks.find_one({"id": task_id}, {'_id': 0})
    return Task(**parse_task_from_mongo(out))


# ========== MEETINGS ==========
@api.post("/meetings", response_model=Meeting)
async def create_meeting(payload: MeetingBase):
    data = payload.model_dump()
    data['date'] = validate_date_str(data['date'])
    data['start_time'] = validate_time_str(data['start_time'])
    data['end_time'] = validate_time_str(data['end_time'])
    if data['end_time'] <= data['start_time']:
        raise HTTPException(status_code=400, detail="end_time must be after start_time")
    norm_parts = []
    for p in data['participants']:
        pl = p.strip().lower()
        if pl not in ['shruti','annagha','admin']:
            raise HTTPException(status_code=400, detail="participants must be any of Shruti, Annagha, Admin")
        norm_parts.append(pl)
    data['participants'] = norm_parts
    meeting = Meeting(**{**data, 'participants': [p.capitalize() for p in norm_parts]})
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
        if pl not in ['shruti','annagha','admin']:
            raise HTTPException(status_code=400, detail="participant must be shruti|annagha|admin")
        query['participants'] = {"$in": [pl]}
    if status:
        if status not in ['scheduled','attended','missed']:
            raise HTTPException(status_code=400, detail="status must be scheduled|attended|missed")
        query['status'] = status
    items = await db.meetings.find(query, {'_id': 0}).sort('start_time', 1).to_list(1000)
    return [Meeting(**parse_meeting_from_mongo(i)) for i in items]


@api.put("/meetings/{meeting_id}", response_model=Meeting)
async def update_meeting(meeting_id: str, payload: MeetingUpdate):
    existing = await db.meetings.find_one({"id": meeting_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meeting not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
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
            if pl not in ['shruti','annagha','admin']:
                raise HTTPException(status_code=400, detail="participants must be any of Shruti, Annagha, Admin")
            norm_parts.append(pl)
        updates['participants'] = norm_parts
        new_att = {p: existing.get('attendance', {}).get(p, 'pending') for p in norm_parts}
        updates['attendance'] = new_att
    merged = {**existing, **updates}
    if merged.get('end_time') and merged.get('start_time') and merged['end_time'] <= merged['start_time']:
        raise HTTPException(status_code=400, detail="end_time must be after start_time")
    merged['updated_at'] = now_iso()
    await db.meetings.update_one({"id": meeting_id}, {"$set": prepare_meeting_for_mongo(merged)})
    out = await db.meetings.find_one({"id": meeting_id}, {'_id': 0})
    return Meeting(**parse_meeting_from_mongo(out))


@api.post("/meetings/{meeting_id}/mark-attended", response_model=Meeting)
async def mark_meeting_attended(meeting_id: str, user: Literal['Shruti','Annagha','Admin']):
    existing = await db.meetings.find_one({"id": meeting_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meeting not found")
    key = user.lower()
    if key not in existing.get('attendance', {}):
        raise HTTPException(status_code=400, detail="User is not a participant of this meeting")
    existing['attendance'][key] = 'attended'
    if all(v == 'attended' for v in existing['attendance'].values()):
        existing['status'] = 'attended'
    existing['updated_at'] = now_iso()
    await db.meetings.update_one({"id": meeting_id}, {"$set": existing})
    out = await db.meetings.find_one({"id": meeting_id}, {'_id': 0})
    return Meeting(**parse_meeting_from_mongo(out))


@api.post("/meetings/{meeting_id}/mark-missed", response_model=Meeting)
async def mark_meeting_missed(meeting_id: str, user: Literal['Shruti','Annagha','Admin']):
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
    out = await db.meetings.find_one({"id": meeting_id}, {'_id': 0})
    return Meeting(**parse_meeting_from_mongo(out))


@api.delete("/meetings/{meeting_id}")
async def delete_meeting(meeting_id: str):
    res = await db.meetings.delete_one({"id": meeting_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return {"ok": True}


# ========== DAY SUMMARY ==========
class DaySummary(BaseModel):
    user: Literal['Shruti','Annagha']
    date: str
    pending_tasks: List[Task]
    completed_tasks: List[Task]
    deleted_tasks: List[Task]
    scheduled_meetings: List[Meeting]
    attended_meetings: List[Meeting]
    missed_meetings: List[Meeting]
    conflicts: List[Dict[str, str]]


@api.get("/summary", response_model=DaySummary)
async def summary(user: Literal['Shruti','Annagha'], date: str):
    date = validate_date_str(date)
    u_l = user.lower()
    all_tasks = await db.tasks.find({"assigned_to": u_l, "date": date}, {'_id': 0}).to_list(1000)
    p = [Task(**parse_task_from_mongo(t)) for t in all_tasks if t.get('status') == 'pending']
    c = [Task(**parse_task_from_mongo(t)) for t in all_tasks if t.get('status') == 'done']
    d = [Task(**parse_task_from_mongo(t)) for t in all_tasks if t.get('status') == 'deleted']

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
            if b_start < a_end and a_start < b_end:
                conflicts.append({"meeting_a": a['id'], "meeting_b": b['id']})

    return DaySummary(
        user=user,
        date=date,
        pending_tasks=p,
        completed_tasks=c,
        deleted_tasks=d,
        scheduled_meetings=sched,
        attended_meetings=attend,
        missed_meetings=miss,
        conflicts=conflicts,
    )


# ========== NEW MODULE ENDPOINTS ==========
# ---- Options ----
@api.get("/options")
async def get_options():
    return {
        "owners": ["Shruti","Annagha","Laxman","Admin"],
        "collab_types": list(CollabType.__args__),
        "mou_statuses": list(MoUStatus.__args__),
        "status_color_tags": list(StatusColorTag.__args__),
        "monetary_statuses": list(MonetaryStatus.__args__),
        "institute_types": list(InstituteType.__args__),
        "states": INDIA_STATES,
        "investor_stages": list(InvestorStage.__args__),
        "investor_types": list(InvestorType.__args__),
        "status_tags": list(StatusTag.__args__),
        "issue_categories": list(IssueCategory.__args__),
        "issue_priorities": list(IssuePriority.__args__),
        "issue_statuses": list(IssueStatus.__args__),
        "general_categories": list(GeneralCategory.__args__),
        "general_statuses": list(GeneralStatus.__args__),
        "general_priorities": list(GeneralPriority.__args__),
    }


# ---- Collaborations ----
@api.post("/collabs", response_model=Collaboration)
async def create_collab(payload: Collaboration):
    doc = prepare_common(payload.model_dump())
    # Validate dates if present
    if doc.get('event_start_date'):
        doc['event_start_date'] = validate_date_str(doc['event_start_date'])
    if doc.get('event_end_date'):
        doc['event_end_date'] = validate_date_str(doc['event_end_date'])
    if doc.get('next_follow_up_date'):
        doc['next_follow_up_date'] = validate_date_str(doc['next_follow_up_date'])
    await db.collabs.insert_one(doc)
    return Collaboration(**doc)


@api.get("/collabs", response_model=List[Collaboration])
async def list_collabs(
    search: Optional[str] = None,
    mou_status: Optional[str] = None,
    collab_type: Optional[str] = None,
    monetary: Optional[str] = None,
    owner: Optional[str] = None,
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = None,
):
    query: Dict = {}
    if search:
        query['$or'] = [
            {"institute_name": {"$regex": search, "$options": "i"}},
            {"event_name": {"$regex": search, "$options": "i"}}
        ]
    if mou_status:
        query['mou_status'] = mou_status
    if collab_type:
        query['collab_type'] = collab_type
    if monetary:
        query['monetary_involvement_status'] = monetary
    if owner:
        query['assigned_owner'] = owner
    # month/year filter over start_date if provided
    if month or year:
        # naive: store string YYYY-MM-DD and filter via regex
        if month and year:
            query['event_start_date'] = {"$regex": f"^{year}-{month:02d}-"}
        elif year:
            query['event_start_date'] = {"$regex": f"^{year}-"}
    items = await db.collabs.find(query, {'_id': 0}).sort('updated_at', -1).to_list(2000)
    return [Collaboration(**i) for i in items]


@api.get("/collabs/{cid}", response_model=Collaboration)
async def get_collab(cid: str):
    item = await db.collabs.find_one({"id": cid}, {'_id': 0})
    if not item:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    return Collaboration(**item)


@api.put("/collabs/{cid}", response_model=Collaboration)
async def update_collab(cid: str, payload: CollaborationUpdate):
    existing = await db.collabs.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    for k in ['event_start_date','event_end_date','next_follow_up_date']:
        if updates.get(k):
            updates[k] = validate_date_str(updates[k])
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.collabs.update_one({"id": cid}, {"$set": merged})
    out = await db.collabs.find_one({"id": cid}, {'_id': 0})
    return Collaboration(**out)


class CollabQuickUpdate(BaseModel):
    actor: Optional[str] = None
    mou_status: Optional[MoUStatus] = None
    next_follow_up_date: Optional[str] = None
    remarks: Optional[str] = None
    assigned_owner: Optional[str] = None
    status_color_tag: Optional[StatusColorTag] = None
    monetary_involvement_status: Optional[MonetaryStatus] = None


@api.post("/collabs/{cid}/quick-update", response_model=Collaboration)
async def quick_update_collab(cid: str, payload: CollabQuickUpdate):
    existing = await db.collabs.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    if updates.get('next_follow_up_date'):
        updates['next_follow_up_date'] = validate_date_str(updates['next_follow_up_date'])
    hist = existing.get('follow_up_history', [])
    hist.append(HistoryEntry(actor=payload.actor, action='quick-update', note='auto').model_dump())
    updates['follow_up_history'] = hist
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.collabs.update_one({"id": cid}, {"$set": merged})
    out = await db.collabs.find_one({"id": cid}, {'_id': 0})
    return Collaboration(**out)


# ---- Investors ----
@api.post("/investors", response_model=Investor)
async def create_investor(payload: Investor):
    doc = prepare_common(payload.model_dump())
    for k in ['last_meeting_date','next_meeting_date']:
        if doc.get(k):
            doc[k] = validate_date_str(doc[k])
    await db.investors.insert_one(doc)
    return Investor(**doc)


@api.get("/investors", response_model=List[Investor])
async def list_investors(search: Optional[str] = None, investor_type: Optional[str] = None, stage: Optional[str] = None, owner: Optional[str] = None):
    query: Dict = {}
    if search:
        query['$or'] = [
            {"investor_name": {"$regex": search, "$options": "i"}},
            {"organization_name": {"$regex": search, "$options": "i"}}
        ]
    if investor_type:
        query['investor_type'] = investor_type
    if stage:
        query['stage'] = stage
    if owner:
        query['owner'] = owner
    items = await db.investors.find(query, {'_id': 0}).sort('updated_at', -1).to_list(2000)
    return [Investor(**i) for i in items]


@api.put("/investors/{iid}", response_model=Investor)
async def update_investor(iid: str, payload: InvestorUpdate):
    existing = await db.investors.find_one({"id": iid})
    if not existing:
        raise HTTPException(status_code=404, detail="Investor not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    for k in ['last_meeting_date','next_meeting_date']:
        if updates.get(k):
            updates[k] = validate_date_str(updates[k])
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.investors.update_one({"id": iid}, {"$set": merged})
    out = await db.investors.find_one({"id": iid}, {'_id': 0})
    return Investor(**out)


class InvestorQuickUpdate(BaseModel):
    actor: Optional[str] = None
    stage: Optional[InvestorStage] = None
    next_meeting_date: Optional[str] = None
    notes: Optional[str] = None


@api.post("/investors/{iid}/quick-update", response_model=Investor)
async def quick_update_investor(iid: str, payload: InvestorQuickUpdate):
    existing = await db.investors.find_one({"id": iid})
    if not existing:
        raise HTTPException(status_code=404, detail="Investor not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    if updates.get('next_meeting_date'):
        updates['next_meeting_date'] = validate_date_str(updates['next_meeting_date'])
    hist = existing.get('follow_up_history', [])
    hist.append(HistoryEntry(actor=payload.actor, action='quick-update', note='auto').model_dump())
    updates['follow_up_history'] = hist
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.investors.update_one({"id": iid}, {"$set": merged})
    out = await db.investors.find_one({"id": iid}, {'_id': 0})
    return Investor(**out)


# ---- Tech Issues ----
@api.post("/tech-issues", response_model=TechIssue)
async def create_issue(payload: TechIssue):
    doc = prepare_common(payload.model_dump())
    if doc.get('expected_resolution_date'):
        doc['expected_resolution_date'] = validate_date_str(doc['expected_resolution_date'])
    await db.tech_issues.insert_one(doc)
    return TechIssue(**doc)


@api.get("/tech-issues", response_model=List[TechIssue])
async def list_issues(search: Optional[str] = None, priority: Optional[str] = None, status: Optional[str] = None, category: Optional[str] = None):
    query: Dict = {}
    if search:
        query['$or'] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    if priority:
        query['priority'] = priority
    if status:
        query['status'] = status
    if category:
        query['category'] = category
    items = await db.tech_issues.find(query, {'_id': 0}).sort('updated_at', -1).to_list(2000)
    return [TechIssue(**i) for i in items]


@api.put("/tech-issues/{tid}", response_model=TechIssue)
async def update_issue(tid: str, payload: TechIssueUpdate):
    existing = await db.tech_issues.find_one({"id": tid})
    if not existing:
        raise HTTPException(status_code=404, detail="Tech issue not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    if updates.get('expected_resolution_date'):
        updates['expected_resolution_date'] = validate_date_str(updates['expected_resolution_date'])
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.tech_issues.update_one({"id": tid}, {"$set": merged})
    out = await db.tech_issues.find_one({"id": tid}, {'_id': 0})
    return TechIssue(**out)


class IssueQuickUpdate(BaseModel):
    priority: Optional[IssuePriority] = None
    status: Optional[IssueStatus] = None


@api.post("/tech-issues/{tid}/quick-update", response_model=TechIssue)
async def quick_update_issue(tid: str, payload: IssueQuickUpdate):
    existing = await db.tech_issues.find_one({"id": tid})
    if not existing:
        raise HTTPException(status_code=404, detail="Tech issue not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.tech_issues.update_one({"id": tid}, {"$set": merged})
    out = await db.tech_issues.find_one({"id": tid}, {'_id': 0})
    return TechIssue(**out)


# ---- General Tasks ----
@api.post("/general-tasks", response_model=GeneralTask)
async def create_general_task(payload: GeneralTask):
    doc = prepare_common(payload.model_dump())
    if doc.get('due_date'):
        doc['due_date'] = validate_date_str(doc['due_date'])
    await db.general_tasks.insert_one(doc)
    return GeneralTask(**doc)


@api.get("/general-tasks", response_model=List[GeneralTask])
async def list_general_tasks(search: Optional[str] = None, assigned_to: Optional[str] = None, status: Optional[str] = None, due_date: Optional[str] = None):
    query: Dict = {}
    if search:
        query['$or'] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    if assigned_to:
        query['assigned_to'] = assigned_to
    if status:
        query['status'] = status
    if due_date:
        query['due_date'] = validate_date_str(due_date)
    items = await db.general_tasks.find(query, {'_id': 0}).sort('updated_at', -1).to_list(2000)
    return [GeneralTask(**i) for i in items]


@api.put("/general-tasks/{gid}", response_model=GeneralTask)
async def update_general_task(gid: str, payload: GeneralTaskUpdate):
    existing = await db.general_tasks.find_one({"id": gid})
    if not existing:
        raise HTTPException(status_code=404, detail="General task not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    if updates.get('due_date'):
        updates['due_date'] = validate_date_str(updates['due_date'])
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.general_tasks.update_one({"id": gid}, {"$set": merged})
    out = await db.general_tasks.find_one({"id": gid}, {'_id': 0})
    return GeneralTask(**out)


class GeneralQuickUpdate(BaseModel):
    status: Optional[GeneralStatus] = None
    priority: Optional[GeneralPriority] = None


@api.post("/general-tasks/{gid}/quick-update", response_model=GeneralTask)
async def quick_update_general_task(gid: str, payload: GeneralQuickUpdate):
    existing = await db.general_tasks.find_one({"id": gid})
    if not existing:
        raise HTTPException(status_code=404, detail="General task not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    await db.general_tasks.update_one({"id": gid}, {"$set": merged})
    out = await db.general_tasks.find_one({"id": gid}, {'_id': 0})
    return GeneralTask(**out)


# ---- Admin Overview ----
class AdminSummary(BaseModel):
    total_collaborations: int
    total_mou_signed: int
    events_this_month: int
    pending_deliverables: int
    investor_active_conversations: int
    investor_decks_shared: int
    calls_this_week: int
    total_expected_investment: float
    bugs_resolved_this_week: int


@api.get("/admin/summary", response_model=AdminSummary)
async def admin_summary():
    # Collaborations
    total_collabs = await db.collabs.count_documents({})
    total_signed = await db.collabs.count_documents({"mou_status": 'Signed'})
    now = datetime.now(timezone.utc)
    ym_regex = f"^{now.year}-{now.month:02d}-"
    events_month = await db.collabs.count_documents({"event_start_date": {"$regex": ym_regex}})
    pending_deliv = await db.collabs.count_documents({"post_event_deliverables_pending": {"$ne": 'None', "$exists": True}})
    # Investors
    investor_active = await db.investors.count_documents({"status_tag": 'Active'})
    decks_shared = await db.investors.count_documents({"stage": 'Deck Shared'})
    # next meeting within 7 days (simple regex match on date strings)
    from datetime import timedelta
    week_regexes = []
    for i in range(7):
        d = (now + timedelta(days=i)).date().isoformat()
        week_regexes.append(d)
    calls_week = await db.investors.count_documents({"next_meeting_date": {"$in": week_regexes}})
    # expected investment sum
    inv_cursor = db.investors.find({"investment_range_lakhs": {"$ne": None}}, {"investment_range_lakhs": 1, "_id": 0})
    expected_sum = 0.0
    async for r in inv_cursor:
        expected_sum += float(r.get('investment_range_lakhs', 0) or 0)
    # Tech issues (resolved in last 7 days)
    start_week = (now - timedelta(days=7)).isoformat()
    bugs_resolved = await db.tech_issues.count_documents({"status": 'Resolved', "updated_at": {"$gte": start_week}})
    return AdminSummary(
        total_collaborations=total_collabs,
        total_mou_signed=total_signed,
        events_this_month=events_month,
        pending_deliverables=pending_deliv,
        investor_active_conversations=investor_active,
        investor_decks_shared=decks_shared,
        calls_this_week=calls_week,
        total_expected_investment=expected_sum,
        bugs_resolved_this_week=bugs_resolved,
    )


# Mount router
app.include_router(api)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
