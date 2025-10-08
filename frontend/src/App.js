import { useEffect, useMemo, useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import axios from "axios";
import { format } from "date-fns";
import { Calendar } from "@/components/ui/calendar";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "sonner";
import { Check, Clock, Trash2, CalendarDays, Pencil, Plus, User, Moon } from "lucide-react";

// Shadcn input/textarea
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function api() { return axios.create({ baseURL: API }); }

const users = ["Admin", "Shruti", "Annagha", "Laxman"];
const priorities = ["low", "medium", "high"];

function useTodayISO() { return format(new Date(), "yyyy-MM-dd"); }

function RoleSwitcher({ role, onChange }) {
  return (
    <div className="flex items-center gap-2" data-testid="role-switcher">
      <User className="size-4 opacity-70" />
      <Select value={role} onValueChange={onChange}>
        <SelectTrigger className="w-[160px]" data-testid="role-switcher-trigger"><SelectValue placeholder="Select role" /></SelectTrigger>
        <SelectContent>
          {users.map(u => (<SelectItem key={u} value={u} data-testid={`role-switcher-${u.toLowerCase()}`}>{u}</SelectItem>))}
        </SelectContent>
      </Select>
    </div>
  );
}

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

/* ======================== DAILY (existing) ======================== */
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
      <div className="flex justify-end gap-2 pt-2"><Button variant="ghost" onClick={onClose} data-testid="meeting-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="meeting-form-submit-button">{initial?.id ? "Save" : "Create"}</Button></div>
    </div>
  );
}

