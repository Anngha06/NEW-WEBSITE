from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Literal, Dict, Any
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

CurrentStatus = Literal['Prospect','Reached Out','In Discussion','MoU Drafting','MoU Signed','Execution','Completed','Delayed (Institute)','Delayed (Internal)','Lost']
OutcomeStatus = Literal['Deal Won','Deal Lost']
SourceType = Literal['Unstop','Email','Inbound','Referral']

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


# ========== TRANSFORMS ==========

def parse_task_from_mongo(item: dict) -> dict:
    if not item:
        return item
    if 'assigned_to' in item and isinstance(item['assigned_to'], str):
        item['assigned_to'] = item['assigned_to'].capitalize()
    return item


def parse_meeting_from_mongo(item: dict) -> dict:
    if not item:
        return item
    if 'participants' in item:
        item['participants'] = [p.capitalize() for p in item['participants']]
    if 'attendance' in item and isinstance(item['attendance'], dict):
        item['attendance'] = {k.capitalize(): v for k, v in item['attendance'].items()}
    return item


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
    date: str
    priority: TaskPriority = 'medium'


class Task(TaskBase):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: TaskStatus = 'pending'
    post_remark: Optional[str] = None
    post_remark_by: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assigned_to: Optional[Literal['Shruti', 'Annagha']] = None
    date: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    post_remark: Optional[str] = None
    post_remark_by: Optional[str] = None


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
    post_remarks: Dict[str, str] = Field(default_factory=dict)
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
    meeting_url: Optional[str] = None
    lead_link: Optional[str] = None
    pre_notes: Optional[str] = None


class HistoryEntry(BaseModel):
    timestamp: str = Field(default_factory=now_iso)
    actor: Optional[str] = None
    action: Optional[str] = None
    note: Optional[str] = None


class HistoryChange(BaseModel):
    timestamp: str = Field(default_factory=now_iso)
    actor: Optional[str] = None
    field: Optional[str] = None
    old: Optional[Any] = None
    new: Optional[Any] = None
    note: Optional[str] = None


