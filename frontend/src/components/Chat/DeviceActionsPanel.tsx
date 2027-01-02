import { useEffect, useRef, useState } from 'react';
import { AppWindow, Flashlight, FlashlightOff, ExternalLink, Volume2, Phone, Lock, Sun, Settings, MessageSquare, ListOrdered, Play, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import { androidDeviceActions } from '../../lib/androidDeviceActions';
import { buildLaunchSequence, type AppLaunchTarget } from '../../lib/multiAppAutomation';

const APP_SHORTCUTS = [
  { label: 'WhatsApp', packageName: 'com.whatsapp', fallback: 'https://www.whatsapp.com/' },
  { label: 'YouTube', packageName: 'com.google.android.youtube', fallback: 'https://www.youtube.com/' },
  { label: 'Google Maps', packageName: 'com.google.android.apps.maps', fallback: 'https://maps.google.com/' },
  { label: 'Chrome', packageName: 'com.android.chrome', fallback: 'https://www.google.com/chrome/' },
];

async function launchAndroidApp(packageName: string, fallback: string): Promise<boolean> {
  const safePackage = packageName.trim();
  if (!/^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$/.test(safePackage)) {
    toast.error('योग्य Android package नाव द्या.');
    return false;
  }
  if (!window.confirm(safePackage + ' अॅप उघडण्यास परवानगी देता का?')) return false;
  if (androidDeviceActions.isNative()) {
    try {
      await androidDeviceActions.launchApp(safePackage);
      toast.success('अॅप उघडले.');
      return true;
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'अॅप उघडता आले नाही.');
      return false;
    }
  }
  const fallbackValue = encodeURIComponent(fallback);
  const intent = 'intent://#Intent;action=android.intent.action.MAIN;category=android.intent.category.LAUNCHER;package=' + safePackage + ';S.browser_fallback_url=' + fallbackValue + ';end';
  window.location.href = intent;
  return true;
}

