import { useCallback, useEffect, useState } from 'react';
import { CalendarDays, CheckCircle2, Clock3, ListChecks, RefreshCw, Volume2 } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';

type AgentTask = { id: string; description: string; status: string };
type ManagedAgent = { id: string; name: string };
type FollowUp = { id: string; title: string; due_at: string; context?: string; source?: string };

type BriefingData = {
  taskTotal: number;
  taskCompleted: number;
  taskPending: number;
  reminders: FollowUp[];
  overdueCount: number;
  reminderTotal: number;
  taskDataIncomplete: boolean;
};

export function summarizeDailyBriefing(
  tasks: AgentTask[],
  reminders: FollowUp[],
  now = Date.now(),
  taskDataIncomplete = false,
): BriefingData {
  const taskCompleted = tasks.filter((task) => task.status.toLowerCase() === 'completed').length;
  const activeReminders = reminders
    .filter((item) => Number.isFinite(Date.parse(item.due_at)))
    .sort((a, b) => Date.parse(a.due_at) - Date.parse(b.due_at));
  return {
    taskTotal: tasks.length,
    taskCompleted,
    taskPending: tasks.length - taskCompleted,
    reminders: activeReminders.slice(0, 3),
    reminderTotal: activeReminders.length,
    taskDataIncomplete,
    overdueCount: activeReminders.filter((item) => Date.parse(item.due_at) <= now).length,
  };
}

