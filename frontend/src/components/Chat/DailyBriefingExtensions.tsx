import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CalendarClock, CloudSun, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';

type AgentTask = { id: string; description?: string; title?: string; status: string; priority?: string; due_at?: string };
type FollowUp = { id: string; title: string; due_at: string };
type PriorityItem = { id: string; title: string; due_at?: string; reason: string };
type CalendarEvent = { id: string; title: string; starts_at: string; url?: string | null };
type WeatherData = { current?: { temperature?: number; feels_like?: number; description?: string; humidity_percent?: number }; location?: { name?: string; country?: string }; units?: string };

export function hasIncompleteBriefingPriorities(agentsFailed: boolean, remindersFailed: boolean, taskFailures: number): boolean {
  return agentsFailed || remindersFailed || taskFailures > 0;
}

export function summarizeBriefingPriorities(tasks: AgentTask[], reminders: FollowUp[], now = Date.now()): PriorityItem[] {
  const items: PriorityItem[] = [];
  for (const task of tasks) {
    if (task.status.toLowerCase() === 'completed') continue;
    const due = task.due_at ? Date.parse(task.due_at) : NaN;
    const priority = (task.priority || '').toLowerCase();
    const overdue = Number.isFinite(due) && due <= now;
    if (overdue || ['urgent', 'critical', 'high'].includes(priority)) {
      items.push({
        id: `task:${task.id}`,
        title: task.title || task.description || 'काम',
        due_at: task.due_at,
        reason: overdue ? 'मुदत संपली' : 'उच्च प्राधान्य',
      });
    }
  }
  for (const reminder of reminders) {
    const due = Date.parse(reminder.due_at);
    if (Number.isFinite(due) && due <= now + 24 * 60 * 60 * 1000) {
      items.push({
        id: `reminder:${reminder.id}`,
        title: reminder.title,
        due_at: reminder.due_at,
        reason: due <= now ? 'मुदत संपली' : 'आजची आठवण',
      });
    }
  }
  return items
    .sort((a, b) => {
      const aDue = a.due_at ? Date.parse(a.due_at) : Number.POSITIVE_INFINITY;
      const bDue = b.due_at ? Date.parse(b.due_at) : Number.POSITIVE_INFINITY;
      return aDue - bDue;
    })
    .slice(0, 5);
}

async function readJson<T>(path: string): Promise<T> {
  const response = await apiFetch(path);
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json() as Promise<T>;
}