export function DeviceActionsPanel() {
  const [packageName, setPackageName] = useState('');
  const [selectedAppIds, setSelectedAppIds] = useState<string[]>([]);
  const [launchSequence, setLaunchSequence] = useState<AppLaunchTarget[]>([]);
  const [sequenceIndex, setSequenceIndex] = useState(-1);
  const [sequenceBusy, setSequenceBusy] = useState(false);
  const [phoneNumber, setPhoneNumber] = useState('');
  const [smsMessage, setSmsMessage] = useState('');
  const [torchOn, setTorchOn] = useState(false);
  const [torchBusy, setTorchBusy] = useState(false);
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
    if (!window.confirm(direction === 'up' ? 'फोनचा मीडिया आवाज वाढवू का?' : 'फोनचा मीडिया आवाज कमी करू का?')) return;
    if (!androidDeviceActions.isNative()) {
      toast.error('आवाज नियंत्रणासाठी Android अॅप आवश्यक आहे.');
      return;
    }
    try {
      await androidDeviceActions.adjustVolume(direction);
      toast.success(direction === 'up' ? 'आवाज वाढवला.' : 'आवाज कमी केला.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'आवाज बदलता आला नाही.');
    }
  };

  const openDialer = async () => {
    if (!window.confirm('Dialer उघडू का? कॉल करण्यापूर्वी नंबर तपासून तुम्हीच कॉल सुरू कराल.')) return;
    if (!androidDeviceActions.isNative()) {
      window.location.href = phoneNumber.trim() ? `tel:${encodeURIComponent(phoneNumber.trim())}` : 'tel:';
      return;
    }
    try {
      await androidDeviceActions.openDialer(phoneNumber.trim());
      toast.success('फोन Dialer उघडला.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Dialer उघडता आला नाही.');
    }
  };

  const openSettings = async (section: 'general' | 'wifi' | 'bluetooth' | 'display' | 'sound' | 'location') => {
    const labels = { general: 'फोन Settings', wifi: 'Wi-Fi Settings', bluetooth: 'Bluetooth Settings', display: 'Display Settings', sound: 'Sound Settings', location: 'Location Settings' };
    if (!window.confirm(`${labels[section]} उघडू का?`)) return;
    try {
      if (androidDeviceActions.isNative()) await androidDeviceActions.openSettings(section);
      else window.location.href = 'intent:#Intent;action=android.settings.SETTINGS;end';
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Settings उघडता आली नाही.');
    }
  };

  const composeSms = async () => {
    const number = phoneNumber.trim();
    const message = smsMessage.trim();
    if (!number || !message) {
      toast.error('SMS साठी फोन नंबर आणि संदेश आवश्यक आहे.');
      return;
    }
    if (!window.confirm('SMS composer उघडू का? संदेश पाठवण्यापूर्वी तुम्हीच Send दाबाल.')) return;
    if (!androidDeviceActions.isNative()) {
      window.location.href = `sms:${encodeURIComponent(number)}?body=${encodeURIComponent(message)}`;
      return;
    }
    try {
      await androidDeviceActions.composeSms(number, message);
      toast.success('SMS composer उघडला. संदेश तुम्ही तपासून पाठवा.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'SMS composer उघडता आला नाही.');
    }
  };

  const lockScreen = async () => {
    if (!window.confirm('Device Admin परवानगी वापरून स्क्रीन लॉक करू का?')) return;
    if (!androidDeviceActions.isNative()) {
      toast.error('स्क्रीन लॉकसाठी Android अॅप आवश्यक आहे.');
      return;
    }
    try {
      await androidDeviceActions.lockScreen();
      toast.success('स्क्रीन लॉक केली.');
    } catch (error) {
      toast.info(error instanceof Error ? error.message : 'स्क्रीन लॉक परवानगी तपासा.');
    }
  };

  const wakeScreen = async () => {
    if (!window.confirm('स्क्रीन जागी करू का?')) return;
    if (!androidDeviceActions.isNative()) {
      toast.error('स्क्रीन जागी करण्यासाठी Android अॅप आवश्यक आहे.');
      return;
    }
    try {
      await androidDeviceActions.wakeScreen();
      toast.success('स्क्रीन जागी केली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'स्क्रीन जागी करता आली नाही.');
    }
  };

  const toggleTorch = async () => {
    if (torchBusy) return;
    if (!window.confirm(torchOn ? 'फ्लॅशलाइट बंद करू का?' : 'फ्लॅशलाइट सुरू करू का?')) return;
    if (androidDeviceActions.isNative()) {
      setTorchBusy(true);
      try {
        await androidDeviceActions.setTorch(!torchOn);
        setTorchOn(!torchOn);
        toast.success(torchOn ? 'फ्लॅशलाइट बंद केली.' : 'फ्लॅशलाइट सुरू केली.');
      } catch (error) {
        toast.error(error instanceof Error ? error.message : 'फ्लॅशलाइट नियंत्रित करता आली नाही.');
      } finally {
        setTorchBusy(false);
      }
      return;
    }
    if (torchOn) {
      try {
        await trackRef.current?.applyConstraints({ advanced: [{ torch: false } as MediaTrackConstraintSet] });
      } catch {
        // Stopping the camera stream is the reliable fallback for turning the torch off.
      }
      stopTorch();
      return;
    }

    if (!navigator.mediaDevices?.getUserMedia) {
      toast.error('या ब्राउझरमध्ये फ्लॅशलाइट नियंत्रण उपलब्ध नाही.');
      return;
    }

    setTorchBusy(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: 'environment' } },
      });
      const track = stream.getVideoTracks()[0];
      if (!track) throw new Error('कॅमेरा उपलब्ध नाही.');
      const capabilities = track.getCapabilities() as MediaTrackCapabilities & { torch?: boolean };
      if (!capabilities.torch) {
        stream.getTracks().forEach((item) => item.stop());
        throw new Error('या फोनच्या ब्राउझरमध्ये Torch नियंत्रण समर्थित नाही.');
      }
      await track.applyConstraints({ advanced: [{ torch: true } as MediaTrackConstraintSet] });
      streamRef.current = stream;
      trackRef.current = track;
      setTorchOn(true);
      toast.success('फ्लॅशलाइट सुरू झाली.');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'फ्लॅशलाइट सुरू करता आली नाही.');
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

      <div className="space-y-3 rounded-xl border border-border p-3">
        <div className="flex items-center gap-2"><ListOrdered className="h-5 w-5" /><h3 className="font-semibold">Multi-App Automation</h3></div>
        <p className="text-xs text-muted-foreground">अॅप्सचा क्रम निवडा. Android सुरक्षा मर्यादेमुळे प्रत्येक अॅप उघडल्यानंतर SHIVAM मध्ये परत येऊन पुढील अॅप सुरू करा.</p>
        <div className="flex flex-wrap gap-3">
          {APP_SHORTCUTS.map((app) => (
            <label key={app.packageName} className="inline-flex items-center gap-2 text-sm">
              <input type="checkbox" checked={selectedAppIds.includes(app.packageName)} disabled={sequenceIndex >= 0 || sequenceBusy}
                onChange={(event) => setSelectedAppIds((current) => event.target.checked ? [...current, app.packageName] : current.filter((id) => id !== app.packageName))} />
              {app.label}
            </label>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" disabled={!selectedAppIds.length || sequenceIndex >= 0 || sequenceBusy}
            onClick={async () => {
              const sequence = buildLaunchSequence(selectedAppIds, APP_SHORTCUTS.map((app) => ({ id: app.packageName, label: app.label, packageName: app.packageName, fallback: app.fallback })));
              if (!sequence.length) { toast.error('किमान एक वैध अॅप निवडा.'); return; }
              const sequenceNames = sequence.map((app) => app.label).join(' → ');
              if (!window.confirm('SHIVAM पुढील अॅप्स उघडणार आहे: ' + sequenceNames + '. पुढे जाऊ का?')) return;
              setSequenceBusy(true); setLaunchSequence(sequence);
              const opened = await launchAndroidApp(sequence[0].packageName, sequence[0].fallback);
              setSequenceIndex(opened ? 0 : -1); if (!opened) setLaunchSequence([]);
              setSequenceBusy(false);
            }}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-3 py-2 text-sm text-primary-foreground disabled:opacity-50"><Play className="h-4 w-4" /> क्रम सुरू करा</button>
          {sequenceIndex >= 0 && <button type="button" disabled={sequenceBusy}
            onClick={async () => {
              const nextIndex = sequenceIndex + 1;
              if (nextIndex >= launchSequence.length) { setSequenceIndex(-1); setLaunchSequence([]); toast.success('निवडलेला अॅप क्रम पूर्ण झाला.'); return; }
              setSequenceBusy(true); const nextApp = launchSequence[nextIndex];
              const opened = await launchAndroidApp(nextApp.packageName, nextApp.fallback);
              if (opened) setSequenceIndex(nextIndex); setSequenceBusy(false);
            }} className="rounded-lg border border-border px-3 py-2 text-sm disabled:opacity-50">पुढील अॅप उघडा</button>}
          {sequenceIndex >= 0 && <button type="button" disabled={sequenceBusy} onClick={() => { setSequenceIndex(-1); setLaunchSequence([]); }}
            className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm disabled:opacity-50"><RotateCcw className="h-4 w-4" /> थांबवा</button>}
        </div>
        {sequenceIndex >= 0 && <p className="text-xs text-muted-foreground" aria-live="polite">{sequenceIndex + 1}/{launchSequence.length} अॅप उघडले: {launchSequence[sequenceIndex]?.label}. SHIVAM मध्ये परत आल्यानंतर पुढील अॅप उघडा.</p>}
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

      <div className="flex flex-wrap items-center gap-2">
        <button type="button" onClick={() => void adjustVolume('up')}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <Volume2 className="h-4 w-4" /> आवाज वाढवा
        </button>
        <button type="button" onClick={() => void adjustVolume('down')}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <Volume2 className="h-4 w-4" /> आवाज कमी करा
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <input value={phoneNumber} onChange={(event) => setPhoneNumber(event.target.value)}
          placeholder="फोन नंबर (पर्यायी)"
          inputMode="tel"
          className="min-w-0 flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <button type="button" onClick={() => void openDialer()}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <Phone className="h-4 w-4" /> कॉल स्क्रीन उघडा
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button type="button" onClick={() => void openSettings('general')} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <Settings className="h-4 w-4" /> फोन Settings
        </button>
        <button type="button" onClick={() => void openSettings('wifi')} className="rounded-lg border border-border px-3 py-2 text-sm">Wi-Fi</button>
        <button type="button" onClick={() => void openSettings('bluetooth')} className="rounded-lg border border-border px-3 py-2 text-sm">Bluetooth</button>
        <button type="button" onClick={() => void openSettings('display')} className="rounded-lg border border-border px-3 py-2 text-sm">Display</button>
        <button type="button" onClick={() => void openSettings('sound')} className="rounded-lg border border-border px-3 py-2 text-sm">Sound</button>
        <button type="button" onClick={() => void openSettings('location')} className="rounded-lg border border-border px-3 py-2 text-sm">Location</button>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <input value={smsMessage} onChange={(event) => setSmsMessage(event.target.value)}
          placeholder="SMS संदेश लिहा"
          className="min-w-0 flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm" />
        <button type="button" onClick={() => void composeSms()}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <MessageSquare className="h-4 w-4" /> SMS composer उघडा
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button type="button" onClick={() => void lockScreen()}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <Lock className="h-4 w-4" /> स्क्रीन लॉक करा
        </button>
        <button type="button" onClick={() => void wakeScreen()}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm">
          <Sun className="h-4 w-4" /> स्क्रीन जागी करा
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-3 rounded-lg border border-border p-3">
        <button type="button" onClick={() => void toggleTorch()} disabled={torchBusy}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">
          {torchOn ? <FlashlightOff className="h-4 w-4" /> : <Flashlight className="h-4 w-4" />}
          {torchBusy ? 'तपासत आहे...' : torchOn ? 'फ्लॅशलाइट बंद करा' : 'फ्लॅशलाइट सुरू करा'}
        </button>
        <span className="text-xs text-muted-foreground">{torchOn ? 'फ्लॅशलाइट सुरू आहे.' : androidDeviceActions.isNative() ? 'Android native flashlight नियंत्रण.' : 'ब्राउझर Torch समर्थन व कॅमेरा परवानगी आवश्यक.'}</span>
      </div>
      <p className="text-xs text-muted-foreground">Android आवृत्तीत अॅप उघडणे, Media आवाज, फ्लॅशलाइट, Dialer, Settings, SMS composer आणि Device Admin मंजुरीनंतर स्क्रीन लॉक native पद्धतीने उपलब्ध आहेत. स्क्रीन जागी करण्यासाठी Android आवृत्ती व लॉक-स्क्रीन निर्बंध लागू होतात. ब्राउझर आवृत्तीत उपलब्ध मर्यादित पर्याय वापरले जातात.</p>
    </section>
  );
}
