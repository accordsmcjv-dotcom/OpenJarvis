import { useCallback, useEffect, useState } from 'react';
import { useTtsStore } from '../lib/tts';
import { useAppStore } from '../lib/store';
import {
  CalendarClock, CheckCircle2, Clock3, ListTodo, RefreshCw,
  AlertCircle
} from 'lucide-react';
import { EnergyDashboard } from '../components/Dashboard/EnergyDashboard';
import { SmartBusinessAssistant } from '../components/Dashboard/SmartBusinessAssistant';
import { SmartPersonalTools } from '../components/Dashboard/SmartPersonalTools';
import { SmartFileManager } from '../components/Dashboard/SmartFileManager';
import { SmartTravelPlanner } from '../components/Dashboard/SmartTravelPlanner';
import { SmartWorkflowAutomation } from '../components/Dashboard/SmartWorkflowAutomation';
import { CostComparison } from '../components/Dashboard/CostComparison';
import { TraceDebugger } from '../components/Dashboard/TraceDebugger';
import { fetchDailyBriefing, fetchPriorityBriefing, fetchNightReview, fetchProactiveSuggestions, fetchSmartRecall, createNote, createSmartReply, fetchSmartActions, saveDecisionMemory, actOnReminder, type SmartActionSuggestion, type SmartRecallResult, type DailyBriefing, type PriorityBriefing, type NightReview, fetchSelfHealth, fetchAttentionFilter, type SelfHealthStatus, type AttentionFilterResult, fetchTimeOptimizer, rescheduleOptimizedReminder, fetchKnowledgeGraph, saveKnowledgeGraphLink, fetchRiskPredictor, type TimeOptimizerResult, type KnowledgeGraphResult, type RiskPredictorResult, fetchSelfLearning, updateSelfLearning, fetchDigitalTwin, runDeepResearch, type SelfLearningResult, type DigitalTwinResult, type DeepResearchResult, apiFetch, fetchWorkOrganizer, createSmartDocument } from '../lib/api';

function dateLabel(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'वेळ उपलब्ध नाही';
  return date.toLocaleString('mr-IN', {
    day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'
  });
}

