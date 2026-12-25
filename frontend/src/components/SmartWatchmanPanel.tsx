import { useCallback, useEffect, useState } from 'react';
import { Capacitor, registerPlugin } from '@capacitor/core';
import { ShieldCheck, ShieldAlert, RefreshCw } from 'lucide-react';

interface DeviceTelemetry {
  batteryPercent?: number;
  batteryTemperatureC?: number;
  charging?: boolean;
  internetValidated?: boolean;
  wifiConnected?: boolean;
  wifiEnabled?: boolean;
  wifiRssiDbm?: number;
  networkTransport?: string;
  storageFreeGb?: number;
  storageTotalGb?: number;
  memoryAvailableGb?: number;
  memoryTotalGb?: number;
  lowMemory?: boolean;
  thermalStatus?: string;
  deviceModel?: string;
}

interface ShivamDevicePlugin {
  startWatchman(): Promise<{ started: boolean }>;
  stopWatchman(): Promise<{ stopping: boolean }>;
  getWatchmanStatus(): Promise<{ enabled: boolean }>;
  getTelemetry(): Promise<DeviceTelemetry>;
}

const ShivamDevice = registerPlugin<ShivamDevicePlugin>('ShivamDevice');

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg p-3 min-w-0" style={{ background: 'var(--color-bg-secondary)' }}>
      <div className="text-[11px]" style={{ color: 'var(--color-text-tertiary)' }}>{label}</div>
      <div className="text-sm font-semibold mt-1 truncate" style={{ color: 'var(--color-text)' }}>{value}</div>
    </div>
  );
}

export default function SmartWatchmanPanel() {
  const native = Capacitor.isNativePlatform();
  const [enabled, setEnabled] = useState(false);
  const [telemetry, setTelemetry] = useState<DeviceTelemetry | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    if (!native) return;
    try {
      const [status, snapshot] = await Promise.all([
        ShivamDevice.getWatchmanStatus(),
        ShivamDevice.getTelemetry(),
      ]);
      setEnabled(!!status.enabled);
      setTelemetry(snapshot);
      setError('');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'फोनची माहिती मिळाली नाही.');
    }
  }, [native]);

  useEffect(() => {
    if (!native) return;
    void refresh();
    const timer = window.setInterval(() => { void refresh(); }, 30000);
    return () => window.clearInterval(timer);
  }, [native, refresh]);

  const toggle = async () => {
    setBusy(true);
    setError('');
    try {
      if (enabled) {
        await ShivamDevice.stopWatchman();
        setEnabled(false);
      } else {
        await ShivamDevice.startWatchman();
        setEnabled(true);
        await refresh();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Smart Watchman बदलता आला नाही. Notification परवानगी तपासा.');
    } finally {
      setBusy(false);
    }
  };

  if (!native) return null;

  const wifi = telemetry?.wifiConnected
    ? (typeof telemetry.wifiRssiDbm === 'number' ? `${telemetry.wifiRssiDbm} dBm` : 'जोडलेले')
    : telemetry?.internetValidated ? 'मोबाईल इंटरनेट' : 'इंटरनेट नाही';
  const storage = typeof telemetry?.storageFreeGb === 'number'
    ? `${telemetry.storageFreeGb.toFixed(1)} / ${(telemetry.storageTotalGb || 0).toFixed(1)} GB मोकळे`
    : 'माहिती उपलब्ध नाही';
  const memory = typeof telemetry?.memoryAvailableGb === 'number'
    ? `${telemetry.memoryAvailableGb.toFixed(1)} GB मोकळी`
    : 'माहिती उपलब्ध नाही';

  return (
    <section className="rounded-xl border p-4" style={{ borderColor: 'var(--color-border)', background: 'var(--color-surface)' }}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <div className="flex items-center gap-2">
          {enabled ? <ShieldCheck size={18} style={{ color: 'var(--color-success)' }} /> : <ShieldAlert size={18} style={{ color: 'var(--color-text-tertiary)' }} />}
          <h2 className="text-sm font-semibold" style={{ color: 'var(--color-text)' }}>SHIVAM Smart Watchman</h2>
        </div>
        <button onClick={() => void refresh()} disabled={busy} aria-label="Refresh device status" className="p-2 rounded-lg" style={{ color: 'var(--color-text-secondary)' }}>
          <RefreshCw size={14} />
        </button>
      </div>
      <p className="text-xs mb-3" style={{ color: 'var(--color-text-secondary)' }}>
        {enabled ? 'सतत निरीक्षण सुरू आहे. महत्त्वाच्या स्थिती बदलांवर सूचना मिळतील.' : 'बॅटरी, तापमान, स्टोरेज, RAM आणि नेटवर्कसाठी पार्श्वभूमी निरीक्षण सुरू करा.'}
      </p>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-3">
        <Metric label="बॅटरी" value={typeof telemetry?.batteryPercent === 'number' ? `${telemetry.batteryPercent}%${telemetry.charging ? ' · चार्जिंग' : ''}` : '—'} />
        <Metric label="बॅटरी तापमान" value={typeof telemetry?.batteryTemperatureC === 'number' ? `${telemetry.batteryTemperatureC.toFixed(1)}°C` : (telemetry?.thermalStatus || '—')} />
        <Metric label="इंटरनेट / Wi-Fi" value={wifi} />
        <Metric label="मोकळे स्टोरेज" value={storage} />
        <Metric label="मोकळी RAM" value={memory} />
        <Metric label="फोनचे तापमान" value={telemetry?.thermalStatus || 'माहिती उपलब्ध नाही'} />
      </div>
      <button onClick={() => void toggle()} disabled={busy} className="px-4 py-2 rounded-lg text-xs font-semibold disabled:opacity-50" style={{ background: enabled ? 'var(--color-bg-tertiary)' : 'var(--color-accent)', color: enabled ? 'var(--color-text)' : 'white' }}>
        {busy ? 'कृपया थांबा…' : enabled ? 'निरीक्षण बंद करा' : 'निरीक्षण सुरू करा'}
      </button>
      {error && <p role="alert" className="text-xs mt-2" style={{ color: 'var(--color-danger)' }}>{error}</p>}
      <p className="text-[10px] mt-3" style={{ color: 'var(--color-text-tertiary)' }}>
        सूचना Android notification परवानगीवर अवलंबून आहेत. Wi-Fi सिग्नल तपासला जातो; मोबाइल नेटवर्कचा signal-strength तपासण्यासाठी अतिरिक्त फोन परवानग्या घेतलेल्या नाहीत.
      </p>
    </section>
  );
}