export function DailyBriefingExtensions() {
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [calendarConnected, setCalendarConnected] = useState(false);
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [priorities, setPriorities] = useState<PriorityItem[]>([]);
  const [prioritiesUnavailable, setPrioritiesUnavailable] = useState(false);
  const [calendarUnavailable, setCalendarUnavailable] = useState(false);
  const [weatherUnavailable, setWeatherUnavailable] = useState(false);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    const [calendarResult, weatherResult, agentsResult, remindersResult] = await Promise.allSettled([
      readJson<{ connected: boolean; items: CalendarEvent[] }>('/v1/connectors/briefing/calendar?limit=8'),
      readJson<{ available: boolean; weather: WeatherData }>('/v1/connectors/briefing/weather'),
      readJson<{ agents?: Array<{ id: string }> }>('/v1/managed-agents'),
      readJson<{ items?: FollowUp[] }>('/v1/follow-ups?status=active'),
    ]);

    if (calendarResult.status === 'fulfilled') {
      setCalendarConnected(calendarResult.value.connected);
      setEvents(calendarResult.value.items || []);
      setCalendarUnavailable(false);
    } else {
      setCalendarUnavailable(true);
      setEvents([]);
    }
    if (weatherResult.status === 'fulfilled') {
      setWeather(weatherResult.value.weather || null);
      setWeatherUnavailable(!weatherResult.value.available);
    } else {
      setWeather(null);
      setWeatherUnavailable(true);
    }

    const agents = agentsResult.status === 'fulfilled' ? agentsResult.value.agents || [] : [];
    const taskResults = await Promise.allSettled(agents.map(async (agent) => {
      const data = await readJson<{ tasks?: AgentTask[] }>(`/v1/managed-agents/${encodeURIComponent(agent.id)}/tasks`);
      return data.tasks || [];
    }));
    const tasks = taskResults.flatMap((result) => result.status === 'fulfilled' ? result.value : []);
    const reminders = remindersResult.status === 'fulfilled' ? remindersResult.value.items || [] : [];
    const prioritiesFailed = hasIncompleteBriefingPriorities(
      agentsResult.status === 'rejected',
      remindersResult.status === 'rejected',
      taskResults.filter((result) => result.status === 'rejected').length,
    );
    setPrioritiesUnavailable(prioritiesFailed);
    setPriorities(summarizeBriefingPriorities(tasks, reminders));
    setLoading(false);
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  return (
    <section className="mx-auto w-full max-w-3xl space-y-3 p-4" aria-labelledby="briefing-extensions-title" aria-live="polite">
      <header className="flex items-center justify-between gap-3">
        <h2 id="briefing-extensions-title" className="text-base font-semibold">दैनिक आढावा — अतिरिक्त माहिती</h2>
        <button type="button" onClick={() => void refresh()} disabled={loading} className="rounded-lg p-2 hover:bg-muted disabled:opacity-50" aria-label="अतिरिक्त माहिती पुन्हा मिळवा">
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </header>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-border p-3">
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold"><CalendarClock className="h-4 w-4 text-cyan-500" /> पुढील कार्यक्रम</div>
          {loading && events.length === 0 ? <p className="text-xs text-muted-foreground">माहिती मिळवत आहे...</p> :
            calendarUnavailable ? <p className="text-xs text-muted-foreground">कॅलेंडर माहिती सध्या उपलब्ध नाही.</p> :
            !calendarConnected ? <p className="text-xs text-muted-foreground">Google Calendar जोडलेले नाही.</p> :
            events.length === 0 ? <p className="text-xs text-muted-foreground">पुढील कार्यक्रम आढळले नाहीत.</p> :
            <ul className="space-y-2">{events.map((event) => <li key={event.id} className="border-t border-border pt-2">
              <p className="text-sm">{event.url ? <a href={event.url} target="_blank" rel="noreferrer" className="underline underline-offset-2">{event.title}</a> : event.title}</p>
              <time className="text-xs text-muted-foreground" dateTime={event.starts_at}>{new Date(event.starts_at).toLocaleString('mr-IN')}</time>
            </li>)}</ul>}
        </div>

        <div className="rounded-xl border border-border p-3">
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold"><CloudSun className="h-4 w-4 text-cyan-500" /> बदनेरा येथील हवामान</div>
          {loading && !weather ? <p className="text-xs text-muted-foreground">हवामान मिळवत आहे...</p> :
            weatherUnavailable || !weather?.current ? <p className="text-xs text-muted-foreground">हवामान उपलब्ध नाही. Weather API key आणि परवानगी तपासा.</p> :
            <div>
              <p className="text-2xl font-semibold tabular-nums">{Math.round(weather.current.temperature ?? 0)}°C</p>
              <p className="text-sm">{weather.current.description || 'सध्याची स्थिती'}</p>
              <p className="mt-1 text-xs text-muted-foreground">जाणवणारे {Math.round(weather.current.feels_like ?? weather.current.temperature ?? 0)}°C · आर्द्रता {weather.current.humidity_percent ?? '—'}%</p>
            </div>}
        </div>
      </div>

      <div className="rounded-xl border border-border p-3">
        <div className="mb-2 flex items-center gap-2 text-sm font-semibold"><AlertTriangle className="h-4 w-4 text-amber-500" /> महत्त्वाची प्रलंबित कामे</div>
        {prioritiesUnavailable && <p role="status" className="mb-2 text-xs text-amber-600">काही कामे किंवा आठवणी मिळाल्या नाहीत. दाखवलेली माहिती अपूर्ण असू शकते; पुन्हा प्रयत्न करा.</p>}
        {priorities.length === 0 ? <p className="text-xs text-muted-foreground">{prioritiesUnavailable ? 'माहिती मिळाली नाही; त्यामुळे प्राधान्याची कामे तपासता आली नाहीत.' : 'उच्च प्राधान्याची किंवा जवळ आलेली कामे नाहीत.'}</p> :
          <ul className="space-y-2">{priorities.map((item) => <li key={item.id} className="flex items-start justify-between gap-3 border-t border-border pt-2">
            <span className="text-sm">{item.title}</span>
            <span className="shrink-0 text-right text-xs text-amber-600">{item.reason}{item.due_at ? ` · ${new Date(item.due_at).toLocaleString('mr-IN')}` : ''}</span>
          </li>)}</ul>}
      </div>
      <p className="text-xs text-muted-foreground">कॅलेंडर व हवामान जोडणी/परवानगी उपलब्ध असेल तेव्हाच माहिती दाखवली जाते.</p>
    </section>
  );
}
