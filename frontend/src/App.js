import { useEffect, useMemo, useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import axios from "axios";
import { format, addDays, parseISO, startOfMonth, endOfMonth, startOfWeek, endOfWeek, eachDayOfInterval, addMonths, subMonths, isSameMonth, isWithinInterval } from "date-fns";
import { Calendar } from "@/components/ui/calendar";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "sonner";
import { Check, Clock, Trash2, CalendarDays, Pencil, Plus, User, Moon, ChevronLeft, ChevronRight, Link as LinkIcon, X, ChevronDown, ChevronUp } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const api = () => axios.create({ baseURL: API });

const users = ["Admin", "Shruti", "Annagha", "Laxman"];
const priorities = ["low", "medium", "high"];

/* ================= THEME TOGGLE ================= */
function DarkModeToggle(){
  const [dark,setDark]=useState(false);
  useEffect(()=>{ const root=document.documentElement; if(dark){root.classList.add('dark');} else {root.classList.remove('dark');}},[dark]);
  return (
    <div className="inline-flex items-center gap-2" data-testid="dark-mode-toggle">
      <button className="px-3 py-2 rounded-md border text-sm" onClick={()=>setDark(v=>!v)}>
        <span className="inline-flex items-center gap-2"><Moon className="size-4" /> {dark? 'Light' : 'Soft dark'}</span>
      </button>
    </div>
  );
}

/* ================= ACCESS GATE ================= */
function GatePrompt({ onResolve }){
  const [ans,setAns]=useState("");
  function submit(){ const a=ans.trim(); if(a==="4"){ onResolve({ role:"Laxman", viewOnly:true }); } else if(a==="22"){ onResolve({ role:"Admin", viewOnly:false }); } else { toast.error("Wrong answer. Try again."); } }
  return (
    <div className="fixed inset-0 z-[100] bg-white/90 backdrop-blur flex items-center justify-center">
      <div className="p-6 rounded-xl border bg-white w-[320px] space-y-3" data-testid="gate-prompt">
        <div className="text-sm text-muted-foreground">Security check</div>
        <div className="text-xl font-semibold">2 + 2 = ?</div>
        <Input value={ans} onChange={e=>setAns(e.target.value)} placeholder="Your answer" data-testid="gate-input"/>
        <Button className="btn-primary w-full" onClick={submit} data-testid="gate-submit">Continue</Button>
      </div>
    </div>
  );
}

/* ================= SMALL UI PIECES ================= */
function RoleSwitcher({ role, onChange, disabled }) {
  return (
    <div className="flex items-center gap-2" data-testid="role-switcher">
      <User className="size-4 opacity-70" />
      <Select value={role} onValueChange={onChange} disabled={disabled}>
        <SelectTrigger className="w-[180px] opacity-100" data-testid="role-switcher-trigger"><SelectValue placeholder="Select role" /></SelectTrigger>
        <SelectContent>
          {users.map(u => (<SelectItem key={u} value={u} data-testid={`role-switcher-${u.toLowerCase()}`}>{u}</SelectItem>))}
        </SelectContent>
      </Select>
    </div>
  );
}

function DateQuick({ date, onChange }){
  const d = new Date(date);
  return (
    <div className="flex items-center gap-2" data-testid="date-quick">
      <Button variant="outline" size="sm" onClick={()=>onChange(format(addDays(d,-1), 'yyyy-MM-dd'))} data-testid="btn-prev"><ChevronLeft className="size-4"/></Button>
      <Button variant="outline" size="sm" onClick={()=>onChange(format(new Date(), 'yyyy-MM-dd'))} data-testid="btn-today">Today</Button>
      <Button variant="outline" size="sm" onClick={()=>onChange(format(addDays(d,1), 'yyyy-MM-dd'))} data-testid="btn-next"><ChevronRight className="size-4"/></Button>
    </div>
  );
}

function DateSelector({ date, onChange }) {
  const d = date ? new Date(date) : new Date();
  return (
    <div className="flex items-center gap-3" data-testid="date-selector">
      <CalendarDays className="size-4 opacity-70" />
      <div className="hidden md:block text-sm text-muted-foreground">{format(d, "EEE, dd LLL yyyy")}</div>
      <Calendar mode="single" selected={d} onSelect={(val) => onChange(val ? format(val, "yyyy-MM-dd") : date)} className="rounded-md border" />
    </div>
  );
}

function PriorityBadge({ priority }) {
  const label = (priority || "medium").toLowerCase();
  const cls = label === "high" ? "badge-priority-high" : label === "low" ? "badge-priority-low" : "badge-priority-medium";
  return <span className={`px-2 py-1 rounded-full text-xs ${cls}`} data-testid={`priority-badge-${label}`}>{label}</span>;
}

/* =============== DAILY TASKS + MEETINGS =============== */
function TaskForm({ initial, onClose, onSaved }) {
  const [title, setTitle] = useState(initial?.title || "");
  const [description, setDescription] = useState(initial?.description || "");
  const [assignedTo, setAssignedTo] = useState(initial?.assigned_to || "Shruti");
  const [date, setDate] = useState(initial?.date || format(new Date(), "yyyy-MM-dd"));
  const [priority, setPriority] = useState(initial?.priority || "medium");

  async function submit() {
    try {
      const payload = { title, description, assigned_to: assignedTo, date, priority };
      if (initial?.id) { const { data } = await api().put(`/tasks/${initial.id}`, payload); toast.success("Task updated"); onSaved(data);} 
      else { const { data } = await api().post(`/tasks`, payload); toast.success("Task created"); onSaved(data); }
    } catch (e) { toast.error(e?.response?.data?.detail || "Failed to save task"); }
  }

  return (
    <div className="space-y-3" data-testid="task-form">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div className="space-y-1"><label className="text-sm">Title</label><Input data-testid="task-form-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Prepare report" /></div>
        <div className="space-y-1"><label className="text-sm">Assignee</label>
          <Select value={assignedTo} onValueChange={setAssignedTo}>
            <SelectTrigger data-testid="task-form-assignee"><SelectValue placeholder="Assignee" /></SelectTrigger>
            <SelectContent>{["Shruti", "Annagha"].map((a) => (<SelectItem key={a} value={a} data-testid={`task-form-assignee-${a.toLowerCase()}`}>{a}</SelectItem>))}</SelectContent>
          </Select>
        </div>
        <div className="space-y-1"><label className="text-sm">Date</label>
          <Calendar mode="single" selected={new Date(date)} onSelect={(val) => setDate(val ? format(val, "yyyy-MM-dd") : date)} className="rounded-md border" data-testid="task-form-date" />
        </div>
        <div className="space-y-1"><label className="text-sm">Priority</label>
          <Select value={priority} onValueChange={setPriority}>
            <SelectTrigger data-testid="task-form-priority"><SelectValue placeholder="Priority" /></SelectTrigger>
            <SelectContent>{priorities.map((p) => (<SelectItem key={p} value={p} data-testid={`task-form-priority-${p}`}>{p}</SelectItem>))}</SelectContent>
          </Select>
        </div>
      </div>
      <div className="space-y-1"><label className="text-sm">Description</label><Textarea data-testid="task-form-description" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Add some context..." /></div>
      <div className="flex justify-end gap-2 pt-2"><Button variant="ghost" onClick={onClose} data-testid="task-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="task-form-submit-button">{initial?.id ? "Save" : "Create"}</Button></div>
    </div>
  );
}

function MeetingForm({ initial, onClose, onSaved }) {
  const [title, setTitle] = useState(initial?.title || "");
  const [agenda, setAgenda] = useState(initial?.agenda || "");
  const [date, setDate] = useState(initial?.date || format(new Date(), "yyyy-MM-dd"));
  const [startTime, setStartTime] = useState(initial?.start_time || "09:00");
  const [endTime, setEndTime] = useState(initial?.end_time || "10:00");
  const [shruti, setShruti] = useState(initial?.participants?.includes("Shruti") || false);
  const [annagha, setAnnagha] = useState(initial?.participants?.includes("Annagha") || false);

  async function submit() {
    try {
      const participants = [shruti ? "Shruti" : null, annagha ? "Annagha" : null].filter(Boolean);
      const payload = { title, agenda, date, start_time: startTime, end_time: endTime, participants };
      if (initial?.id) { const { data } = await api().put(`/meetings/${initial.id}`, payload); toast.success("Meeting updated"); onSaved(data);} 
      else { const { data } = await api().post(`/meetings`, payload); toast.success("Meeting created"); onSaved(data); }
    } catch (e) { toast.error(e?.response?.data?.detail || "Failed to save meeting"); }
  }

  return (
    <div className="space-y-3" data-testid="meeting-form">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div className="space-y-1"><label className="text-sm">Title</label><Input data-testid="meeting-form-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Sprint planning" /></div>
        <div className="space-y-1"><label className="text-sm">Date</label>
          <Calendar mode="single" selected={new Date(date)} onSelect={(val) => setDate(val ? format(val, "yyyy-MM-dd") : date)} className="rounded-md border" data-testid="meeting-form-date" />
        </div>
        <div className="space-y-1"><label className="text-sm">Start time</label><Input data-testid="meeting-form-start-time" type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} /></div>
        <div className="space-y-1"><label className="text-sm">End time</label><Input data-testid="meeting-form-end-time" type="time" value={endTime} onChange={(e) => setEndTime(e.target.value)} /></div>
      </div>
      <div className="space-y-1"><label className="text-sm">Agenda</label><Textarea data-testid="meeting-form-agenda" value={agenda} onChange={(e) => setAgenda(e.target.value)} placeholder="What are we discussing?" /></div>
      <div className="space-y-1"><label className="text-sm">Participants</label>
        <div className="flex gap-3">
          <label className="flex items-center gap-2 text-sm"><input data-testid="meeting-form-participant-shruti" type="checkbox" checked={shruti} onChange={(e) => setShruti(e.target.checked)} /> Shruti</label>
          <label className="flex items-center gap-2 text-sm"><input data-testid="meeting-form-participant-annagha" type="checkbox" checked={annagha} onChange={(e) => setAnnagha(e.target.checked)} /> Annagha</label>
        </div>
      </div>
      <div className="flex justify-end gap-2"><Button variant="ghost" onClick={onClose} data-testid="meeting-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="meeting-form-submit-button">{initial?.id ? "Save" : "Create"}</Button></div>
    </div>
  );
}

