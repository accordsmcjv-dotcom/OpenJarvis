import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { CheckCircle2, Circle, ListChecks, Pause, Play, Plus, RefreshCw, Trash2 } from 'lucide-react';
import { createMission, deleteMission, fetchMissions, setMissionStatus, updateMissionStep, type Mission, type MissionStep } from '../lib/mission-planner';

const surface = { background: 'var(--color-surface)', border: '1px solid var(--color-border)' };
const muted = { color: 'var(--color-text-secondary)' };
const control = { background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' };
const statusText: Record<string, string> = { active: 'सुरू', paused: 'थांबवले', completed: 'पूर्ण', failed: 'अयशस्वी', pending: 'प्रलंबित', in_progress: 'चालू', skipped: 'वगळले' };

export function MissionPlannerPanel() {
  const [missions, setMissions] = useState<Mission[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [title, setTitle] = useState('');
  const [objective, setObjective] = useState('');
  const [stepTitles, setStepTitles] = useState(['', '']);
  const [stepDescriptions, setStepDescriptions] = useState(['', '']);
  const [resultText, setResultText] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const items = await fetchMissions();
      setMissions(items);
      setSelectedId(current => items.some(item => item.id === current) ? current : (items[0]?.id ?? ''));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'मोहिमा मिळवता आल्या नाहीत.');
    } finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);

  const selected = useMemo(() => missions.find(item => item.id === selectedId) ?? null, [missions, selectedId]);
  const replaceMission = (updated: Mission) => setMissions(items => items.map(item => item.id === updated.id ? updated : item));

  const addStep = () => {
    if (stepTitles.length >= 50) return;
    setStepTitles(items => [...items, '']); setStepDescriptions(items => [...items, '']);
  };
  const removeStep = (index: number) => {
    if (stepTitles.length <= 1) return;
    setStepTitles(items => items.filter((_, i) => i !== index));
    setStepDescriptions(items => items.filter((_, i) => i !== index));
  };
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const steps = stepTitles.map((stepTitle, index) => ({ title: stepTitle.trim(), description: stepDescriptions[index].trim() }));
    if (!title.trim() || steps.some(step => !step.title)) { setError('मोहिमेचे नाव आणि प्रत्येक टप्प्याचे नाव भरा.'); return; }
    setSaving(true); setError('');
    try {
      const created = await createMission({ title: title.trim(), objective: objective.trim(), steps });
      setMissions(items => [created, ...items]); setSelectedId(created.id);
      setTitle(''); setObjective(''); setStepTitles(['', '']); setStepDescriptions(['', '']);
    } catch (err) { setError(err instanceof Error ? err.message : 'मोहिम तयार झाली नाही.'); }
    finally { setSaving(false); }
  };
  const changeStep = async (step: MissionStep, status: 'in_progress' | 'completed' | 'failed' | 'skipped') => {
    if (!selected) return;
    setError('');
    try { replaceMission(await updateMissionStep(selected.id, step.id, status, resultText[step.id] ?? '')); }
    catch (err) { setError(err instanceof Error ? err.message : 'टप्पा अद्ययावत झाला नाही.'); }
  };
  const togglePause = async () => {
    if (!selected) return;
    try { replaceMission(await setMissionStatus(selected.id, selected.status === 'paused' ? 'active' : 'paused')); }
    catch (err) { setError(err instanceof Error ? err.message : 'मोहिमेची स्थिती बदलता आली नाही.'); }
  };
  const removeSelected = async () => {
    if (!selected || !window.confirm('ही मोहीम आणि तिचे सर्व टप्पे हटवायचे आहेत का?')) return;
    try { await deleteMission(selected.id); setMissions(items => items.filter(item => item.id !== selected.id)); setSelectedId(''); }
    catch (err) { setError(err instanceof Error ? err.message : 'मोहिम हटवता आली नाही.'); }
  };

  return <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6 md:px-8">
    <div className="max-w-5xl mx-auto space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>Multi-Step Mission Planner</h1><p className="text-sm mt-1" style={muted}>मोठे काम क्रमवार टप्प्यांत विभागा, प्रगती नोंदवा आणि पुढील टप्पा ठरवा.</p></div>
        <button type="button" onClick={() => void refresh()} disabled={loading} className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm disabled:opacity-50" style={control}><RefreshCw size={14} className={loading ? 'animate-spin' : ''}/> पुन्हा तपासा</button>
      </header>
      {error && <div role="alert" className="rounded-lg px-3 py-2 text-sm" style={{ color: 'var(--color-error)', background: 'color-mix(in srgb, var(--color-error) 10%, transparent)' }}>{error}</div>}
      <section className="rounded-xl p-4 space-y-3" style={surface}>
        <h2 className="font-medium" style={{ color: 'var(--color-text)' }}>नवीन मोहीम तयार करा</h2>
        <form onSubmit={submit} className="space-y-3">
          <label className="block text-sm space-y-1" style={muted}>मोहिमेचे नाव<input value={title} onChange={event => setTitle(event.target.value)} maxLength={180} required className="w-full rounded-lg px-3 py-2" style={control} placeholder="उदा. नवीन प्रकल्प पूर्ण करणे"/></label>
          <label className="block text-sm space-y-1" style={muted}>उद्दिष्ट<textarea value={objective} onChange={event => setObjective(event.target.value)} maxLength={4000} rows={2} className="w-full rounded-lg px-3 py-2" style={control} placeholder="या मोहिमेत काय साध्य करायचे?"/></label>
          <div className="space-y-2"><div className="flex items-center justify-between"><h3 className="text-sm font-medium" style={{ color: 'var(--color-text)' }}>कामाचे टप्पे</h3><button type="button" onClick={addStep} disabled={stepTitles.length >= 50} className="text-xs inline-flex items-center gap-1 rounded-lg px-2 py-1" style={control}><Plus size={13}/> टप्पा जोडा</button></div>
            {stepTitles.map((step, index) => <div key={index} className="grid grid-cols-1 md:grid-cols-[1fr_1fr_auto] gap-2"><input aria-label={`टप्पा ${index + 1}`} value={step} onChange={event => setStepTitles(items => items.map((item, i) => i === index ? event.target.value : item))} maxLength={180} required className="rounded-lg px-3 py-2 text-sm" style={control} placeholder={`टप्पा ${index + 1}`}/><input aria-label={`टप्पा ${index + 1} तपशील`} value={stepDescriptions[index]} onChange={event => setStepDescriptions(items => items.map((item, i) => i === index ? event.target.value : item))} maxLength={4000} className="rounded-lg px-3 py-2 text-sm" style={control} placeholder="टप्प्याचा तपशील (ऐच्छिक)"/><button type="button" onClick={() => removeStep(index)} disabled={stepTitles.length <= 1} aria-label={`टप्पा ${index + 1} काढा`} className="rounded-lg px-3 py-2 text-sm disabled:opacity-40" style={control}><Trash2 size={14}/></button></div>)}
          </div>
          <button type="submit" disabled={saving} className="inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50" style={{ background: 'var(--color-accent)', color: 'white' }}><Plus size={15}/>{saving ? 'तयार करत आहे...' : 'मोहीम तयार करा'}</button>
        </form>
      </section>
      <section className="grid grid-cols-1 md:grid-cols-[280px_1fr] gap-4">
        <aside className="rounded-xl p-3 space-y-2" style={surface}><h2 className="font-medium px-1" style={{ color: 'var(--color-text)' }}>मोहिमा ({missions.length})</h2>
          {missions.length === 0 && <p className="text-sm p-2" style={muted}>अजून मोहीम तयार केलेली नाही.</p>}
          {missions.map(mission => <button type="button" key={mission.id} onClick={() => setSelectedId(mission.id)} className="w-full text-left rounded-lg p-3 space-y-1" style={mission.id === selectedId ? { background: 'var(--color-accent-subtle)', border: '1px solid var(--color-accent)' } : control}><span className="block text-sm font-medium" style={{ color: 'var(--color-text)' }}>{mission.title}</span><span className="block text-xs" style={muted}>{statusText[mission.status]} · {Math.round(mission.progress * 100)}%</span></button>)}
        </aside>
        <div className="rounded-xl p-4 space-y-4 min-w-0" style={surface}>
          {!selected && <div className="py-8 text-center" style={muted}><ListChecks size={28} className="mx-auto mb-2"/><p>तपशील पाहण्यासाठी मोहीम निवडा किंवा नवीन तयार करा.</p></div>}
          {selected && <>
            <div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold" style={{ color: 'var(--color-text)' }}>{selected.title}</h2><p className="text-sm mt-1" style={muted}>{selected.objective || 'उद्दिष्ट दिलेले नाही.'}</p><p className="text-xs mt-2" style={muted}>स्थिती: {statusText[selected.status]}</p></div><div className="flex gap-2"><button type="button" onClick={() => void togglePause()} disabled={!['active','paused'].includes(selected.status)} className="rounded-lg px-3 py-2 text-sm inline-flex items-center gap-1 disabled:opacity-40" style={control}>{selected.status === 'paused' ? <Play size={14}/> : <Pause size={14}/>} {selected.status === 'paused' ? 'पुन्हा सुरू' : 'थांबवा'}</button><button type="button" onClick={() => void removeSelected()} className="rounded-lg px-3 py-2 text-sm" style={control} aria-label="मोहीम हटवा"><Trash2 size={14}/></button></div></div>
            <div className="h-2 rounded-full overflow-hidden" style={{ background: 'var(--color-bg-secondary)' }}><div className="h-full rounded-full" style={{ width: `${Math.round(selected.progress * 100)}%`, background: 'var(--color-accent)' }}/></div>
            <div className="space-y-3">{selected.steps.map((step, index) => <article key={step.id} className="rounded-lg p-3 space-y-2" style={control}><div className="flex items-start gap-2"><div className="pt-0.5">{step.status === 'completed' || step.status === 'skipped' ? <CheckCircle2 size={17}/> : <Circle size={17}/>}</div><div className="min-w-0 flex-1"><div className="flex flex-wrap justify-between gap-2"><strong className="text-sm">{index + 1}. {step.title}</strong><span className="text-xs" style={muted}>{statusText[step.status]}</span></div>{step.description && <p className="text-xs mt-1 whitespace-pre-wrap" style={muted}>{step.description}</p>}{step.result && <p className="text-xs mt-2 whitespace-pre-wrap" style={muted}>निकाल: {step.result}</p>}</div></div>
              {(selected.status === 'active' || selected.status === 'failed') && <div className="flex flex-wrap gap-2"><input aria-label={`${step.title} निकाल`} value={resultText[step.id] ?? ''} onChange={event => setResultText(items => ({ ...items, [step.id]: event.target.value }))} maxLength={8000} className="min-w-0 flex-1 rounded-lg px-2 py-1.5 text-xs" style={{ background: 'var(--color-surface)', color: 'var(--color-text)', border: '1px solid var(--color-border)' }} placeholder="निकाल / नोंद (ऐच्छिक)"/>{step.status === 'pending' || step.status === 'failed' ? <button type="button" onClick={() => void changeStep(step, 'in_progress')} className="rounded-lg px-2 py-1.5 text-xs" style={{ background: 'var(--color-accent)', color: 'white' }}>सुरू करा</button> : null}{step.status === 'in_progress' && <><button type="button" onClick={() => void changeStep(step, 'completed')} className="rounded-lg px-2 py-1.5 text-xs" style={{ background: 'var(--color-accent)', color: 'white' }}>पूर्ण</button><button type="button" onClick={() => void changeStep(step, 'failed')} className="rounded-lg px-2 py-1.5 text-xs" style={control}>अयशस्वी</button></>}{step.status === 'pending' && <button type="button" onClick={() => void changeStep(step, 'skipped')} className="rounded-lg px-2 py-1.5 text-xs" style={control}>वगळा</button>}</div>}
            </article>)}</div>
          </>}
        </div>
      </section>
    </div>
  </div>;
}
