import { useEffect, useMemo, useState } from 'react';
import { toast } from 'sonner';
import { Activity, Clock3, Play, Pause, Plus, RefreshCw, Trash2, History } from 'lucide-react';
import {
  createWorkflowRoutine,
  deleteWorkflowRoutine,
  fetchWorkflowHistory,
  fetchWorkflowRoutines,
  runWorkflowRoutine,
  updateWorkflowRoutine,
} from '../../lib/api';
import type { WorkflowRoutine, WorkflowRunRecord } from '../../lib/api';

type AgentOption = { id: string; name: string };

export function WorkflowRoutinesPanel({ agents }: { agents: AgentOption[] }) {
  const [routines, setRoutines] = useState<WorkflowRoutine[]>([]);
  const [name, setName] = useState('');
  const [agentId, setAgentId] = useState('');
  const [stepsText, setStepsText] = useState('');
  const [scheduleType, setScheduleType] = useState('manual');
  const [scheduleValue, setScheduleValue] = useState('');
  const [busy, setBusy] = useState(false);
  const [historyFor, setHistoryFor] = useState<string | null>(null);
  const [history, setHistory] = useState<WorkflowRunRecord[]>([]);
  const agentOptions = useMemo(() => agents.filter((agent) => !!agent.id), [agents]);

  const refresh = async () => {
    try {
      setRoutines(await fetchWorkflowRoutines());
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Workflow list मिळाली नाही.');
    }
  };

  useEffect(() => {
    if (!agentId && agentOptions[0]) setAgentId(agentOptions[0].id);
  }, [agentId, agentOptions]);

  useEffect(() => { void refresh(); }, []);

  const create = async () => {
    const steps = stepsText.split('\n').map((step) => step.trim()).filter(Boolean);
    if (!name.trim() || !agentId || steps.length === 0) {
      toast.error('नाव, Agent आणि किमान एक Step आवश्यक आहे.');
      return;
    }
    setBusy(true);
    try {
      await createWorkflowRoutine({ name: name.trim(), agent_id: agentId, steps, schedule_type: scheduleType, schedule_value: scheduleValue.trim() });
      setName('');
      setStepsText('');
      setScheduleType('manual');
      setScheduleValue('');
      await refresh();
      toast.success('Workflow तयार झाला.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Workflow तयार झाला नाही.');
    } finally { setBusy(false); }
  };

  const run = async (routine: WorkflowRoutine) => {
    setBusy(true);
    try {
      const result = await runWorkflowRoutine(routine.id);
      toast.success(result.status === 'completed' ? 'Workflow पूर्ण झाला.' : 'Workflow पूर्ण झाला नाही.');
      await refresh();
      if (historyFor === routine.id) setHistory(await fetchWorkflowHistory(routine.id));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Workflow चालवता आला नाही.');
      await refresh();
    } finally { setBusy(false); }
  };

  const toggle = async (routine: WorkflowRoutine) => {
    setBusy(true);
    try {
      await updateWorkflowRoutine(routine.id, { enabled: !routine.enabled });
      await refresh();
    } catch (error) { toast.error(error instanceof Error ? error.message : 'बदल जतन झाला नाही.'); }
    finally { setBusy(false); }
  };

  const showHistory = async (id: string) => {
    if (historyFor === id) { setHistoryFor(null); return; }
    try {
      setHistory(await fetchWorkflowHistory(id));
      setHistoryFor(id);
    } catch (error) { toast.error(error instanceof Error ? error.message : 'History मिळाली नाही.'); }
  };

  const remove = async (id: string) => {
    setBusy(true);
    try { await deleteWorkflowRoutine(id); await refresh(); toast.success('Workflow हटवला.'); }
    catch (error) { toast.error(error instanceof Error ? error.message : 'Workflow हटवता आला नाही.'); }
    finally { setBusy(false); }
  };

  return (
    <section className="mb-8 rounded-xl p-4" style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}>
      <div className="flex items-center justify-between gap-3 mb-3">
        <div>
          <h2 className="text-base font-semibold flex items-center gap-2" style={{ color: 'var(--color-text)' }}>
            <Activity size={17} /> Smart Workflow & Routine Automation
          </h2>
          <p className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>
            क्रमाने AI कामे चालवा आणि वेळापत्रक ठरवा. बाह्य कृती आपोआप केल्या जात नाहीत.
          </p>
        </div>
        <button onClick={() => void refresh()} className="p-2 rounded-lg" title="Refresh"><RefreshCw size={15} /></button>
      </div>

      <div className="grid gap-2 md:grid-cols-2 mb-3">
        <input value={name} onChange={(event) => setName(event.target.value)} placeholder="Workflow चे नाव" className="rounded-lg px-3 py-2 text-sm min-w-0" style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }} />
        <select value={agentId} onChange={(event) => setAgentId(event.target.value)} className="rounded-lg px-3 py-2 text-sm min-w-0" style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
          <option value="">Agent निवडा</option>
          {agentOptions.map((agent) => <option key={agent.id} value={agent.id}>{agent.name}</option>)}
        </select>
        <textarea value={stepsText} onChange={(event) => setStepsText(event.target.value)} rows={3} placeholder={'प्रत्येक ओळीत एक Step लिहा\nउदा. आजच्या कामांचा सारांश तयार करा'} className="rounded-lg px-3 py-2 text-sm md:col-span-2" style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }} />
        <select value={scheduleType} onChange={(event) => setScheduleType(event.target.value)} className="rounded-lg px-3 py-2 text-sm" style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
          <option value="manual">Manual — स्वतः चालवा</option>
          <option value="daily">Daily — रोज</option>
          <option value="weekly">Weekly — आठवड्यातून</option>
          <option value="interval">Interval — ठरावीक सेकंदांनी</option>
        </select>
        {scheduleType !== 'manual' && <input value={scheduleValue} onChange={(event) => setScheduleValue(event.target.value)} placeholder={scheduleType === 'daily' ? 'HH:MM (उदा. 09:00)' : scheduleType === 'weekly' ? '1@09:00 (1=सोमवार)' : 'सेकंद (किमान 30)'} className="rounded-lg px-3 py-2 text-sm min-w-0" style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }} />}
      </div>
      <button disabled={busy || !agentOptions.length} onClick={() => void create()} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium disabled:opacity-40" style={{ background: 'var(--color-accent)', color: 'var(--color-on-accent)' }}>
        <Plus size={15} /> Workflow तयार करा
      </button>

      <div className="mt-4 space-y-2">
        {routines.map((routine) => (
          <div key={routine.id} className="rounded-lg p-3" style={{ background: 'var(--color-bg-primary)', border: '1px solid var(--color-border)' }}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="min-w-0">
                <div className="font-medium text-sm" style={{ color: 'var(--color-text)' }}>{routine.name}</div>
                <div className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>
                  {routine.steps.length} Steps · {routine.schedule_type === 'manual' ? 'Manual' : routine.schedule_type + ' · ' + routine.schedule_value} · {routine.status}
                </div>
              </div>
              <div className="flex items-center gap-1">
                <button disabled={busy || !routine.enabled} onClick={() => void run(routine)} className="p-2 rounded-md disabled:opacity-40" title="Run now"><Play size={15} /></button>
                <button disabled={busy} onClick={() => void toggle(routine)} className="p-2 rounded-md" title={routine.enabled ? 'Pause' : 'Resume'}>{routine.enabled ? <Pause size={15} /> : <Clock3 size={15} />}</button>
                <button onClick={() => void showHistory(routine.id)} className="p-2 rounded-md" title="History"><History size={15} /></button>
                <button disabled={busy} onClick={() => void remove(routine.id)} className="p-2 rounded-md" title="Delete"><Trash2 size={15} /></button>
              </div>
            </div>
            {historyFor === routine.id && (
              <div className="mt-3 space-y-2">
                {history.length === 0 && <p className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>अजून Run History नाही.</p>}
                {history.map((entry) => (
                  <div key={entry.id} className="text-xs rounded-md p-2" style={{ background: 'var(--color-bg-secondary)', color: 'var(--color-text-secondary)' }}>
                    <strong>{entry.status}</strong> · {new Date(entry.started_at * 1000).toLocaleString()}
                    {entry.error && <p>{entry.error}</p>}
                    {entry.steps.map((step) => <p key={step.step}>Step {step.step}: {step.status}{step.result ? ' — ' + step.result.slice(0, 180) : ''}</p>)}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {routines.length === 0 && <p className="text-sm py-3" style={{ color: 'var(--color-text-secondary)' }}>अजून Workflow तयार केलेला नाही.</p>}
      </div>
    </section>
  );
}