class Collaboration(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    institute_name: str
    event_name: Optional[str] = None
    collab_type: Optional[CollabType] = None
    reached_out_on: Optional[str] = None
    reached_out_by: Optional[str] = None
    event_start_date: Optional[str] = None
    event_end_date: Optional[str] = None
    event_link: Optional[str] = None
    thumbnail_url: Optional[str] = None
    event_id_code: Optional[str] = None
    primary_owner: Optional[Literal['Shruti','Annagha']] = None
    collaborators: List[str] = []
    current_status: Optional[CurrentStatus] = None
    outcome: Optional[OutcomeStatus] = None
    outcome_reason: Optional[str] = None
    source: Optional[SourceType] = None
    monetary_involvement_status: Optional[MonetaryStatus] = None
    monetary_amount: Optional[float] = None
    monetary_remarks: Optional[str] = None
    remarks: Optional[str] = None
    tags: List[str] = []

    # Legacy/supporting fields kept for compatibility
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
    proof_upload_links: List[str] = []
    testimonials: int = 0
    status_color_tag: Optional[StatusColorTag] = None
    assigned_owner: Optional[str] = None
    follow_up_history: List[HistoryEntry] = []
    activity_log: List[HistoryChange] = []
    institute_type: Optional[InstituteType] = None
    region_state: Optional[str] = None
    goodies_sent: bool = False
    credit_allocation_done: bool = False
    post_event_deliverables_pending: Optional[Literal['Testimonials','Photos','Certificates','None']] = None
    last_reminder_by: Optional[str] = None
    last_reminder_on: Optional[str] = None
    my_next_action_text: Optional[str] = None
    my_next_action_due_date: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class CollaborationUpdate(BaseModel):
    institute_name: Optional[str] = None
    event_name: Optional[str] = None
    collab_type: Optional[CollabType] = None
    reached_out_on: Optional[str] = None
    reached_out_by: Optional[str] = None
    event_start_date: Optional[str] = None
    event_end_date: Optional[str] = None
    event_link: Optional[str] = None
    thumbnail_url: Optional[str] = None
    event_id_code: Optional[str] = None
    primary_owner: Optional[Literal['Shruti','Annagha']] = None
    collaborators: Optional[List[str]] = None
    current_status: Optional[CurrentStatus] = None
    outcome: Optional[OutcomeStatus] = None
    outcome_reason: Optional[str] = None
    source: Optional[SourceType] = None
    monetary_involvement_status: Optional[MonetaryStatus] = None
    monetary_amount: Optional[float] = None
    monetary_remarks: Optional[str] = None
    remarks: Optional[str] = None
    tags: Optional[List[str]] = None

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
    post_event_deliverables_pending: Optional[Literal['Testimonials','Photos','Certificates','None']] = None
    last_reminder_by: Optional[str] = None
    last_reminder_on: Optional[str] = None
    my_next_action_text: Optional[str] = None
    my_next_action_due_date: Optional[str] = None


# Investor and GeneralTask models unchanged below (omitted for brevity)

# ========== ROOT & OPTIONS ==========
@api.get("/")
async def root():
    return {"message": "TaskSync API ready"}


@api.get("/options")
async def get_options():
    return {
        "owners": ["Shruti","Annagha","Laxman","Admin"],
        "collab_types": list(CollabType.__args__),
        "collab_statuses": list(CurrentStatus.__args__),
        "collab_outcomes": list(OutcomeStatus.__args__),
        "collab_sources": list(SourceType.__args__),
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
# (keep previous task endpoints; omitted here for brevity)

# ========== MEETINGS ==========
# (keep previous meeting endpoints; omitted here for brevity)

# ========== COLLABS ==========
@api.post("/collabs", response_model=Collaboration)
async def create_collab(payload: Collaboration):
    doc = payload.model_dump()
    # Validate dates
    for k in ['reached_out_on','event_start_date','event_end_date','my_next_action_due_date']:
        if doc.get(k):
            doc[k] = validate_date_str(doc[k])
    if not doc.get('event_id_code'):
        inst = (doc.get('institute_name') or '').upper()
        ev = (doc.get('event_name') or '').upper().replace(' ', '')
        year = (doc.get('event_start_date') or now_iso()[:10])[:4]
        short = ''.join([w[0] for w in inst.split() if w])[:4]
        ev_short = ''.join([w[0:4] for w in ev.split() if w])[:8]
        doc['event_id_code'] = f"ACE-{short}-{ev_short}-{year}"
    doc['created_at'] = now_iso()
    doc['updated_at'] = now_iso()
    await db.collabs.insert_one(doc)
    return Collaboration(**doc)


@api.get("/collabs", response_model=List[Collaboration])
async def list_collabs(
    search: Optional[str] = None,
    mou_status: Optional[str] = None,
    collab_type: Optional[str] = None,
    monetary: Optional[str] = None,
    owner: Optional[str] = None,
    primary_owner: Optional[str] = None,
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
        query['primary_owner'] = owner
    if primary_owner:
        query['primary_owner'] = primary_owner
    if month and year:
        query['event_start_date'] = {"$regex": f"^{year}-{month:02d}-"}
    elif year:
        query['event_start_date'] = {"$regex": f"^{year}-"}
    items = await db.collabs.find(query, {'_id': 0}).sort('updated_at', -1).to_list(2000)
    return [Collaboration(**i) for i in items]


@api.put("/collabs/{cid}", response_model=Collaboration)
async def update_collab(cid: str, payload: CollaborationUpdate):
    existing = await db.collabs.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    for k in ['reached_out_on','event_start_date','event_end_date','my_next_action_due_date']:
        if updates.get(k):
            updates[k] = validate_date_str(updates[k])
    # Build activity log entries for changed fields
    changes: List[HistoryChange] = []
    for k, v in updates.items():
        if existing.get(k) != v:
            changes.append(HistoryChange(field=k, old=existing.get(k), new=v, actor=payload.__dict__.get('actor') if hasattr(payload, '__dict__') else 'system'))
    merged = {**existing, **updates}
    merged['updated_at'] = now_iso()
    if changes:
        merged.setdefault('activity_log', [])
        merged['activity_log'].extend([c.model_dump() for c in changes])
    await db.collabs.update_one({"id": cid}, {"$set": merged})
    out = await db.collabs.find_one({"id": cid}, {'_id': 0})
    return Collaboration(**out)


class CollabQuickUpdate(BaseModel):
    actor: Optional[str] = None
    mou_status: Optional[MoUStatus] = None
    next_follow_up_date: Optional[str] = None
    remarks: Optional[str] = None
    primary_owner: Optional[Literal['Shruti','Annagha']] = None
    current_status: Optional[CurrentStatus] = None
    my_next_action_text: Optional[str] = None
    my_next_action_due_date: Optional[str] = None


@api.post("/collabs/{cid}/quick-update", response_model=Collaboration)
async def quick_update_collab(cid: str, payload: CollabQuickUpdate):
    existing = await db.collabs.find_one({"id": cid})
    if not existing:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    updates = {k: v for k,v in payload.model_dump(exclude_unset=True).items()}
    if updates.get('next_follow_up_date'):
        updates['next_follow_up_date'] = validate_date_str(updates['next_follow_up_date'])
    if updates.get('my_next_action_due_date'):
        updates['my_next_action_due_date'] = validate_date_str(updates['my_next_action_due_date'])
    # Log changes
    changes: List[HistoryChange] = []
    for k, v in updates.items():
        if existing.get(k) != v:
            changes.append(HistoryChange(field=k, old=existing.get(k), new=v, actor=payload.actor or 'system'))
    merged = {**existing, **updates, 'updated_at': now_iso()}
    if changes:
        merged.setdefault('activity_log', [])
        merged['activity_log'].extend([c.model_dump() for c in changes])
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


@api.get("/collabs/{cid}/neighbors")
async def collab_neighbors(cid: str):
    items = await db.collabs.find({}, {'_id': 0, 'id': 1}).sort('updated_at', -1).to_list(2000)
    ids = [i['id'] for i in items]
    if cid not in ids:
        raise HTTPException(status_code=404, detail="Not in result set")
    idx = ids.index(cid)
    prev_id = ids[idx-1] if idx-1 >=0 else None
    next_id = ids[idx+1] if idx+1 < len(ids) else None
    return {"prev": prev_id, "next": next_id}


@api.delete("/collabs/{cid}")
async def delete_collab(cid: str):
    res = await db.collabs.delete_one({"id": cid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    return {"ok": True}


# ========== OTHER ENDPOINTS (Tasks, Meetings, General) KEPT AS-IS ABOVE ==========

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
    all_tasks = await db.tasks.find({"date": date, "assigned_to": {"$regex": f"^{user}$", "$options": "i"}}, {'_id': 0}).to_list(1000)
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