function TasksPanel({ role, date }) {
  const [pending, setPending] = useState([]); const [completed, setCompleted] = useState([]); const [deleted, setDeleted] = useState([]);
  const [showForm, setShowForm] = useState(false); const [editing, setEditing] = useState(null);
  const isAdmin = role === "Admin"; const canManage = isAdmin;
  async function fetchLists(){ const who = role === "Admin" ? undefined : role; const params = new URLSearchParams({ date }); if(who) params.append("assigned_to", who); const {data} = await api().get(`/tasks?${params.toString()}`); const items=data||[]; setPending(items.filter(t=>t.status==='pending')); setCompleted(items.filter(t=>t.status==='done')); setDeleted(items.filter(t=>t.status==='deleted')); }
  useEffect(()=>{ fetchLists(); },[role,date]);
  async function markDone(id){ await api().post(`/tasks/${id}/mark-done`); toast.success("Task done"); fetchLists();}
  async function markDeleted(id){ await api().post(`/tasks/${id}/mark-deleted`); toast.success("Task deleted"); fetchLists();}

  function TaskRow({ t }){
    return (
      <div className="flex items-start gap-3 p-3 rounded-lg border card-hover" data-testid={`task-row-${t.id}`}>
        <div className="flex-1"><div className="flex items-center gap-2"><PriorityBadge priority={t.priority} /><div className="font-medium">{t.title}</div></div>{t.description? <div className="text-sm text-muted-foreground mt-1">{t.description}</div>:null}<div className="text-xs text-muted-foreground mt-1">{t.assigned_to} • {t.date}</div></div>
        <div className="flex items-center gap-2">
          {t.status==='pending' && (<><Button size="sm" className="btn-soft" onClick={()=>markDone(t.id)} data-testid={`task-row-${t.id}-done`}><Check className="size-4"/> Done</Button><Button size="sm" variant="destructive" onClick={()=>markDeleted(t.id)} data-testid={`task-row-${t.id}-delete`}><Trash2 className="size-4"/></Button></>)}
          {canManage && (<Button size="sm" variant="outline" onClick={()=>{ setEditing(t); setShowForm(true); }} data-testid={`task-row-${t.id}-edit`}><Pencil className="size-4"/></Button>)}
        </div>
      </div>
    );
  }

  return (
    <Card className="fade-in"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Tasks</div>{canManage && (<Button className="btn-primary" onClick={()=>{ setEditing(null); setShowForm(true); }} data-testid="task-create-open-button"><Plus className="size-4"/> New Task</Button>)}</CardTitle></CardHeader><CardContent>{showForm && (<TaskForm initial={editing} onClose={()=>setShowForm(false)} onSaved={()=>{ setShowForm(false); fetchLists(); }}/>) }<Tabs defaultValue="pending" data-testid="tasks-tabs"><TabsList><TabsTrigger value="pending" data-testid="tasks-tab-pending">Pending</TabsTrigger><TabsTrigger value="completed" data-testid="tasks-tab-completed">Completed</TabsTrigger><TabsTrigger value="deleted" data-testid="tasks-tab-deleted">Deleted</TabsTrigger></TabsList><TabsContent value="pending"><div className="space-y-3 mt-3">{pending.length===0? <div data-testid="tasks-empty">No tasks scheduled today.</div>: pending.map(t=> <TaskRow key={t.id} t={t}/>)}</div></TabsContent><TabsContent value="completed"><div className="space-y-3 mt-3">{completed.map(t=> <TaskRow key={t.id} t={t}/>)}</div></TabsContent><TabsContent value="deleted"><div className="space-y-3 mt-3">{deleted.map(t=> <TaskRow key={t.id} t={t}/>)}</div></TabsContent></Tabs></CardContent></Card>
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
  function MeetingRow({ m }){ return (<div className="flex items-start gap-3 p-3 rounded-lg border card-hover" data-testid={`meeting-row-${m.id}`}><div className="flex items-center gap-2 text-sm text-muted-foreground min-w-[120px]"><Clock className="size-4"/> {m.start_time} - {m.end_time}</div><div className="flex-1"><div className="font-medium">{m.title}</div>{m.agenda? <div className="text-sm text-muted-foreground mt-1">{m.agenda}</div>:null}<div className="text-xs text-muted-foreground mt-1">{(m.participants||[]).join(", ")}</div></div><div className="flex items-center gap-2">{role!=='Admin' && (<><Button size="sm" className="btn-soft" onClick={()=>markAttended(m.id)} data-testid={`meeting-row-${m.id}-attended`}><Check className="size-4"/> Attended</Button><Button size="sm" variant="destructive" onClick={()=>markMissed(m.id)} data-testid={`meeting-row-${m.id}-missed`}><Trash2 className="size-4"/> Missed</Button></>)}{role==='Admin' && (<><Button size="sm" variant="outline" onClick={()=>{ setEditing(m); setShowForm(true); }} data-testid={`meeting-row-${m.id}-edit`}><Pencil className="size-4"/></Button><Button size="sm" variant="destructive" onClick={()=>removeMeeting(m.id)} data-testid={`meeting-row-${m.id}-delete`}><Trash2 className="size-4"/></Button></>)}</div></div>); }
  return (<Card className="fade-in"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Meetings</div>{isAdmin && (<Button className="btn-primary" onClick={()=>{ setEditing(null); setShowForm(true); }} data-testid="meeting-create-open-button"><Plus className="size-4"/> New Meeting</Button>)}</CardTitle></CardHeader><CardContent>{showForm && (<MeetingForm initial={editing} onClose={()=>setShowForm(false)} onSaved={()=>{ setShowForm(false); fetchLists(); }}/>) }<Tabs defaultValue="scheduled" data-testid="meetings-tabs"><TabsList><TabsTrigger value="scheduled" data-testid="meetings-tab-scheduled">Upcoming</TabsTrigger><TabsTrigger value="attended" data-testid="meetings-tab-attended">Attended</TabsTrigger><TabsTrigger value="missed" data-testid="meetings-tab-missed">Missed</TabsTrigger></TabsList><TabsContent value="scheduled"><div className="space-y-3 mt-3">{scheduled.map(m=> <MeetingRow key={m.id} m={m}/>)}</div></TabsContent><TabsContent value="attended"><div className="space-y-3 mt-3">{attended.map(m=> <MeetingRow key={m.id} m={m}/>)}</div></TabsContent><TabsContent value="missed"><div className="space-y-3 mt-3">{missed.map(m=> <MeetingRow key={m.id} m={m}/>)}</div></TabsContent></Tabs></CardContent></Card>);
}

function SummaryBanner({ role, date }){
  const [conflicts, setConflicts] = useState([]);
  async function load(){ if(role==='Admin'){ setConflicts([]); return;} const {data} = await api().get(`/summary`, { params: { user: role, date } }); setConflicts(data.conflicts||[]);} 
  useEffect(()=>{ load(); },[role,date]);
  if(role==='Admin' || !conflicts.length) return null;
  return (<div className="p-3 rounded-lg border bg-amber-50 text-amber-900" data-testid="conflict-warning">Warning: You have {conflicts.length} meeting time conflict(s) today.</div>);
}

/* ======================== NEW MODULES ======================== */
function useOptions(){
  const [opts,setOpts]=useState(null);
  useEffect(()=>{ api().get('/options').then(r=>setOpts(r.data)).catch(()=>setOpts({})); },[]);
  return opts;
}

function CollaborationsModule(){
  const opts = useOptions();
  const [items,setItems]=useState([]); const [showForm,setShowForm]=useState(false);
  const [filters,setFilters]=useState({ search:"", mou_status:"", collab_type:"", monetary:"", owner:"" });

  async function load(){ const params = new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/collabs?${params.toString()}`); setItems(data||[]);} 
  useEffect(()=>{ load(); },[JSON.stringify(filters)]);

  function QuickEdit({ it }){
    const [mou,setMou]=useState(it.mou_status||'');
    const [next,setNext]=useState(it.next_follow_up_date||'');
    const [remarks,setRemarks]=useState(it.remarks||'');
    const [owner,setOwner]=useState(it.assigned_owner||'');
    async function save(){ await api().post(`/collabs/${it.id}/quick-update`, { mou_status:mou || undefined, next_follow_up_date: next || undefined, remarks, assigned_owner: owner || undefined, actor:'Admin'}); toast.success('Saved'); load(); }
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-2 mt-2" data-testid={`collab-quick-${it.id}`}>
        <Select value={mou} onValueChange={setMou}><SelectTrigger data-testid={`collab-mou-${it.id}`}><SelectValue placeholder="MoU status"/></SelectTrigger><SelectContent>{(opts?.mou_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
        <Input type="date" value={next} onChange={e=>setNext(e.target.value)} data-testid={`collab-next-${it.id}`} />
        <Input value={owner} onChange={e=>setOwner(e.target.value)} placeholder="Owner" data-testid={`collab-owner-${it.id}`} />
        <Button className="btn-primary" onClick={save} data-testid={`collab-save-${it.id}`}>Save</Button>
        <div className="md:col-span-4"><Textarea value={remarks} onChange={e=>setRemarks(e.target.value)} placeholder="Remarks" data-testid={`collab-remarks-${it.id}`}/></div>
      </div>
    );
  }

  function CreateForm(){
    const [form,setForm]=useState({ institute_name:"", event_name:"", collab_type:"", event_start_date:"", event_end_date:"", event_link:"", institute_type:"", region_state:"", assigned_owner:"", remarks:"" });
    async function submit(){ 
      const payload = { ...form, poc_names:[], proof_upload_links:[] };
      // Convert empty strings to null for optional enum fields
      if (payload.collab_type === '') payload.collab_type = null;
      if (payload.institute_type === '') payload.institute_type = null;
      if (payload.region_state === '') payload.region_state = null;
      if (payload.assigned_owner === '') payload.assigned_owner = null;
      if (payload.event_link === '') payload.event_link = null;
      if (payload.remarks === '') payload.remarks = null;
      await api().post('/collabs', payload); 
      toast.success('Collaboration created'); 
      setShowForm(false); 
      load(); 
    }
    return (
      <div className="space-y-2" data-testid="collab-form">
        <div className="grid md:grid-cols-3 gap-2">
          <Input placeholder="Institute name" value={form.institute_name} onChange={e=>setForm({...form, institute_name:e.target.value})} data-testid="collab-form-institute"/>
          <Input placeholder="Event name" value={form.event_name} onChange={e=>setForm({...form, event_name:e.target.value})} data-testid="collab-form-event"/>
          <Select value={form.collab_type} onValueChange={v=>setForm({...form, collab_type:v})}><SelectTrigger data-testid="collab-form-type"><SelectValue placeholder="Type"/></SelectTrigger><SelectContent>{(opts?.collab_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Input type="date" value={form.event_start_date} onChange={e=>setForm({...form, event_start_date:e.target.value})} data-testid="collab-form-start"/>
          <Input type="date" value={form.event_end_date} onChange={e=>setForm({...form, event_end_date:e.target.value})} data-testid="collab-form-end"/>
          <Input placeholder="Event URL" value={form.event_link} onChange={e=>setForm({...form, event_link:e.target.value})} data-testid="collab-form-link"/>
          <Select value={form.institute_type} onValueChange={v=>setForm({...form, institute_type:v})}><SelectTrigger data-testid="collab-form-itype"><SelectValue placeholder="Institute Type"/></SelectTrigger><SelectContent>{(opts?.institute_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Select value={form.region_state} onValueChange={v=>setForm({...form, region_state:v})}><SelectTrigger data-testid="collab-form-state"><SelectValue placeholder="State"/></SelectTrigger><SelectContent>{(opts?.states||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Input placeholder="Owner" value={form.assigned_owner} onChange={e=>setForm({...form, assigned_owner:e.target.value})} data-testid="collab-form-owner"/>
        </div>
        <Textarea placeholder="Remarks" value={form.remarks} onChange={e=>setForm({...form, remarks:e.target.value})} data-testid="collab-form-remarks"/>
        <div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="collab-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="collab-form-submit">Create</Button></div>
      </div>
    );
  }

  return (
    <Card className="fade-in" data-testid="collabs-module">
      <CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Collaborations & Partnerships</div><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} data-testid="collab-create-open"><Plus className="size-4"/> New</Button></CardTitle></CardHeader>
      <CardContent>
        {showForm && <CreateForm />}
        <div className="grid md:grid-cols-5 gap-2 mb-3">
          <Input placeholder="Search" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="collab-filter-search"/>
          <Select value={filters.mou_status} onValueChange={v=>setFilters({...filters, mou_status:v})}><SelectTrigger data-testid="collab-filter-mou"><SelectValue placeholder="MoU Status"/></SelectTrigger><SelectContent>{(opts?.mou_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Select value={filters.collab_type} onValueChange={v=>setFilters({...filters, collab_type:v})}><SelectTrigger data-testid="collab-filter-type"><SelectValue placeholder="Type"/></SelectTrigger><SelectContent>{(opts?.collab_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Select value={filters.monetary} onValueChange={v=>setFilters({...filters, monetary:v})}><SelectTrigger data-testid="collab-filter-monetary"><SelectValue placeholder="Monetary"/></SelectTrigger><SelectContent>{(opts?.monetary_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select>
          <Input placeholder="Owner" value={filters.owner} onChange={e=>setFilters({...filters, owner:e.target.value})} data-testid="collab-filter-owner"/>
        </div>
        <div className="space-y-3">
          {items.map(it=> (
            <div key={it.id} className="p-3 rounded-lg border card-hover" data-testid={`collab-row-${it.id}`}>
              <div className="flex flex-wrap items-center justify-between gap-2"><div className="font-medium">{it.institute_name} {it.event_name? '• '+it.event_name: ''}</div><div className="text-xs text-muted-foreground">{it.collab_type || ''} {it.event_start_date? `• ${it.event_start_date}`:''}</div></div>
              <QuickEdit it={it} />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

function InvestorsModule(){
  const opts = useOptions();
  const [items,setItems]=useState([]); const [showForm,setShowForm]=useState(false); const [filters,setFilters]=useState({ search:"", investor_type:"", stage:"", owner:"" });
  async function load(){ const params=new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/investors?${params.toString()}`); setItems(data||[]);} useEffect(()=>{ load(); },[JSON.stringify(filters)]);
  function QuickEdit({ it }){ const [stage,setStage]=useState(it.stage||''); const [next,setNext]=useState(it.next_meeting_date||''); const [notes,setNotes]=useState(it.notes||''); async function save(){ await api().post(`/investors/${it.id}/quick-update`, { stage: stage || undefined, next_meeting_date: next || undefined, notes, actor:'Admin'}); toast.success('Saved'); load(); } return (<div className="grid grid-cols-1 md:grid-cols-4 gap-2 mt-2" data-testid={`inv-quick-${it.id}`}><Select value={stage} onValueChange={setStage}><SelectTrigger data-testid={`inv-stage-${it.id}`}><SelectValue placeholder="Stage"/></SelectTrigger><SelectContent>{(opts?.investor_stages||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input type="date" value={next} onChange={e=>setNext(e.target.value)} data-testid={`inv-next-${it.id}`}/><Button className="btn-primary" onClick={save} data-testid={`inv-save-${it.id}`}>Save</Button><div className="md:col-span-4"><Textarea value={notes} onChange={e=>setNotes(e.target.value)} placeholder="Notes" data-testid={`inv-notes-${it.id}`}/></div></div>); }
  function CreateForm(){ const [f,setF]=useState({investor_name:"", organization_name:"", link_url:"", contact_info:"", stage:"", next_meeting_date:"", investor_type:"", investment_range_lakhs:"", owner:"", notes:""}); async function submit(){ 
    const payload = {...f, investment_range_lakhs: f.investment_range_lakhs? parseFloat(f.investment_range_lakhs): undefined};
    // Convert empty strings to null for optional enum fields
    if (payload.stage === '') payload.stage = null;
    if (payload.investor_type === '') payload.investor_type = null;
    if (payload.link_url === '') payload.link_url = null;
    if (payload.contact_info === '') payload.contact_info = null;
    if (payload.next_meeting_date === '') payload.next_meeting_date = null;
    if (payload.owner === '') payload.owner = null;
    if (payload.notes === '') payload.notes = null;
    if (payload.organization_name === '') payload.organization_name = null;
    await api().post('/investors', payload); 
    toast.success('Investor added'); 
    setShowForm(false); 
    load(); 
  } return (<div className="space-y-2" data-testid="inv-form"><div className="grid md:grid-cols-3 gap-2"><Input placeholder="Investor name" value={f.investor_name} onChange={e=>setF({...f, investor_name:e.target.value})} data-testid="inv-form-name"/><Input placeholder="Organization" value={f.organization_name} onChange={e=>setF({...f, organization_name:e.target.value})} data-testid="inv-form-org"/><Input placeholder="Link" value={f.link_url} onChange={e=>setF({...f, link_url:e.target.value})} data-testid="inv-form-link"/><Input placeholder="Contact" value={f.contact_info} onChange={e=>setF({...f, contact_info:e.target.value})} data-testid="inv-form-contact"/><Select value={f.stage} onValueChange={v=>setF({...f, stage:v})}><SelectTrigger data-testid="inv-form-stage"><SelectValue placeholder="Stage"/></SelectTrigger><SelectContent>{(opts?.investor_stages||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input type="date" value={f.next_meeting_date} onChange={e=>setF({...f, next_meeting_date:e.target.value})} data-testid="inv-form-next"/><Select value={f.investor_type} onValueChange={v=>setF({...f, investor_type:v})}><SelectTrigger data-testid="inv-form-type"><SelectValue placeholder="Type"/></SelectTrigger><SelectContent>{(opts?.investor_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Investment (Lakhs)" value={f.investment_range_lakhs} onChange={e=>setF({...f, investment_range_lakhs:e.target.value})} data-testid="inv-form-amount"/><Input placeholder="Owner" value={f.owner} onChange={e=>setF({...f, owner:e.target.value})} data-testid="inv-form-owner"/></div><Textarea placeholder="Notes" value={f.notes} onChange={e=>setF({...f, notes:e.target.value})} data-testid="inv-form-notes"/><div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="inv-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="inv-form-submit">Create</Button></div></div>); }
  return (<Card className="fade-in" data-testid="investors-module"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Investor & Funding Tracker</div><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} data-testid="inv-create-open"><Plus className="size-4"/> New</Button></CardTitle></CardHeader><CardContent>{showForm && <CreateForm/>}<div className="grid md:grid-cols-4 gap-2 mb-3"><Input placeholder="Search" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="inv-filter-search"/><Select value={filters.investor_type} onValueChange={v=>setFilters({...filters, investor_type:v})}><SelectTrigger data-testid="inv-filter-type"><SelectValue placeholder="Investor Type"/></SelectTrigger><SelectContent>{(opts?.investor_types||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={filters.stage} onValueChange={v=>setFilters({...filters, stage:v})}><SelectTrigger data-testid="inv-filter-stage"><SelectValue placeholder="Stage"/></SelectTrigger><SelectContent>{(opts?.investor_stages||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Owner" value={filters.owner} onChange={e=>setFilters({...filters, owner:e.target.value})} data-testid="inv-filter-owner"/></div><div className="space-y-3">{items.map(it=> (<div key={it.id} className="p-3 rounded-lg border card-hover" data-testid={`inv-row-${it.id}`}><div className="flex items-center justify-between"><div className="font-medium">{it.investor_name} {it.organization_name? '• '+it.organization_name:''}</div><div className="text-xs text-muted-foreground">{it.investor_type || ''}</div></div><QuickEdit it={it}/></div>))}</div></CardContent></Card>);
}

function TechIssuesModule(){
  const opts = useOptions();
  const [items,setItems]=useState([]); const [showForm,setShowForm]=useState(false); const [filters,setFilters]=useState({ search:"", priority:"", status:"", category:"" });
  async function load(){ const params=new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/tech-issues?${params.toString()}`); setItems(data||[]);} useEffect(()=>{ load(); },[JSON.stringify(filters)]);
  function QuickEdit({ it }){ const [status,setStatus]=useState(it.status||''); const [priority,setPriority]=useState(it.priority||''); async function save(){ await api().post(`/tech-issues/${it.id}/quick-update`, { status: status||undefined, priority: priority||undefined }); toast.success('Saved'); load(); } return (<div className="grid grid-cols-1 md:grid-cols-3 gap-2 mt-2" data-testid={`ti-quick-${it.id}`}><Select value={status} onValueChange={setStatus}><SelectTrigger data-testid={`ti-status-${it.id}`}><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.issue_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={priority} onValueChange={setPriority}><SelectTrigger data-testid={`ti-priority-${it.id}`}><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.issue_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Button className="btn-primary" onClick={save} data-testid={`ti-save-${it.id}`}>Save</Button></div>); }
  function CreateForm(){ const [f,setF]=useState({ title:"", category:"", description:"", priority:"", assigned_dev:"", reported_by:"", status:"", expected_resolution_date:"", is_feature_request:false, integration_link:""}); async function submit(){ 
    const payload = {...f};
    // Convert empty strings to null for optional enum fields
    if (payload.category === '') payload.category = null;
    if (payload.priority === '') payload.priority = null;
    if (payload.status === '') payload.status = null;
    if (payload.description === '') payload.description = null;
    if (payload.assigned_dev === '') payload.assigned_dev = null;
    if (payload.reported_by === '') payload.reported_by = null;
    if (payload.expected_resolution_date === '') payload.expected_resolution_date = null;
    if (payload.integration_link === '') payload.integration_link = null;
    await api().post('/tech-issues', payload); 
    toast.success('Issue added'); 
    setShowForm(false); 
    load(); 
  } return (<div className="space-y-2" data-testid="ti-form"><div className="grid md:grid-cols-3 gap-2"><Input placeholder="Title" value={f.title} onChange={e=>setF({...f, title:e.target.value})} data-testid="ti-form-title"/><Select value={f.category} onValueChange={v=>setF({...f, category:v})}><SelectTrigger data-testid="ti-form-category"><SelectValue placeholder="Category"/></SelectTrigger><SelectContent>{(opts?.issue_categories||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={f.priority} onValueChange={v=>setF({...f, priority:v})}><SelectTrigger data-testid="ti-form-priority"><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.issue_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Assigned dev" value={f.assigned_dev} onChange={e=>setF({...f, assigned_dev:e.target.value})} data-testid="ti-form-assignee"/><Input placeholder="Reported by" value={f.reported_by} onChange={e=>setF({...f, reported_by:e.target.value})} data-testid="ti-form-reporter"/><Select value={f.status} onValueChange={v=>setF({...f, status:v})}><SelectTrigger data-testid="ti-form-status"><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.issue_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input type="date" value={f.expected_resolution_date} onChange={e=>setF({...f, expected_resolution_date:e.target.value})} data-testid="ti-form-eta"/><Input placeholder="Integration/Branch link" value={f.integration_link} onChange={e=>setF({...f, integration_link:e.target.value})} data-testid="ti-form-link"/></div><Textarea placeholder="Description" value={f.description} onChange={e=>setF({...f, description:e.target.value})} data-testid="ti-form-desc"/><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.is_feature_request} onChange={e=>setF({...f, is_feature_request:e.target.checked})} data-testid="ti-form-feature"/> Feature Request</label><div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="ti-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="ti-form-submit">Create</Button></div></div>); }
  return (<Card className="fade-in" data-testid="tech-module"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>Tech Issues & Features</div><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} data-testid="ti-create-open"><Plus className="size-4"/> New</Button></CardTitle></CardHeader><CardContent>{showForm && <CreateForm/>}<div className="grid md:grid-cols-4 gap-2 mb-3"><Input placeholder="Search" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="ti-filter-search"/><Select value={filters.category} onValueChange={v=>setFilters({...filters, category:v})}><SelectTrigger data-testid="ti-filter-category"><SelectValue placeholder="Category"/></SelectTrigger><SelectContent>{(opts?.issue_categories||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={filters.priority} onValueChange={v=>setFilters({...filters, priority:v})}><SelectTrigger data-testid="ti-filter-priority"><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.issue_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={filters.status} onValueChange={v=>setFilters({...filters, status:v})}><SelectTrigger data-testid="ti-filter-status"><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.issue_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select></div><div className="space-y-3">{items.map(it=> (<div key={it.id} className="p-3 rounded-lg border card-hover" data-testid={`ti-row-${it.id}`}><div className="flex items-center justify-between"><div className="font-medium">{it.title}</div><div className="text-xs text-muted-foreground">{it.category || ''}</div></div><div className="text-sm text-muted-foreground mt-1">{it.description || ''}</div><QuickEdit it={it}/></div>))}</div></CardContent></Card>);
}

function GeneralTasksModule(){
  const opts = useOptions();
  const [items,setItems]=useState([]); const [showForm,setShowForm]=useState(false); const [filters,setFilters]=useState({ search:"", assigned_to:"", status:"", due_date:"" });
  async function load(){ const params=new URLSearchParams(); Object.entries(filters).forEach(([k,v])=>{ if(v) params.append(k,v);}); const {data}=await api().get(`/general-tasks?${params.toString()}`); setItems(data||[]);} useEffect(()=>{ load(); },[JSON.stringify(filters)]);
  function QuickEdit({ it }){ const [status,setStatus]=useState(it.status||''); const [priority,setPriority]=useState(it.priority||''); async function save(){ await api().post(`/general-tasks/${it.id}/quick-update`, { status: status||undefined, priority: priority||undefined }); toast.success('Saved'); load(); } return (<div className="grid grid-cols-1 md:grid-cols-3 gap-2 mt-2" data-testid={`gt-quick-${it.id}`}><Select value={status} onValueChange={setStatus}><SelectTrigger data-testid={`gt-status-${it.id}`}><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.general_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={priority} onValueChange={setPriority}><SelectTrigger data-testid={`gt-priority-${it.id}`}><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.general_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Button className="btn-primary" onClick={save} data-testid={`gt-save-${it.id}`}>Save</Button></div>); }
  function CreateForm(){ const [f,setF]=useState({ title:"", category:"", description:"", assigned_to:"", due_date:"", status:"", attachments_links:[], priority:"", remarks:"", completion_proof_link:"", recurring:false}); async function submit(){ 
    const payload = {...f};
    // Convert empty strings to null for optional enum fields
    if (payload.category === '') payload.category = null;
    if (payload.status === '') payload.status = null;
    if (payload.priority === '') payload.priority = null;
    if (payload.description === '') payload.description = null;
    if (payload.assigned_to === '') payload.assigned_to = null;
    if (payload.due_date === '') payload.due_date = null;
    if (payload.remarks === '') payload.remarks = null;
    if (payload.completion_proof_link === '') payload.completion_proof_link = null;
    await api().post('/general-tasks', payload); 
    toast.success('Task added'); 
    setShowForm(false); 
    load(); 
  } return (<div className="space-y-2" data-testid="gt-form"><div className="grid md:grid-cols-3 gap-2"><Input placeholder="Title" value={f.title} onChange={e=>setF({...f, title:e.target.value})} data-testid="gt-form-title"/><Select value={f.category} onValueChange={v=>setF({...f, category:v})}><SelectTrigger data-testid="gt-form-category"><SelectValue placeholder="Category"/></SelectTrigger><SelectContent>{(opts?.general_categories||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Assigned to" value={f.assigned_to} onChange={e=>setF({...f, assigned_to:e.target.value})} data-testid="gt-form-assignee"/><Input type="date" value={f.due_date} onChange={e=>setF({...f, due_date:e.target.value})} data-testid="gt-form-due"/><Select value={f.status} onValueChange={v=>setF({...f, status:v})}><SelectTrigger data-testid="gt-form-status"><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.general_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Select value={f.priority} onValueChange={v=>setF({...f, priority:v})}><SelectTrigger data-testid="gt-form-priority"><SelectValue placeholder="Priority"/></SelectTrigger><SelectContent>{(opts?.general_priorities||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input placeholder="Proof link (optional)" value={f.completion_proof_link} onChange={e=>setF({...f, completion_proof_link:e.target.value})} data-testid="gt-form-proof"/></div><Textarea placeholder="Description / Remarks" value={f.description} onChange={e=>setF({...f, description:e.target.value})} data-testid="gt-form-desc"/><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.recurring} onChange={e=>setF({...f, recurring:e.target.checked})} data-testid="gt-form-recurring"/> Recurring</label><div className="flex justify-end gap-2"><Button variant="ghost" onClick={()=>setShowForm(false)} data-testid="gt-form-cancel">Cancel</Button><Button className="btn-primary" onClick={submit} data-testid="gt-form-submit">Create</Button></div></div>); }
  return (<Card className="fade-in" data-testid="general-module"><CardHeader className="flex items-center justify-between"><CardTitle className="flex items-center justify-between w-full"><div>General Task Board / Remarks</div><Button className="btn-primary" onClick={()=>setShowForm(v=>!v)} data-testid="gt-create-open"><Plus className="size-4"/> New</Button></CardTitle></CardHeader><CardContent>{showForm && <CreateForm/>}<div className="grid md:grid-cols-4 gap-2 mb-3"><Input placeholder="Search (title/desc)" value={filters.search} onChange={e=>setFilters({...filters, search:e.target.value})} data-testid="gt-filter-search"/><Input placeholder="Assigned to" value={filters.assigned_to} onChange={e=>setFilters({...filters, assigned_to:e.target.value})} data-testid="gt-filter-assignee"/><Select value={filters.status} onValueChange={v=>setFilters({...filters, status:v})}><SelectTrigger data-testid="gt-filter-status"><SelectValue placeholder="Status"/></SelectTrigger><SelectContent>{(opts?.general_statuses||[]).map(x=> <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent></Select><Input type="date" value={filters.due_date} onChange={e=>setFilters({...filters, due_date:e.target.value})} data-testid="gt-filter-due"/></div><div className="space-y-3">{items.map(it=> (<div key={it.id} className="p-3 rounded-lg border card-hover" data-testid={`gt-row-${it.id}`}><div className="flex items-center justify-between"><div className="font-medium">{it.title}</div><div className="text-xs text-muted-foreground">{it.category || ''}</div></div><div className="text-sm text-muted-foreground mt-1">{it.description || ''}</div><QuickEdit it={it}/></div>))}</div></CardContent></Card>);
}

function AdminOverview(){
  const [s,setS]=useState(null);
  async function load(){ const {data}=await api().get('/admin/summary'); setS(data);} useEffect(()=>{ load(); },[]);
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
  return (
    <div className="grid md:grid-cols-4 gap-4" data-testid="admin-overview">
      {cards.map(c=> (
        <div key={c.k} className="p-4 rounded-xl border bg-white shadow-sm card-hover"><div className="text-xs text-muted-foreground">{c.label}</div><div className="text-2xl font-semibold">{s? s[c.k]: '—'}</div></div>
      ))}
    </div>
  );
}

/* ======================== TOP-LEVEL APP ======================== */
function DailyDashboard(){
  const [role, setRole] = useState("Admin");
  const [date, setDate] = useState(format(new Date(), "yyyy-MM-dd"));
  useEffect(()=>{ api().get("/").catch(()=>{}); },[]);
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between"><RoleSwitcher role={role} onChange={setRole} /><DarkModeToggle/></div>
      <div className="flex flex-col md:flex-row gap-6">
        <div className="md:w-1/3"><Card><CardHeader><CardTitle>Select Date</CardTitle></CardHeader><CardContent><DateSelector date={date} onChange={setDate} /></CardContent></Card></div>
        <div className="md:w-2/3 space-y-3"><SummaryBanner role={role} date={date} /><TasksPanel role={role} date={date} /></div>
      </div>
      <MeetingsPanel role={role} date={date} />
    </div>
  );
}

function Shell(){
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
          <TabsList>
            <TabsTrigger value="daily" data-testid="tab-daily">Daily</TabsTrigger>
            <TabsTrigger value="collabs" data-testid="tab-collabs">Collaborations</TabsTrigger>
            <TabsTrigger value="investors" data-testid="tab-investors">Investors</TabsTrigger>
            <TabsTrigger value="tech" data-testid="tab-tech">Tech</TabsTrigger>
            <TabsTrigger value="general" data-testid="tab-general">General</TabsTrigger>
            <TabsTrigger value="admin" data-testid="tab-admin">Admin</TabsTrigger>
          </TabsList>
          <TabsContent value="daily"><DailyDashboard/></TabsContent>
          <TabsContent value="collabs"><CollaborationsModule/></TabsContent>
          <TabsContent value="investors"><InvestorsModule/></TabsContent>
          <TabsContent value="tech"><TechIssuesModule/></TabsContent>
          <TabsContent value="general"><GeneralTasksModule/></TabsContent>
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
