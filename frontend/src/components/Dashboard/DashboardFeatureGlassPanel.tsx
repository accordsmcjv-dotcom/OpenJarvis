import { useState } from 'react';
import { BrainCircuit, BriefcaseBusiness, ShieldCheck, Cpu, Sparkles } from 'lucide-react';

type Feature = { id: number; name: string; match?: string[] };
type Group = { title: string; subtitle: string; icon: typeof BrainCircuit; features: Feature[] };

const groups: Group[] = [
  {
    title: 'बुद्धिमत्ता व स्मरणशक्ती',
    subtitle: 'विचार, आठवणी आणि वैयक्तिक समज',
    icon: BrainCircuit,
    features: [
      { id: 1, name: 'Smart Time Optimizer', match: ['Smart Time Optimizer'] },
      { id: 2, name: 'Knowledge Graph Memory', match: ['Knowledge Graph Memory'] },
      { id: 3, name: 'Risk & Mistake Predictor', match: ['Risk & Mistake Predictor'] },
      { id: 4, name: 'Self Health Monitor', match: ['Self Health Monitor'] },
      { id: 5, name: 'Intelligent Attention Filter', match: ['Intelligent Attention Filter'] },
      { id: 6, name: 'Adaptive Conversation Intelligence', match: ['Adaptive Conversation Intelligence'] },
      { id: 7, name: 'Daily Briefing', match: ['कामांचा आढावा', 'आजचा एकत्रित आढावा'] },
      { id: 8, name: 'Smart Recall', match: ['Smart Recall'] },
      { id: 9, name: 'Context-aware Notifications', match: ['Context-aware Notifications'] },
      { id: 10, name: 'Quick Capture', match: ['Quick Capture'] },
      { id: 11, name: 'Smart Reply', match: ['Smart Reply'] },
      { id: 12, name: 'Proactive SHIVAM Suggestions', match: ['Proactive SHIVAM Suggestions'] },
      { id: 13, name: 'Priority Intelligence', match: ['Priority Intelligence'] },
      { id: 14, name: 'Night Review', match: ['Night Review'] },
      { id: 15, name: 'आगामी आठवणी', match: ['आगामी आठवणी', 'Reminder Action Controls'] },
    ],
  },
  {
    title: 'कामे व निर्णय',
    subtitle: 'नियोजन, कृती आणि स्वयंचलन',
    icon: BriefcaseBusiness,
    features: [
      { id: 16, name: 'Smart Action Suggestions', match: ['Smart Action Suggestions'] },
      { id: 17, name: 'Decision Memory', match: ['Decision Memory'] },
      { id: 18, name: 'Reminder Action Controls', match: ['Reminder Action Controls'] },
      { id: 19, name: 'Self Learning Engine', match: ['Self Learning Engine'] },
      { id: 20, name: 'Personal Digital Twin', match: ['Personal Digital Twin'] },
      { id: 21, name: 'Deep Research Agent', match: ['Deep Research Agent'] },
      { id: 22, name: 'Multi-App Automation', match: ['Multi-App Automation'] },
      { id: 23, name: 'Smart Document Creator', match: ['Smart Document Creator'] },
      { id: 24, name: 'Automatic Work Organizer', match: ['Automatic Work Organizer'] },
      { id: 25, name: 'Privacy Guardian', match: ['Privacy Guardian'] },
      { id: 26, name: 'Smart Backup & Recovery', match: ['Smart Backup & Recovery'] },
      { id: 27, name: 'Offline Intelligence Mode', match: ['Offline Intelligence Mode'] },
    ],
  },
  {
    title: 'वैयक्तिक व व्यावसायिक सहाय्यक',
    subtitle: 'दैनंदिन आणि विशेष कामांसाठी',
    icon: Sparkles,
    features: [
      { id: 28, name: 'Smart Business Assistant', match: ['Smart Business Assistant'] },
      { id: 29, name: 'Smart Email Assistant', match: ['Smart Email Assistant', 'Smart Reply'] },
      { id: 30, name: 'Advanced Calendar Intelligence', match: ['Calendar', 'Smart Time Optimizer'] },
      { id: 31, name: 'Personal Finance Assistant', match: ['Personal Finance', 'Cost Comparison'] },
      { id: 32, name: 'Smart Travel Planner', match: ['Smart Travel Planner'] },
      { id: 33, name: 'Intelligent File Manager', match: ['Smart File Manager'] },
      { id: 34, name: 'Smart Workflow & Routine Automation', match: ['Smart Workflow Automation'] },
    ],
  },
  {
    title: 'सिस्टम व संसाधन निरीक्षण',
    subtitle: 'ऊर्जा, खर्च आणि तांत्रिक तपासणी',
    icon: Cpu,
    features: [
      { id: 35, name: 'Energy Monitoring', match: ['Energy Dashboard', 'Energy Monitoring'] },
      { id: 36, name: 'Cost Comparison', match: ['Cost Comparison'] },
      { id: 37, name: 'Trace Debugger', match: ['Trace Debugger'] },
    ],
  },
];

