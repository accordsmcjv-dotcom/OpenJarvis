import { useEffect, useRef, useState } from 'react';
import { AppWindow, Flashlight, FlashlightOff, ExternalLink, Volume2, Phone } from 'lucide-react';
import { toast } from 'sonner';

type NativeDeviceActions = {
  launchApp(options: { packageName: string }): Promise<void>;
  adjustVolume(options: { direction: 'up' | 'down' }): Promise<void>;
  setTorch(options: { enabled: boolean }): Promise<void>;
  openDialer(options: { number?: string }): Promise<void>;
};

declare global {
  interface Window {
    Capacitor?: { isNativePlatform?: () => boolean; Plugins?: { ShivamDeviceActions?: NativeDeviceActions } };
  }
}

const APP_SHORTCUTS = [
  { label: 'WhatsApp', packageName: 'com.whatsapp', fallback: 'https://www.whatsapp.com/' },
  { label: 'YouTube', packageName: 'com.google.android.youtube', fallback: 'https://www.youtube.com/' },
  { label: 'Google Maps', packageName: 'com.google.android.apps.maps', fallback: 'https://maps.google.com/' },
  { label: 'Chrome', packageName: 'com.android.chrome', fallback: 'https://www.google.com/chrome/' },
];

function nativeActions() {
  return window.Capacitor?.Plugins?.ShivamDeviceActions;
}

async function launchAndroidApp(packageName: string, fallback: string) {
  const safePackage = packageName.trim();
  if (!/^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$/.test(safePackage)) {
    toast.error('योग्य Android package नाव द्या.');
    return;
  }
  try {
    const plugin = nativeActions();
    if (plugin) {
      await plugin.launchApp({ packageName: safePackage });
      return;
    }
    const fallbackValue = encodeURIComponent(fallback);
    const intent = `intent://#Intent;action=android.intent.action.MAIN;category=android.intent.category.LAUNCHER;package=${safePackage};S.browser_fallback_url=${fallbackValue};end`;
    window.location.href = intent;
  } catch {
    toast.error('अॅप उघडता आले नाही. Package नाव आणि अॅप तपासा.');
  }
}

