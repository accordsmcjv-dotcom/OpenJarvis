import { useCallback, useEffect, useState } from "react";
import {
  createShivamWorkflow,
  deleteShivamWorkflow,
  fetchShivamWorkflows,
  updateShivamWorkflowStep,
  type ShivamWorkflow,
} from "../../lib/api";

const templates = [
  {
    id: "site_visit",
    title: "Site Visit",
    description: "साइट भेट आणि निरीक्षण",
    steps: [
      "साइटवर पोहोचणे",
      "कामाची सद्यस्थिती तपासणे",
      "निरीक्षण आणि मोजमाप नोंदवणे",
      "फोटो आणि आवश्यक नोंदी घेणे",
      "पुढील काम निश्चित करणे",
    ],
  },
  {
    id: "client_followup",
    title: "Client Follow-up",
    description: "क्लायंटशी संपर्क आणि पाठपुरावा",
    steps: [
      "क्लायंटशी संपर्क साधणे",
      "चर्चेतील मुद्दे नोंदवणे",
      "आवश्यक माहिती किंवा कागदपत्रे पाठवणे",
      "पुढील Follow-up तारीख ठरवणे",
    ],
  },
  {
    id: "daily_routine",
    title: "Daily Routine",
    description: "दैनंदिन कामांची यादी",
    steps: [
      "आजच्या कामांचे नियोजन",
      "महत्त्वाची कामे पूर्ण करणे",
      "प्रलंबित कामांचा आढावा",
      "उद्याच्या कामांची तयारी",
    ],
  },
];

