import { useCallback, useEffect, useState } from 'react';
import { BellRing, RefreshCw, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';

type Settings = {
  vip_keywords: string[];
  muted_keywords: string[];
  urgent_keywords: string[];
  focus_mode: boolean;
};
type Notice = {
  id: string;
  title: string;
  reason: string;
  due_at: string;
  priority: 'urgent' | 'vip' | 'normal' | 'muted';
  visible: boolean;
};

const defaults: Settings = {
  vip_keywords: [],
  muted_keywords: ['promotion', 'advertisement', 'जाहिरात'],
  urgent_keywords: ['urgent', 'emergency', 'otp', 'fraud', 'payment failed', 'आपत्कालीन', 'तातडीचे', 'ओटीपी', 'फसवणूक'],
  focus_mode: false,
};

export function AttentionFilterPanel() {
  const [settings, setSettings] = useState<Settings>(defaults);
  const [vipText, setVipText] = useState('');
  const [mutedText, setMutedText] = useState('');
  const [items, setItems] = useState<Notice[]>([]);
  const [suppressed, setSuppressed] = useState(0);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    const [settingsResponse, noticesResponse] = await Promise.all([
      apiFetch('/v1/attention-filter/settings'),
      apiFetch('/v1/attention-filter/notifications'),
    ]);
    if (!settingsResponse.ok || !noticesResponse.ok) throw new Error('लक्ष व्यवस्थापन माहिती मिळाली नाही.');
    const nextSettings = await settingsResponse.json();
    const nextNotices = await noticesResponse.json();
    setSettings(nextSettings);
    setItems(nextNotices.items ?? []);
    setSuppressed(nextNotices.suppressed_count ?? 0);
    setVipText((nextSettings.vip_keywords ?? []).join(', '));
    setMutedText((nextSettings.muted_keywords ?? []).join(', '));
  }, []);

  useEffect(() => {
    void refresh().catch(() => undefined);
  }, [refresh]);

  const save = async (changes: Partial<Settings>) => {
    setBusy(true);
    try {
      const response = await apiFetch('/v1/attention-filter/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(changes),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? 'सेटिंग जतन झाली नाही.');
      }
      await refresh();
      toast.success('लक्ष व्यवस्थापन सेटिंग जतन झाली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सेटिंग जतन करता आली नाही.');
    } finally {
      setBusy(false);
    }
  };

  const parseList = (value: string) => value.split(',').map((part) => part.trim()).filter(Boolean);

  return (
    <section className="mx-auto w-full max-w-4xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold"><BellRing className="h-5 w-5 text-cyan-500" /> Intelligent Attention Filter</h2>
          <p className="text-xs text-muted-foreground">महत्त्वाच्या सूचना पुढे, अनावश्यक सूचना शांत.</p>
        </div>
        <button type="button" onClick={() => void refresh().catch((e) => toast.error(e.message))} aria-label="सूचना रिफ्रेश करा" className="rounded-lg p-2 hover:bg-muted"><RefreshCw className="h-4 w-4" /></button>
      </header>

      <div className="flex items-center justify-between gap-3 rounded-xl border border-border p-3">
        <div>
          <p className="text-sm font-semibold">Focus Mode</p>
          <p className="text-xs text-muted-foreground">सामान्य सूचना थांबवा; VIP आणि तातडीच्या सूचना दिसू द्या.</p>
        </div>
        <button type="button" disabled={busy} aria-pressed={settings.focus_mode}
          onClick={() => void save({ focus_mode: !settings.focus_mode })}
          className={`rounded-lg px-4 py-2 text-sm font-medium ${settings.focus_mode ? 'bg-cyan-600 text-white' : 'border border-border hover:bg-muted'}`}>
          {settings.focus_mode ? 'सुरू आहे' : 'बंद आहे'}
        </button>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-2 rounded-xl border border-border p-3">
          <span className="text-sm font-semibold">VIP संपर्क / शब्द</span>
          <textarea value={vipText} onChange={(e) => setVipText(e.target.value)} rows={3} maxLength={1000} placeholder="उदा. Sonu, शिव, मल्हार" className="w-full rounded-lg border border-border bg-background p-2 text-sm" />
          <button type="button" disabled={busy} onClick={() => void save({ vip_keywords: parseList(vipText) })} className="rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">VIP यादी जतन करा</button>
        </label>
        <label className="space-y-2 rounded-xl border border-border p-3">
          <span className="text-sm font-semibold">शांत ठेवायचे शब्द</span>
          <textarea value={mutedText} onChange={(e) => setMutedText(e.target.value)} rows={3} maxLength={1000} placeholder="उदा. promotion, advertisement" className="w-full rounded-lg border border-border bg-background p-2 text-sm" />
          <button type="button" disabled={busy} onClick={() => void save({ muted_keywords: parseList(mutedText) })} className="rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">यादी जतन करा</button>
        </label>
      </div>

      <div className="flex items-center gap-2 text-xs text-muted-foreground"><ShieldCheck className="h-4 w-4" /> नियम स्थानिक सर्व्हरवरील SQLite मध्ये जतन होतात. बाहेर संदेश पाठवला जात नाही.</div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">प्राधान्याने दाखवलेल्या सूचना ({items.length})</h3>
        <span className="text-xs text-muted-foreground">शांत ठेवलेल्या: {suppressed}</span>
      </div>
      {items.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">सध्या दाखवण्यासारखी सूचना नाही.</p> : items.map((item) => (
        <article key={item.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
          <div className="min-w-0">
            <p className="text-sm font-semibold">{item.title}</p>
            <p className="text-xs text-muted-foreground">{item.reason}</p>
            <p className="mt-1 text-xs text-muted-foreground">{item.due_at ? new Date(item.due_at).toLocaleString() : ''}</p>
          </div>
          <span className="shrink-0 rounded-full border border-border px-2 py-1 text-xs">{item.priority === 'urgent' ? 'तातडीचे' : item.priority === 'vip' ? 'VIP' : 'सामान्य'}</span>
        </article>
      ))}
    </section>
  );
}