export function DashboardFeatureGlassPanel() {
  const [notice, setNotice] = useState('');

  const openFeature = (feature: Feature) => {
    const headings = Array.from(document.querySelectorAll<HTMLElement>('.dashboard-feature-content h2, .dashboard-feature-content h3, .dashboard-feature-content h4'));
    const candidates = feature.match || [feature.name];
    const target = headings.find((heading) => {
      const text = (heading.innerText || '').toLocaleLowerCase();
      return candidates.some((candidate) => text.includes(candidate.toLocaleLowerCase()));
    });
    if (target) {
      const section = target.closest('section') || target;
      section.scrollIntoView({ behavior: 'smooth', block: 'start' });
      section.classList.add('shivam-feature-focus');
      window.setTimeout(() => section.classList.remove('shivam-feature-focus'), 1300);
      setNotice(feature.name + ' उघडले.');
    } else {
      setNotice(feature.name + ' साठी स्वतंत्र कार्यरत विभाग Dashboard मध्ये सध्या सापडला नाही.');
    }
  };

  return (
    <section className="shivam-glass-hub" aria-label="SHIVAM सुविधा समूह">
      <div className="shivam-glass-heading">
        <div>
          <p className="shivam-glass-eyebrow">SHIVAM FEATURE HUB</p>
          <h2>सर्व सुविधा — गटानुसार</h2>
          <p>हवी ती सुविधा निवडा</p>
        </div>
        <span className="shivam-glass-count">37 MODULES</span>
      </div>
      <div className="shivam-glass-groups">
        {groups.map((group) => {
          const Icon = group.icon;
          return (
            <div className="shivam-glass-group" key={group.title}>
              <div className="shivam-glass-group-head">
                <span className="shivam-glass-icon"><Icon size={18} /></span>
                <div>
                  <h3>{group.title}</h3>
                  <p>{group.subtitle}</p>
                </div>
                <span className="shivam-glass-total">{group.features.length.toString().padStart(2, '0')}</span>
              </div>
              <div className="shivam-glass-buttons">
                {group.features.map((feature) => (
                  <button
                    type="button"
                    key={feature.id}
                    className="shivam-glass-button"
                    onClick={() => openFeature(feature)}
                    aria-label={feature.id + '. ' + feature.name + ' उघडा'}
                  >
                    <span className="shivam-glass-number">{String(feature.id).padStart(2, '0')}</span>
                    <span className="shivam-glass-label">{feature.name}</span>
                    <span className="shivam-glass-arrow" aria-hidden="true">›</span>
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
      <div className="shivam-glass-status" aria-live="polite">
        <ShieldCheck size={14} /> {notice || 'बटण दाबल्यावर संबंधित विभागाकडे जाईल.'}
      </div>
    </section>
  );
}