export function DashboardPage() {
  const [briefing, setBriefing] = useState<DailyBriefing | null>(null);
  const [priority, setPriority] = useState<PriorityBriefing | null>(null);
  const [nightReview, setNightReview] = useState<NightReview | null>(null);
  const ttsState = useTtsStore((s) => s.state);
  const activeId = useAppStore((s) => s.activeId);
  const streamState = useAppStore((s) => s.streamState);
  const isExecuting = streamState.isStreaming && streamState.conversationId === activeId;
  const [wakeStatus, setWakeStatus] = useState<'listening' | 'capturing' | 'thinking' | 'off'>('off');

  useEffect(() => {
    const handleWakeStatus = (event: Event) => {
      const next = (event as CustomEvent<string>).detail;
      if (next === 'listening' || next === 'capturing' || next === 'thinking' || next === 'off') {
        setWakeStatus(next);
      }
    };
    window.addEventListener('shivamWakeStatus', handleWakeStatus);
    return () => window.removeEventListener('shivamWakeStatus', handleWakeStatus);
  }, []);

  const reactorState = isExecuting ? 'executing'
    : ttsState === 'speaking' ? 'speaking'
    : wakeStatus === 'capturing' || wakeStatus === 'listening' ? 'listening'
    : wakeStatus === 'thinking' || ttsState === 'loading' ? 'thinking' : 'idle';

  const reactorLabel = reactorState === 'listening' ? 'ऐकत आहे'
    : reactorState === 'thinking' ? 'विचार करत आहे'
    : reactorState === 'speaking' ? 'बोलत आहे'
    : reactorState === 'executing' ? 'काम सुरू आहे' : 'तयार आहे';
  const [proactive, setProactive] = useState<{ suggestions: Array<{ kind: string; title: string; action: string }> } | null>(null);

  const [recallQuery, setRecallQuery] = useState('');
  const [recallResult, setRecallResult] = useState<SmartRecallResult | null>(null);
  const [recallLoading, setRecallLoading] = useState(false);
  const [recallError, setRecallError] = useState('');
  const [captureText, setCaptureText] = useState('');
  const [captureStatus, setCaptureStatus] = useState('');
  const [replyMessage, setReplyMessage] = useState('');
  const [whatsappRecipient, setWhatsappRecipient] = useState('');
  const [replyDraft, setReplyDraft] = useState('');
  const [replyStatus, setReplyStatus] = useState('');
  const [replyLoading, setReplyLoading] = useState(false);
  const [smartActions, setSmartActions] = useState<SmartActionSuggestion[]>([]);
  const [decisionText, setDecisionText] = useState('');
  const [decisionConsent, setDecisionConsent] = useState(false);
  const [decisionStatus, setDecisionStatus] = useState('');
  const [reminderStatus, setReminderStatus] = useState('');
  const [selfHealth, setSelfHealth] = useState<SelfHealthStatus | null>(null);
  const [attention, setAttention] = useState<AttentionFilterResult | null>(null);
  const [timeOptimizer, setTimeOptimizer] = useState<TimeOptimizerResult | null>(null);
  const [knowledgeGraph, setKnowledgeGraph] = useState<KnowledgeGraphResult | null>(null);
  const [riskPredictor, setRiskPredictor] = useState<RiskPredictorResult | null>(null);
  const [graphFrom, setGraphFrom] = useState("");
  const [graphTo, setGraphTo] = useState("");
  const [graphStatus, setGraphStatus] = useState("");
    const [optimizerStatus, setOptimizerStatus] = useState("");
    const [selfLearning, setSelfLearning] = useState<SelfLearningResult | null>(null);
    const [digitalTwin, setDigitalTwin] = useState<DigitalTwinResult | null>(null);
    const [learningTitle, setLearningTitle] = useState("");
    const [learningValue, setLearningValue] = useState("");
    const [learningCategory, setLearningCategory] = useState<"preference" | "routine" | "workflow">("preference");
    const [learningConsent, setLearningConsent] = useState(false);
    const [learningStatus, setLearningStatus] = useState("");
    const [researchQuery, setResearchQuery] = useState("");
    const [researchConsent, setResearchConsent] = useState(false);
    const [researchResult, setResearchResult] = useState<DeepResearchResult | null>(null);
    const [researchStatus, setResearchStatus] = useState("");
    const [researchLoading, setResearchLoading] = useState(false);
    const [workOrganizer, setWorkOrganizer] = useState<Awaited<ReturnType<typeof fetchWorkOrganizer>> | null>(null);
    const [appWorkflow, setAppWorkflow] = useState("chrome, maps, calendar");
    const [appWorkflowConsent, setAppWorkflowConsent] = useState(false);
    const [appWorkflowStatus, setAppWorkflowStatus] = useState("");
    const [documentTitle, setDocumentTitle] = useState("");
    const [documentContent, setDocumentContent] = useState("");
    const [documentFormat, setDocumentFormat] = useState<"word"|"excel">("word");
    const [documentStatus, setDocumentStatus] = useState("");

    const [privacyText, setPrivacyText] = useState("");
    const [privacyResult, setPrivacyResult] = useState<any>(null);
    const [backupList, setBackupList] = useState<any[]>([]);
    const [backupConsent, setBackupConsent] = useState(false);
    const [backupStatus, setBackupStatus] = useState("");
    const [offlineStatus, setOfflineStatus] = useState<any>(null);





  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');


    const scanPrivacy = async () => {
      try {
        const r = await apiFetch("/v1/privacy/scan", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({text:privacyText})});
        const data = await r.json();
        setPrivacyResult(data);
      } catch { setPrivacyResult({error:"Privacy तपासणी करता आली नाही."}); }
    };
    const refreshSafetyData = async () => {
      try {
        const [b,o] = await Promise.all([apiFetch("/v1/smart-backup"), apiFetch("/v1/offline-status")]);
        if (b.ok) { const data = await b.json(); setBackupList(data.backups || []); }
        if (o.ok) setOfflineStatus(await o.json());
      } catch {}
    };
    const createSafeBackup = async () => {
      if (!backupConsent) return;
      setBackupStatus("बॅकअप तयार होत आहे...");
      try {
        const r = await apiFetch("/v1/smart-backup", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({confirmed:true})});
        const data = await r.json();
        setBackupStatus(data.success ? "बॅकअप तयार व पडताळला." : (data.error || "बॅकअप अयशस्वी."));
        if (data.backups) setBackupList(data.backups.backups || []);
        else await refreshSafetyData();
      } catch { setBackupStatus("बॅकअप तयार करता आला नाही."); }
    };
    const restoreSafeBackup = async (filename:string) => {
      if (!backupConsent || !window.confirm("हा Backup निवडून Memory बदलायची आहे का? आधी सध्याचा Backup घेतला जाईल.")) return;
      setBackupStatus("Restore सुरू आहे...");
      try {
        const r = await apiFetch("/v1/smart-backup/restore", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({confirmed:true, filename})});
        const data = await r.json();
        setBackupStatus(data.message || data.error || "Restore प्रक्रिया पूर्ण झाली.");
        await refreshSafetyData();
      } catch { setBackupStatus("Restore करता आला नाही."); }
    };

    const openWhatsAppDraft = () => {
    const phone = whatsappRecipient.replace(/\D/g, '');
    if (!/^\d{10,15}$/.test(phone)) {
      setReplyStatus('कृपया देशाच्या कोडसह योग्य मोबाइल नंबर द्या.');
      return;
    }
    if (!replyDraft.trim()) {
      setReplyStatus('आधी उत्तराचा मसुदा तयार करा.');
      return;
    }
    if (!window.confirm('हा मसुदा WhatsApp मध्ये उघडायचा आहे का? संदेश आपोआप पाठवला जाणार नाही.')) return;
    const url = `https://wa.me/${phone}?text=${encodeURIComponent(replyDraft.trim())}`;
    window.location.href = url;
  };

  useEffect(() => { void refreshSafetyData(); }, []);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [data, priorityData, nightData] = await Promise.all([
        fetchDailyBriefing(),
        fetchPriorityBriefing().catch(() => null),
        fetchNightReview().catch(() => null)
      ]);
      setBriefing(data);
      setPriority(priorityData);
      setNightReview(nightData);
    } catch {
      setError('Daily Briefing मिळू शकले नाही. सर्व्हर आणि API key तपासा.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSelfHealth().then(setSelfHealth).catch(() => setSelfHealth(null));
    fetchAttentionFilter().then(setAttention).catch(() => setAttention(null));
    fetchTimeOptimizer().then(setTimeOptimizer).catch(() => setTimeOptimizer(null));
    fetchKnowledgeGraph().then(setKnowledgeGraph).catch(() => setKnowledgeGraph(null));
    fetchRiskPredictor().then(setRiskPredictor).catch(() => setRiskPredictor(null));
    fetchSelfLearning().then(setSelfLearning).catch(() => setSelfLearning(null));
    fetchDigitalTwin().then(setDigitalTwin).catch(() => setDigitalTwin(null));
    fetchWorkOrganizer().then(setWorkOrganizer).catch(() => setWorkOrganizer(null));
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const applyTimeSuggestion = async (item: TimeOptimizerResult["suggestions"][number]) => {
    const oldDue = new Date(item.current_due).getTime() / 1000;
    const newDue = new Date(item.suggested_due).getTime() / 1000;
    if (!Number.isFinite(oldDue) || !Number.isFinite(newDue)) return;
    if (!window.confirm(`"${item.title}" या आठवणीची वेळ बदलून ${dateLabel(item.suggested_due)} करायची आहे का?`)) return;
    try {
      await rescheduleOptimizedReminder({ text: item.reminder_text, old_due: oldDue, new_due: newDue, confirmed: true });
      setOptimizerStatus("आठवणीची वेळ बदलली.");
      const refreshed = await fetchTimeOptimizer();
      setTimeOptimizer(refreshed);
    } catch (e) {
      setOptimizerStatus(e instanceof Error ? e.message : "वेळ बदलता आली नाही.");
    }
  };

  const addGraphLink = async () => {
    const from = graphFrom.trim();
    const to = graphTo.trim();
    if (!from || !to) { setGraphStatus("दोन्ही नावे भरा."); return; }
    if (!window.confirm(`"${from}" आणि "${to}" यांच्यात संबंध जतन करायचा आहे का?`)) return;
    try {
      await saveKnowledgeGraphLink({ from, to, relation: "related", confirmed: true });
      setGraphFrom("");
      setGraphTo("");
      setGraphStatus("संबंध जतन केला.");
      setKnowledgeGraph(await fetchKnowledgeGraph());
    } catch (e) {
      setGraphStatus(e instanceof Error ? e.message : "संबंध जतन करता आला नाही.");
    }
  };

  const runSmartRecall = async () => {
    const query = recallQuery.trim();
    if (!query) return;
    setRecallLoading(true);
    setRecallError('');
    try {
      setRecallResult(await fetchSmartRecall(query));
    } catch {
      setRecallError('शोध पूर्ण झाला नाही. सर्व्हर आणि API key तपासा.');
    } finally {
      setRecallLoading(false);
    }
  };

  const saveQuickCapture = async () => {
    const text = captureText.trim();
    if (!text) return;
    try {
      await createNote("Quick Capture", text);
      setCaptureText("");
      setCaptureStatus("नोंद यशस्वीरीत्या जतन झाली.");
    } catch {
      setCaptureStatus("नोंद जतन करता आली नाही.");
    }
  };

  const generateSmartReply = async () => {
    const message = replyMessage.trim();
    if (!message) return;
    setReplyLoading(true);
    setReplyStatus("");
    setReplyDraft("");
    try {
      const result = await createSmartReply(message);
      setReplyDraft(result.draft || "");
      setReplyStatus("मसुदा तयार आहे. पाठवण्यापूर्वी तपासा.");
    } catch {
      setReplyStatus("मसुदा तयार करता आला नाही.");
    } finally {
      setReplyLoading(false);
    }
  };

  useEffect(() => {
    fetchProactiveSuggestions().then(setProactive).catch(() => setProactive(null));
  }, []);
  useEffect(() => {
    fetchSmartActions().then(data => setSmartActions(data.suggestions || [])).catch(() => setSmartActions([]));
  }, []);



  const saveDecision = async () => {
    if (!decisionConsent || decisionText.trim().length < 5) {
      setDecisionStatus('मजकूर आणि स्पष्ट संमती आवश्यक आहे.');
      return;
    }
    try {
      await saveDecisionMemory(decisionText.trim(), true);
      setDecisionText('');
      setDecisionConsent(false);
      setDecisionStatus('निर्णय संमतीने जतन झाला.');
    } catch (error) {
      setDecisionStatus(error instanceof Error ? error.message : 'निर्णय जतन करता आला नाही.');
    }
  };

  const handleReminderAction = async (id: string, text: string, due: number, action: "complete" | "5" | "10" | "15" | "30" | "tomorrow") => {
    setReminderStatus('');
    try {
      const result = await actOnReminder(id, text, due, action);
      setReminderStatus(result.message);
      await refresh();
    } catch (error) {
      setReminderStatus(error instanceof Error ? error.message : 'आठवणीवर कृती करता आली नाही.');
      await refresh();
    }
  };

    const refreshLearning = async () => {
      const [learning, twin] = await Promise.all([fetchSelfLearning(), fetchDigitalTwin()]);
      setSelfLearning(learning);
      setDigitalTwin(twin);
    };

    const changeLearning = async (action: "enable" | "disable" | "add" | "delete", id?: string) => {
      if (!learningConsent) {
        setLearningStatus("आधी स्पष्ट संमती द्या.");
        return;
      }
      if (action === "disable" && !window.confirm("Self Learning बंद केल्यास जतन केलेल्या सर्व learning नोंदी कायमच्या पुसल्या जातील. पुढे जाऊ?")) return;
      if (action === "enable" && !window.confirm("तुम्ही स्पष्टपणे जतन कराल त्या preference, routine आणि workflow नोंदी वापरण्यास संमती देता का?")) return;
      if (action === "delete" && !window.confirm("ही नोंद काढून टाकायची आहे का?")) return;
      try {
        const result = await updateSelfLearning({
          action, confirmed: true, id,
          ...(action === "add" ? { title: learningTitle.trim(), value: learningValue.trim(), category: learningCategory } : {})
        });
        setSelfLearning(result);
        setLearningTitle("");
        setLearningValue("");
        setLearningConsent(false);
        await refreshLearning();
        setLearningStatus(action === "disable" ? "Self Learning बंद केले; सर्व नोंदी पुसल्या." :
          action === "enable" ? "Self Learning सुरू केले." :
          action === "delete" ? "नोंद काढली." : "नोंद संमतीने जतन केली.");
      } catch (error) {
        setLearningStatus(error instanceof Error ? error.message : "Self Learning कृती अयशस्वी.");
      }
    };

    const startDeepResearch = async () => {
      if (!researchConsent || researchQuery.trim().length < 3) {
        setResearchStatus("संशोधनाचा विषय आणि स्पष्ट संमती आवश्यक आहे.");
        return;
      }
      if (!window.confirm("हा विषय ऑनलाइन शोध सेवेकडे पाठवून संशोधन करायचे आहे का?")) return;
      setResearchLoading(true);
      setResearchStatus("");
      setResearchResult(null);
      try {
        setResearchResult(await runDeepResearch(researchQuery.trim(), true));
        setResearchStatus("संशोधन अहवाल तयार झाला. निष्कर्ष मूळ स्रोतांत पडताळा.");
      } catch (error) {
        setResearchStatus(error instanceof Error ? error.message : "संशोधन पूर्ण करता आले नाही. Tavily API key तपासा.");
      } finally {
        setResearchLoading(false);
        setResearchConsent(false);
      }
    };

    const requestAppWorkflow = async () => {
      const allowed = new Set(["chrome","youtube","gmail","whatsapp","camera","settings","phone","maps","calendar","contacts","messages","clock","files"]);
      const apps = appWorkflow.toLowerCase().split(/[，,\\n]+/).map(x=>x.trim()).filter(Boolean);
      if(!appWorkflowConsent || apps.length<2 || apps.length>8 || apps.some(x=>!allowed.has(x))) { setAppWorkflowStatus("२ ते ८ मान्य अॅपची नावे आणि संमती आवश्यक."); return; }
      if(!window.confirm("प्रत्येक अॅपसाठी स्वतंत्र मंजुरी विनंती तयार करू?")) return;
      try {
        let count=0;
        for(const app of apps) {
          const r=await apiFetch("/v1/tools/execute",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:"open_android_app",arguments:{app_name:app}})});
          const result=await r.json();
          if(!r.ok || !result.pending_approval) throw new Error(result.error||app+" मंजुरी तयार झाली नाही.");
          count++;
        }
        setAppWorkflowStatus(count+" स्वतंत्र मंजुरी विनंत्या तयार. Pending Approvals मध्ये प्रत्येक अॅप मंजूर करा.");
        setAppWorkflowConsent(false);
      } catch(e) { setAppWorkflowStatus(e instanceof Error?e.message:"Workflow अयशस्वी."); }
    };
    const generateSmartDocument = async () => {
      if(documentTitle.trim().length<2 || documentContent.trim().length<2) { setDocumentStatus("शीर्षक आणि मजकूर भरा."); return; }
      if(!window.confirm("हा "+documentFormat.toUpperCase()+" दस्तऐवज तयार करू?")) return;
      try {
        const result=await createSmartDocument({format:documentFormat,title:documentTitle.trim(),filename:documentTitle.trim(),content:documentContent.trim(),confirmed:true});
        const r=await apiFetch(result.download_url);
        if(!r.ok) throw new Error("फाइल तयार झाली; डाउनलोड अयशस्वी.");
        const url=window.URL.createObjectURL(await r.blob());
        const link=document.createElement("a"); link.href=url; link.download=result.filename; document.body.appendChild(link); link.click(); link.remove();
        window.setTimeout(()=>window.URL.revokeObjectURL(url),1500);
        setDocumentStatus(result.message||"दस्तऐवज डाउनलोड सुरू.");
      } catch(e) { setDocumentStatus(e instanceof Error?e.message:"दस्तऐवज तयार करता आला नाही."); }
    };

    const stamp = new Date().toLocaleString('mr-IN', {
      dateStyle: 'medium', timeStyle: 'short'
    });

  const dailyBriefingSpeech = briefing
    ? [
        'शुभ प्रभात. हा आहे तुमचा आजचा दैनिक आढावा.',
        `एकूण ${briefing.tasks.total} कामांपैकी ${briefing.tasks.completed} पूर्ण झाली आहेत आणि ${briefing.tasks.pending} कामे बाकी आहेत.`,
        briefing.tasks.items.length
          ? 'बाकी कामे अशी आहेत. ' + briefing.tasks.items.slice(0, 8).map((item, i) => `${i + 1}. ${item.task}`).join('. ')
          : 'सध्या कोणतेही काम बाकी नाही.',
        briefing.reminders.items.length
          ? 'आगामी आठवणी. ' + briefing.reminders.items.slice(0, 8).map((item) => `${item.text}. ${item.overdue ? 'या आठवणीची वेळ निघून गेली आहे.' : dateLabel(item.due_at)}`).join('. ')
          : 'सध्या आगामी आठवणी नाहीत.',
        'तुमचा दिवस नियोजनबद्ध आणि उत्तम जावो.'
      ].join(' ')
    : '';

  return (
    <div className="flex-1 overflow-y-auto px-6 py-8">
      <div className="max-w-5xl mx-auto space-y-5">
        <section className="hud-panel rounded-2xl p-5 flex flex-col items-center justify-center gap-2">
        <div className={`shivam-home shivam-home-${reactorState} shivam-dashboard-reactor`} aria-label="SHIVAM Reactor">
          <div className="shivam-reactor" aria-hidden="true">
            <div className="shivam-reactor-ring shivam-ring-outer" />
            <div className="shivam-reactor-ring shivam-ring-mid" />
            <div className="shivam-reactor-ring shivam-ring-inner" />
            <div className="shivam-reactor-cross shivam-cross-a" />
            <div className="shivam-reactor-cross shivam-cross-b" />
            <div className="shivam-reactor-core shivam-avatar-core">
              <div className="shivam-avatar" aria-hidden="true">
                <span className="shivam-avatar-brow" />
                <span className="shivam-avatar-eye shivam-avatar-eye-left" />
                <span className="shivam-avatar-eye shivam-avatar-eye-right" />
                <span className="shivam-avatar-nose" />
                <span className="shivam-avatar-mouth" />
                <span className="shivam-avatar-scan" />
              </div>
            </div>
            <span className="shivam-orbit-dot shivam-dot-a" />
            <span className="shivam-orbit-dot shivam-dot-b" />
            <span className="shivam-orbit-dot shivam-dot-c" />
          </div>
          <div className="shivam-wordmark">SHIVAM</div>
          <div className="shivam-ready"><span className="hud-heartbeat" /> {reactorLabel}</div>
        </div>
      </section>
<header className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-semibold" style={{ color: 'var(--color-text)' }}>
              SHIVAM — Daily Briefing
            </h1>
            <p className="text-sm mt-1" style={{ color: 'var(--color-text-secondary)' }}>
        आजची कामे, आगामी आठवणी आणि सिस्टमची माहिती
            </p>
                   <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-2">Smart Time Optimizer</h2>
            <p className="text-xs mb-3">उशिरा झालेल्या आठवणी आणि जवळच्या वेळांचे संघर्ष.</p>
            {timeOptimizer ? <>
              {timeOptimizer.suggestions.map((item, i) => <div key={i} className="rounded-lg p-2 mb-2">
                <p className="text-sm font-medium">{item.title}</p>
                <p className="text-xs">{item.reason} सुचवलेली वेळ: {dateLabel(item.suggested_due)}</p>
                <button onClick={() => void applyTimeSuggestion(item)} className="mt-2 rounded-lg border px-3 py-1 text-xs">संमती देऊन वेळ बदला</button>
              </div>)}
              {timeOptimizer.conflicts.map((item, i) => <p key={i} className="text-xs py-1">{item.first} / {item.second} — {item.reason}</p>)}
              {!timeOptimizer.suggestions.length && !timeOptimizer.conflicts.length && <p className="text-sm">सध्या वेळेचा संघर्ष आढळला नाही.</p>}
            </> : <p className="text-sm">वेळ नियोजन माहिती उपलब्ध नाही.</p>}
            {optimizerStatus && <p className="text-xs mt-2">{optimizerStatus}</p>}
          </section>

          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-2">Knowledge Graph Memory</h2>
            {knowledgeGraph && <p className="text-xs mb-2">घटक: {knowledgeGraph.node_count} | संबंध: {knowledgeGraph.edge_count}</p>}
            <div className="grid grid-cols-1 gap-2">
              <input value={graphFrom} onChange={e => setGraphFrom(e.target.value)} placeholder="पहिले नाव / काम / ठिकाण" className="rounded-lg border bg-transparent p-2 text-sm" />
              <input value={graphTo} onChange={e => setGraphTo(e.target.value)} placeholder="संबंधित नाव / काम / ठिकाण" className="rounded-lg border bg-transparent p-2 text-sm" />
              <button onClick={() => void addGraphLink()} className="rounded-lg border px-3 py-2 text-sm">संमतीने संबंध जतन करा</button>
            </div>
            {knowledgeGraph?.nodes.slice(0, 8).map(node => <p key={node.id} className="text-xs py-1">{node.type}: {node.label}</p>)}
            {graphStatus && <p className="text-xs mt-2">{graphStatus}</p>}
          </section>

          <section className="hud-panel rounded-xl p-4 md:col-span-2">
            <h2 className="font-semibold mb-2">Risk & Mistake Predictor</h2>
            {riskPredictor ? <>
              <p className="text-sm mb-2">एकूण तपासणी: {riskPredictor.risk_count} | उशिराच्या आठवणी: {riskPredictor.high}</p>
              {riskPredictor.risks.slice(0, 10).map((risk, i) => <div key={i} className="py-2 border-b border-white/10">
                <p className="text-sm font-medium">{risk.title}</p>
                <p className="text-xs">{risk.reason}</p>
                {risk.next_action && <p className="text-xs mt-1">पुढील कृती: {risk.next_action}</p>}
              </div>)}
              {!riskPredictor.risks.length && <p className="text-sm">सध्या संभाव्य धोके आढळले नाहीत.</p>}
            </> : <p className="text-sm">जोखीम माहिती उपलब्ध नाही.</p>}
            <p className="text-xs mt-2">ही निरीक्षणाधारित सूचना आहे; कोणतीही कृती आपोआप केली जात नाही.</p>
          </section>
        </div>
          </div>
          <button
            type="button"
            onClick={() => void refresh()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm disabled:opacity-50"
            style={{ borderColor: 'var(--color-border)', color: 'var(--color-text)' }}
          >
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </header>




                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
<section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3">Self Health Monitor</h2>
            {selfHealth ? <>
              <p className="text-sm mb-3">{selfHealth.status === 'ok' ? 'सिस्टमची स्थिती ठीक आहे' : `${selfHealth.warning_count} सूचना तपासण्याची गरज`}</p>
              {selfHealth.checks.map((c, i) => <div key={i} className="flex justify-between gap-3 text-sm py-1"><span>{c.name}</span><span>{c.detail}</span></div>)}
            </> : <p className="text-sm">Health माहिती उपलब्ध नाही.</p>}
          </section>
          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3">Intelligent Attention Filter</h2>
            {attention ? <>
              <p className="text-sm mb-3">तातडीचे: {attention.urgent} | महत्त्वाचे: {attention.high} | एकूण: {attention.total}</p>
              {attention.items.slice(0, 8).map((item, i) => <div key={`${item.type}-${item.title}-${i}`} className="rounded-lg p-3 mb-2" style={{ background: 'var(--color-bg-secondary)' }}>
                            <div className="flex items-center justify-between gap-2 mb-1">
                                <span className="text-xs font-medium">{item.type === 'task' ? 'काम' : item.type === 'reminder' ? 'आठवण' : 'मंजुरी'}</span>
                                <span className="text-xs">{item.level === 'urgent' ? 'तातडीचे' : item.level === 'high' ? 'महत्त्वाचे' : 'सामान्य'}</span>
                            </div>
                            <p className="text-sm font-medium">{item.title}</p>
                            <p className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>{item.reason}</p>
                        </div>)}
              {attention.items.length === 0 && <p className="text-sm">सध्या प्राधान्याची सूचना नाही.</p>}
            </> : <p className="text-sm">Attention माहिती उपलब्ध नाही.</p>}
          </section>
        </div>
        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold">Adaptive Conversation Intelligence</h2>
          <p className="text-sm mt-2">SHIVAM संभाषणाच्या संदर्भानुसार उत्तर देण्यासाठी मार्गदर्शन वापरतो. ही सुविधा पार्श्वभूमीत कार्यरत आहे.</p>
        </section>

        <section className="hud-panel rounded-xl p-4">
          <div className="flex items-center justify-between gap-2 mb-4">
            <h2 className="font-semibold flex items-center gap-2" style={{ color: 'var(--color-text)' }}>
              <ListTodo size={18} /> कामांचा आढावा
            </h2>
            <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
              {stamp}
            </span>
          </div>

          <div className="flex flex-wrap gap-2 mb-4">
            <button
              type="button"
              disabled={!briefing || !dailyBriefingSpeech}
              onClick={() => {
                const tts = useTtsStore.getState();
                if (tts.state === 'speaking' || tts.state === 'loading') {
                  tts.stop();
                } else if (briefing && dailyBriefingSpeech) {
                  void tts.speak('daily-briefing-' + briefing.generated_at, dailyBriefingSpeech);
                }
              }}
              className="rounded-lg px-4 py-2 text-sm disabled:opacity-50"
              style={{ background: 'var(--color-accent)', color: 'white' }}
            >
              {ttsState === 'speaking' || ttsState === 'loading' ? 'आवाज बंद करा' : 'ऐकून घ्या'}
            </button>
          </div>
          {briefing && (
            <div className="rounded-xl p-4 mb-4" style={{ background: 'var(--color-bg-secondary)' }}>
              <h3 className="font-semibold mb-3">आजचा एकत्रित आढावा</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                <div className="rounded-lg p-3 border">
                  <p className="text-xs">एकूण कामे</p>
                  <p className="text-xl font-semibold">{briefing.tasks.total}</p>
                </div>
                <div className="rounded-lg p-3 border">
                  <p className="text-xs">पूर्ण कामे</p>
                  <p className="text-xl font-semibold">{briefing.tasks.completed}</p>
                </div>
                <div className="rounded-lg p-3 border">
                  <p className="text-xs">बाकी कामे</p>
                  <p className="text-xl font-semibold">{briefing.tasks.pending}</p>
                </div>
                <div className="rounded-lg p-3 border">
                  <p className="text-xs">आठवणी</p>
                  <p className="text-xl font-semibold">{briefing.reminders.total}</p>
                  <p className="text-xs">मुदत संपल्या: {briefing.reminders.items.filter(item => item.overdue).length}</p>
                </div>
              </div>
              <div className="mt-3">
                <p className="text-sm font-medium mb-2">पुढील आठवणी</p>
                {briefing.reminders.items.length ? briefing.reminders.items.slice(0, 3).map((item, index) => (
                  <div key={`daily-summary-${item.due}-${index}`} className="flex justify-between gap-3 py-2 border-b last:border-0" style={{ borderColor: 'var(--color-border)' }}>
                    <span className="text-sm">{item.text}</span>
                    <span className="text-xs shrink-0" style={{ color: item.overdue ? '#d97706' : 'var(--color-text-secondary)' }}>
                      {item.overdue ? 'मुदत संपली' : dateLabel(item.due_at)}
                    </span>
                  </div>
                )) : <p className="text-sm">सध्या आगामी आठवणी नाहीत.</p>}
              </div>
            </div>
          )}
          {loading && !briefing ? (
            <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>माहिती लोड होत आहे...</p>
          ) : error ? (
            <p className="text-sm flex items-center gap-2 text-amber-500">
              <AlertCircle size={16} /> {error}
            </p>
          ) : briefing ? (
            <>
              <div className="grid grid-cols-3 gap-3 mb-4">
                <div className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                  <div className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>एकूण</div>
                  <div className="text-2xl font-semibold">{briefing.tasks.total}</div>
                </div>
                <div className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                  <div className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>बाकी</div>
                  <div className="text-2xl font-semibold">{briefing.tasks.pending}</div>
                </div>
                <div className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                  <div className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>पूर्ण</div>
                  <div className="text-2xl font-semibold">{briefing.tasks.completed}</div>
                </div>
              </div>
              {briefing.tasks.items.length ? (
                <ul className="space-y-2">
                  {briefing.tasks.items.map((item, index) => (
                    <li key={`${item.task}-${index}`} className="flex items-start gap-2 text-sm">
                      <Clock3 size={15} className="mt-0.5 shrink-0" style={{ color: 'var(--color-text-tertiary)' }} />
                      <span>{item.task}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सध्या बाकी कामे नाहीत.</p>
              )}
            </>
          ) : null}
        </section>

        <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Smart Recall — आठवणी शोधा</h2>
            <div className="flex flex-wrap gap-2">
              <input
                value={recallQuery}
                onChange={(e) => setRecallQuery(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') void runSmartRecall(); }}
                placeholder="जुनी नोंद किंवा लक्षात ठेवलेली गोष्ट शोधा..."
                maxLength={100}
                className="min-w-0 flex-1 rounded-lg border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg-secondary)', color: 'var(--color-text)' }}
              />
              <button type="button" onClick={() => void runSmartRecall()} disabled={recallLoading || !recallQuery.trim()}
                className="rounded-lg px-4 py-2 text-sm disabled:opacity-50"
                style={{ background: 'var(--color-accent)', color: 'white' }}>
                {recallLoading ? 'शोधत आहे...' : 'शोधा'}
              </button>
            </div>
            {recallError && <p className="text-sm text-amber-500 mt-2">{recallError}</p>}
            {recallResult && (
              <div className="mt-4 space-y-3">
                <p className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>
                  Notes: {recallResult.notes_count} · Memory: {recallResult.memory_count}
                </p>
                {[
                  { title: 'Notes मधील निकाल', items: recallResult.notes },
                  { title: 'Memory मधील निकाल', items: recallResult.memories }
                ].map((group) => (
                  <div key={group.title}>
                    <h3 className="text-sm font-medium mb-2" style={{ color: 'var(--color-text)' }}>{group.title}</h3>
                    {group.items.length === 0 ? (
                      <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>निकाल सापडला नाही.</p>
                    ) : group.items.map((item, index) => (
                      <div key={index} className="rounded-lg p-3 mb-2 text-sm break-words"
                        style={{ background: 'var(--color-bg-secondary)', color: 'var(--color-text)' }}>
                        {String(item.title || item.text || item.content || item.value || JSON.stringify(item))}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Context-aware Notifications</h2>
            {(briefing?.reminders.items || []).length === 0 ? (
              <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सध्या आगामी आठवणी नाहीत.</p>
            ) : (
              <div className="space-y-2">
                {(briefing?.reminders.items || []).slice(0, 8).map((item, i) => (
                  <div key={`context-${i}`} className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                    <p className="text-sm">{item.text}</p>
                    <p className="text-xs mt-1" style={{ color: item.overdue ? '#d97706' : 'var(--color-text-secondary)' }}>
                      {item.overdue ? 'मुदत झाली' : 'आगामी'} · {dateLabel(item.due_at)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Quick Capture — झटपट नोंद</h2>
            <textarea value={captureText} onChange={e => setCaptureText(e.target.value)}
              maxLength={10000} rows={3} placeholder="लक्षात आलेली गोष्ट येथे लिहा..."
              className="w-full rounded-lg border p-3 text-sm"
              style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg-secondary)', color: 'var(--color-text)' }} />
            <button type="button" onClick={() => void saveQuickCapture()} disabled={!captureText.trim()}
              className="mt-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50"
              style={{ background: 'var(--color-accent)', color: 'white' }}>Note जतन करा</button>
            {captureStatus && <p className="text-xs mt-2">{captureStatus}</p>}
          </section>

          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Smart Reply — उत्तराचा मसुदा</h2>
            <input
              type="tel"
              value={whatsappRecipient}
              onChange={e => setWhatsappRecipient(e.target.value)}
              maxLength={18}
              placeholder="प्राप्तकर्त्याचा मोबाइल नंबर (देशाच्या कोडसह)"
              className="w-full rounded-lg border p-3 mb-3 text-sm"
              style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg-secondary)', color: 'var(--color-text)' }}
            />
            <textarea value={replyMessage} onChange={e => setReplyMessage(e.target.value)}
              maxLength={5000} rows={3} placeholder="उत्तर द्यायचा संदेश येथे पेस्ट करा..."
              className="w-full rounded-lg border p-3 text-sm"
              style={{ borderColor: 'var(--color-border)', background: 'var(--color-bg-secondary)', color: 'var(--color-text)' }} />
            <button type="button" onClick={() => void generateSmartReply()}
              disabled={replyLoading || !replyMessage.trim()}
              className="mt-2 rounded-lg px-4 py-2 text-sm disabled:opacity-50"
              style={{ background: 'var(--color-accent)', color: 'white' }}>
              {replyLoading ? 'मसुदा तयार होत आहे...' : 'उत्तर तयार करा'}
            </button>
            {replyStatus && <p className="text-xs mt-2">{replyStatus}</p>}
            {replyDraft && <div className="rounded-lg p-3 mt-3 text-sm whitespace-pre-wrap"
              style={{ background: 'var(--color-bg-secondary)' }}>{replyDraft}</div>}
            <button
              type="button"
              onClick={openWhatsAppDraft}
              disabled={!replyDraft.trim() || !whatsappRecipient.trim()}
              className="mt-3 rounded-lg px-4 py-2 text-sm disabled:opacity-50"
              style={{ background: '#168a50', color: 'white' }}
            >
              WhatsApp मध्ये मसुदा उघडा
            </button>
            <p className="text-xs mt-2" style={{ color: 'var(--color-text-secondary)' }}>
              हा फक्त मसुदा आहे. कोणताही संदेश आपोआप पाठवला जाणार नाही.
            </p>
          </section>

          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Proactive SHIVAM Suggestions</h2>
            {!proactive ? (
              <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सूचना उपलब्ध नाहीत.</p>
            ) : proactive.suggestions.length === 0 ? (
              <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सध्या नवीन सूचना नाहीत.</p>
            ) : (
              <div className="space-y-2">
                {proactive.suggestions.map((item, index) => (
                  <div key={`${item.kind}-${index}`} className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                    <p className="text-sm font-medium" style={{ color: 'var(--color-text)' }}>{item.title}</p>
                    <p className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>{item.action}</p>
                  </div>
                ))}
                <p className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>या फक्त सूचना आहेत. कोणतीही कृती करण्यापूर्वी तुमची परवानगी आवश्यक आहे.</p>
              </div>
            )}
          </section>

          <section className="hud-panel rounded-xl p-4">
          <div className="flex items-center justify-between gap-3 mb-3">
            <h2 className="font-semibold flex items-center gap-2" style={{ color: 'var(--color-text)' }}>
              <AlertCircle size={18} /> Priority Intelligence
            </h2>
            <span className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>
              तातडीचे {priority?.urgent ?? 0} · लवकर {priority?.high ?? 0}
            </span>
          </div>
          {priority === null ? (
            <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              प्राधान्य माहिती सध्या उपलब्ध नाही.
            </p>
          ) : priority.items.length === 0 ? (
            <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              सध्या तातडीची कामे किंवा जवळच्या आठवणी नाहीत.
            </p>
          ) : (
            <ul className="space-y-2">
              {priority.items.map((item, index) => (
                <li key={`${item.type}-${item.title}-${index}`}
                  className="flex items-start justify-between gap-3 rounded-lg p-3"
                  style={{ background: 'var(--color-bg-secondary)' }}>
                  <div className="min-w-0">
                    <div className="text-sm font-medium">{item.title}</div>
                    <div className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>
                      {item.type === 'task' ? 'काम' : 'आठवण'} · {item.reason}
                    </div>
                  </div>
                  <span className="text-xs shrink-0">
                    {item.priority === 'urgent' ? 'तातडीचे' : item.priority === 'high' ? 'लवकर' : 'सामान्य'}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold flex items-center gap-2 mb-3" style={{ color: 'var(--color-text)' }}>
            <CalendarClock size={18} /> Night Review
          </h2>
          {!nightReview ? (
            <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>आजचा आढावा उपलब्ध नाही.</p>
          ) : (
            <div className="space-y-3 text-sm">
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                  <div className="text-xs">बाकी कामे</div>
                  <strong className="text-xl">{nightReview.tasks.pending_count}</strong>
                </div>
                <div className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                  <div className="text-xs">आजच्या Notes</div>
                  <strong className="text-xl">{nightReview.notes.today_count}</strong>
                </div>
              </div>
              <div className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>
                एकूण पूर्ण कामे: {nightReview.tasks.completed_total} (पूर्ण झाल्याची तारीख उपलब्ध नाही)
              </div>
              {nightReview.tasks.pending.slice(0, 5).map((task, i) => <div key={`task-${i}`}>• {task}</div>)}
              {nightReview.notes.items.slice(0, 3).map((note, i) => (
                <div key={`note-${i}`} className="rounded-lg p-2" style={{ background: 'var(--color-bg-secondary)' }}>
                  <strong>{note.title}</strong><div className="text-xs mt-1">{note.text}</div>
                </div>
              ))}
              <div className="font-medium">उद्याच्या आठवणी: {nightReview.tomorrow_reminders.count}</div>
              {nightReview.tomorrow_reminders.items.map((item, i) => (
                <div key={`reminder-${i}`} className="text-xs">• {item.text} — {dateLabel(item.due_at)}</div>
              ))}
            </div>
          )}
        </section>

        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold flex items-center gap-2 mb-4" style={{ color: 'var(--color-text)' }}>
            <CalendarClock size={18} /> आगामी आठवणी
          </h2>
          {briefing?.reminders.items.length ? (
            <ul className="space-y-3">
              {briefing.reminders.items.map((item, index) => (
                <li key={`${item.due}-${index}`} className="flex items-start justify-between gap-3 border-b pb-3 last:border-0"
                    style={{ borderColor: 'var(--color-border)' }}>
                  <div className="min-w-0">
                    <div className="text-sm font-medium">{item.text}</div>
                    <div className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>
                      {item.repeat === 'daily' ? 'दररोज' : item.repeat === 'weekly' ? 'दर आठवड्याला' : 'एकदाच'}
                    </div>
                  </div>
                  <div className="text-xs text-right shrink-0" style={{ color: item.overdue ? '#d97706' : 'var(--color-text-secondary)' }}>
                    {item.overdue ? 'मुदत झाली' : dateLabel(item.due_at)}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              {loading ? 'आठवणी लोड होत आहेत...' : 'सध्या आगामी आठवणी नाहीत.'}
            </p>
          )}
        </section>

        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Smart Action Suggestions</h2>
          {smartActions.length ? <div className="space-y-2">
            {smartActions.slice(0, 8).map((item, index) => (
              <div key={`smart-action-${index}`} className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                <div className="text-sm font-medium">{item.title}</div>
                <div className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>{item.suggestion}</div>
              </div>
            ))}
          </div> : <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सध्या नवीन कृती सूचना नाहीत.</p>}
          <p className="text-xs mt-3" style={{ color: 'var(--color-text-secondary)' }}>या फक्त सूचना आहेत. तुमच्या परवानगीशिवाय कृती होणार नाही.</p>
        </section>

        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Decision Memory</h2>
          <textarea className="w-full rounded-lg p-3 text-sm"
            style={{ background: 'var(--color-bg-secondary)', color: 'var(--color-text)', border: '1px solid var(--color-border)' }}
            rows={3} value={decisionText} onChange={event => setDecisionText(event.target.value)}
            placeholder="जतन करायचा निर्णय येथे लिहा..." />
          <label className="flex items-start gap-2 text-xs mt-3" style={{ color: 'var(--color-text-secondary)' }}>
            <input type="checkbox" checked={decisionConsent} onChange={event => setDecisionConsent(event.target.checked)} />
            हा निर्णय भविष्यातील संदर्भासाठी जतन करण्यास माझी स्पष्ट संमती आहे.
          </label>
          <button type="button" className="mt-3 rounded-lg px-4 py-2 text-sm"
            style={{ background: 'var(--color-accent)', color: 'white' }}
            onClick={() => void saveDecision()} disabled={!decisionConsent || decisionText.trim().length < 5}>
            निर्णय जतन करा
          </button>
          {decisionStatus && <p className="text-xs mt-2">{decisionStatus}</p>}
        </section>

        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold mb-3" style={{ color: 'var(--color-text)' }}>Reminder Action Controls</h2>
          {briefing?.reminders.items.length ? <div className="space-y-3">
            {briefing.reminders.items.map((item, index) => (
              <div key={`reminder-control-${item.due}-${index}`} className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                <div className="text-sm font-medium">{item.text}</div>
                <div className="text-xs mt-1" style={{ color: 'var(--color-text-secondary)' }}>
                  {dateLabel(item.due_at)} · {item.repeat === 'daily' ? 'दररोज' : item.repeat === 'weekly' ? 'दर आठवड्याला' : 'एकदाच'}
                </div>
                <div className="flex flex-wrap gap-2 mt-3">
                  <button type="button" className="rounded-lg px-3 py-1 text-xs border" style={{ borderColor: 'var(--color-border)' }} onClick={() => void handleReminderAction(item.id, item.text, item.due, "complete")}>पूर्ण करा</button>
                  <button type="button" className="rounded-lg px-3 py-1 text-xs border" style={{ borderColor: 'var(--color-border)' }} onClick={() => void handleReminderAction(item.id, item.text, item.due, "5")}>५ मिनिटे</button>
                  <button type="button" className="rounded-lg px-3 py-1 text-xs border" style={{ borderColor: 'var(--color-border)' }} onClick={() => void handleReminderAction(item.id, item.text, item.due, "10")}>१० मिनिटे</button>
                  <button type="button" className="rounded-lg px-3 py-1 text-xs border" style={{ borderColor: 'var(--color-border)' }} onClick={() => void handleReminderAction(item.id, item.text, item.due, "15")}>१५ मिनिटे</button>
                  <button type="button" className="rounded-lg px-3 py-1 text-xs border" style={{ borderColor: 'var(--color-border)' }} onClick={() => void handleReminderAction(item.id, item.text, item.due, "30")}>३० मिनिटे</button>
                  <button type="button" className="rounded-lg px-3 py-1 text-xs border" style={{ borderColor: 'var(--color-border)' }} onClick={() => void handleReminderAction(item.id, item.text, item.due, "tomorrow")}>उद्यापर्यंत पुढे</button>
                </div>
              </div>
            ))}
          </div> : <p className="text-sm" style={{ color: 'var(--color-text-secondary)' }}>सध्या आठवणी नाहीत.</p>}
          {reminderStatus && <p className="text-xs mt-3">{reminderStatus}</p>}
        </section>


          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-2">28. Self Learning Engine</h2>
            <p className="text-xs mb-3" style={{ color: 'var(--color-text-secondary)' }}>
              फक्त तुम्ही स्पष्टपणे जतन केलेल्या preference, routine आणि workflow नोंदी. संवेदनशील माहिती जतन करू नका.
            </p>
            <p className="text-sm mb-3">स्थिती: {selfLearning?.enabled ? "सुरू" : "बंद"} · जतन नोंदी: {selfLearning?.count ?? 0}</p>
            <label className="flex items-start gap-2 text-xs mb-3">
              <input type="checkbox" checked={learningConsent} onChange={e => setLearningConsent(e.target.checked)} />
              मी ही कृती स्पष्टपणे मंजूर करतो/करते. बंद केल्यास सर्व learning नोंदी पुसल्या जातील.
            </label>
            <div className="flex flex-wrap gap-2 mb-3">
              <button type="button" disabled={!learningConsent || !!selfLearning?.enabled}
                onClick={() => void changeLearning("enable")} className="rounded-lg border px-3 py-2 text-xs disabled:opacity-40">Learning सुरू करा</button>
              <button type="button" disabled={!learningConsent || !selfLearning?.enabled}
                onClick={() => void changeLearning("disable")} className="rounded-lg border px-3 py-2 text-xs disabled:opacity-40">बंद करा व नोंदी पुसा</button>
            </div>
            {selfLearning?.enabled && <>
              <input value={learningTitle} onChange={e => setLearningTitle(e.target.value)} maxLength={80}
                placeholder="नोंदीचे शीर्षक" className="w-full rounded-lg border bg-transparent p-2 text-sm mb-2" />
              <textarea value={learningValue} onChange={e => setLearningValue(e.target.value)} maxLength={500} rows={2}
                placeholder="काय लक्षात ठेवायचे?" className="w-full rounded-lg border bg-transparent p-2 text-sm mb-2" />
              <select value={learningCategory} onChange={e => setLearningCategory(e.target.value as "preference" | "routine" | "workflow")}
                className="w-full rounded-lg border bg-transparent p-2 text-sm mb-2">
                <option value="preference">आवड / Preference</option>
                <option value="routine">दिनक्रम / Routine</option>
                <option value="workflow">कामाची पद्धत / Workflow</option>
              </select>
              <button type="button" disabled={!learningConsent || learningTitle.trim().length < 2 || learningValue.trim().length < 2}
                onClick={() => void changeLearning("add")} className="rounded-lg px-3 py-2 text-sm disabled:opacity-40"
                style={{ background: 'var(--color-accent)', color: 'white' }}>संमतीने नोंद जतन करा</button>
              <div className="mt-3 space-y-2">
                {(selfLearning?.entries || []).slice().reverse().map(entry => (
                  <div key={entry.id} className="rounded-lg p-2" style={{ background: 'var(--color-bg-secondary)' }}>
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="text-sm font-medium">{entry.title}</p>
                        <p className="text-xs whitespace-pre-wrap">{entry.value}</p>
                      </div>
                      <button type="button" disabled={!learningConsent} onClick={() => void changeLearning("delete", entry.id)}
                        className="text-xs border rounded px-2 py-1 disabled:opacity-40">काढा</button>
                    </div>
                  </div>
                ))}
              </div>
            </>}
            {learningStatus && <p className="text-xs mt-3">{learningStatus}</p>}
          </section>

          <section className="hud-panel rounded-xl p-4">
            <h2 className="font-semibold mb-2">29. Personal Digital Twin</h2>
            <p className="text-xs mb-3" style={{ color: 'var(--color-text-secondary)' }}>
              हे फक्त Self Learning मध्ये तुम्ही स्वतः जतन केलेल्या नोंदींचे वाचन आहे. व्यक्तिमत्त्व किंवा निर्णयांचा अंदाज लावला जात नाही.
            </p>
            {!digitalTwin?.enabled ? <p className="text-sm">Digital Twin पाहण्यासाठी आधी Self Learning सुरू करा.</p> : <>
              <p className="text-sm mb-2">नोंदी: {digitalTwin.entry_count} · अनुमान: नाही</p>
              <div className="flex flex-wrap gap-2 mb-3">
                {Object.entries(digitalTwin.categories || {}).map(([key, value]) => (
                  <span key={key} className="rounded-lg border px-2 py-1 text-xs">{key}: {value}</span>
                ))}
              </div>
              {(digitalTwin.profile || []).slice().reverse().map(entry => (
                <div key={entry.id} className="rounded-lg p-2 mb-2" style={{ background: 'var(--color-bg-secondary)' }}>
                  <p className="text-sm font-medium">{entry.title}</p>
                  <p className="text-xs whitespace-pre-wrap">{entry.value}</p>
                </div>
              ))}
            </>}
          </section>

          <section className="hud-panel rounded-xl p-4 md:col-span-2">
            <h2 className="font-semibold mb-2">30. Deep Research Agent</h2>
            <p className="text-xs mb-3" style={{ color: 'var(--color-text-secondary)' }}>
              Tavily Web Search credential आवश्यक. विषय ऑनलाइन शोध सेवेकडे पाठवला जाईल; गोपनीय माहिती देऊ नका.
            </p>
            <textarea value={researchQuery} onChange={e => setResearchQuery(e.target.value)} maxLength={500} rows={2}
              placeholder="संशोधनाचा विषय किंवा प्रश्न लिहा..." className="w-full rounded-lg border bg-transparent p-3 text-sm" />
            <label className="flex items-start gap-2 text-xs mt-3">
              <input type="checkbox" checked={researchConsent} onChange={e => setResearchConsent(e.target.checked)} />
              मी हा विषय ऑनलाइन शोध सेवेकडे पाठवण्यास स्पष्ट संमती देतो/देते.
            </label>
            <button type="button" disabled={researchLoading || !researchConsent || researchQuery.trim().length < 3}
              onClick={() => void startDeepResearch()} className="mt-3 rounded-lg px-4 py-2 text-sm disabled:opacity-40"
              style={{ background: 'var(--color-accent)', color: 'white' }}>
              {researchLoading ? "संशोधन सुरू आहे..." : "संमतीने संशोधन करा"}
            </button>
            {researchStatus && <p className="text-xs mt-3">{researchStatus}</p>}
            {researchResult && <div className="mt-4 space-y-3">
              <h3 className="text-sm font-semibold">सारांश</h3>
              <p className="text-sm whitespace-pre-wrap">{researchResult.summary || "सारांश उपलब्ध नाही."}</p>
              <p className="text-xs" style={{ color: 'var(--color-text-secondary)' }}>{researchResult.note}</p>
              {researchResult.findings.map((item, index) => (
                <div key={`${item.url}-${index}`} className="rounded-lg p-3" style={{ background: 'var(--color-bg-secondary)' }}>
                  <p className="text-sm font-medium">{item.title}</p>
                  <p className="text-xs mt-1 whitespace-pre-wrap">{item.summary}</p>
                  {item.url && <a href={item.url} target="_blank" rel="noreferrer" className="text-xs underline mt-2 inline-block">मूळ स्रोत उघडा</a>}
                </div>
              ))}
            </div>}
          </section>

                  <section className="hud-panel rounded-xl p-4 md:col-span-2">
          <h2 className="font-semibold mb-2">31. Multi-App Automation</h2>
          <p className="text-xs mb-2">अॅप नावे comma ने लिहा. प्रत्येक अॅपसाठी स्वतंत्र मंजुरी आवश्यक.</p>
          <input value={appWorkflow} onChange={e=>setAppWorkflow(e.target.value)} className="w-full rounded-lg border bg-transparent p-2 text-sm" />
          <label className="flex gap-2 text-xs mt-2"><input type="checkbox" checked={appWorkflowConsent} onChange={e=>setAppWorkflowConsent(e.target.checked)}/> स्वतंत्र मंजुरी विनंत्यांना संमती</label>
          <button type="button" disabled={!appWorkflowConsent} onClick={()=>void requestAppWorkflow()} className="mt-2 rounded-lg px-3 py-2 text-sm border">मंजुरी विनंत्या तयार करा</button>
          {appWorkflowStatus && <p className="text-xs mt-2">{appWorkflowStatus}</p>}
        </section>
        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold mb-2">32. Smart Document Creator</h2>
          <p className="text-xs mb-2">Word आणि Excel उपलब्ध. PDF अजून उपलब्ध नाही.</p>
          <input value={documentTitle} onChange={e=>setDocumentTitle(e.target.value)} placeholder="दस्तऐवजाचे शीर्षक" className="w-full rounded-lg border bg-transparent p-2 text-sm mb-2"/>
          <select value={documentFormat} onChange={e=>setDocumentFormat(e.target.value as "word"|"excel")} className="w-full rounded-lg border bg-transparent p-2 text-sm mb-2"><option value="word">Word (.docx)</option><option value="excel">Excel (.xlsx, CSV मजकूर)</option></select>
          <textarea value={documentContent} onChange={e=>setDocumentContent(e.target.value)} rows={4} maxLength={100000} placeholder="दस्तऐवजाचा मजकूर" className="w-full rounded-lg border bg-transparent p-2 text-sm"/>
          <button type="button" onClick={()=>void generateSmartDocument()} className="mt-2 rounded-lg px-3 py-2 text-sm border">तयार करा व डाउनलोड करा</button>
          {documentStatus && <p className="text-xs mt-2">{documentStatus}</p>}
        </section>
        <section className="hud-panel rounded-xl p-4">
          <h2 className="font-semibold mb-2">33. Automatic Work Organizer</h2>
          <p className="text-xs mb-2">अपूर्ण कामांचे वाचन; मूळ tasks.json बदलत नाही.</p>
          <p className="text-xs mb-2">प्रलंबित कामे: {workOrganizer?.count ?? "—"}</p>
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {(workOrganizer?.items||[]).map(item=><div key={item.id} className="rounded-lg p-2" style={{background:"var(--color-bg-secondary)"}}><p className="text-sm font-medium">{item.task}</p><p className="text-xs">{item.priority==="high"?"तातडीचे":item.priority==="medium"?"लवकर":"सामान्य"} · {item.reason}</p><p className="text-xs">{item.next_step}</p></div>)}
            {workOrganizer && !workOrganizer.count && <p className="text-sm">सध्या अपूर्ण कामे नाहीत.</p>}
          </div>
        </section>
<div className="grid grid-cols-1 lg:grid-cols-2 gap-4">

          <section className="hud-panel rounded-xl p-4 space-y-3">
            <h2 className="font-semibold">34. Privacy Guardian</h2>
            <p className="text-xs">ईमेल, मोबाइल, ओळख क्रमांक व गुप्त माहिती तपासा. मजकूर सर्व्हरवर जतन होत नाही.</p>
            <textarea value={privacyText} onChange={e=>setPrivacyText(e.target.value)} maxLength={20000} rows={3} placeholder="तपासायचा मजकूर येथे टाका" className="w-full rounded-lg border bg-transparent p-2 text-sm"/>
            <button type="button" onClick={()=>void scanPrivacy()} disabled={!privacyText.trim()} className="rounded-lg border px-3 py-2 text-sm">गोपनीयता तपासा</button>
            {privacyResult && <div className="text-xs">{privacyResult.error || <>जोखीम: {privacyResult.risk === "high" ? "संवेदनशील माहिती आढळली" : "कमी"} · आढळले: {(privacyResult.detected||[]).join(", ") || "काही नाही"}<pre className="whitespace-pre-wrap mt-2">{privacyResult.masked_preview}</pre></>}</div>}
          </section>
          <section className="hud-panel rounded-xl p-4 space-y-3">
            <h2 className="font-semibold">35. Smart Backup & Recovery</h2>
            <p className="text-xs">फक्त Memory व Memory Categories चा स्थानिक Backup. Restore आधी Preview/वैधता तपासली जाते.</p>
            <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={backupConsent} onChange={e=>setBackupConsent(e.target.checked)}/> मी Backup किंवा Restore करण्यास संमती देतो.</label>
            <button type="button" disabled={!backupConsent} onClick={()=>void createSafeBackup()} className="rounded-lg border px-3 py-2 text-sm">आता Backup घ्या</button>
            <p className="text-xs">उपलब्ध Backup: {backupList.length}</p>
            <div className="space-y-2 max-h-48 overflow-y-auto">{backupList.map((b:any)=><div key={b.file} className="rounded-lg p-2 text-xs" style={{background:"var(--color-bg-secondary)"}}><p className="break-all">{b.file}</p><p>{b.valid_json ? "JSON वैध" : "अवैध"} · {b.size_bytes} bytes</p><button type="button" disabled={!backupConsent || !b.valid_json} onClick={()=>void restoreSafeBackup(b.file)} className="mt-1 rounded border px-2 py-1">Restore</button></div>)}</div>
            {backupStatus && <p className="text-xs">{backupStatus}</p>}
          </section>
          <section className="hud-panel rounded-xl p-4 space-y-2">
            <h2 className="font-semibold">36. Offline Intelligence Mode</h2>
            <p className="text-xs">स्थिती: {offlineStatus?.mode === "limited_offline" ? "मर्यादित स्थानिक सुविधा" : "स्थिती उपलब्ध नाही"}</p>
            <p className="text-xs">स्थानिक सुविधा: {(offlineStatus?.local_features || []).join(" · ")}</p>
            <p className="text-xs">AI Chat: {offlineStatus?.ai_chat_available_offline ? "ऑफलाइन उपलब्ध" : "AI उत्तरांसाठी इंटरनेट आवश्यक"}</p>
            <button type="button" onClick={()=>void refreshSafetyData()} className="rounded-lg border px-3 py-2 text-sm">स्थिती अद्ययावत करा</button>
          </section>

            <SmartBusinessAssistant />
            <SmartPersonalTools />
            <SmartFileManager />
            <SmartTravelPlanner />
          <SmartWorkflowAutomation />
            <EnergyDashboard />
          <CostComparison />
        </div>

        <div className="flex items-center gap-2 text-xs" style={{ color: 'var(--color-text-secondary)' }}>
          <CheckCircle2 size={14} /> Dashboard माहिती मूळ tasks.json आणि reminders.json मधून वाचली जाते.
        </div>
        <TraceDebugger />
      </div>
    </div>
  );
}
