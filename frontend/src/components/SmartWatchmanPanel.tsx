import { useCallback, useEffect, useState } from 'react';
import { Capacitor, registerPlugin } from '@capacitor/core';
import { ShieldCheck, ShieldAlert, RefreshCw } from 'lucide-react';

interface WatchmanNativePlugin {
  startWatchman(): Promise<{ started: boolean }>;
  stopWatchman(): Promise<{ stopping: boolean }>;
  getWatchmanStatus(): Promise<{ enabled: boolean }>;
}

const Watchman = registerPlugin<WatchmanNativePlugin>('ShivamWatchman');

export default function SmartWatchmanPanel() {
  const native = Capacitor.isNativePlatform();
  const [enabled, setEnabled] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    if (!native) return;
    try {
      const status = await Watchman.getWatchmanStatus();
      setEnabled(!!status.enabled);
      setError('');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Watchman स्थिती मिळाली नाही.');
    }
  }, [native]);

  useEffect(() => { void refresh(); }, [refresh]);

  const toggle = async () => {
    setBusy(true);
    setError('');
    try {
      if (enabled) await Watchman.stopWatchman();
      else await Watchman.startWatchman();
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Watchman बदलता आला नाही.');
    } finally {
      setBusy(false);
    }
  };

  if (!native) return null;
  return (
    <section className="rounded-xl border p-4" style={{ borderColor: 'var(--color-border)', background: 'var(--color-surface)' }}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <div className="flex items-center gap-2">
          {enabled ? <ShieldCheck size={18} style={{ color: 'var(--color-success)' }} /> : <ShieldAlert size={18} style={{ color: 'var(--color-text-tertiary)' }} />}
          <h2 className="text-sm font-semibold" style={{ color: 'var(--color-text)' }}>SHIVAM Smart Watchman</h2>
        </div>
        <button type="button" onClick={() => void refresh()} disabled={busy} aria-label="स्थिती अद्ययावत करा" className="p-2 rounded-lg" style={{ color: 'var(--color-text-secondary)' }}>
          <RefreshCw size={14} />
        </button>
      </div>
      <p className="text-xs mb-3" style={{ color: 'var(--color-text-secondary)' }}>
        {enabled ? 'फोनचे निरीक्षण सुरू आहे. बॅटरी, तापमान, स्टोरेज, RAM आणि नेटवर्कमधील महत्त्वाचे बदल तपासले जातील.' : 'निरीक्षण फक्त तुम्ही सुरू केल्यावर चालेल. पार्श्वभूमी निरीक्षणासाठी Android Notification परवानगी आवश्यक आहे.'}
      </p>
      <button type="button" onClick={() => void toggle()} disabled={busy} className="px-4 py-2 rounded-lg text-xs font-semibold disabled:opacity-50" style={{ background: enabled ? 'var(--color-bg-tertiary)' : 'var(--color-accent)', color: enabled ? 'var(--color-text)' : 'white' }}>
        {busy ? 'कृपया थांबा…' : enabled ? 'निरीक्षण बंद करा' : 'निरीक्षण सुरू करा'}
      </button>
      {error && <p role="alert" className="text-xs mt-2" style={{ color: 'var(--color-danger)' }}>{error}</p>}
      <p className="text-[10px] mt-3" style={{ color: 'var(--color-text-tertiary)' }}>
        निरीक्षण स्थानिक फोनवरच होते; दूरस्थ सर्व्हरवर telemetry पाठवली जात नाही. प्रत्यक्ष फोनवरील पडताळणी APK install केल्यानंतर होईल.
      </p>
    </section>
  );
}