export function SmartWorkflowAutomation() {
  const [workflows, setWorkflows] = useState<ShivamWorkflow[]>([]);
  const [selected, setSelected] = useState(templates[0].id);
  const [customTitle, setCustomTitle] = useState("");
  const [customSteps, setCustomSteps] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const data = await fetchShivamWorkflows();
      setWorkflows(data.items || []);
    } catch (e: any) {
      setStatus(e.message || "Workflow माहिती मिळाली नाही.");
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const create = async () => {
    const template = templates.find(x => x.id === selected);
    const title = selected === "custom" ? customTitle.trim() : template?.title || "";
    const steps = selected === "custom"
      ? customSteps.split(/\r?\n/).map(x => x.trim()).filter(Boolean)
      : template?.steps || [];

    if (!title || !steps.length) {
      setStatus("Workflow चे नाव आणि किमान एक टप्पा आवश्यक आहे.");
      return;
    }

    setBusy(true);
    setStatus("");
    try {
      await createShivamWorkflow({ title, template: selected, steps });
      setCustomTitle("");
      setCustomSteps("");
      setStatus("नवीन Workflow तयार झाला.");
      await refresh();
    } catch (e: any) {
      setStatus(e.message || "Workflow तयार झाला नाही.");
    } finally {
      setBusy(false);
    }
  };

  const toggleStep = async (workflow: ShivamWorkflow, stepId: string, done: boolean) => {
    setBusy(true);
    setStatus("");
    try {
      await updateShivamWorkflowStep({
        workflow_id: workflow.id,
        step_id: stepId,
        done,
      });
      await refresh();
    } catch (e: any) {
      setStatus(e.message || "टप्पा अद्ययावत झाला नाही.");
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id: string) => {
    if (!window.confirm("हा Workflow कायमचा हटवायचा आहे का?")) return;
    setBusy(true);
    setStatus("");
    try {
      await deleteShivamWorkflow(id);
      setStatus("Workflow हटवला.");
      await refresh();
    } catch (e: any) {
      setStatus(e.message || "Workflow हटवता आला नाही.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="hud-panel rounded-xl p-4 space-y-4">
      <div>
        <h2 className="text-lg font-semibold">48. Smart Workflow & Routine Automation</h2>
        <p className="text-xs opacity-70">
          तयार नमुन्यांमधून किंवा स्वतःच्या Checklist मधून कामांचे टप्पे आणि प्रगती सांभाळा.
        </p>
      </div>

      <div className="space-y-2">
        <h3 className="text-sm font-medium">नवीन Workflow तयार करा</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {templates.map(template => (
            <button
              key={template.id}
              type="button"
              onClick={() => setSelected(template.id)}
              className={`rounded-lg border p-3 text-left text-sm ${selected === template.id ? "border-cyan-500 bg-cyan-500/10" : ""}`}
            >
              <span className="block font-medium">{template.title}</span>
              <span className="text-xs opacity-70">{template.description}</span>
            </button>
          ))}
          <button
            type="button"
            onClick={() => setSelected("custom")}
            className={`rounded-lg border p-3 text-left text-sm ${selected === "custom" ? "border-cyan-500 bg-cyan-500/10" : ""}`}
          >
            <span className="block font-medium">स्वतःचा Workflow</span>
            <span className="text-xs opacity-70">स्वतःचे नाव आणि टप्पे लिहा</span>
          </button>
        </div>

        {selected === "custom" && (
          <div className="space-y-2">
            <input
              value={customTitle}
              onChange={e => setCustomTitle(e.target.value)}
              maxLength={200}
              placeholder="Workflow चे नाव"
              className="w-full rounded-lg border bg-transparent p-2 text-sm"
            />
            <textarea
              value={customSteps}
              onChange={e => setCustomSteps(e.target.value)}
              rows={5}
              maxLength={8000}
              placeholder={"प्रत्येक टप्पा नवीन ओळीत लिहा\nउदा.\nपहिले काम\nदुसरे काम"}
              className="w-full rounded-lg border bg-transparent p-2 text-sm"
            />
          </div>
        )}

        <button
          type="button"
          onClick={() => void create()}
          disabled={busy}
          className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
        >
          {busy ? "कृपया थांबा..." : "＋ Workflow तयार करा"}
        </button>
      </div>

      {status && <p role="status" className="text-xs opacity-80">{status}</p>}

      <div className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-medium text-sm">माझे Workflows ({workflows.length})</h3>
          <button
            type="button"
            onClick={() => void refresh()}
            disabled={busy}
            className="rounded-lg border px-3 py-1 text-xs"
          >
            Refresh
          </button>
        </div>

        {workflows.length === 0 && (
          <p className="rounded-lg border p-3 text-sm opacity-70">
            अजून Workflow तयार केलेला नाही. वरील नमुन्यांमधून सुरुवात करा.
          </p>
        )}

        {workflows.map(workflow => {
          const total = workflow.steps?.length || 0;
          const completed = workflow.steps?.filter(step => step.done).length || 0;
          const progress = total ? Math.round(completed / total * 100) : 0;

          return (
            <article key={workflow.id} className="rounded-lg border p-3 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h4 className="font-medium text-sm break-words">{workflow.title}</h4>
                  <p className="text-xs opacity-70">{completed}/{total} टप्पे पूर्ण · {progress}%</p>
                </div>
                <button
                  type="button"
                  onClick={() => void remove(workflow.id)}
                  disabled={busy}
                  className="rounded-lg border px-2 py-1 text-xs text-red-400 disabled:opacity-50"
                >
                  हटवा
                </button>
              </div>

              <div className="h-2 overflow-hidden rounded-full bg-gray-500/20">
                <div
                  className="h-full rounded-full bg-cyan-500 transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>

              <div className="space-y-2">
                {workflow.steps?.map(step => (
                  <label key={step.id} className="flex items-start gap-2 text-sm cursor-pointer">
                    <input
                      type="checkbox"
                      checked={step.done}
                      disabled={busy}
                      onChange={e => void toggleStep(workflow, step.id, e.target.checked)}
                      className="mt-1 accent-cyan-500"
                    />
                    <span className={step.done ? "line-through opacity-50" : ""}>
                      {step.title}
                    </span>
                  </label>
                ))}
              </div>

              {progress === 100 && total > 0 && (
                <p className="text-xs text-emerald-400">✓ Workflow पूर्ण झाला!</p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