export function DeviceActionsPanel() {
  const [packageName, setPackageName] = useState('');
  const [dialNumber, setDialNumber] = useState('');
  const [torchOn, setTorchOn] = useState(false);
  const [torchBusy, setTorchBusy] = useState(false);
  const [nativeTorch, setNativeTorch] = useState(false);
  const streamRef = useRef<MediaStream | null>(null);
  const trackRef = useRef<MediaStreamTrack | null>(null);

  const stopTorch = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    trackRef.current = null;
    setTorchOn(false);
  };

  useEffect(() => () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
  }, []);

  const adjustVolume = async (direction: 'up' | 'down') => {
    try {
      const plugin = nativeActions();
      if (!plugin) {
        toast.error('Android native आवाज नियंत्रणासाठी SHIVAM Android आवृत्ती आवश्यक आहे.');
        return;
      }
      await plugin.adjustVolume({ direction });
      toast.success(direction === 'up' ? 'मीडिया आवाज वाढवला.' : 'मीडिया आवाज कमी केला.');
    } catch {
      toast.error('Android आवाज बदलता आला नाही.');
    }
  };

  const openDialer = async () => {
    try {
      const plugin = nativeActions();
      if (plugin) {
        await plugin.openDialer({ number: dialNumber.trim() || undefined });
      } else {
        window.location.href = dialNumber.trim() ? `tel:${encodeURIComponent(dialNumber.trim())}` : 'tel:';
      }
    } catch {
      toast.error('फोन Dialer उघडता आला नाही.');
    }
  };

  const toggleTorch = async () => {
    if (torchBusy) return;
    setTorchBusy(true);
    try {
      const plugin = nativeActions();
      if (plugin) {
        await plugin.setTorch({ enabled: !torchOn });
        setNativeTorch(true);
        setTorchOn(!torchOn);
        return;
      }
      if (torchOn) {
        try {
          await trackRef.current?.applyConstraints({ advanced: [{ torch: false } as MediaTrackConstraintSet] });
        } catch { /* stopping the stream switches off the browser torch */ }
        stopTorch();
        return;
      }
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('या ब्राउझरमध्ये फ्लॅशलाइट नियंत्रण उपलब्ध नाही.');
      const stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' } } });
      const track = stream.getVideoTracks()[0];
      if (!track) throw new Error('कॅमेरा उपलब्ध नाही.');
      const capabilities = track.getCapabilities() as MediaTrackCapabilities & { torch?: boolean };
      if (!capabilities.torch) {
        stream.getTracks().forEach((item) => item.stop());
        throw new Error('या ब्राउझरमध्ये Torch समर्थित नाही.');
      }
      await track.applyConstraints({ advanced: [{ torch: true } as MediaTrackConstraintSet] });
      streamRef.current = stream;
      trackRef.current = track;
      setNativeTorch(false);
      setTorchOn(true);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'फ्लॅशलाइट नियंत्रित करता आली नाही.');
    } finally {
      setTorchBusy(false);
    }
  };

  return (
    <section className="mx-auto w-full max-w-3xl space-y-3 p-4">
      <header className="flex items-center gap-2">
        <AppWindow className="h-5 w-5" />
        <h2 className="text-lg font-semibold">फोन नियंत्रण</h2>
      </header>

      <div className="flex flex-wrap gap-2">
        {APP_SHORTCUTS.map((app) => (
          <button key={app.packageName} type="button"
            onClick={() => void launchAndroidApp(app.packageName, app.fallback)}
            className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm hover:bg-muted">
            <ExternalLink className="h-4 w-4" /> {app.label} उघडा
          </button>
        ))}
      </div>

      <label className="block space-y-1 text-sm">
        <span>इतर Android अॅपचे package नाव</span>
        <input value={packageName} onChange={(event) => setPackageName(event.target.value)}
          placeholder="उदा. com.example.app"
          className="w-full rounded-lg border border-border bg-background px-3 py-2" />
      </label>
      <button type="button" disabled={!packageName.trim()}
        onClick={() => void launchAndroidApp(packageName, 'https://www.google.com/')}
        className="rounded-lg border border-border px-3 py-2 text-sm disabled:opacity-50">
        दिलेले अॅप उघडा
      </button>

      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border p-3">
        <Volume2 className="h-4 w-4" />
        <span className="text-sm">मीडिया आवाज</span>
        <button type="button" onClick={() => void adjustVolume('down')} className="rounded-lg border border-border px-3 py-2 text-sm">आवाज कमी −</button>
        <button type="button" onClick={() => void adjustVolume('up')} className="rounded-lg border border-border px-3 py-2 text-sm">आवाज वाढवा +</button>
      </div>

      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border p-3">
        <Phone className="h-4 w-4" />
        <input value={dialNumber} onChange={(event) => setDialNumber(event.target.value)}
          inputMode="tel" placeholder="फोन नंबर (ऐच्छिक)"
          className="min-w-0 flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <button type="button" onClick={() => void openDialer()} className="rounded-lg border border-border px-3 py-2 text-sm">कॉल स्क्रीन उघडा</button>
      </div>

      <div className="flex flex-wrap items-center gap-3 rounded-lg border border-border p-3">
        <button type="button" onClick={() => void toggleTorch()} disabled={torchBusy}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
          {torchOn ? <FlashlightOff className="h-4 w-4" /> : <Flashlight className="h-4 w-4" />}
          {torchBusy ? 'तपासत आहे...' : torchOn ? 'फ्लॅशलाइट बंद करा' : 'फ्लॅशलाइट सुरू करा'}
        </button>
        <span className="text-xs text-muted-foreground">
          {torchOn ? (nativeTorch ? 'Android फ्लॅशलाइट सुरू आहे.' : 'ब्राउझर Torch सुरू आहे.') : 'Android आवृत्तीत native Torch; वेबमध्ये कॅमेरा परवानगी आवश्यक.'}
        </span>
      </div>
    </section>
  );
}
