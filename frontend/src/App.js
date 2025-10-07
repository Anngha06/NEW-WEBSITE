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
import { Check, Clock, Trash2, CalendarDays, Pencil, Plus, User } from "lucide-react";

// Shadcn input/textarea
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function api() {
  const instance = axios.create({ baseURL: API });
  return instance;
}

const users = ["Admin", "Shruti", "Annagha"];
const priorities = ["low", "medium", "high"];

function useTodayISO() {
  return format(new Date(), "yyyy-MM-dd");
}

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

function DateSelector({ date, onChange }) {
  const d = date ? new Date(date) : new Date();
  return (
    <div className="flex items-center gap-3" data-testid="date-selector">
      <CalendarDays className="size-4 opacity-70" />
      <div className="hidden md:block text-sm text-muted-foreground">{format(d, "EEE, dd LLL yyyy")}</div>
      <Calendar
        mode="single"
        selected={d}
        onSelect={(val) => onChange(val ? format(val, "yyyy-MM-dd") : date)}
        className="rounded-md border"
      />
    </div>
  );
}

function PriorityBadge({ priority }) {
  const label = (priority || "medium").toLowerCase();
  const cls = label === "high" ? "badge-priority-high" : label === "low" ? "badge-priority-low" : "badge-priority-medium";
  return <span className={`px-2 py-1 rounded-full text-xs ${cls}`} data-testid={`priority-badge-${label}`}>{label}</span>;
}

function TaskForm({ initial, onClose, onSaved }) {
  const [title, setTitle] = useState(initial?.title || "");
  const [description, setDescription] = useState(initial?.description || "");
  const [assignedTo, setAssignedTo] = useState(initial?.assigned_to || "Shruti");
  const [date, setDate] = useState(initial?.date || format(new Date(), "yyyy-MM-dd"));
  const [priority, setPriority] = useState(initial?.priority || "medium");

  async function submit() {
    try {
      const payload = { title, description, assigned_to: assignedTo, date, priority };
      if (initial?.id) {
        const { data } = await api().put(`/tasks/${initial.id}`, payload);
        toast.success("Task updated");
        onSaved(data);
      } else {
        const { data } = await api().post(`/tasks`, payload);
        toast.success("Task created");
        onSaved(data);
      }
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Failed to save task");
    }
  }

  return (
    <div className="space-y-3" data-testid="task-form">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div className="space-y-1">
          <label className="text-sm">Title</label>
          <Input data-testid="task-form-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Prepare report" />
        </div>
        <div className="space-y-1">
          <label className="text-sm">Assignee</label>
          <Select value={assignedTo} onValueChange={setAssignedTo}>
            <SelectTrigger data-testid="task-form-assignee"><SelectValue placeholder="Assignee" /></SelectTrigger>
            <SelectContent>
              {["Shruti", "Annagha"].map((a) => (<SelectItem key={a} value={a} data-testid={`task-form-assignee-${a.toLowerCase()}`}>{a}</SelectItem>))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <label className="text-sm">Date</label>
          <Calendar
            mode="single"
            selected={new Date(date)}
            onSelect={(val) => setDate(val ? format(val, "yyyy-MM-dd") : date)}
            className="rounded-md border"
            data-testid="task-form-date"
          />
        </div>
        <div className="space-y-1">
          <label className="text-sm">Priority</label>
          <Select value={priority} onValueChange={setPriority}>
            <SelectTrigger data-testid="task-form-priority"><SelectValue placeholder="Priority" /></SelectTrigger>
            <SelectContent>
              {priorities.map((p) => (<SelectItem key={p} value={p} data-testid={`task-form-priority-${p}`}>{p}</SelectItem>))}
            </SelectContent>
          </Select>
        </div>
      </div>
      <div className="space-y-1">
        <label className="text-sm">Description</label>
        <Textarea data-testid="task-form-description" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Add some context..." />
      </div>
      <div className="flex justify-end gap-2 pt-2">
        <Button variant="ghost" onClick={onClose} data-testid="task-form-cancel">Cancel</Button>
        <Button className="btn-primary" onClick={submit} data-testid="task-form-submit-button">{initial?.id ? "Save" : "Create"}</Button>
      </div>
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
      if (initial?.id) {
        const { data } = await api().put(`/meetings/${initial.id}`, payload);
        toast.success("Meeting updated");
        onSaved(data);
      } else {
        const { data } = await api().post(`/meetings`, payload);
        toast.success("Meeting created");
        onSaved(data);
      }
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Failed to save meeting");
    }
  }

  return (
    <div className="space-y-3" data-testid="meeting-form">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div className="space-y-1">
          <label className="text-sm">Title</label>
          <Input data-testid="meeting-form-title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Sprint planning" />
        </div>
        <div className="space-y-1">
          <label className="text-sm">Date</label>
          <Calendar
            mode="single"
            selected={new Date(date)}
            onSelect={(val) => setDate(val ? format(val, "yyyy-MM-dd") : date)}
            className="rounded-md border"
            data-testid="meeting-form-date"
          />
        </div>
        <div className="space-y-1">
          <label className="text-sm">Start time</label>
          <Input data-testid="meeting-form-start-time" type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} />
        </div>
        <div className="space-y-1">
          <label className="text-sm">End time</label>
          <Input data-testid="meeting-form-end-time" type="time" value={endTime} onChange={(e) => setEndTime(e.target.value)} />
        </div>
      </div>
      <div className="space-y-1">
        <label className="text-sm">Agenda</label>
        <Textarea data-testid="meeting-form-agenda" value={agenda} onChange={(e) => setAgenda(e.target.value)} placeholder="What are we discussing?" />
      </div>
      <div className="space-y-1">
        <label className="text-sm">Participants</label>
        <div className="flex gap-3">
          <label className="flex items-center gap-2 text-sm"><input data-testid="meeting-form-participant-shruti" type="checkbox" checked={shruti} onChange={(e) => setShruti(e.target.checked)} /> Shruti</label>
          <label className="flex items-center gap-2 text-sm"><input data-testid="meeting-form-participant-annagha" type="checkbox" checked={annagha} onChange={(e) => setAnnagha(e.target.checked)} /> Annagha</label>
        </div>
      </div>
      <div className="flex justify-end gap-2 pt-2">
        <Button variant="ghost" onClick={onClose} data-testid="meeting-form-cancel">Cancel</Button>
        <Button className="btn-primary" onClick={submit} data-testid="meeting-form-submit-button">{initial?.id ? "Save" : "Create"}</Button>
      </div>
    </div>
  );
}