/* ===== Enhanced Daily Summary Strip ===== */
function DailySummaryStrip({ role, date }){
  const [cards,setCards]=useState([]);
  async function load(){
    try {
      if(role==='Admin'){
        const {data} = await api().get('/admin/summary');
        setCards([
          { label: 'Events This Month', value: data.events_this_month, id:'kpi-events' },
          { label: 'Active Investors', value: data.investor_active_conversations, id:'kpi-investors' },
          { label: 'Calls This Week', value: data.calls_this_week, id:'kpi-calls' },
          { label: 'Pending Deliverables', value: data.pending_deliverables, id:'kpi-deliver' },
        ]);
      } else {
        const {data} = await api().get('/summary', { params: { user: role, date } });
        setCards([
          { label: 'Pending Tasks', value: data.pending_tasks.length, id:'kpi-pending' },
          { label: 'Upcoming Meetings', value: data.scheduled_meetings.length, id:'kpi-upcoming' },
          { label: 'Completed Today', value: data.completed_tasks.length, id:'kpi-completed' },
          { label: 'Conflicts', value: data.conflicts.length, id:'kpi-conflicts' },
        ]);
      }
    } catch {}
  }
  useEffect(()=>{ load(); },[role,date]);
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3" data-testid="daily-summary-strip">
      {cards.map(c=> (
        <div key={c.id} className="kpi" data-testid={`kpi-${c.id}`}>
          <div className="label">{c.label}</div>
          <div className="value">{c.value ?? '—'}</div>
        </div>
      ))}
    </div>
  );
}