export function buildMarathiBriefingText(data: BriefingData): string {
  const parts = [
    \`आज एकूण \${data.taskTotal} कामे आहेत. त्यापैकी \${data.taskCompleted} पूर्ण झाली आहेत आणि \${data.taskPending} बाकी आहेत.\`,
    \`सक्रिय आठवणी \${data.reminderTotal} आहेत. मुदत संपलेल्या आठवणी \${data.overdueCount} आहेत.\`,
  ];
  if (data.reminders.length > 0) {
    parts.push('पुढील आठवणी: ' + data.reminders.map((item) => item.title).join(', ') + '.');
  } else {
    parts.push('सध्या आगामी आठवणी नाहीत.');
  }
  return parts.join(' ');
}

export function DailyBriefingPanel() {
  const [briefing, setBriefing] = useState<BriefingData | null>(null);
  const [loading, setLoading] = useState(true);
  const [voiceBusy, setVoiceBusy] = useState(false);
  const [audioUrl, setAudioUrl] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const [agentsResponse, remindersResponse] = await Promise.all([
        apiFetch('/v1/managed-agents'),
        apiFetch('/v1/follow-ups?status=active'),
      ]);
      if (!remindersResponse.ok) throw new Error('स्मरणपत्रे मिळाली नाहीत.');
      const remindersData = await remindersResponse.json();
      const reminders: FollowUp[] = remindersData.items ?? [];

      let tasks: AgentTask[] = [];
      let taskDataIncomplete = !agentsResponse.ok;
      if (agentsResponse.ok) {
        const agentsData = await agentsResponse.json();
        const agents: ManagedAgent[] = agentsData.agents ?? [];
        const taskResults = await Promise.allSettled(
          agents.map(async (agent) => {
            const response = await apiFetch(`/v1/managed-agents/${encodeURIComponent(agent.id)}/tasks`);
            if (!response.ok) throw new Error('कामांची यादी मिळाली नाही.');
            const data = await response.json();
            return (data.tasks ?? []) as AgentTask[];
          }),
        );
        taskDataIncomplete = taskResults.some((result) => result.status === 'rejected');
        tasks = taskResults.flatMap((result) => result.status === 'fulfilled' ? result.value : []);
      }
      setBriefing(summarizeDailyBriefing(tasks, reminders, Date.now(), taskDataIncomplete));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'आजचा आढावा मिळवता आला नाही.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl);
  }, [audioUrl]);

  const createVoiceBriefing = async () => {
    if (!briefing) return;
    setVoiceBusy(true);
    try {
      const response = await apiFetch('/v1/speech/synthesize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: buildMarathiBriefingText(briefing) }),
      });
      if (!response.ok) throw new Error('आवाज तयार करता आला नाही. आवाजाची सेवा तपासा.');
      const nextUrl = URL.createObjectURL(await response.blob());
      setAudioUrl(nextUrl);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'आवाज तयार करता आला नाही.');
    } finally {
      setVoiceBusy(false);
    }
  };

  return (
    <section className="mx-auto w-full max-w-3xl space-y-3 p-4" aria-labelledby="daily-briefing-title">
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <CalendarDays className="h-5 w-5 text-cyan-500" />
          <h2 id="daily-briefing-title" className="text-lg font-semibold">आजचा एकत्रित आढावा</h2>
        </div>
        <button type="button" onClick={() => void refresh()} disabled={loading} className="rounded-lg p-2 hover:bg-muted disabled:opacity-50" aria-label="आजचा आढावा पुन्हा मिळवा">
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </header>

      {loading && !briefing ? (
        <p className="rounded-xl border border-border p-4 text-sm text-muted-foreground" role="status">आजचा आढावा तयार होत आहे...</p>
      ) : briefing ? (
        <>
          {briefing.taskDataIncomplete && <p className="rounded-lg border border-amber-500/40 p-3 text-xs text-amber-700" role="status">काही Agent कामांची माहिती मिळाली नाही; कामांची संख्या अपूर्ण असू शकते.</p>}
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <div className="rounded-xl border border-border p-3">
              <ListChecks className="mb-2 h-4 w-4 text-cyan-500" />
              <p className="text-2xl font-semibold tabular-nums">{briefing.taskTotal}</p>
              <p className="text-xs text-muted-foreground">एकूण कामे</p>
            </div>
            <div className="rounded-xl border border-border p-3">
              <CheckCircle2 className="mb-2 h-4 w-4 text-emerald-500" />
              <p className="text-2xl font-semibold tabular-nums">{briefing.taskCompleted}</p>
              <p className="text-xs text-muted-foreground">पूर्ण कामे</p>
            </div>
            <div className="rounded-xl border border-border p-3">
              <Clock3 className="mb-2 h-4 w-4 text-amber-500" />
              <p className="text-2xl font-semibold tabular-nums">{briefing.taskPending}</p>
              <p className="text-xs text-muted-foreground">बाकी कामे</p>
            </div>
          </div>
          <div className="rounded-xl border border-border p-3">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <button type="button" onClick={() => void createVoiceBriefing()} disabled={voiceBusy} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted disabled:opacity-50">
                <Volume2 className="h-4 w-4" /> {voiceBusy ? 'आवाज तयार होत आहे...' : 'मराठी आवाज तयार करा'}
              </button>
              {audioUrl && <audio controls src={audioUrl} className="h-9 max-w-full" aria-label="मराठी दैनिक आढावा" />}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold">आठवणी आणि पुढील कामे</p>
              <p className="text-xs text-muted-foreground">एकूण सक्रिय आठवणी: {briefing.reminderTotal} · पुढील दाखवलेल्या: {briefing.reminders.length}</p>
            </div>
            {briefing.overdueCount > 0 && (
              <p className="mt-2 text-xs font-medium text-amber-600">मुदत संपलेल्या आठवणी: {briefing.overdueCount}</p>
            )}
            {briefing.reminders.length === 0 ? (
              <p className="mt-2 text-sm text-muted-foreground">सध्या आगामी आठवणी नाहीत.</p>
            ) : (
              <ul className="mt-2 space-y-2">
                {briefing.reminders.map((item) => {
                  const overdue = Date.parse(item.due_at) <= Date.now();
                  return (
                    <li key={item.id} className="flex items-start justify-between gap-3 border-t border-border pt-2">
                      <div className="min-w-0">
                        <p className="break-words text-sm">{item.title}</p>
                        {item.context && <p className="text-xs text-muted-foreground">{item.context}</p>}
                      </div>
                      <time className={`shrink-0 text-right text-xs ${overdue ? 'text-amber-600' : 'text-muted-foreground'}`} dateTime={item.due_at}>
                        {new Date(item.due_at).toLocaleString('mr-IN')}
                      </time>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
          <p className="text-xs text-muted-foreground">हा आढावा उपलब्ध Agent कामे आणि सक्रिय स्मरणपत्रांवर आधारित आहे.</p>
        </>
      ) : (
        <p className="rounded-xl border border-dashed border-border p-4 text-sm text-muted-foreground">आढावा उपलब्ध नाही. पुन्हा प्रयत्न करा.</p>
      )}
    </section>
  );
}
