import { useCallback, useEffect, useState } from 'react';
import { BellRing, RefreshCw, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../../lib/api';
import { androidAttention } from '../../lib/androidAttention';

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
type NativeStatus = Awaited<ReturnType<typeof androidAttention.getStatus>>;

const defaults: Settings = {
  vip_keywords: [],
  muted_keywords: ['promotion', 'advertisement', 'जाहिरात'],
  urgent_keywords: ['urgent', 'emergency', 'otp', 'fraud', 'payment failed', 'आपत्कालीन', 'तातडीचे', 'ओटीपी', 'फसवणूक'],
  focus_mode: false,
};

const parseList = (value: string) => value.split(',').map((part) => part.trim()).filter(Boolean);

export function AttentionFilterPanel() {
  const [settings, setSettings] = useState<Settings>(defaults);
  const [vipText, setVipText] = useState('');
  const [mutedText, setMutedText] = useState('');
  const [phoneText, setPhoneText] = useState('');
  const [focusStart, setFocusStart] = useState('22:00');
  const [focusEnd, setFocusEnd] = useState('07:00');
  const [scheduleEnabled, setScheduleEnabled] = useState(false);
  const [nativeStatus, setNativeStatus] = useState<NativeStatus | null>(null);
  const [hideNativeNotifications, setHideNativeNotifications] = useState(false);
  const [vipRingBoost, setVipRingBoost] = useState(false);
  const [vipRingVolume, setVipRingVolume] = useState(10);
  const [items, setItems] = useState<Notice[]>([]);
  const [suppressed, setSuppressed] = useState(0);
  const [busy, setBusy] = useState(false);
  const isAndroid = androidAttention.isNative();

  const refresh = useCallback(async () => {
    const [settingsResponse, noticesResponse] = await Promise.all([
      apiFetch('/v1/attention-filter/settings'),
      apiFetch('/v1/attention-filter/notifications'),
    ]);
    if (!settingsResponse.ok || !noticesResponse.ok) throw new Error('लक्ष व्यवस्थापन माहिती मिळाली नाही.');
    const nextSettings = await settingsResponse.json() as Settings;
    const nextNotices = await noticesResponse.json();
    setSettings(nextSettings);
    setVipText((nextSettings.vip_keywords ?? []).join(', '));
    setMutedText((nextSettings.muted_keywords ?? []).join(', '));
    if (androidAttention.isNative()) {
      await androidAttention.saveFilterRules({
        vipKeywords: nextSettings.vip_keywords ?? [],
        mutedKeywords: nextSettings.muted_keywords ?? [],
        urgentKeywords: nextSettings.urgent_keywords ?? [],
      });
    }

    let combined: Notice[] = nextNotices.items ?? [];
    let hidden = nextNotices.suppressed_count ?? 0;
    if (androidAttention.isNative()) {
      const status = await androidAttention.getStatus();
      setNativeStatus(status);
      setFocusStart(status.focusStart || '22:00');
      setFocusEnd(status.focusEnd || '07:00');
      setScheduleEnabled(status.focusScheduleEnabled);
      setHideNativeNotifications(status.hideNotifications);
      setVipRingBoost(status.vipRingBoost);
      setVipRingVolume(status.vipRingVolume || 10);
      setPhoneText((status.vipNumbers ?? []).join(', '));
      const classified = await Promise.all(status.notifications.map(async (notice) => {
        try {
          const response = await apiFetch('/v1/attention-filter/classify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              title: notice.title || 'सूचना',
              body: notice.body || '',
              sender: notice.packageName || '',
            }),
          });
          if (!response.ok) return null;
          const result = await response.json();
          const visible = result.visible && (!status.focusMode || ['urgent', 'vip'].includes(result.priority));
          return {
            id: notice.id,
            title: notice.title || notice.packageName,
            reason: [notice.packageName, notice.body].filter(Boolean).join(' · ') || result.reason,
            due_at: notice.postedAt ? new Date(notice.postedAt).toISOString() : '',
            priority: result.priority,
            visible,
          } as Notice;
        } catch {
          return null;
        }
      }));
      const nativeItems = classified.filter((item): item is Notice => item !== null);
      hidden += nativeItems.filter((item) => !item.visible).length;
      combined = [...nativeItems.filter((item) => item.visible), ...combined];
    } else {
      setNativeStatus(null);
    }
    setItems(combined);
    setSuppressed(hidden);
  }, []);

  useEffect(() => {
    void refresh().catch(() => undefined);
    const onFocus = () => void refresh().catch(() => undefined);
    const interval = window.setInterval(() => void refresh().catch(() => undefined), 30000);
    window.addEventListener('focus', onFocus);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener('focus', onFocus);
    };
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
      if (changes.focus_mode !== undefined && androidAttention.isNative()) {
        await androidAttention.setFocusMode(changes.focus_mode);
      }
      await refresh();
      toast.success('लक्ष व्यवस्थापन सेटिंग जतन झाली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सेटिंग जतन करता आली नाही.');
    } finally {
      setBusy(false);
    }
  };

  const clearNativeNotifications = async () => {
    if (!androidAttention.isNative()) return;
    setBusy(true);
    try {
      await androidAttention.clearNotifications();
      await refresh();
      toast.success('फोनवरील पकडलेल्या सूचना पुसल्या.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सूचना पुसता आल्या नाहीत.');
    } finally {
      setBusy(false);
    }
  };

  const saveSchedule = async () => {
    if (!androidAttention.isNative()) {
      toast.error('वेळेनुसार Focus Mode Android अॅपमध्ये सेट करा.');
      return;
    }
    setBusy(true);
    try {
      await androidAttention.saveFocusSchedule(scheduleEnabled, focusStart, focusEnd);
      await refresh();
      toast.success(scheduleEnabled ? 'दररोजचे Focus वेळापत्रक सुरू झाले.' : 'Focus वेळापत्रक बंद झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'वेळापत्रक जतन झाले नाही.');
    } finally {
      setBusy(false);
    }
  };

  const savePhoneNumbers = async () => {
    if (!androidAttention.isNative()) return;
    setBusy(true);
    try {
      await androidAttention.saveVipNumbers(parseList(phoneText));
      await refresh();
      toast.success('VIP फोन नंबर जतन झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'VIP नंबर जतन झाले नाहीत.');
    } finally {
      setBusy(false);
    }
  };

  const saveNativeNotificationPreference = async (enabled: boolean) => {
    setBusy(true);
    try {
      await androidAttention.setHideNotifications(enabled);
      setHideNativeNotifications(enabled);
      toast.success(enabled ? 'निवडलेल्या सूचना Android सूचना-पटलातूनही लपवल्या जातील.' : 'Android सूचना-पटलातील सूचना लपवणे बंद केले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सूचना सेटिंग जतन झाली नाही.');
    } finally {
      setBusy(false);
    }
  };

  const saveNativeCallPreference = async () => {
    setBusy(true);
    try {
      await androidAttention.saveCallPrioritySettings(vipRingBoost, vipRingVolume);
      toast.success(vipRingBoost ? 'VIP कॉलसाठी रिंग आवाजाची पातळी जतन झाली.' : 'VIP Ring Boost बंद झाले.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'VIP कॉल सेटिंग जतन झाले नाही.');
    } finally {
      setBusy(false);
    }
  };

  const requestNotificationAccess = async () => {
    try {
      await androidAttention.openNotificationAccessSettings();
      toast('SHIVAM साठी Notification Access परवानगी सुरू करा.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'सेटिंग उघडता आली नाही.');
    }
  };

  const requestCallRole = async () => {
    try {
      await androidAttention.requestCallScreeningRole();
      toast('Android च्या स्क्रीनवर SHIVAM ला Call Screening भूमिका द्या.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Call Screening भूमिका उपलब्ध नाही.');
    }
  };

  const focusModeActive = nativeStatus?.focusScheduleEnabled ? nativeStatus.focusMode : settings.focus_mode;
  let lastCall: { number?: string; vip?: boolean } | null = null;
  if (nativeStatus?.lastCall) {
    try { lastCall = JSON.parse(nativeStatus.lastCall); } catch { lastCall = null; }
  }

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
        <button type="button" disabled={busy} aria-pressed={focusModeActive}
          onClick={() => void save({ focus_mode: !focusModeActive })}
          className={`rounded-lg px-4 py-2 text-sm font-medium ${focusModeActive ? 'bg-cyan-600 text-white' : 'border border-border hover:bg-muted'}`}>
          {focusModeActive ? 'सुरू आहे' : 'बंद आहे'}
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

      {isAndroid && (
        <div className="space-y-3 rounded-xl border border-border p-3">
          <h3 className="text-sm font-semibold">Android सूचना आणि कॉल परवानग्या</h3>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm">सर्व अॅप्सच्या सूचना</span>
            <button type="button" onClick={() => void requestNotificationAccess()} className="rounded-lg border border-border px-3 py-2 text-xs">
              {nativeStatus?.notificationAccess ? 'परवानगी सुरू आहे' : 'Notification Access सुरू करा'}
            </button>
          </div>
          <p className="text-xs text-muted-foreground">परवानगी दिल्यावर SHIVAM सूचना वाचून या पॅनेलमध्ये प्राधान्य लावेल. Android च्या मूळ सूचना आपोआप हटवल्या जाणार नाहीत.</p>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm">VIP फोन कॉल ओळख</span>
            <button type="button" onClick={() => void requestCallRole()} className="rounded-lg border border-border px-3 py-2 text-xs">
              {nativeStatus?.callScreeningRole ? 'Call Screening सुरू आहे' : 'Call Screening परवानगी द्या'}
            </button>
          </div>
          <label className="block space-y-2">
            <span className="text-sm font-semibold">VIP फोन नंबर (स्वल्पविरामाने वेगळे करा)</span>
            <textarea value={phoneText} onChange={(e) => setPhoneText(e.target.value)} rows={2} maxLength={600} placeholder="उदा. +9198XXXXXXXX, 98XXXXXXXX" className="w-full rounded-lg border border-border bg-background p-2 text-sm" />
            <button type="button" disabled={busy} onClick={() => void savePhoneNumbers()} className="rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">VIP नंबर जतन करा</button>
          </label>
          {lastCall && <p className="text-xs text-muted-foreground">शेवटचा कॉल: {lastCall.number || 'नंबर उपलब्ध नाही'} · {lastCall.vip ? 'VIP' : 'सामान्य'} (कॉल ब्लॉक केलेला नाही)</p>}
          <label className="flex items-start gap-2 text-sm">
            <input type="checkbox" checked={hideNativeNotifications} disabled={busy} onChange={(e) => void saveNativeNotificationPreference(e.target.checked)} />
            <span><strong>फिल्टर केलेल्या सूचना Android सूचना-पटलातून लपवा</strong><span className="block text-xs text-muted-foreground">Muted शब्दांच्या सूचना लपतील; Focus Mode मध्ये VIP आणि तातडीच्या सूचना दिसतील.</span></span>
          </label>
          <div className="space-y-2 rounded-lg border border-border p-2">
            <label className="flex items-start gap-2 text-sm">
              <input type="checkbox" checked={vipRingBoost} disabled={busy} onChange={(e) => setVipRingBoost(e.target.checked)} />
              <span><strong>VIP कॉलचा रिंग आवाज वाढवा</strong><span className="block text-xs text-muted-foreground">फक्त VIP नंबरचा कॉल आल्यावर फोनचा Ring volume निवडलेल्या पातळीवर बदलेल.</span></span>
            </label>
            <label className="block space-y-1 text-xs text-muted-foreground">VIP Ring Volume: {vipRingVolume}/15
              <input type="range" min="1" max="15" value={vipRingVolume} onChange={(e) => setVipRingVolume(Number(e.target.value))} className="w-full" />
            </label>
            <p className="text-xs text-muted-foreground">हा बदल फोनच्या रिंग आवाजावर लागू होईल आणि आपोआप पूर्ववत होणार नाही; नंतर फोनच्या आवाज सेटिंगमधून कमी करू शकता.</p>
            <button type="button" disabled={busy} onClick={() => void saveNativeCallPreference()} className="rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">VIP कॉल सेटिंग जतन करा</button>
          </div>
        </div>
      )}

      {isAndroid && (
        <div className="space-y-3 rounded-xl border border-border p-3">
          <h3 className="text-sm font-semibold">दररोजचे Focus वेळापत्रक</h3>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={scheduleEnabled} onChange={(e) => setScheduleEnabled(e.target.checked)} />
            वेळापत्रक सुरू करा
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="space-y-1 text-xs text-muted-foreground">सुरू होण्याची वेळ
              <input type="time" value={focusStart} onChange={(e) => setFocusStart(e.target.value)} className="w-full rounded-lg border border-border bg-background p-2 text-sm text-foreground" />
            </label>
            <label className="space-y-1 text-xs text-muted-foreground">बंद होण्याची वेळ
              <input type="time" value={focusEnd} onChange={(e) => setFocusEnd(e.target.value)} className="w-full rounded-lg border border-border bg-background p-2 text-sm text-foreground" />
            </label>
          </div>
          <button type="button" disabled={busy} onClick={() => void saveSchedule()} className="rounded-lg border border-border px-3 py-2 text-xs hover:bg-muted">वेळापत्रक जतन करा</button>
          <p className="text-xs text-muted-foreground">फोन रीस्टार्ट झाल्यावरही वेळापत्रक पुन्हा सुरू होईल. Android Doze मुळे अलार्म काही मिनिटे उशिरा लागू शकतो.</p>
        </div>
      )}

      <div className="flex items-center gap-2 text-xs text-muted-foreground"><ShieldCheck className="h-4 w-4" /> नियम आणि पकडलेल्या सूचनांची माहिती फोनवरच साठते. बाहेर पाठवली जात नाही.</div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">प्राधान्याने दाखवलेल्या सूचना ({items.length})</h3>
        <div className="flex items-center gap-2"><span className="text-xs text-muted-foreground">शांत ठेवलेल्या: {suppressed}</span>{isAndroid && (nativeStatus?.notifications.length ?? 0) > 0 && <button type="button" disabled={busy} onClick={() => void clearNativeNotifications()} className="rounded-lg border border-border px-2 py-1 text-xs">फोनवरील सूचना पुसा</button>}</div>
      </div>
      {items.length === 0 ? <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-muted-foreground">सध्या दाखवण्यासारखी सूचना नाही.</p> : items.map((item) => (
        <article key={item.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
          <div className="min-w-0">
            <p className="text-sm font-semibold">{item.title}</p>
            <p className="text-xs text-muted-foreground">{item.reason}</p>
            <p className="mt-1 text-xs text-muted-foreground">{item.due_at ? new Date(item.due_at).toLocaleString() : ''}</p>
          </div>
          <span className="shrink-0 rounded-full border border-border px-2 py-1 text-xs">{item.priority === 'urgent' ? 'तातडीचे' : item.priority === 'vip' ? 'VIP' : item.priority === 'muted' ? 'शांत' : 'सामान्य'}</span>
        </article>
      ))}
    </section>
  );
}