/* =============== TASKS PANEL (restored) =============== */
function TasksPanel({ role, date, readOnly = false }) {
  const [pending, setPending] = useState([]);
  const [completed, setCompleted] = useState([]);
  const [deleted, setDeleted] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null);

  const isAdmin = role === "Admin";
  const canManage = isAdmin && !readOnly;

  async function fetchLists() {
    const who = role === "Admin" ? undefined : role;
    const params = new URLSearchParams({ date });
    if (who) params.append("assigned_to", who);
    const { data } = await api().get(`/tasks?${params.toString()}`);
    const items = data || [];
    setPending(items.filter((t) => t.status === "pending"));
    setCompleted(items.filter((t) => t.status === "done"));
    setDeleted(items.filter((t) => t.status === "deleted"));
  }

  useEffect(() => { fetchLists(); }, [role, date]);

  async function markDone(id) { if (readOnly) return; await api().post(`/tasks/${id}/mark-done`); toast.success("Task done"); fetchLists(); }
  async function markDeleted(id) { if (readOnly) return; await api().post(`/tasks/${id}/mark-deleted`); toast.success("Task deleted"); fetchLists(); }

  function TaskRow({ t }) {
    return (
      <div className="flex items-start gap-3 p-4 rounded-xl border card-hover bg-white" data-testid={`task-row-${t.id}`}>
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <PriorityBadge priority={t.priority} />
            <div className="font-semibold">{t.title}</div>
          </div>
          {t.description ? <div className="text-sm text-muted-foreground mt-1 leading-relaxed">{t.description}</div> : null}
          <div className="text-xs text-muted-foreground mt-1">{t.assigned_to} • {t.date}</div>
        </div>
        <div className="flex items-center gap-2">
          {!readOnly && t.status === 'pending' && (
            <>
              <Button size="sm" className="btn-soft" onClick={() => markDone(t.id)} data-testid={`task-row-${t.id}-done`}>
                <Check className="size-4" /> Done
              </Button>
              <Button size="sm" variant="destructive" onClick={() => markDeleted(t.id)} data-testid={`task-row-${t.id}-delete`}>
                <Trash2 className="size-4" />
              </Button>
            </>
          )}
          {canManage && (
            <Button size="sm" variant="outline" onClick={() => { setEditing(t); setShowForm(true); }} data-testid={`task-row-${t.id}-edit`}>
              <Pencil className="size-4" />
            </Button>
          )}
        </div>
      </div>
    );
  }

  return (
    <Card className="fade-in">
      <CardHeader className="flex items-center justify-between">
        <CardTitle className="flex items-center justify-between w-full">
          <div>Tasks</div>
          {canManage && (
            <Button className="btn-primary" onClick={() => { setEditing(null); setShowForm(true); }} data-testid="task-create-open-button">
              <Plus className="size-4" /> New Task
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        {showForm && (
          <TaskForm
            initial={editing}
            onClose={() => setShowForm(false)}
            onSaved={() => { setShowForm(false); fetchLists(); }}
          />
        )}
        <Tabs defaultValue="pending" data-testid="tasks-tabs">
          <TabsList>
            <TabsTrigger value="pending" data-testid="tasks-tab-pending">Pending</TabsTrigger>
            <TabsTrigger value="completed" data-testid="tasks-tab-completed">Completed</TabsTrigger>
            <TabsTrigger value="deleted" data-testid="tasks-tab-deleted">Deleted</TabsTrigger>
          </TabsList>
          <TabsContent value="pending">
            <div className="space-y-3 mt-3">
              {pending.length === 0 ? <div data-testid="tasks-empty">No tasks scheduled today.</div> : pending.map(t => <TaskRow key={t.id} t={t} />)}
            </div>
          </TabsContent>
          <TabsContent value="completed">
            <div className="space-y-3 mt-3">{completed.map(t => <TaskRow key={t.id} t={t} />)}</div>
          </TabsContent>
          <TabsContent value="deleted">
            <div className="space-y-3 mt-3">{deleted.map(t => <TaskRow key={t.id} t={t} />)}</div>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}

/* ===== Reminder Poller (hourly) ===== */
function useFollowUpReminder(){
  useEffect(()=>{
    let stopped=false;
    async function check(){
      try {
        const { data } = await api().get('/collabs');
        const today = format(new Date(), 'yyyy-MM-dd');
        (data||[]).forEach(c=>{
          if(c.reminder_active && c.next_follow_up_date && c.next_follow_up_date <= today){
            toast.message(`Follow-up due: ${c.institute_name}${c.event_name? ' • '+c.event_name:''}`, { description: `Next follow-up date: ${c.next_follow_up_date}` });
          }
        })
      } catch {}
    }
    check();
    const id = setInterval(()=>{ if(!stopped) check(); }, 60*60*1000);
    return ()=>{ stopped=true; clearInterval(id); };
  },[]);
}

function StickyFilters({ children, chips, onClear }){
  return (
    <div className="sticky-filters" data-testid="sticky-filters">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex-1">{children}</div>
        {onClear && <Button size="sm" variant="outline" onClick={onClear} data-testid="filters-clear">Clear</Button>}
      </div>
      {chips?.length ? <div className="chips mt-2">{chips}</div> : null}
    </div>
  );
}

/* =================== COLLABORATIONS =================== */
const typeTag = (type) => {
  switch(type){
    case 'Hackathon': return {emoji:'🧑‍💻', cls:'tag-blue'};
    case 'Workshop':
    case 'Workshop / Talk': return {emoji:'🎤', cls:'tag-green'};
    case 'Fest':
    case 'Tech Fest': return {emoji:'🪩', cls:'tag-purple'};
    case 'Placement Session':
    case 'Placement Drive': return {emoji:'🧭', cls:'tag-yellow'};
    case 'Normal Collab': return {emoji:'💼', cls:'tag-pink'};
    default: return {emoji:'🤝', cls:'tag-teal'};
  }
};

function useOptions(){
  const [opts,setOpts]=useState(null); useEffect(()=>{ api().get('/options').then(r=>setOpts(r.data)).catch(()=>setOpts({})); },[]);
  return opts;
}

function groupItems(items, groupBy){
  if(!groupBy || groupBy==='none') return { 'All': items };
  const groups={};
  items.forEach(it=>{
    let key='Other';
    if(groupBy==='college') key = it.institute_name || 'Other';
    if(groupBy==='type') key = it.collab_type || 'Other';
    if(groupBy==='mou') key = it.mou_status || 'Other';
    if(groupBy==='month') key = (it.event_start_date||'').slice(0,7) || 'Unknown';
    groups[key] = groups[key] || [];
    groups[key].push(it);
  });
  return groups;
}

function CollaborationsModule({ readOnly }){
  useFollowUpReminder();
  const opts = useOptions();
  const [items,setItems]=useState([]);
  const [showForm,setShowForm]=useState(false);
  const [filters,setFilters]=useState({ search:"", mou_status:"", collab_type:"", monetary:"", owner:"" });
  const [groupBy,setGroupBy]=useState('none');
  const [sortBy,setSortBy]=useState('updated');
  const [compact,setCompact]=useState(false);
  const [view,setView]=useState('list'); // list | cards | calendar
  const [allPOCs,setAllPOCs]=useState([]);

  async function load(){ const params = new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/collabs?${params.toString()}`); setItems(data||[]);} 
  useEffect(()=>{ load(); },[JSON.stringify(filters)]);
  useEffect(()=>{ api().get('/pocs').then(r=>setAllPOCs(r.data||[])).catch(()=>{}); },[]);

  const chips = Object.entries(filters).filter(([,v])=>!!v).map(([k,v])=> (
    <span key={`${k}-${v}`} className="chip" data-testid={`chip-${k}`}>
      <span className="text-xs text-muted-foreground">{k}</span>
      <span>{String(v)}</span>
      {!readOnly && <button onClick={()=>setFilters(prev=>({...prev,[k]:""}))} aria-label="clear"> <X className="size-3"/> </button>}
    </span>
  ));

  function RowInline({ it }){
    const [mou,setMou]=useState(it.mou_status||'');
    const [owner,setOwner]=useState(it.assigned_owner||'');
    const [next,setNext]=useState(it.next_follow_up_date||'');
    const [rem,setRem]=useState(!!it.reminder_active);
    async function savePatch(p){ await api().post(`/collabs/${it.id}/quick-update`, { ...p, actor:'Admin'}); }
    async function onChangeMou(v){ setMou(v); if(!readOnly){ await savePatch({mou_status:v}); toast.success('MoU updated'); } }
    async function onChangeOwner(v){ setOwner(v); if(!readOnly){ await savePatch({assigned_owner:v}); } }
    async function onChangeNext(v){ setNext(v); if(!readOnly){ await savePatch({next_follow_up_date:v}); } }
    async function toggleRem(){ const n=!rem; setRem(n); await api().post(`/collabs/${it.id}/reminder`, null, { params: { active: n } }); toast.message(n? 'Hourly reminder ON':'Hourly reminder OFF'); }
    async function onDelete(){ if(readOnly) return; await api().delete(`/collabs/${it.id}`); toast.success('Deleted'); load(); }
    const tag = typeTag(it.collab_type);
    const dates = it.event_end_date && it.event_start_date ? `${it.event_start_date} – ${it.event_end_date}` : (it.event_start_date || '');
    const stageSteps = ['Contacted','MoU Sent','Signed','Executed','Completed','Proof Received'];
    const activeIdx = Math.max(0, stageSteps.findIndex(s=> (it.stage||'').toLowerCase().includes(s.toLowerCase().split(' ')[0])));
    return (
      <div className={`p-3 rounded-lg border card-hover bg-white ${compact? 'py-2':''}`} data-testid={`collab-row-${it.id}`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className={`tag ${tag.cls}`} data-testid={`type-tag-${it.id}`}>{tag.emoji} {it.collab_type||'—'}</span>
            <a href={it.event_link||'#'} target="_blank" rel="noreferrer" className="font-semibold inline-flex items-center gap-1" data-testid={`collab-title-${it.id}`}>
              {it.institute_name}{it.event_name? ` • ${it.event_name}`:''}
              {it.event_link? <LinkIcon className="size-3"/>: null}
            </a>
            {dates? <span className="text-xs text-muted-foreground">{dates}</span>: null}
          </div>
          <div className="flex items-center gap-2">
            <Select value={mou} onValueChange={onChangeMou} disabled={readOnly}>
              <SelectTrigger className="w-[170px]" data-testid={`inline-mou-${it.id}`}><SelectValue placeholder="MoU status"/></SelectTrigger>
              <SelectContent>{(opts?.mou_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent>
            </Select>
            <Select value={owner} onValueChange={onChangeOwner} disabled={readOnly}>
              <SelectTrigger className="w-[150px]" data-testid={`inline-owner-${it.id}`}><SelectValue placeholder="Owner"/></SelectTrigger>
              <SelectContent>{(opts?.owners||users).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent>
            </Select>
            <Input type="date" value={next||''} onChange={(e)=>onChangeNext(e.target.value)} disabled={readOnly} data-testid={`inline-next-${it.id}`} />
            <Button size="sm" variant={rem? 'default':'outline'} onClick={toggleRem} data-testid={`collab-rem-${it.id}`}>{rem? 'Reminding' : 'Remind'}</Button>
            {!readOnly && <Button size="sm" variant="destructive" onClick={onDelete} data-testid={`collab-delete-${it.id}`}><Trash2 className="size-4"/></Button>}
          </div>
        </div>
        <div className="flex items-center justify-between mt-2">
          <div className="progress" data-testid={`stage-progress-${it.id}`}>
            {['Contacted','MoU Sent','Signed','Executed','Completed','Proof'].map((_,idx)=> <span key={idx} className={`dot ${idx<=activeIdx?'active':''}`}/>) }
          </div>
          {it.thumbnail_url && <img src={it.thumbnail_url} alt="logo" className="h-7 w-7 rounded" />}
        </div>
      </div>
    );
  }

  function CreateForm({ presetInstitute }){
    const [form,setForm]=useState({ institute_name:presetInstitute||"", event_name:"", collab_type:"", event_start_date:"", event_end_date:"", event_link:"", institute_type:"", region_state:"", assigned_owner:"", remarks:"" });
    async function submit(){ await api().post('/collabs', { ...form, poc_names:[], proof_upload_links:[] }); toast.success('Collaboration created'); setShowForm(false); load(); }
    return (
      <div className="space-y-2" data-testid="collab-form">
        <div className="grid md:grid-cols-3 gap-2">
          <Input placeholder="College / Institute" value={form.institute_name} onChange={e=>setForm({...form, institute_name:e.target.value})} data-testid="collab-form-institute"/>
          <Input placeholder="Event name" value={form.event_name} onChange={e=>setForm({...form, event_name:e.target.value})} data-testid="collab-form-event"/>
          <Select value={form.collab_type} onValueChange={v=>setForm({...form, collab_type:v})}><SelectTrigger data-testid="collab-form-type"><SelectValue placeholder="Type"/></SelectTrigger><SelectContent>{(opts?.collab_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Input type="date" value={form.event_start_date} onChange={e=>setForm({...form, event_start_date:e.target.value})} data-testid="collab-form-start"/>
          <Input type="date" value={form.event_end_date} onChange={e=>setForm({...form, event_end_date:e.target.value})} data-testid="collab-form-end"/>
          <Input placeholder="Event/Unstop URL" value={form.event_link} onChange={e=>setForm({...form, event_link:e.target.value})} data-testid="collab-form-link"/>
          <Select value={form.institute_type} onValueChange={v=>setForm({...form, institute_type:v})}><SelectTrigger data-testid="collab-form-itype"><SelectValue placeholder="Institute Type"/></SelectTrigger><SelectContent>{(opts?.institute_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Select value={form.region_state} onValueChange={v=>setForm({...form, region_state:v})}><SelectTrigger data-testid="collab-form-state"><SelectValue placeholder="State"/></SelectTrigger><SelectContent>{(opts?.states||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Select value={form.assigned_owner} onValueChange={v=>setForm({...form, assigned_owner:v})}><SelectTrigger data-testid="collab-form-owner"><SelectValue placeholder="Handled by"/></SelectTrigger><SelectContent>{(opts?.owners||users).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
        </div>
        <Textarea placeholder="Remarks" value={form.remarks} onChange={e=>setForm({...form, remarks:e.target.value})} data-testid="collab-form-remarks"/>
        <div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="collab-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="collab-form-submit">Create</Button></div>
      </div>
    );
  }

  const grouped = useMemo(()=>{
    const sorted=[...items].sort((a,b)=>{
      if(sortBy==='date') return String(a.event_start_date||'').localeCompare(String(b.event_start_date||''));
      if(sortBy==='owner') return String(a.assigned_owner||'').localeCompare(String(b.assigned_owner||''));
      return String(b.updated_at||'').localeCompare(String(a.updated_at||''));
    });
    return groupItems(sorted, groupBy);
  },[items, groupBy, sortBy]);

  function CardsView(){
    const colleges = useMemo(()=>{
      const map={};
      (items||[]).forEach(c=>{ const k=c.institute_name||'Other'; map[k]=map[k]||[]; map[k].push(c); });
      return map;
    },[items]);
    const pocsByInst = useMemo(()=>{ const m={}; (allPOCs||[]).forEach(p=>{ const k=p.institute_name||'Other'; m[k]=m[k]||[]; m[k].push(p); }); return m; },[allPOCs]);
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" data-testid="collab-cards">
        {Object.entries(colleges).map(([inst,arr])=>{
          const lastUpdated = arr.map(a=>a.updated_at).sort().reverse()[0];
          const logo = arr.find(a=>a.thumbnail_url)?.thumbnail_url;
          const pocs = pocsByInst[inst]||[];
          return (
            <div key={inst} className="p-4 rounded-xl border bg-white card-hover">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-full bg-[#EEF3FF] flex items-center justify-center overflow-hidden">{logo? <img src={logo} alt="logo" className="h-full w-full object-cover"/> : <span className="font-semibold text-[#2B35AF]">{inst?.slice(0,2)?.toUpperCase()}</span>}</div>
                <div className="flex-1">
                  <div className="font-semibold">{inst}</div>
                  <div className="text-xs text-muted-foreground">{arr.length} collaborations • Updated {lastUpdated? format(parseISO(lastUpdated), 'dd LLL yyyy'): '—'}</div>
                </div>
                {!readOnly && <Button size="sm" className="btn-primary" onClick={()=>{ setShowForm(true); setTimeout(()=>{ const el=document.querySelector('[data-testid="collab-form-institute"]'); if(el){ el.value=inst; el.dispatchEvent(new Event('input', { bubbles:true })); } }, 50); }} data-testid={`card-add-${inst}`}>+ Add Event</Button>}
              </div>
              {pocs.length? <div className="mt-3"><div className="text-xs text-muted-foreground mb-1">POCs</div><div className="flex flex-wrap gap-2">{pocs.map(p=> <span key={p.id} className="chip">{p.name} • {p.designation}</span>)}</div></div> : null}
            </div>
          );
        })}
      </div>
    );
  }

  function CalendarView(){
    const [month,setMonth]=useState(new Date());
    const start = startOfWeek(startOfMonth(month));
    const end = endOfWeek(endOfMonth(month));
    const days = eachDayOfInterval({ start, end });
    function next(){ setMonth(addMonths(month,1)); }
    function prev(){ setMonth(subMonths(month,1)); }
    return (
      <div data-testid="collab-calendar" className="bg-white rounded-xl border">
        <div className="flex items-center justify-between p-3 border-b">
          <div className="font-semibold">{format(month,'LLLL yyyy')}</div>
          <div className="flex items-center gap-2">
            <Button size="sm" variant="outline" onClick={prev} data-testid="cal-prev"><ChevronLeft className="size-4"/></Button>
            <Button size="sm" variant="outline" onClick={()=>setMonth(new Date())} data-testid="cal-today">Today</Button>
            <Button size="sm" variant="outline" onClick={next} data-testid="cal-next"><ChevronRight className="size-4"/></Button>
          </div>
        </div>
        <div className="grid grid-cols-7 text-xs text-muted-foreground p-3 pt-2">
          {['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].map(d=> <div key={d} className="px-1 py-1">{d}</div>)}
        </div>
        <div className="grid grid-cols-7 gap-px p-3 pt-0">
          {days.map((d,idx)=>{
            const dayStr = format(d,'yyyy-MM-dd');
            const events = (items||[]).filter(ev=>{
              const s = ev.event_start_date; const e = ev.event_end_date||s; if(!s) return false;
              const range = { start: parseISO(s+'T00:00:00Z'), end: parseISO(e+'T23:59:00Z') };
              return isWithinInterval(new Date(dayStr+'T12:00:00Z'), range);
            });
            return (
              <div key={idx} className={`min-h-[100px] p-2 border rounded ${!isSameMonth(d,month)? 'opacity-50':''}`}>
                <div className="text-[11px] text-muted-foreground">{format(d,'d')}</div>
                <div className="mt-1 space-y-1">
                  {events.slice(0,3).map(ev=>{ const tag=typeTag(ev.collab_type); return (
                    <div key={ev.id} title={`${ev.event_name||''} • ${ev.institute_name}`} className={`tag ${tag.cls} w-full justify-start`} data-testid={`cal-ev-${ev.id}`}>
                      {tag.emoji} {ev.event_name||ev.institute_name}
                    </div>
                  ); })}
                  {events.length>3 && <div className="text-[11px] text-muted-foreground">+{events.length-3} more</div>}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  return (
    <Card className="fade-in" data-testid="collabs-module">
      <CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Collaborations & Partnerships</div><div className="flex items-center gap-2"><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} disabled={readOnly} data-testid="collab-create-open"><Plus className="size-4"/> New</Button><Button variant="outline" size="sm" onClick={()=>setCompact(v=>!v)} data-testid="collab-compact-toggle">{compact? 'Comfort' : 'Compact'}</Button><Select value={view} onValueChange={setView}><SelectTrigger className="w-[140px]" data-testid="collab-view"><SelectValue placeholder="View"/></SelectTrigger><SelectContent><SelectItem value="list">List</SelectItem><SelectItem value="cards">Cards</SelectItem><SelectItem value="calendar">Calendar</SelectItem></SelectContent></Select></div></CardTitle></CardHeader>
      <CardContent>
        {showForm && <CreateForm />}
        <StickyFilters onClear={()=>setFilters({ search:"", mou_status:"", collab_type:"", monetary:"", owner:"" })} chips={Object.keys(filters).length? chips: []}>
          <div className="grid md:grid-cols-5 gap-2">
            <Input placeholder="Search" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="collab-filter-search"/>
            <Select value={filters.mou_status} onValueChange={v=>setFilters({...filters, mou_status:v})}><SelectTrigger data-testid="collab-filter-mou"><SelectValue placeholder="MoU Status"/></SelectTrigger><SelectContent>{(opts?.mou_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
            <Select value={filters.collab_type} onValueChange={v=>setFilters({...filters, collab_type:v})}><SelectTrigger data-testid="collab-filter-type"><SelectValue placeholder="Type"/></SelectTrigger><SelectContent>{(opts?.collab_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
            <Select value={filters.monetary} onValueChange={v=>setFilters({...filters, monetary:v})}><SelectTrigger data-testid="collab-filter-monetary"><SelectValue placeholder="Monetary"/></SelectTrigger><SelectContent>{(["Yes","No","Pending"]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
            <Select value={filters.owner} onValueChange={v=>setFilters({...filters, owner:v})}><SelectTrigger data-testid="collab-filter-owner"><SelectValue placeholder="Owner"/></SelectTrigger><SelectContent>{(opts?.owners||users).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          </div>
          <div className="grid md:grid-cols-4 gap-2 mt-2">
            <Select value={groupBy} onValueChange={setGroupBy}><SelectTrigger data-testid="collab-group"><SelectValue placeholder="Group by"/></SelectTrigger><SelectContent><SelectItem value="none">No Group</SelectItem><SelectItem value="college">By College</SelectItem><SelectItem value="mou">By MoU Status</SelectItem><SelectItem value="type">By Type</SelectItem><SelectItem value="month">By Month</SelectItem></SelectContent></Select>
            <Select value={sortBy} onValueChange={setSortBy}><SelectTrigger data-testid="collab-sort"><SelectValue placeholder="Sort by"/></SelectTrigger><SelectContent><SelectItem value="updated">Last Updated</SelectItem><SelectItem value="date">Event Date</SelectItem><SelectItem value="owner">Owner</SelectItem></SelectContent></Select>
          </div>
        </StickyFilters>

        {view==='list' && (
          <div className="space-y-5 mt-3" data-testid="collab-groups">
            {Object.entries(grouped).map(([title,arr])=> (
              <div key={title}>
                {groupBy!=='none' && <div className="group-title">{title}</div>}
                <div className="space-y-3">{arr.map(it=> <RowInline key={it.id} it={it} />)}</div>
              </div>
            ))}
          </div>
        )}
        {view==='cards' && <div className="mt-3"><CardsView/></div>}
        {view==='calendar' && <div className="mt-3"><CalendarView/></div>}
      </CardContent>
    </Card>
  );
}

/* =================== INVESTORS =================== */
function InvestorsModule({ readOnly }){
  const opts = useOptions();
  const [items,setItems]=useState([]);
  const [showForm,setShowForm]=useState(false);
  const [filters,setFilters]=useState({ search:"", investor_type:"", stage:"", owner:"" });
  const [groupBy,setGroupBy]=useState('none');
  const [sortBy,setSortBy]=useState('updated');

  async function load(){ const params=new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/investors?${params.toString()}`); setItems(data||[]);} useEffect(()=>{ load(); },[JSON.stringify(filters)]);

  const chips = Object.entries(filters).filter(([,v])=>!!v).map(([k,v])=> (
    <span key={`${k}-${v}`} className="chip" data-testid={`inv-chip-${k}`}>
      <span className="text-xs text-muted-foreground">{k}</span>
      <span>{String(v)}</span>
      {!readOnly && <button onClick={()=>setFilters(prev=>({...prev,[k]:""}))}><X className="size-3"/></button>}
    </span>
  ));

  function Row({ it }){
    const [stage,setStage]=useState(it.stage||'');
    const [next,setNext]=useState(it.next_meeting_date||'');
    async function save(){ await api().post(`/investors/${it.id}/quick-update`, { stage: stage || undefined, next_meeting_date: next || undefined, actor:'Admin'}); }
    return (
      <div className="p-3 rounded-lg border card-hover bg-white" data-testid={`inv-row-${it.id}`}>
        <div className="flex items-center justify-between gap-2">
          <div className="font-semibold">{it.investor_name} {it.organization_name? '• '+it.organization_name:''}</div>
          <div className="flex items-center gap-2">
            <Select value={stage} onValueChange={(v)=>{setStage(v); if(!readOnly) save();}} disabled={readOnly}><SelectTrigger className="w-[160px]" data-testid={`inv-stage-${it.id}`}><SelectValue placeholder="Stage"/></SelectTrigger><SelectContent>{(opts?.investor_stages||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
            <Input type="date" value={next||''} onChange={(e)=>{setNext(e.target.value);}} onBlur={()=>{ if(!readOnly) save(); }} disabled={readOnly} data-testid={`inv-next-${it.id}`} />
          </div>
        </div>
      </div>
    );
  }

  const grouped = useMemo(()=>{
    const sorted=[...items].sort((a,b)=>{ if(sortBy==='stage') return String(a.stage||'').localeCompare(String(b.stage||'')); if(sortBy==='owner') return String(a.owner||'').localeCompare(String(b.owner||'')); return String(b.updated_at||'').localeCompare(String(a.updated_at||'')); });
    const groups={}; if(groupBy==='none'){ groups['All']=sorted; } else { sorted.forEach(it=>{ const key = groupBy==='stage'? (it.stage||'Other') : groupBy==='type'? (it.investor_type||'Other') : (it.owner||'Other'); groups[key]=groups[key]||[]; groups[key].push(it); }); }
    return groups;
  },[items,groupBy,sortBy]);

  function CreateForm(){ const [f,setF]=useState({investor_name:"", organization_name:"", link_url:"", contact_info:"", stage:"", next_meeting_date:"", investor_type:"", investment_range_lakhs:"", owner:"", notes:""}); async function submit(){ const payload={...f, investment_range_lakhs: f.investment_range_lakhs? parseFloat(f.investment_range_lakhs): undefined}; await api().post('/investors', payload); toast.success('Investor added'); setShowForm(false); load(); } return (<div className="space-y-2" data-testid="inv-form"><div className="grid md:grid-cols-3 gap-2"><Input placeholder="Investor name" value={f.investor_name} onChange={e=>setF({...f, investor_name:e.target.value})} data-testid="inv-form-name"/><Input placeholder="Organization" value={f.organization_name} onChange={e=>setF({...f, organization_name:e.target.value})} data-testid="inv-form-org"/><Input placeholder="Link" value={f.link_url} onChange={e=>setF({...f, link_url:e.target.value})} data-testid="inv-form-link"/><Input placeholder="Contact" value={f.contact_info} onChange={e=>setF({...f, contact_info:e.target.value})} data-testid="inv-form-contact"/><Select value={f.stage} onValueChange={v=>setF({...f, stage:v})}><SelectTrigger data-testid="inv-form-stage"><SelectValue placeholder="Stage"/></SelectTrigger><SelectContent>{(opts?.investor_stages||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input type="date" value={f.next_meeting_date} onChange={e=>setF({...f, next_meeting_date:e.target.value})} data-testid="inv-form-next"/><Select value={f.investor_type} onValueChange={v=>setF({...f, investor_type:v})}><SelectTrigger data-testid="inv-form-type"><SelectValue placeholder="Type"/></SelectTrigger><SelectContent>{(opts?.investor_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Investment (Lakhs)" value={f.investment_range_lakhs} onChange={e=>setF({...f, investment_range_lakhs:e.target.value})} data-testid="inv-form-amount"/><Select value={f.owner} onValueChange={v=>setF({...f, owner:v})}><SelectTrigger data-testid="inv-form-owner"><SelectValue placeholder="Owner"/></SelectTrigger><SelectContent>{(opts?.owners||users).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select></div><Textarea placeholder="Notes" value={f.notes} onChange={e=>setF({...f, notes:e.target.value})} data-testid="inv-form-notes"/><div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="inv-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="inv-form-submit">Create</Button></div></div>); }

  return (<Card className="fade-in" data-testid="investors-module"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Investor & Funding Tracker</div><div className="flex items-center gap-2"><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} disabled={readOnly} data-testid="inv-create-open"><Plus className="size-4"/> New</Button><Select value={groupBy} onValueChange={setGroupBy}><SelectTrigger data-testid="inv-group"><SelectValue placeholder="Group by"/></SelectTrigger><SelectContent><SelectItem value="none">No Group</SelectItem><SelectItem value="stage">By Stage</SelectItem><SelectItem value="type">By Type</SelectItem><SelectItem value="owner">By Owner</SelectItem></SelectContent></Select><Select value={sortBy} onValueChange={setSortBy}><SelectTrigger data-testid="inv-sort"><SelectValue placeholder="Sort by"/></SelectTrigger><SelectContent><SelectItem value="updated">Last Updated</SelectItem><SelectItem value="stage">Stage</SelectItem><SelectItem value="owner">Owner</SelectItem></SelectContent></Select></div></CardTitle></CardHeader><CardContent>{showForm && <CreateForm/>}<StickyFilters onClear={()=>setFilters({ search:"", investor_type:"", stage:"", owner:"" })} chips={chips}><div className="grid md:grid-cols-4 gap-2"><Input placeholder="Search" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="inv-filter-search"/><Select value={filters.investor_type} onValueChange={v=>setFilters({...filters, investor_type:v})}><SelectTrigger data-testid="inv-filter-type"><SelectValue placeholder="Investor Type"/></SelectTrigger><SelectContent>{(opts?.investor_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={filters.stage} onValueChange={v=>setFilters({...filters, stage:v})}><SelectTrigger data-testid="inv-filter-stage"><SelectValue placeholder="Stage"/></SelectTrigger><SelectContent>{(opts?.investor_stages||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={filters.owner} onValueChange={v=>setFilters({...filters, owner:v})}><SelectTrigger data-testid="inv-filter-owner"><SelectValue placeholder="Owner"/></SelectTrigger><SelectContent>{(opts?.owners||users).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select></div></StickyFilters><div className="space-y-5 mt-3">{Object.entries(grouped).map(([title,arr])=> (<div key={title}>{groupBy!=='none' && <div className="group-title">{title}</div>}<div className="space-y-3">{arr.map(it=> <Row key={it.id} it={it}/>)}</div></div>))}</div></CardContent></Card>);
}

/* =================== GENERAL =================== */
function GeneralTasksModule({ readOnly }){
  const opts = useOptions();
  const [items,setItems]=useState([]);
  const [showForm,setShowForm]=useState(false);
  const [filters,setFilters]=useState({ search:"", assigned_to:"", status:"", due_date:"" });
  const [groupBy,setGroupBy]=useState('none');
  const [sortBy,setSortBy]=useState('updated');

  async function load(){ const params=new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/general-tasks?${params.toString()}`); setItems(data||[]);} useEffect(()=>{ load(); },[JSON.stringify(filters)]);

  const chips = Object.entries(filters).filter(([,v])=>!!v).map(([k,v])=> (
    <span key={`${k}-${v}`} className="chip" data-testid={`gt-chip-${k}`}>
      <span className="text-xs text-muted-foreground">{k}</span>
      <span>{String(v)}</span>
      {!readOnly && <button onClick={()=>setFilters(prev=>({...prev,[k]:""}))}><X className="size-3"/></button>}
    </span>
  ));

  function Row({ it }){
    const [status,setStatus]=useState(it.status||'');
    const [priority,setPriority]=useState(it.priority||'');
    async function save(){ await api().post(`/general-tasks/${it.id}/quick-update`, { status: status||undefined, priority: priority||undefined }); }
    return (
      <div className="p-3 rounded-lg border card-hover bg-white" data-testid={`gt-row-${it.id}`}>
        <div className="flex items-center justify-between gap-2">
          <div className="font-semibold">{it.title}</div>
          <div className="flex items-center gap-2">
            <Select value={status} onValueChange={(v)=>{setStatus(v); if(!readOnly) save();}} disabled={readOnly}><SelectTrigger className="w-[150px]" data-testid={`gt-status-${it.id}`}><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.general_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
            <Select value={priority} onValueChange={(v)=>{setPriority(v); if(!readOnly) save();}} disabled={readOnly}><SelectTrigger className="w-[130px]" data-testid={`gt-priority-${it.id}`}><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.general_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          </div>
        </div>
        {it.description? <div className="text-sm text-muted-foreground mt-1">{it.description}</div>: null}
      </div>
    );
  }

  const grouped = useMemo(()=>{
    const sorted=[...items].sort((a,b)=>{ if(sortBy==='due') return String(a.due_date||'').localeCompare(String(b.due_date||'')); if(sortBy==='priority') return String(a.priority||'').localeCompare(String(b.priority||'')); return String(b.updated_at||'').localeCompare(String(a.updated_at||'')); });
    const groups={}; if(groupBy==='none'){ groups['All']=sorted; } else { sorted.forEach(it=>{ const key = groupBy==='status'? (it.status||'Other') : groupBy==='assignee'? (it.assigned_to||'Other') : (it.priority||'Other'); groups[key]=groups[key]||[]; groups[key].push(it); }); }
    return groups;
  },[items,groupBy,sortBy]);

  function CreateForm(){ const [f,setF]=useState({ title:"", category:"", description:"", assigned_to:"", due_date:"", status:"", attachments_links:[], priority:"", remarks:"", completion_proof_link:"", recurring:false}); async function submit(){ await api().post('/general-tasks', f); toast.success('Task added'); setShowForm(false); load(); } return (<div className="space-y-2" data-testid="gt-form"><div className="grid md:grid-cols-3 gap-2"><Input placeholder="Title" value={f.title} onChange={e=>setF({...f, title:e.target.value})} data-testid="gt-form-title"/><Select value={f.category} onValueChange={v=>setF({...f, category:v})}><SelectTrigger data-testid="gt-form-category"><SelectValue placeholder="Category"/></SelectTrigger><SelectContent>{(opts?.general_categories||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Assigned to" value={f.assigned_to} onChange={e=>setF({...f, assigned_to:e.target.value})} data-testid="gt-form-assignee"/><Input type="date" value={f.due_date} onChange={e=>setF({...f, due_date:e.target.value})} data-testid="gt-form-due"/><Select value={f.status} onValueChange={v=>setF({...f, status:v})}><SelectTrigger data-testid="gt-form-status"><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.general_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={f.priority} onValueChange={v=>setF({...f, priority:v})}><SelectTrigger data-testid="gt-form-priority"><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.general_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Proof link (optional)" value={f.completion_proof_link} onChange={e=>setF({...f, completion_proof_link:e.target.value})} data-testid="gt-form-proof"/></div><Textarea placeholder="Description / Remarks" value={f.description} onChange={e=>setF({...f, description:e.target.value})} data-testid="gt-form-desc"/><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.recurring} onChange={e=>setF({...f, recurring:e.target.checked})} data-testid="gt-form-recurring"/> Recurring</label><div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="gt-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="gt-form-submit">Create</Button></div></div>); }

  return (<Card className="fade-in" data-testid="general-module"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>General Task Board / Remarks</div><div className="flex items-center gap-2"><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} disabled={readOnly} data-testid="gt-create-open"><Plus className="size-4"/> New</Button><Select value={groupBy} onValueChange={setGroupBy}><SelectTrigger data-testid="gt-group"><SelectValue placeholder="Group by"/></SelectTrigger><SelectContent><SelectItem value="none">No Group</SelectItem><SelectItem value="status">By Status</SelectItem><SelectItem value="assignee">By Assignee</SelectItem><SelectItem value="priority">By Priority</SelectItem></SelectContent></Select><Select value={sortBy} onValueChange={setSortBy}><SelectTrigger data-testid="gt-sort"><SelectValue placeholder="Sort by"/></SelectTrigger><SelectContent><SelectItem value="updated">Last Updated</SelectItem><SelectItem value="due">Due Date</SelectItem><SelectItem value="priority">Priority</SelectItem></SelectContent></Select></div></CardTitle></CardHeader><CardContent>{showForm && <CreateForm/>}<StickyFilters onClear={()=>setFilters({ search:"", assigned_to:"", status:"", due_date:"" })} chips={chips}><div className="grid md:grid-cols-4 gap-2"><Input placeholder="Search (title/desc)" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="gt-filter-search"/><Input placeholder="Assigned to" value={filters.assigned_to} onChange={e=>setFilters({...filters, assigned_to:e.target.value})} data-testid="gt-filter-assignee"/><Select value={filters.status} onValueChange={v=>setFilters({...filters, status:v})}><SelectTrigger data-testid="gt-filter-status"><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.general_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input type="date" value={filters.due_date} onChange={e=>setFilters({...filters, due_date:e.target.value})} data-testid="gt-filter-due"/></div></StickyFilters><div className="space-y-5 mt-3">{Object.entries(grouped).map(([title,arr])=> (<div key={title}>{groupBy!=='none' && <div className="group-title">{title}</div>}<div className="space-y-3">{arr.map(it=> <Row key={it.id} it={it}/>)}</div></div>))}</div></CardContent></Card>);
}

/* =================== POC DIRECTORY =================== */
function POCModule(){
  const [items,setItems]=useState([]);
  const [form,setForm]=useState({ institute_name:"", name:"", designation:"", phone:"", email:"" });
  async function load(){ const {data}=await api().get('/pocs'); setItems(data||[]);} useEffect(()=>{ load(); },[]);
  async function add(){ await api().post('/pocs', form); toast.success('POC added'); setForm({ institute_name:"", name:"", designation:"", phone:"", email:"" }); load(); }
  async function del(id){ await api().delete(`/pocs/${id}`); toast.success('POC deleted'); load(); }
  const grouped = useMemo(()=>{ const g={}; items.forEach(p=>{ const k=p.institute_name||'Other'; g[k]=g[k]||[]; g[k].push(p); }); return g; },[items]);
  return (
    <Card className="fade-in" data-testid="poc-module">
      <CardHeader><CardTitle>Institute POCs</CardTitle></CardHeader>
      <CardContent>
        <div className="grid md:grid-cols-5 gap-2 mb-3">
          <Input placeholder="Institute" value={form.institute_name} onChange={e=>setForm({...form, institute_name:e.target.value})} data-testid="poc-institute"/>
          <Input placeholder="Name" value={form.name} onChange={e=>setForm({...form, name:e.target.value})} data-testid="poc-name"/>
          <Input placeholder="Designation" value={form.designation} onChange={e=>setForm({...form, designation:e.target.value})} data-testid="poc-designation"/>
          <Input placeholder="Phone" value={form.phone} onChange={e=>setForm({...form, phone:e.target.value})} data-testid="poc-phone"/>
          <Input placeholder="Email" value={form.email} onChange={e=>setForm({...form, email:e.target.value})} data-testid="poc-email"/>
        </div>
        <div className="flex justify-end mb-4"><Button className="btn-primary" onClick={add} data-testid="poc-add">Add POC</Button></div>
        <div className="space-y-5">
          {Object.entries(grouped).map(([inst,arr])=> (
            <div key={inst}>
              <div className="group-title">{inst}</div>
              <div className="space-y-2">
                {arr.map(p=> (
                  <div key={p.id} className="p-3 rounded-lg border bg-white flex items-center justify-between" data-testid={`poc-row-${p.id}`}>
                    <div className="text-sm">{p.name} • {p.designation} • {p.phone} • {p.email}</div>
                    <Button size="sm" variant="destructive" onClick={()=>del(p.id)} data-testid={`poc-del-${p.id}`}><Trash2 className="size-4"/></Button>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

/* =================== SHELL =================== */
function DailyDashboard({ readOnly }){
  const [role, setRole] = useState("Admin");
  const [date, setDate] = useState(format(new Date(), "yyyy-MM-dd"));
  useEffect(()=>{ api().get("/").catch(()=>{}); },[]);
  return (
    <div className="space-y-6" data-testid="daily-dashboard">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3"><RoleSwitcher role={role} onChange={setRole} disabled={readOnly} /><DateQuick date={date} onChange={setDate}/></div>
        <DarkModeToggle/>
      </div>
      <DailySummaryStrip role={role} date={date} />
      <div className="flex flex-col md:flex-row gap-6">
        <div className="md:w-1/3"><Card><CardHeader><CardTitle>Select Date</CardTitle></CardHeader><CardContent><DateSelector date={date} onChange={setDate} /></CardContent></Card></div>
        <div className="md:w-2/3 space-y-3"><TasksPanel role={role} date={date} /></div>
      </div>
      <MeetingsPanel role={role} date={date} />
    </div>
  );
}

function MeetingsPanel({ role, date }){
  const [scheduled,setScheduled]=useState([]); const [attended,setAttended]=useState([]); const [missed,setMissed]=useState([]); const [showForm,setShowForm]=useState(false); const [editing,setEditing]=useState(null);
  const isAdmin = role === 'Admin';
  async function fetchLists(){ const params = new URLSearchParams({ date }); if(role!=="Admin") params.append("participant", role); const {data} = await api().get(`/meetings?${params.toString()}`); if(role!=="Admin"){ const s = await api().get(`/summary`, { params: { user: role, date } }); setScheduled(s.data.scheduled_meetings||[]); setAttended(s.data.attended_meetings||[]); setMissed(s.data.missed_meetings||[]);} else { setScheduled(data.filter(m=>m.status==='scheduled')); setAttended(data.filter(m=>m.status==='attended')); setMissed(data.filter(m=>m.status==='missed')); } }
  useEffect(()=>{ fetchLists(); },[role,date]);
  async function markAttended(id){ await api().post(`/meetings/${id}/mark-attended`, null, { params: { user: role } }); toast.success("Marked attended"); fetchLists(); }
  async function markMissed(id){ await api().post(`/meetings/${id}/mark-missed`, null, { params: { user: role } }); toast.success("Marked missed"); fetchLists(); }
  async function removeMeeting(id){ await api().delete(`/meetings/${id}`); toast.success("Meeting removed"); fetchLists(); }
  function MeetingRow({ m }){
    return (
      <div className="timeline-item p-4 pl-6 rounded-xl border card-hover bg-white" data-testid={`meeting-row-${m.id}`}>
        <span className="timeline-bullet"/>
        <div className="flex items-center gap-2 text-sm text-muted-foreground"><Clock className="size-4"/> {m.start_time} - {m.end_time}</div>
        <div className="font-semibold mt-1">{m.title}</div>
        {m.agenda? <div className="text-sm text-muted-foreground mt-1 leading-relaxed">{m.agenda}</div>:null}
        <div className="text-xs text-muted-foreground mt-1">{(m.participants||[]).join(', ')}</div>
        <div className="flex items-center gap-2 mt-2">
          {role!=='Admin' && (<>
            <Button size="sm" className="btn-soft" onClick={()=>markAttended(m.id)} data-testid={`meeting-row-${m.id}-attended`}><Check className="size-4"/> Attended</Button>
            <Button size="sm" variant="destructive" onClick={()=>markMissed(m.id)} data-testid={`meeting-row-${m.id}-missed`}><Trash2 className="size-4"/> Missed</Button>
          </>)}
          {role==='Admin' && (<>
            <Button size="sm" variant="outline" onClick={()=>{ setEditing(m); setShowForm(true); }} data-testid={`meeting-row-${m.id}-edit`}><Pencil className="size-4"/></Button>
            <Button size="sm" variant="destructive" onClick={()=>removeMeeting(m.id)} data-testid={`meeting-row-${m.id}-delete`}><Trash2 className="size-4"/></Button>
          </>)}
        </div>
      </div>
    );
  }
  return (<Card className="fade-in"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Meetings</div>{isAdmin && (<Button className="btn-primary" onClick={()=>{ setEditing(null); setShowForm(true); }} data-testid="meeting-create-open-button"><Plus className="size-4"/> New Meeting</Button>)}</CardTitle></CardHeader><CardContent>{showForm && (<MeetingForm initial={editing} onClose={()=>setShowForm(false)} onSaved={()=>{ setShowForm(false); fetchLists(); }}/>) }<Tabs defaultValue="scheduled" data-testid="meetings-tabs"><TabsList><TabsTrigger value="scheduled" data-testid="meetings-tab-scheduled">Upcoming</TabsTrigger><TabsTrigger value="attended" data-testid="meetings-tab-attended">Attended</TabsTrigger><TabsTrigger value="missed" data-testid="meetings-tab-missed">Missed</TabsTrigger></TabsList><TabsContent value="scheduled"><div className="timeline space-y-3 mt-3">{scheduled.map(m=> <MeetingRow key={m.id} m={m}/>)}</div></TabsContent><TabsContent value="attended"><div className="timeline space-y-3 mt-3">{attended.map(m=> <MeetingRow key={m.id} m={m}/>)}</div></TabsContent><TabsContent value="missed"><div className="timeline space-y-3 mt-3">{missed.map(m=> <MeetingRow key={m.id} m={m}/>)}</div></TabsContent></Tabs></CardContent></Card>);
}

function AdminOverview(){
  const [s,setS]=useState(null); useEffect(()=>{ api().get('/admin/summary').then(r=>setS(r.data)).catch(()=>{}); },[]);
  const cards = [
    {k:'total_collaborations',label:'Total Collaborations'},
    {k:'total_mou_signed',label:'MoUs Signed'},
    {k:'events_this_month',label:'Events This Month'},
    {k:'pending_deliverables',label:'Pending Deliverables'},
    {k:'investor_active_conversations',label:'Active Investor Conversations'},
    {k:'investor_decks_shared',label:'Decks Shared'},
    {k:'calls_this_week',label:'Calls This Week'},
    {k:'total_expected_investment',label:'Total Expected Investment (Lakhs)'}
  ];
  return (<div className="grid md:grid-cols-4 gap-4" data-testid="admin-overview">{cards.map(c=> (<div key={c.k} className="kpi"><div className="label">{c.label}</div><div className="value">{s? s[c.k]: '—'}</div></div>))}</div>);
}

function Shell(){
  const [gate,setGate]=useState(null); // {role, viewOnly}
  if(!gate){ return <GatePrompt onResolve={setGate} />; }

  return (
    <div className="app-shell">
      <header className="header-blur">
        <div className="mx-auto max-w-6xl px-4 py-3 flex items-center justify-between">
          <div className="font-semibold text-base">TaskSync</div>
          <div className="text-xs text-muted-foreground">AceInt Control Center</div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6 space-y-6">
        <Tabs defaultValue="daily" data-testid="root-tabs">
          <div className="flex items-center justify-between gap-3">
            <TabsList>
              <TabsTrigger value="daily" data-testid="tab-daily">Daily</TabsTrigger>
              <TabsTrigger value="collabs" data-testid="tab-collabs">Collaborations</TabsTrigger>
              <TabsTrigger value="investors" data-testid="tab-investors">Investors</TabsTrigger>
              <TabsTrigger value="general" data-testid="tab-general">General</TabsTrigger>
              <TabsTrigger value="poc" data-testid="tab-poc">POCs</TabsTrigger>
              <TabsTrigger value="admin" data-testid="tab-admin">Admin</TabsTrigger>
            </TabsList>
            <DarkModeToggle />
          </div>
          <TabsContent value="daily"><DailyDashboard readOnly={gate.viewOnly} /></TabsContent>
          <TabsContent value="collabs"><CollaborationsModule readOnly={gate.viewOnly} /></TabsContent>
          <TabsContent value="investors"><InvestorsModule readOnly={gate.viewOnly} /></TabsContent>
          <TabsContent value="general"><GeneralTasksModule readOnly={gate.viewOnly} /></TabsContent>
          <TabsContent value="poc"><POCModule/></TabsContent>
          <TabsContent value="admin"><AdminOverview/></TabsContent>
        </Tabs>
      </main>
    </div>
  );
}

function App(){
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Shell/>} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