function TasksPanel({ role, date }) {
  const [pending, setPending] = useState([]);
  const [completed, setCompleted] = useState([]);
  const [deleted, setDeleted] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null);

  const isAdmin = role === "Admin";
  const canManage = isAdmin; // admin create/edit; users can mark done/delete from list

  async function fetchLists() {
    const who = role === "Admin" ? undefined : role;
    const params = new URLSearchParams({ date });
    if (who) params.append("assigned_to", who);
    const [all] = await Promise.all([
      api().get(`/tasks?${params.toString()}`)
    ]);
    const items = all.data || [];
    setPending(items.filter((t) => t.status === "pending"));
    setCompleted(items.filter((t) => t.status === "done"));
    setDeleted(items.filter((t) => t.status === "deleted"));
  }

  useEffect(() => { fetchLists(); }, [role, date]);

  async function markDone(id) {
    await api().post(`/tasks/${id}/mark-done`);
    toast.success("Task done");
    fetchLists();
  }
  async function markDeleted(id) {
    await api().post(`/tasks/${id}/mark-deleted`);
    toast.success("Task deleted");
    fetchLists();
  }

  function TaskRow({ t }) {
    return (
      <div className="flex items-start gap-3 p-3 rounded-lg border card-hover" data-testid={`task-row-${t.id}`}>
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <PriorityBadge priority={t.priority} />
            <div className="font-medium">{t.title}</div>
          </div>
          {t.description ? <div className="text-sm text-muted-foreground mt-1">{t.description}</div> : null}
          <div className="text-xs text-muted-foreground mt-1">{t.assigned_to} • {t.date}</div>
        </div>
        <div className="flex items-center gap-2">
          {t.status === 'pending' && (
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

function MeetingsPanel({ role, date }) {
  const [scheduled, setScheduled] = useState([]);
  const [attended, setAttended] = useState([]);
  const [missed, setMissed] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null);

  const isAdmin = role === "Admin";

  async function fetchLists() {
    const params = new URLSearchParams({ date });
    if (role !== "Admin") params.append("participant", role);
    const { data } = await api().get(`/meetings?${params.toString()}`);
    // We need status per user; use /summary for role-specific split
    if (role !== "Admin") {
      const s = await api().get(`/summary`, { params: { user: role, date } });
      setScheduled(s.data.scheduled_meetings || []);
      setAttended(s.data.attended_meetings || []);
      setMissed(s.data.missed_meetings || []);
    } else {
      // Admin: split by overall meeting status
      setScheduled(data.filter(m => m.status === 'scheduled'));
      setAttended(data.filter(m => m.status === 'attended'));
      setMissed(data.filter(m => m.status === 'missed'));
    }
  }

  useEffect(() => { fetchLists(); }, [role, date]);

  async function markAttended(id) {
    await api().post(`/meetings/${id}/mark-attended`, null, { params: { user: role } });
    toast.success("Marked attended");
    fetchLists();
  }
  async function markMissed(id) {
    await api().post(`/meetings/${id}/mark-missed`, null, { params: { user: role } });
    toast.success("Marked missed");
    fetchLists();
  }
  async function removeMeeting(id) {
    await api().delete(`/meetings/${id}`);
    toast.success("Meeting removed");
    fetchLists();
  }

  function MeetingRow({ m }) {
    return (
      <div className="flex items-start gap-3 p-3 rounded-lg border card-hover" data-testid={`meeting-row-${m.id}`}>
        <div className="flex items-center gap-2 text-sm text-muted-foreground min-w-[120px]">
          <Clock className="size-4" /> {m.start_time} - {m.end_time}
        </div>
        <div className="flex-1">
          <div className="font-medium">{m.title}</div>
          {m.agenda ? <div className="text-sm text-muted-foreground mt-1">{m.agenda}</div> : null}
          <div className="text-xs text-muted-foreground mt-1">{(m.participants || []).join(", ")}</div>
        </div>
        <div className="flex items-center gap-2">
          {role !== 'Admin' && (
            <>
              <Button size="sm" className="btn-soft" onClick={() => markAttended(m.id)} data-testid={`meeting-row-${m.id}-attended`}><Check className="size-4" /> Attended</Button>
              <Button size="sm" variant="destructive" onClick={() => markMissed(m.id)} data-testid={`meeting-row-${m.id}-missed`}><Trash2 className="size-4" /> Missed</Button>
            </>
          )}
          {role === 'Admin' && (
            <>
              <Button size="sm" variant="outline" onClick={() => { setEditing(m); setShowForm(true); }} data-testid={`meeting-row-${m.id}-edit`}><Pencil className="size-4" /></Button>
              <Button size="sm" variant="destructive" onClick={() => removeMeeting(m.id)} data-testid={`meeting-row-${m.id}-delete`}><Trash2 className="size-4" /></Button>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <Card className="fade-in">
      <CardHeader className="flex items-center justify-between">
        <CardTitle className="flex items-center justify-between w-full">
          <div>Meetings</div>
          {isAdmin && (
            <Button className="btn-primary" onClick={() => { setEditing(null); setShowForm(true); }} data-testid="meeting-create-open-button">
              <Plus className="size-4" /> New Meeting
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        {showForm && (
          <MeetingForm initial={editing} onClose={() => setShowForm(false)} onSaved={() => { setShowForm(false); fetchLists(); }} />
        )}
        <Tabs defaultValue="scheduled" data-testid="meetings-tabs">
          <TabsList>
            <TabsTrigger value="scheduled" data-testid="meetings-tab-scheduled">Upcoming</TabsTrigger>
            <TabsTrigger value="attended" data-testid="meetings-tab-attended">Attended</TabsTrigger>
            <TabsTrigger value="missed" data-testid="meetings-tab-missed">Missed</TabsTrigger>
          </TabsList>
          <TabsContent value="scheduled">
            <div className="space-y-3 mt-3">{scheduled.map(m => <MeetingRow key={m.id} m={m} />)}</div>
          </TabsContent>
          <TabsContent value="attended">
            <div className="space-y-3 mt-3">{attended.map(m => <MeetingRow key={m.id} m={m} />)}</div>
          </TabsContent>
          <TabsContent value="missed">
            <div className="space-y-3 mt-3">{missed.map(m => <MeetingRow key={m.id} m={m} />)}</div>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}

function SummaryBanner({ role, date }) {
  const [conflicts, setConflicts] = useState([]);

  async function load() {
    if (role === 'Admin') { setConflicts([]); return; }
    const { data } = await api().get(`/summary`, { params: { user: role, date } });
    setConflicts(data.conflicts || []);
  }
  useEffect(() => { load(); }, [role, date]);

  if (role === 'Admin') return null;
  if (!conflicts.length) return null;

  return (
    <div className="p-3 rounded-lg border bg-amber-50 text-amber-900" data-testid="conflict-warning">
      Warning: You have {conflicts.length} meeting time conflict(s) today.
    </div>
  );
}

function Dashboard() {
  const [role, setRole] = useState("Admin");
  const [date, setDate] = useState(format(new Date(), "yyyy-MM-dd"));

  useEffect(() => {
    // Ping API once
    api().get("/").catch(() => {});
  }, []);

  return (
    <div className="app-shell">
      <header className="header-blur">
        <div className="mx-auto max-w-6xl px-4 py-3 flex items-center justify-between">
          <div className="font-semibold text-base">TaskSync</div>
          <RoleSwitcher role={role} onChange={setRole} />
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 space-y-6">
        <div className="flex flex-col md:flex-row gap-6">
          <div className="md:w-1/3">
            <Card>
              <CardHeader>
                <CardTitle>Select Date</CardTitle>
              </CardHeader>
              <CardContent>
                <DateSelector date={date} onChange={setDate} />
              </CardContent>
            </Card>
          </div>
          <div className="md:w-2/3 space-y-3">
            <SummaryBanner role={role} date={date} />
            <TasksPanel role={role} date={date} />
          </div>
        </div>
        <MeetingsPanel role={role} date={date} />
      </main>
    </div>
  );
}

function App() {
  return (
    <div>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;
