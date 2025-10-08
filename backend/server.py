from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Literal, Dict
import uuid
from datetime import datetime, timezone

# ========== ENV & DB SETUP ==========
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api = APIRouter(prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ========== HELPERS & ENUMS ==========
TaskPriority = Literal['low', 'medium', 'high']
TaskStatus = Literal['pending', 'done', 'deleted']
MeetingStatus = Literal['scheduled', 'attended', 'missed']

CollabType = Literal['Fest', 'Hackathon', 'Workshop', 'Placement Session', 'Tech Club', 'Normal Collab']
MoUStatus = Literal['Signed', 'In Discussion', 'Delayed (Institute Side)', 'Not Applicable']
StatusColorTag = Literal['Signed', 'Discussion', 'Delayed', 'Completed']
MonetaryStatus = Literal['Yes', 'No', 'Pending']
InstituteType = Literal['Tier-1', 'Tier-2', 'Private', 'Govt']

InvestorStage = Literal['Reached Out', 'Call Done', 'Deck Shared', 'Follow-Up', 'In Negotiation', 'Closed']
InvestorType = Literal['Angel', 'VC', 'Incubator', 'CSR', 'Government']
StatusTag = Literal['Active', 'Pending', 'Inactive']

IssueCategory = Literal['Frontend', 'Backend', 'UI/UX', 'GSAP Animation', 'Platform Logic', 'Dashboard', 'Integration']
IssuePriority = Literal['Low', 'Medium', 'High', 'Critical']
IssueStatus = Literal['Pending', 'In Progress', 'Resolved', 'Deferred']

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
        _ = datetime.fromisoformat(d)
        if len(d) != 10:
            raise ValueError
        return d
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid date format (YYYY-MM-DD) -> {d}")


# ========== MODELS (existing abbreviated) ==========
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
    meeting_url: Optional[str] = None
    lead_link: Optional[str] = None
    pre_notes: Optional[str] = None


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


# Collab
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
    thumbnail_url: Optional[str] = None
    event_id_code: Optional[str] = None
    handled_by: Optional[str] = None
    stage: Optional[str] = None
    stage_comments: Dict[str, List[str]] = {}
    impact_metrics: Dict[str, Optional[float]] = {"participants": None, "college_signups": None, "external_signups": None, "testimonials": None, "post_visibility": None}
    reminder_active: bool = False
    reminder_interval_minutes: int = 60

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
    thumbnail_url: Optional[str] = None
    event_id_code: Optional[str] = None
    handled_by: Optional[str] = None
    stage: Optional[str] = None
    stage_comments: Optional[Dict[str, List[str]]] = None
    impact_metrics: Optional[Dict[str, Optional[float]]] = None
    reminder_active: Optional[bool] = None
    reminder_interval_minutes: Optional[int] = None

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


# Investor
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


# General task board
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


# NEW: POC directory
class POC(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    institute_name: str
    name: str
    designation: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class POCUpdate(BaseModel):
    institute_name: Optional[str] = None
    name: Optional[str] = None
    designation: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None


# ========== TRANSFORMS ==========

def prepare_common(doc: dict) -> dict:
    d = doc.copy()
    d['updated_at'] = now_iso()
    if 'created_at' not in d:
        d['created_at'] = now_iso()
    return d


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


def parse_task_from_mongo(item: dict) -> dict:
    if not item:
        return item
    if 'assigned_to' in item and isinstance(item['assigned_to'], str):
        item['assigned_to'] = item['assigned_to'].capitalize()
    return item


# ========== ROOT & OPTIONS ==========
@api.get("/")
async def root():
    return {"message": "TaskSync API ready"}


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


# ========== TASKS ==========
@api.post("/tasks", response_model=Task)
async def create_task(payload: TaskBase):
    task = Task(**payload.model_dump())
    doc = task.model_dump()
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
    merged = {**existing, **updates, 'updated_at': now_iso()}
    await db.tasks.update_one({"id": task_id}, {"$set": merged})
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
    norm_parts = [p.strip().lower() for p in data['participants']]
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
        query['participants'] = {"$in": [pl]}
    if status:
        query['status'] = status
    items = await db.meetings.find(query, {'_id': 0}).sort('start_time', 1).to_list(1000)
    return [Meeting(**parse_meeting_from_mongo(i)) for i in items]


@api.put("/meetings/{meeting_id}", response_model=Meeting)
async def update_meeting(meeting_id: str, payload: MeetingUpdate):
    existing = await db.meetings.find_one({"id": meeting_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meeting not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    merged = {**existing, **updates, 'updated_at': now_iso()}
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


# ========== COLLABS ==========
@api.post("/collabs", response_model=Collaboration)
async def create_collab(payload: Collaboration):
    doc = prepare_common(payload.model_dump())
    for k in ['event_start_date','event_end_date','next_follow_up_date']:
        if doc.get(k):
            doc[k] = validate_date_str(doc[k])
    # Auto event_id_code if not provided
    if not doc.get('event_id_code'):
        inst = (doc.get('institute_name') or '').upper()
        ev = (doc.get('event_name') or '').upper().replace(' ', '')
        year = (doc.get('event_start_date') or now_iso()[:10])[:4]
        short = ''.join([w[0] for w in inst.split() if w])[:4]
        ev_short = ''.join([w[0:4] for w in ev.split() if w])[:8]
        doc['event_id_code'] = f"ACE-{short}-{ev_short}-{year}"
    await db.collabs.insert_one(doc)
    return Collaboration(**doc)


@api.get("/collabs", response_model=List[Collaboration])
async def list_collabs(search: Optional[str] = None, mou_status: Optional[str] = None, collab_type: Optional[str] = None, monetary: Optional[str] = None, owner: Optional[str] = None, month: Optional[int] = Query(None, ge=1, le=12), year: Optional[int] = None):
    query: Dict = {}
    if search:
        query['$or'] = [{"institute_name": {"$regex": search, "$options": "i"}}, {"event_name": {"$regex": search, "$options": "i"}}]
    if mou_status:
        query['mou_status'] = mou_status
    if collab_type:
        query['collab_type'] = collab_type
    if monetary:
        query['monetary_involvement_status'] = monetary
    if owner:
        query['assigned_owner'] = owner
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
    merged = {**existing, **updates, 'updated_at': now_iso()}
    await db.collabs.update_one({"id": cid}, {"$set": merged})
    out = await db.collabs.find_one({"id": cid}, {'_id': 0})
    return Collaboration(**out)


@api.post("/collabs/{cid}/quick-update", response_model=Collaboration)
async def quick_update_collab(cid: str, payload: Dict):
    existing = await db.collabs.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    updates = {k: v for k,v in payload.items() if v is not None}
    if updates.get('next_follow_up_date'):
        updates['next_follow_up_date'] = validate_date_str(updates['next_follow_up_date'])
    hist = existing.get('follow_up_history', [])
    hist.append(HistoryEntry(actor=payload.get('actor'), action='quick-update', note='auto').model_dump())
    updates['follow_up_history'] = hist
    merged = {**existing, **updates, 'updated_at': now_iso()}
    await db.collabs.update_one({"id": cid}, {"$set": merged})
    out = await db.collabs.find_one({"id": cid}, {'_id': 0})
    return Collaboration(**out)


@api.post("/collabs/{cid}/reminder", response_model=Collaboration)
async def toggle_reminder(cid: str, active: bool):
    existing = await db.collabs.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    existing['reminder_active'] = bool(active)
    existing['last_reminder_on'] = now_iso()
    await db.collabs.update_one({"id": cid}, {"$set": existing})
    out = await db.collabs.find_one({"id": cid}, {'_id': 0})
    return Collaboration(**out)


@api.delete("/collabs/{cid}")
async def delete_collab(cid: str):
    res = await db.collabs.delete_one({"id": cid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    return {"ok": True}


# ========== GENERAL TASKS ==========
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
        query['$or'] = [{"title": {"$regex": search, "$options": "i"}}, {"description": {"$regex": search, "$options": "i"}}]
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
    merged = {**existing, **updates, 'updated_at': now_iso()}
    await db.general_tasks.update_one({"id": gid}, {"$set": merged})
    out = await db.general_tasks.find_one({"id": gid}, {'_id': 0})
    return GeneralTask(**out)


@api.post("/general-tasks/{gid}/quick-update", response_model=GeneralTask)
async def quick_update_general_task(gid: str, payload: Dict):
    existing = await db.general_tasks.find_one({"id": gid})
    if not existing:
        raise HTTPException(status_code=404, detail="General task not found")
    updates = {k: v for k,v in payload.items() if v is not None}
    merged = {**existing, **updates, 'updated_at': now_iso()}
    await db.general_tasks.update_one({"id": gid}, {"$set": merged})
    out = await db.general_tasks.find_one({"id": gid}, {'_id': 0})
    return GeneralTask(**out)


# ========== POC DIRECTORY ==========
@api.post("/pocs", response_model=POC)
async def create_poc(payload: POC):
    doc = prepare_common(payload.model_dump())
    await db.pocs.insert_one(doc)
    return POC(**doc)


@api.get("/pocs", response_model=List[POC])
async def list_pocs(institute_name: Optional[str] = None):
    query: Dict = {}
    if institute_name:
        query['institute_name'] = institute_name
    items = await db.pocs.find(query, {'_id': 0}).sort('updated_at', -1).to_list(2000)
    return [POC(**i) for i in items]


@api.put("/pocs/{pid}", response_model=POC)
async def update_poc(pid: str, payload: POCUpdate):
    existing = await db.pocs.find_one({"id": pid})
    if not existing:
        raise HTTPException(status_code=404, detail="POC not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    merged = {**existing, **updates, 'updated_at': now_iso()}
    await db.pocs.update_one({"id": pid}, {"$set": merged})
    out = await db.pocs.find_one({"id": pid}, {'_id': 0})
    return POC(**out)


@api.delete("/pocs/{pid}")
async def delete_poc(pid: str):
    res = await db.pocs.delete_one({"id": pid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="POC not found")
    return {"ok": True}


# ========== SUMMARY ==========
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


app.include_router(api)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
