import { useEffect, useState, useCallback, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { toast } from 'sonner';
import { useAppStore } from '../lib/store';
import {
  fetchManagedAgents,
  fetchAgentTasks,
  fetchAgentChannels,
  bindAgentChannel,
  unbindAgentChannel,
  fetchTemplates,
  createManagedAgent,
  pauseManagedAgent,
  resumeManagedAgent,
  deleteManagedAgent,
  runManagedAgent,
  recoverManagedAgent,
  askAgent,
  fetchLearningLog,
  triggerLearning,
  fetchAgentTraces,
  fetchAgentTrace,
  fetchManagedAgent,
  fetchAvailableTools,
  fetchModels,
  updateManagedAgent,
  fetchRecommendedModel,
  sendblueVerify,
  sendblueRegisterWebhook,
  sendblueTest,
  sendblueHealth,
  fetchTelegramStatus,
  saveTelegramBotToken,
  sendTelegramMessage,
  fetchServiceConnectors,
  fetchGoogleDriveFiles,
  fetchGoogleContacts,
  fetchGoogleTasks,
  fetchGoogleSheetValues,
  appendGoogleSheetRow,
  fetchGitHubRepositories,
  fetchGitHubIssues,
  fetchGitHubPullRequests,
  fetchGitHubWorkflowRuns,
  createGitHubIssue,
  fetchYouTubeChannel,
  fetchYouTubeUploads,
  fetchOutlookInbox,
  fetchOneDriveFiles,
  uploadOneDriveTextFile,
  fetchDropboxFiles,
  uploadDropboxTextFile,
  fetchAsanaTasks,
  fetchTodoistTasks,
  fetchMicrosoftTodoTasks,
  fetchGoogleKeepNotes,
  fetchTrelloBoards,
  fetchTrelloCards,
  triggerZapierWebhook,
  createAsanaTask,
  fetchSpotifyPlaylists,
  fetchJiraIssues,
  fetchLinearIssues,
  fetchNotionPages,
  importEvernoteArchive,
  searchEvernoteNotes,
  createGoogleTask,
  createGooglePhotosPickerSession,
  getGooglePhotosPickerSession,
  fetchGooglePickedMedia,
  deleteGooglePhotosPickerSession,
  geocodeGoogleMapsAddress,
  getGoogleMapsDirections,
  searchGoogleMapsNearby,
  downloadGoogleDriveFile,
  fetchHomeAssistantMediaPlayers,
  controlHomeAssistantTv,
  startServiceConnectorOAuth,
  saveServiceConnectorCredentials,
  testServiceConnector,
  disconnectServiceConnector,
  performServiceConnectorAction,
} from '../lib/api';
import type { AgentTask, ChannelBinding, AgentTemplate, ManagedAgent, LearningLogEntry, AgentTrace, AgentTraceDetail, ToolInfo } from '../lib/api';
import { useAgentEvents } from '../lib/useAgentEvents';
import type { AgentEvent } from '../lib/useAgentEvents';
import {
  Plus,
  Bot,
  Pause,
  Play,
  Trash2,
  ChevronLeft,
  ListTodo,
  Brain,
  Zap,
  MoreHorizontal,
  AlertTriangle,
  DollarSign,
  Activity,
  MessageSquare,
  Settings,
  FileText,
  X,
  ChevronRight,
  Send,
  RefreshCw,
  Wifi,
  Database,
  Copy,
  Check,
  Pencil,
  Loader2,
} from 'lucide-react';
import { SOURCE_CATALOG } from '../types/connectors';
import type { ConnectRequest } from '../types/connectors';
import { listConnectors, connectSource } from '../lib/connectors-api';
import type { ToolCallInfo } from '../types';
import { ToolCallCard } from '../components/Chat/ToolCallCard';
import { getAgentSchedule, normalizeAgentSchedule, buildAgentExecutionInstruction } from '../lib/agent-schedule';

// ---------------------------------------------------------------------------
// Status helpers
// ---------------------------------------------------------------------------

type AgentStatus =
  | 'idle'
  | 'running'
  | 'paused'
  | 'error'
  | 'archived'
  | 'needs_attention'
  | 'budget_exceeded'
  | 'stalled';

const STATUS_COLOR: Record<AgentStatus, string> = {
  idle: 'var(--color-success)',
  running: 'var(--color-accent)',
  paused: 'var(--color-text-tertiary)',
  error: 'var(--color-error)',
  archived: 'var(--color-text-tertiary)',
  needs_attention: 'var(--color-warning)',
  budget_exceeded: 'var(--color-warning)',
  stalled: 'var(--color-warning)',
};

function statusColor(s: string): string {
  return STATUS_COLOR[s as AgentStatus] || 'var(--color-text-tertiary)';
}

function StatusBadge({ status }: { status: string }) {
  const color = statusColor(status);
  return (
    <span
      className="px-2 py-0.5 rounded-full text-xs font-medium"
      style={{ background: color + '20', color }}
    >
      {status.replace('_', ' ')}
    </span>
  );
}

function StatusDot({ status }: { status: string }) {
  const color = statusColor(status);
  return (
    <span
      className="w-2 h-2 rounded-full inline-block flex-shrink-0"
      style={{ background: color }}
      title={status}
    />
  );
}

function formatCost(cost?: number): string {
  if (cost === undefined || cost === null) return '—';
  return `$${cost.toFixed(4)}`;
}

function formatRelativeTime(ts?: number | null): string {
  if (!ts) return 'Never';
  const diff = Date.now() - ts * 1000;
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'Just now';
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

function formatSchedule(type?: string, value?: string): string {
  if (!type || type === 'manual') return 'Manual';
  if (type === 'cron' && value) {
    // Try to display human-readable for common cron patterns
    const parts = value.trim().split(/\s+/);
    if (parts.length === 5) {
      const [min, hour, , , dow] = parts;
      const hourNum = parseInt(hour, 10);
      const formatHour = (h: number) => {
        if (h === 0) return '12:00 AM';
        if (h < 12) return `${h}:00 AM`;
        if (h === 12) return '12:00 PM';
        return `${h - 12}:00 PM`;
      };
      // Daily pattern: 0 H * * *
      if (min === '0' && !isNaN(hourNum) && parts[2] === '*' && parts[3] === '*' && dow === '*') {
        return `Daily at ${formatHour(hourNum)}`;
      }
      // Weekly pattern: 0 H * * days
      if (min === '0' && !isNaN(hourNum) && parts[2] === '*' && parts[3] === '*' && dow !== '*') {
        const DAY_NAMES: Record<string, string> = { '1': 'Mon', '2': 'Tue', '3': 'Wed', '4': 'Thu', '5': 'Fri', '6': 'Sat', '7': 'Sun' };
        const dayList = dow.split(',').map(d => DAY_NAMES[d] || d).join(', ');
        return `Weekly on ${dayList} at ${formatHour(hourNum)}`;
      }
    }
    return `Cron: ${value}`;
  }
  if (type === 'cron') return 'Cron';
  if (type === 'interval' && value) {
    const total = parseInt(value);
    if (!isNaN(total) && total > 0) {
      const h = Math.floor(total / 3600);
      const m = Math.floor((total % 3600) / 60);
      const s = total % 60;
      const parts: string[] = [];
      if (h > 0) parts.push(`${h}h`);
      if (m > 0) parts.push(`${m}m`);
      if (s > 0) parts.push(`${s}s`);
      return `Every ${parts.join(' ') || '0s'}`;
    }
    return `Every ${value}`;
  }
  return type || 'Manual';
}

function formatAgentSchedule(agent: ManagedAgent): string {
  const { type, value } = getAgentSchedule(agent);
  return formatSchedule(type, value);
}

// ---------------------------------------------------------------------------
// Launch Wizard
// ---------------------------------------------------------------------------

const CATEGORY_MAP: Record<string, string> = {
  communication: 'Communication',
  channel: 'Communication',
  search: 'Search & Browse',
  browser: 'Search & Browse',
  code: 'Code & Dev',
  system: 'Code & Dev',
  filesystem: 'Files & Data',
  memory: 'Memory & Knowledge',
  knowledge_graph: 'Memory & Knowledge',
  reasoning: 'Reasoning & AI',
  math: 'Reasoning & AI',
  inference: 'Reasoning & AI',
  agents: 'Reasoning & AI',
  media: 'Media',
};

const TOOL_NAME_FALLBACK: Record<string, string> = {
  file_read: 'Files & Data',
  file_write: 'Files & Data',
  pdf_extract: 'Files & Data',
  db_query: 'Files & Data',
  http_request: 'Files & Data',
  apply_patch: 'Code & Dev',
  git_status: 'Code & Dev',
  git_diff: 'Code & Dev',
  git_log: 'Code & Dev',
  git_commit: 'Code & Dev',
  channel_send: 'Communication',
  channel_list: 'Communication',
  channel_status: 'Communication',
};

const CATEGORY_ORDER = [
  'Communication', 'Search & Browse', 'Code & Dev', 'Files & Data',
  'Memory & Knowledge', 'Reasoning & AI', 'Media',
];

const POPULAR_TOOLS = new Set([
  'slack', 'email', 'telegram', 'whatsapp',
  'web_search', 'browser',
  'code_interpreter', 'shell_exec', 'git_status', 'git_diff',
  'file_read', 'file_write', 'pdf_extract',
  'retrieval', 'memory_store',
  'think', 'llm', 'calculator',
  'image_generate',
]);

const BROWSER_SUB_TOOLS = [
  'browser_navigate', 'browser_click', 'browser_type',
  'browser_screenshot', 'browser_extract', 'browser_axtree',
];

function parseIntervalParts(val: string): { hours: number; minutes: number; seconds: number } {
  const total = parseInt(val) || 0;
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const seconds = total % 60;
  return { hours, minutes, seconds };
}

function serializeInterval(hours: number, minutes: number, seconds: number): string {
  return String(hours * 3600 + minutes * 60 + seconds);
}

interface WizardState {
  step: 1 | 2;
  templateId: string;
  templateData: AgentTemplate | null;
  name: string;
  instruction: string;
  model: string;
  scheduleType: string;
  scheduleValue: string;
  selectedTools: string[];
  budget: string;
  routerPolicy: string;
  memoryExtraction: string;
  observationCompression: string;
  retrievalStrategy: string;
  taskDecomposition: string;
  maxTurns: number;
  temperature: number;
}


const TEMPLATE_INSTRUCTIONS: Record<string, string> = {
  'daily-briefing': 'Every morning, give me a fun quote of the day, summarize my top important emails, list any meetings today from my calendar, and tell me the weather for [my city].',
  'daily_briefing': 'Every morning, give me a fun quote of the day, summarize my top important emails, list any meetings today from my calendar, and tell me the weather for [my city].',
  'research-monitor': 'Search for the latest news and papers on [your topic]. Summarize the top 3 most relevant findings and explain why they matter.',
  'research_monitor': 'Search for the latest news and papers on [your topic]. Summarize the top 3 most relevant findings and explain why they matter.',
  'code-reviewer': 'Review the latest commits in [repo]. Check for bugs, security issues, and style violations. Summarize findings with file paths and line numbers.',
  'code_reviewer': 'Review the latest commits in [repo]. Check for bugs, security issues, and style violations. Summarize findings with file paths and line numbers.',
  'meeting-prep': 'Before my next meeting, pull context from my emails, messages, and past meetings with the attendees. Summarize key topics and suggest talking points.',
  'meeting_prep': 'Before my next meeting, pull context from my emails, messages, and past meetings with the attendees. Summarize key topics and suggest talking points.',
  'personal_deep_research': 'Search across all my personal data — messages, emails, meetings, documents, and notes — to answer [my question]. Cite your sources.',
  'inbox_triager': 'Check my recent emails and messages. Categorize them by priority (urgent, important, FYI, spam). Summarize the top items I should act on.',
};

function Tooltip({ text }: { text: string }) {
  return <span className="inline-block ml-1 cursor-help" style={{ color: 'var(--color-text-tertiary)', fontSize: 10 }} title={text}>(?)</span>;
}

// ---------------------------------------------------------------------------
// ToolsPicker — dev-inventory style tool selector used by the launch wizard
// ---------------------------------------------------------------------------

const TOOL_CATEGORY_ORDER = [
  'filesystem',
  'system',
  'code',
  'vcs',
  'storage',
  'memory',
  'knowledge',
  'knowledge_graph',
  'search',
  'network',
  'browser',
  'database',
  'data',
  'math',
  'reasoning',
  'inference',
  'media',
  'audio',
  'skill',
  'channel',
  'communication',
  'other',
];

const TOOL_CATEGORY_LABELS: Record<string, string> = {
  filesystem: 'filesystem',
  system: 'shell & exec',
  code: 'code & repl',
  vcs: 'git',
  storage: 'memory · storage',
  memory: 'memory',
  knowledge: 'knowledge',
  knowledge_graph: 'knowledge graph',
  search: 'search',
  network: 'network',
  browser: 'browser',
  database: 'database',
  data: 'data',
  math: 'math',
  reasoning: 'reasoning',
  inference: 'inference',
  media: 'media',
  audio: 'audio',
  skill: 'skills',
  channel: 'channel primitives',
  communication: 'channels',
  other: 'other',
};

function ToolsPicker({
  tools,
  selected,
  onChange,
}: {
  tools: ToolInfo[];
  selected: string[];
  onChange: (next: string[]) => void;
}) {
  const [hovered, setHovered] = useState<ToolInfo | null>(null);
  const [pulseKey, setPulseKey] = useState(0);

  // Channels (source === 'channel') live in ChannelRegistry and aren't
  // directly callable by the LLM — the agent talks to them through the
  // `channel_send` tool. Showing them in the tools picker is misleading,
  // so filter them out; channel bindings are configured separately.
  const tollableTools = tools.filter((t) => t.source !== 'channel');

  // Group by category, respecting the preferred order then alphabetical.
  const grouped = (() => {
    const buckets: Record<string, ToolInfo[]> = {};
    for (const t of tollableTools) {
      const cat = TOOL_CATEGORY_ORDER.includes(t.category) ? t.category : 'other';
      (buckets[cat] ||= []).push(t);
    }
    for (const cat of Object.keys(buckets)) {
      buckets[cat].sort((a, b) => a.name.localeCompare(b.name));
    }
    return TOOL_CATEGORY_ORDER
      .filter((cat) => buckets[cat]?.length)
      .map((cat) => ({ category: cat, items: buckets[cat] }));
  })();

  const configurable = tollableTools.filter((t) => t.configured).map((t) => t.name);
  const allSelected =
    configurable.length > 0 && configurable.every((n) => selected.includes(n));

  const toggle = (name: string) => {
    const next = selected.includes(name)
      ? selected.filter((t) => t !== name)
      : [...selected, name];
    onChange(next);
    setPulseKey((k) => k + 1);
  };

  const hint = hovered
    ? hovered.configured
      ? hovered.description || hovered.name
      : `Needs ${hovered.credential_keys.join(', ') || 'credentials'}`
    : 'hover a tool for details';

  return (
    <div>
      <div className="flex items-baseline justify-between mb-1">
        <label
          className="block text-[13px] font-medium"
          style={{ color: 'var(--color-text-secondary)' }}
        >
          Tools
        </label>
        <div className="flex items-center gap-2">
          <span
            key={pulseKey}
            className="tools-count"
            style={{
              fontFamily:
                'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
              fontSize: 10.5,
              color: 'var(--color-text-tertiary)',
            }}
          >
            <span style={{ color: 'var(--color-accent)' }}>
              {selected.length}
            </span>
            <span style={{ opacity: 0.5 }}> / {tollableTools.length}</span>
          </span>
          <span style={{ color: 'var(--color-text-tertiary)', opacity: 0.3 }}>·</span>
          <button
            type="button"
            onClick={() => onChange(allSelected ? [] : configurable)}
            disabled={tools.length === 0}
            className="transition-colors"
            style={{
              fontFamily:
                'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
              fontSize: 10,
              color: 'var(--color-text-tertiary)',
              background: 'none',
              border: 'none',
              padding: 0,
              cursor: tools.length === 0 ? 'default' : 'pointer',
              textDecoration: 'underline',
              textUnderlineOffset: 2,
            }}
            onMouseEnter={(e) =>
              (e.currentTarget.style.color = 'var(--color-text)')
            }
            onMouseLeave={(e) =>
              (e.currentTarget.style.color = 'var(--color-text-tertiary)')
            }
          >
            {allSelected ? 'none' : 'all'}
          </button>
        </div>
      </div>
      <p
        className="text-[10.5px] mb-2"
        style={{ color: 'var(--color-text-tertiary)' }}
      >
        What the agent is allowed to call. An empty selection makes a
        chat-only agent.
      </p>
      {tools.length === 0 ? (
        <div
          className="px-3 py-2 rounded-lg text-xs"
          style={{
            background: 'var(--color-bg-secondary)',
            border: '1px solid var(--color-border)',
            color: 'var(--color-text-tertiary)',
          }}
        >
          Loading available tools…
        </div>
      ) : (
        <div
          className="rounded-lg overflow-hidden"
          style={{
            background: 'var(--color-bg-secondary)',
            border: '1px solid var(--color-border)',
          }}
          onMouseLeave={() => setHovered(null)}
        >
          <div
            className="px-2.5 py-2 overflow-y-auto"
            style={{ maxHeight: 200 }}
          >
            {grouped.map(({ category, items }, idx) => (
              <div key={category} style={{ marginTop: idx === 0 ? 0 : 10 }}>
                <div
                  className="flex items-center gap-1.5 mb-1.5"
                  style={{
                    fontFamily:
                      'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
                    fontSize: 9.5,
                    color: 'var(--color-text-tertiary)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.1em',
                  }}
                >
                  <span style={{ opacity: 0.5 }}>─</span>
                  <span>{TOOL_CATEGORY_LABELS[category] || category}</span>
                  <span
                    className="flex-1"
                    style={{
                      borderBottom: '1px dashed var(--color-border)',
                      marginBottom: 3,
                      opacity: 0.5,
                    }}
                  />
                </div>
                <div className="flex flex-wrap gap-1">
                  {items.map((tool) => {
                    const isSelected = selected.includes(tool.name);
                    const disabled = !tool.configured;
                    return (
                      <button
                        key={tool.name}
                        type="button"
                        disabled={disabled}
                        onClick={() => toggle(tool.name)}
                        onMouseEnter={() => setHovered(tool)}
                        onFocus={() => setHovered(tool)}
                        className="tool-chip"
                        style={{
                          fontFamily:
                            'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
                          fontSize: 11,
                          lineHeight: 1.2,
                          padding: '3px 7px 3px 5px',
                          borderRadius: 4,
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: 5,
                          background: isSelected
                            ? 'color-mix(in srgb, var(--color-accent) 14%, transparent)'
                            : 'var(--color-bg)',
                          color: disabled
                            ? 'var(--color-text-tertiary)'
                            : isSelected
                              ? 'var(--color-accent)'
                              : 'var(--color-text-secondary)',
                          border: disabled
                            ? '1px dashed var(--color-border)'
                            : `1px solid ${isSelected ? 'var(--color-accent)' : 'var(--color-border)'}`,
                          boxShadow: isSelected
                            ? 'inset 0 0 0 1px color-mix(in srgb, var(--color-accent) 30%, transparent)'
                            : 'none',
                          cursor: disabled ? 'not-allowed' : 'pointer',
                          opacity: disabled ? 0.55 : 1,
                          transition:
                            'background 120ms, color 120ms, border-color 120ms, transform 80ms',
                        }}
                        onMouseDown={(e) =>
                          !disabled && (e.currentTarget.style.transform = 'scale(0.97)')
                        }
                        onMouseUp={(e) =>
                          (e.currentTarget.style.transform = 'scale(1)')
                        }
                      >
                        <span
                          style={{
                            opacity: isSelected ? 1 : 0.5,
                            color: disabled
                              ? 'var(--color-text-tertiary)'
                              : isSelected
                                ? 'var(--color-accent)'
                                : 'var(--color-text-tertiary)',
                            fontSize: 10.5,
                          }}
                        >
                          {disabled ? '⨯' : isSelected ? '▣' : '□'}
                        </span>
                        <span>{tool.name}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
          {/* Live description strip */}
          <div
            className="flex items-start gap-2 px-2.5 py-1.5"
            style={{
              borderTop: '1px solid var(--color-border)',
              background: 'var(--color-bg)',
              fontFamily:
                'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
              fontSize: 10.5,
              color: 'var(--color-text-tertiary)',
              minHeight: 26,
            }}
          >
            <span
              style={{
                color: hovered
                  ? hovered.configured
                    ? 'var(--color-accent)'
                    : '#f59e0b'
                  : 'var(--color-text-tertiary)',
                opacity: hovered ? 1 : 0.5,
              }}
            >
              {hovered ? (hovered.configured ? '▸' : '!') : '·'}
            </span>
            {hovered && (
              <span
                style={{
                  color: 'var(--color-text)',
                  fontWeight: 500,
                }}
              >
                {hovered.name}
              </span>
            )}
            <span
              className="min-w-0 whitespace-normal break-words"
              style={{
                flex: 1,
                color: 'var(--color-text-tertiary)',
                lineHeight: 1.4,
              }}
            >
              {hovered ? `— ${hint}` : hint}
            </span>
          </div>
        </div>
      )}
      <style>{`
        @keyframes tools-count-pulse {
          0% { transform: scale(1); }
          40% { transform: scale(1.18); }
          100% { transform: scale(1); }
        }
        .tools-count {
          display: inline-block;
          animation: tools-count-pulse 220ms ease-out;
        }
      `}</style>
    </div>
  );
}

function LaunchWizard({
  templates,
  onClose,
  onLaunched,
}: {
  templates: AgentTemplate[];
  onClose: () => void;
  onLaunched: () => void;
}) {
  const UNIVERSAL_DEFAULTS = {
    memoryExtraction: 'structured_json',
    observationCompression: 'summarize',
    retrievalStrategy: 'sqlite',
    taskDecomposition: 'hierarchical',
    maxTurns: 25,
    temperature: 0.3,
  };

  const [wizard, setWizard] = useState<WizardState>({
    step: 1,
    templateId: '',
    templateData: null,
    name: '',
    instruction: '',
    model: '',
    scheduleType: 'manual',
    scheduleValue: '',
    selectedTools: [],
    budget: '',
    routerPolicy: '',
    ...UNIVERSAL_DEFAULTS,
  });
  const [launching, setLaunching] = useState(false);
  const [recommendedModel, setRecommendedModel] = useState('');
  const [availableTools, setAvailableTools] = useState<ToolInfo[]>([]);
  const models = useAppStore((s) => s.models);

  useEffect(() => {
    fetchRecommendedModel().then((r) => {
      setRecommendedModel(r.model);
      if (!wizard.model) {
        setWizard((w) => ({ ...w, model: r.model }));
      }
    }).catch(() => {});
    fetchAvailableTools().then((tools) => {
      setAvailableTools(tools);
    }).catch(() => {});
  }, []);

  function selectTemplate(tpl: AgentTemplate | null) {
    if (tpl) {
      setWizard((w) => ({
        ...w,
        step: 2,
        templateId: tpl.id,
        templateData: tpl,
        name: '',
        instruction: (tpl as any).instruction || TEMPLATE_INSTRUCTIONS[tpl.id] || '',
        model: recommendedModel || w.model,
        scheduleType: (tpl as any).schedule_type || 'manual',
        scheduleValue: (tpl as any).schedule_value || '',
        selectedTools: (tpl as any).tools || [],
        memoryExtraction: (tpl as any).memory_extraction || UNIVERSAL_DEFAULTS.memoryExtraction,
        observationCompression: (tpl as any).observation_compression || UNIVERSAL_DEFAULTS.observationCompression,
        retrievalStrategy: (tpl as any).retrieval_strategy || UNIVERSAL_DEFAULTS.retrievalStrategy,
        taskDecomposition: (tpl as any).task_decomposition || UNIVERSAL_DEFAULTS.taskDecomposition,
        maxTurns: (tpl as any).max_turns || UNIVERSAL_DEFAULTS.maxTurns,
        temperature: (tpl as any).temperature ?? UNIVERSAL_DEFAULTS.temperature,
      }));
    } else {
      setWizard((w) => ({
        ...w,
        step: 2,
        templateId: '',
        templateData: null,
        name: '',
        instruction: '',
        model: recommendedModel || w.model,
        scheduleType: 'manual',
        scheduleValue: '',
        selectedTools: [],
        ...UNIVERSAL_DEFAULTS,
      }));
    }
  }

  async function handleLaunch() {
    if (!wizard.name.trim()) { toast.error('Name is required'); return; }
    setLaunching(true);
    try {
      const { type: apiScheduleType, value: apiScheduleValue } = normalizeAgentSchedule(
        wizard.scheduleType,
        wizard.scheduleValue,
      );

      const config: Record<string, unknown> = {
        schedule_type: apiScheduleType,
        schedule_value: apiScheduleValue || undefined,
        tools: wizard.selectedTools,
        learning_enabled: !!wizard.routerPolicy,
        memory_extraction: wizard.memoryExtraction,
        observation_compression: wizard.observationCompression,
        retrieval_strategy: wizard.retrievalStrategy,
        task_decomposition: wizard.taskDecomposition,
        max_turns: wizard.maxTurns,
        temperature: wizard.temperature,
      };
      if (wizard.budget) config.budget = parseFloat(wizard.budget);
      config.instruction = buildAgentExecutionInstruction(wizard.instruction);
      if (wizard.model) config.model = wizard.model;
      if (wizard.routerPolicy) config.router_policy = wizard.routerPolicy;

      await createManagedAgent({
        name: wizard.name.trim(),
        template_id: wizard.templateId || undefined,
        config,
      });
      toast.success(`Agent "${wizard.name}" created`);
      onLaunched();
    } catch (err: any) {
      toast.error(err.message || 'Failed to create agent');
    } finally {
      setLaunching(false);
    }
  }

  const formatScheduleLabel = (type: string, value: string) => {
    if (type === 'manual') return 'Manual (run on demand)';
    if (type === 'cron') return `Cron: ${value}`;
    if (type === 'interval') {
      const secs = parseInt(value, 10);
      if (secs >= 3600) return `Every ${secs / 3600}h`;
      if (secs >= 60) return `Every ${secs / 60}m`;
      return `Every ${secs}s`;
    }
    return type;
  };

  // ── Step 1: Template Selection ──
  if (wizard.step === 1) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.6)' }}>
        <div className="rounded-xl p-6 w-full max-w-lg" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)' }}>
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-semibold" style={{ color: 'var(--color-text)' }}>New Agent — Choose Template</h2>
            <button onClick={onClose} className="p-1 rounded hover:bg-opacity-10" style={{ color: 'var(--color-text-tertiary)' }}><X size={18} /></button>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {templates.map((tpl) => (
              <button
                key={tpl.id}
                onClick={() => selectTemplate(tpl)}
                className="text-left p-4 rounded-lg transition-all items-start"
                style={{ border: '1px solid var(--color-border)', background: 'var(--color-bg-secondary)' }}
                onMouseEnter={(e) => { e.currentTarget.style.borderColor = 'var(--color-accent)'; e.currentTarget.style.background = 'color-mix(in srgb, var(--color-accent-purple) 6%, transparent)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.borderColor = 'var(--color-border)'; e.currentTarget.style.background = 'var(--color-bg-secondary)'; }}
              >
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-lg">{(tpl as any).icon || '🤖'}</span>
                  <span className="font-semibold text-sm" style={{ color: 'var(--color-text)' }}>{tpl.name}</span>
                </div>
                <div className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)', textAlign: 'left' }}>{tpl.description}</div>
                {(tpl as any).tools && (
                  <div className="flex flex-wrap gap-1 mt-2">
                    {((tpl as any).tools as string[]).slice(0, 4).map((t: string) => (
                      <span key={t} className="text-xs px-1.5 py-0.5 rounded" style={{ background: 'color-mix(in srgb, var(--color-accent-purple) 12%, transparent)', color: 'var(--color-accent-purple)' }}>{t}</span>
                    ))}
                    {((tpl as any).tools as string[]).length > 4 && (
                      <span className="text-xs px-1.5 py-0.5 rounded" style={{ color: 'var(--color-text-tertiary)' }}>+{((tpl as any).tools as string[]).length - 4}</span>
                    )}
                  </div>
                )}
              </button>
            ))}
            <button
              onClick={() => selectTemplate(null)}
              className="text-left p-4 rounded-lg transition-all items-start"
              style={{ border: '1px solid var(--color-border)', background: 'var(--color-bg-secondary)' }}
              onMouseEnter={(e) => { e.currentTarget.style.borderColor = 'var(--color-accent)'; e.currentTarget.style.background = 'color-mix(in srgb, var(--color-accent-purple) 6%, transparent)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.borderColor = 'var(--color-border)'; e.currentTarget.style.background = 'var(--color-bg-secondary)'; }}
            >
              <div className="flex items-center gap-2 mb-1">
                <span className="text-lg">⚙️</span>
                <span className="font-semibold text-sm" style={{ color: 'var(--color-text)' }}>Custom Agent</span>
              </div>
              <div className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)', textAlign: 'left' }}>Start from scratch. Pick your own tools, schedule, and behavior.</div>
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ── Step 2: Configuration ──
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.6)' }}>
      <div className="rounded-xl p-6 w-full max-w-lg max-h-[85vh] overflow-y-auto" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)' }}>
        <div className="flex justify-between items-center mb-4">
          <div className="flex items-center gap-2">
            <button onClick={() => setWizard((w) => ({ ...w, step: 1 }))} className="p-1 rounded" style={{ color: 'var(--color-text-tertiary)' }}><ChevronLeft size={18} /></button>
            <h2 className="text-lg font-semibold" style={{ color: 'var(--color-text)' }}>
              {wizard.templateData ? `New ${wizard.templateData.name}` : 'New Custom Agent'}
            </h2>
          </div>
          <button onClick={onClose} className="p-1 rounded" style={{ color: 'var(--color-text-tertiary)' }}><X size={18} /></button>
        </div>

        <div className="space-y-4">
          {/* Name */}
          <div>
            <label className="block text-sm font-medium mb-1" style={{ color: 'var(--color-text-secondary)' }}>Agent Name</label>
            <input
              value={wizard.name}
              onChange={(e) => setWizard((w) => ({ ...w, name: e.target.value }))}
              placeholder="e.g. AI Research Tracker"
              className="w-full px-3 py-2 rounded-lg text-sm bg-transparent"
              style={{ border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
            />
          </div>

          {/* Instruction */}
          <div>
            <label className="block text-sm font-medium mb-1" style={{ color: 'var(--color-text-secondary)' }}>What should this agent do?</label>
            <textarea
              value={wizard.instruction}
              onChange={(e) => setWizard((w) => ({ ...w, instruction: e.target.value }))}
              placeholder="e.g. Monitor the latest research papers on reasoning and chain-of-thought in LLMs"
              rows={3}
              className="w-full px-3 py-2 rounded-lg text-sm bg-transparent resize-none"
              style={{ border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
            />
            {wizard.instruction.includes('[') && (
              <p className="text-[10px] mt-1" style={{ color: 'var(--color-warning)' }}>
                Replace the [bracketed text] with your own values
              </p>
            )}
          </div>

          {/* Tools picker */}
          <ToolsPicker
            tools={availableTools}
            selected={wizard.selectedTools}
            onChange={(next) =>
              setWizard((w) => ({ ...w, selectedTools: next }))
            }
          />

          {/* Model + Schedule row */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium mb-1" style={{ color: 'var(--color-text-secondary)' }}>Intelligence</label>
              <select
                value={wizard.model}
                onChange={(e) => setWizard((w) => ({ ...w, model: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg text-sm"
                style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.id}{m.id === recommendedModel ? ' (recommended)' : ''}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1" style={{ color: 'var(--color-text-secondary)' }}>Schedule</label>
              <select
                value={wizard.scheduleType}
                onChange={(e) => setWizard((w) => ({ ...w, scheduleType: e.target.value, scheduleValue: e.target.value === 'manual' ? '' : w.scheduleValue }))}
                className="w-full px-3 py-2 rounded-lg text-sm"
                style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
              >
                <option value="manual">Manual (run on demand)</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="hourly">Every N hours</option>
                <option value="cron">Custom (cron expression)</option>
              </select>
              {wizard.scheduleType === 'daily' && (
                <select
                  value={(() => { const m = wizard.scheduleValue.match(/^0\s+(\d+)\s/); return m ? m[1] : '9'; })()}
                  onChange={(e) => setWizard((w) => ({ ...w, scheduleValue: `0 ${e.target.value} * * *` }))}
                  className="w-full px-3 py-1.5 rounded-lg text-xs mt-1.5"
                  style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
                >
                  {Array.from({ length: 24 }, (_, i) => {
                    const label = i === 0 ? '12 AM' : i < 12 ? `${i} AM` : i === 12 ? '12 PM' : `${i - 12} PM`;
                    return <option key={i} value={String(i)}>{label}</option>;
                  })}
                </select>
              )}
              {wizard.scheduleType === 'weekly' && (
                <div className="mt-1.5 space-y-1.5">
                  <div className="flex gap-1">
                    {(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'] as const).map((day, idx) => {
                      const dayNum = String(idx + 1);
                      const cronParts = wizard.scheduleValue.match(/\*\s+\*\s+(.+)$/);
                      const selectedDays = cronParts ? cronParts[1].split(',') : [];
                      const isSelected = selectedDays.includes(dayNum);
                      return (
                        <button
                          key={day}
                          type="button"
                          onClick={() => {
                            const newDays = isSelected ? selectedDays.filter(d => d !== dayNum) : [...selectedDays, dayNum].sort();
                            const hourMatch = wizard.scheduleValue.match(/^0\s+(\d+)\s/);
                            const hour = hourMatch ? hourMatch[1] : '9';
                            setWizard((w) => ({ ...w, scheduleValue: newDays.length > 0 ? `0 ${hour} * * ${newDays.join(',')}` : '' }));
                          }}
                          className="px-1.5 py-1 rounded text-xs font-medium"
                          style={{
                            background: isSelected ? 'var(--color-accent)' : 'var(--color-bg)',
                            color: isSelected ? 'var(--color-on-accent)' : 'var(--color-text-tertiary)',
                            border: `1px solid ${isSelected ? 'var(--color-accent)' : 'var(--color-border)'}`,
                          }}
                        >
                          {day}
                        </button>
                      );
                    })}
                  </div>
                  <select
                    value={(() => { const m = wizard.scheduleValue.match(/^0\s+(\d+)\s/); return m ? m[1] : '9'; })()}
                    onChange={(e) => {
                      const cronParts = wizard.scheduleValue.match(/\*\s+\*\s+(.+)$/);
                      const days = cronParts ? cronParts[1] : '1';
                      setWizard((w) => ({ ...w, scheduleValue: `0 ${e.target.value} * * ${days}` }));
                    }}
                    className="w-full px-3 py-1.5 rounded-lg text-xs"
                    style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
                  >
                    {Array.from({ length: 24 }, (_, i) => {
                      const label = i === 0 ? '12 AM' : i < 12 ? `${i} AM` : i === 12 ? '12 PM' : `${i - 12} PM`;
                      return <option key={i} value={String(i)}>{label}</option>;
                    })}
                  </select>
                </div>
              )}
              {wizard.scheduleType === 'hourly' && (
                <div className="flex items-center gap-2 mt-1.5">
                  <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>Every</span>
                  <input
                    type="number" min="1" max="24"
                    value={(() => { const secs = parseInt(wizard.scheduleValue || '0', 10); return secs > 0 ? Math.round(secs / 3600) : 1; })()}
                    onChange={(e) => {
                      const hrs = Math.min(24, Math.max(1, parseInt(e.target.value, 10) || 1));
                      setWizard((w) => ({ ...w, scheduleValue: String(hrs * 3600) }));
                    }}
                    className="w-14 px-2 py-1 rounded text-xs text-center"
                    style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
                  />
                  <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>hours</span>
                </div>
              )}
              {wizard.scheduleType === 'cron' && (
                <input
                  value={wizard.scheduleValue}
                  onChange={(e) => setWizard((w) => ({ ...w, scheduleValue: e.target.value }))}
                  placeholder="0 9 * * *"
                  className="w-full px-3 py-1.5 rounded-lg text-xs bg-transparent mt-1.5"
                  style={{ border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
                />
              )}
            </div>
          </div>

          {/* Tools tags */}
          {wizard.selectedTools.length > 0 && (
            <div>
              <label className="block text-sm font-medium mb-1" style={{ color: 'var(--color-text-secondary)' }}>
                Tools <span style={{ color: 'var(--color-text-tertiary)', fontWeight: 400 }}>(from template)</span>
              </label>
              <div className="flex flex-wrap gap-1.5">
                {wizard.selectedTools.map((t) => (
                  <span key={t} className="text-xs px-2 py-1 rounded" style={{ background: 'color-mix(in srgb, var(--color-accent-purple) 12%, transparent)', color: 'var(--color-accent-purple)' }}>{t}</span>
                ))}
              </div>
            </div>
          )}

          {/* Advanced Settings */}
          <details className="rounded-lg" style={{ border: '1px solid var(--color-border)' }}>
            <summary className="px-3 py-2 cursor-pointer text-sm font-medium" style={{ color: 'var(--color-text-tertiary)' }}>
              Advanced Settings <span className="text-xs font-normal">(optional)</span>
            </summary>
            <div className="px-3 pb-3 pt-1 space-y-3" style={{ borderTop: '1px solid var(--color-border)' }}>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Memory Extraction<Tooltip text="How the agent remembers context between runs" /></label>
                  <select value={wizard.memoryExtraction} onChange={(e) => setWizard((w) => ({ ...w, memoryExtraction: e.target.value }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
                    <option value="structured_json">Structured JSON</option>
                    <option value="causality_graph">Causality Graph</option>
                    <option value="scratchpad">Scratchpad</option>
                    <option value="none">None</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Observation Compression<Tooltip text="How the agent summarizes long tool outputs" /></label>
                  <select value={wizard.observationCompression} onChange={(e) => setWizard((w) => ({ ...w, observationCompression: e.target.value }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
                    <option value="summarize">Summarize</option>
                    <option value="truncate">Truncate</option>
                    <option value="none">None</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Retrieval Strategy<Tooltip text="How the agent searches your knowledge base" /></label>
                  <select value={wizard.retrievalStrategy} onChange={(e) => setWizard((w) => ({ ...w, retrievalStrategy: e.target.value }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
                    <option value="sqlite">BM25 (SQLite FTS5)</option>
                    <option value="hybrid">Hybrid (BM25 + Semantic)</option>
                    <option value="colbert">ColBERTv2</option>
                    <option value="none">None</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Task Decomposition<Tooltip text="How the agent breaks complex tasks into steps" /></label>
                  <select value={wizard.taskDecomposition} onChange={(e) => setWizard((w) => ({ ...w, taskDecomposition: e.target.value }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
                    <option value="hierarchical">Hierarchical</option>
                    <option value="phased">Phased</option>
                    <option value="monolithic">Monolithic</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Max Turns</label>
                  <input type="number" value={wizard.maxTurns} onChange={(e) => setWizard((w) => ({ ...w, maxTurns: parseInt(e.target.value, 10) || 25 }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }} />
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Temperature</label>
                  <input type="number" step="0.1" min="0" max="2" value={wizard.temperature}
                    onChange={(e) => setWizard((w) => ({ ...w, temperature: parseFloat(e.target.value) || 0.3 }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }} />
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Budget ($)</label>
                  <input type="number" step="0.01" value={wizard.budget} onChange={(e) => setWizard((w) => ({ ...w, budget: e.target.value }))}
                    placeholder="Unlimited"
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }} />
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>Schedule Type</label>
                  <select value={wizard.scheduleType} onChange={(e) => setWizard((w) => ({ ...w, scheduleType: e.target.value, scheduleValue: e.target.value === 'manual' ? '' : w.scheduleValue }))}
                    className="w-full px-2 py-1 rounded text-xs" style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}>
                    <option value="manual">Manual</option>
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                    <option value="hourly">Every N hours</option>
                    <option value="cron">Custom (cron)</option>
                  </select>
                </div>
              </div>
            </div>
          </details>

          {/* Launch */}
          <div className="flex gap-3 pt-2">
            <button
              onClick={handleLaunch}
              disabled={launching || !wizard.name.trim()}
              className="flex-1 py-2.5 rounded-lg text-sm font-semibold"
              style={{ background: 'var(--color-accent)', color: 'var(--color-on-accent)', opacity: launching || !wizard.name.trim() ? 0.5 : 1 }}
            >
              {launching ? 'Creating...' : 'Launch Agent'}
            </button>
            <button onClick={onClose} className="px-4 py-2.5 rounded-lg text-sm" style={{ border: '1px solid var(--color-border)', color: 'var(--color-text-secondary)' }}>
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Overflow menu
// ---------------------------------------------------------------------------

function OverflowMenu({
  agentId,
  onDelete,
}: {
  agentId: string;
  onDelete: (id: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handler(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  return (
    <div ref={ref} className="relative">
      <button
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        className="p-1 rounded cursor-pointer"
        style={{ color: 'var(--color-text-tertiary)' }}
        title="More actions"
      >
        <MoreHorizontal size={14} />
      </button>
      {open && (
        <div
          className="absolute right-0 top-6 z-20 rounded-lg py-1 min-w-[120px]"
          style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', boxShadow: '0 4px 12px rgba(0,0,0,0.15)' }}
        >
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete(agentId);
              setOpen(false);
            }}
            className="w-full text-left px-3 py-1.5 text-xs cursor-pointer flex items-center gap-2"
            style={{ color: 'var(--color-error)' }}
          >
            <Trash2 size={12} /> Delete
          </button>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Agent List Card
// ---------------------------------------------------------------------------

function AgentCard({
  agent,
  onClick,
  onPause,
  onResume,
  onRun,
  onRecover,
  onDelete,
  onChat,
  onEdit,
}: {
  agent: ManagedAgent;
  onClick: () => void;
  onPause: (id: string) => void;
  onResume: (id: string) => void;
  onRun: (id: string) => void;
  onRecover: (id: string) => void;
  onDelete: (id: string) => void;
  onChat: (id: string) => void;
  onEdit: (id: string) => void;
}) {
  const canPause = agent.status === 'running' || agent.status === 'idle';
  const canResume = agent.status === 'paused';
  const canRecover = agent.status === 'error' || agent.status === 'stalled' || agent.status === 'needs_attention';

  return (
    <div
      onClick={onClick}
      className="p-4 rounded-lg cursor-pointer transition-colors"
      style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
      onMouseEnter={(e) => (e.currentTarget.style.borderColor = 'var(--color-accent)')}
      onMouseLeave={(e) => (e.currentTarget.style.borderColor = 'var(--color-border)')}
    >
      {/* Row 1: Name + status dot */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 min-w-0">
          <Bot size={16} style={{ color: 'var(--color-accent)', flexShrink: 0 }} />
          <span className="font-medium text-sm truncate" style={{ color: 'var(--color-text)' }}>
            {agent.name}
          </span>
        </div>
        <StatusDot status={agent.status} />
      </div>

      {/* Row 2: Schedule + last run */}
      <div className="text-xs mb-2 flex items-center gap-3" style={{ color: 'var(--color-text-tertiary)' }}>
        <span>{formatAgentSchedule(agent)}</span>
        <span>·</span>
        <span>Last run: {formatRelativeTime(agent.last_run_at)}</span>
      </div>

      {/* Row 3: Stats */}
      <div className="flex items-center gap-4 mb-3 text-xs" style={{ color: 'var(--color-text-secondary)' }}>
        <span className="flex items-center gap-1">
          <Activity size={11} />
          {agent.total_runs ?? 0} runs
        </span>
        <span className="flex items-center gap-1">
          <DollarSign size={11} />
          {formatCost(agent.total_cost)}
        </span>
      </div>

      {/* Budget progress bar */}
      {(agent.config?.max_cost as number) > 0 && (
        <div className="mb-3">
          <div className="flex justify-between text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>
            <span>Budget</span>
            <span>
              {formatCost(agent.total_cost)} / ${(agent.config?.max_cost as number).toFixed(0)}
            </span>
          </div>
          <div className="w-full rounded-full h-1.5" style={{ background: 'var(--color-bg)' }}>
            <div
              className="h-1.5 rounded-full transition-all"
              style={{
                width: `${Math.min(100, ((agent.total_cost ?? 0) / (agent.config?.max_cost as number)) * 100)}%`,
                background:
                  ((agent.total_cost ?? 0) / (agent.config?.max_cost as number)) > 0.9
                    ? 'var(--color-error)'
                    : ((agent.total_cost ?? 0) / (agent.config?.max_cost as number)) > 0.75
                      ? 'var(--color-warning)'
                      : 'var(--color-success)',
              }}
            />
          </div>
        </div>
      )}

      {/* Row 4: Actions */}
      <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
        <button
          onClick={(e) => { e.stopPropagation(); onChat(agent.id); }}
          className="p-1.5 rounded cursor-pointer transition-colors"
          style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-secondary)' }}
          title="Chat with agent"
        >
          <MessageSquare size={13} />
        </button>
        <button
          onClick={(e) => { e.stopPropagation(); onEdit(agent.id); }}
          className="p-1.5 rounded cursor-pointer transition-colors"
          style={{ background: 'var(--color-bg-tertiary)', color: 'var(--color-text-secondary)' }}
          title="Edit agent"
        >
          <Pencil size={13} />
        </button>
        <button
          onClick={() => onRun(agent.id)}
          className="flex items-center gap-1 px-2 py-1 rounded text-xs cursor-pointer transition-colors"
          style={{ background: 'var(--color-accent)' + '15', color: 'var(--color-accent)' }}
          title="Run now"
        >
          <Zap size={11} /> Run Now
        </button>
        {canPause && (
          <button
            onClick={() => onPause(agent.id)}
            className="p-1 rounded cursor-pointer"
            style={{ color: 'var(--color-text-secondary)' }}
            title="Pause"
          >
            <Pause size={13} />
          </button>
        )}
        {canResume && (
          <button
            onClick={() => onResume(agent.id)}
            className="p-1 rounded cursor-pointer"
            style={{ color: 'var(--color-success)' }}
            title="Resume"
          >
            <Play size={13} />
          </button>
        )}
        {canRecover && (
          <button
            onClick={() => onRecover(agent.id)}
            className="flex items-center gap-1 px-2 py-1 rounded text-xs cursor-pointer"
            style={{ background: 'var(--color-error)20', color: 'var(--color-error)' }}
            title="Recover agent"
          >
            <AlertTriangle size={11} /> Recover
          </button>
        )}
        <div className="ml-auto">
          <OverflowMenu agentId={agent.id} onDelete={onDelete} />
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Detail view — Configuration grid with editable model
// ---------------------------------------------------------------------------

function AgentInstructionSection({ agent, onAgentUpdated }: { agent: ManagedAgent; onAgentUpdated: () => void }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const currentInstruction = (agent.config?.instruction as string) || '';

  async function save() {
    try {
      const newConfig = { ...(agent.config || {}), instruction: draft.trim() };
      await updateManagedAgent(agent.id, { config: newConfig });
      onAgentUpdated();
    } catch { /* ignore */ }
    setEditing(false);
  }

  return (
    <div
      className="p-3 rounded-lg"
      style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
    >
      <div className="flex items-center gap-2 mb-2">
        <h3 className="text-sm font-semibold" style={{ color: 'var(--color-text)' }}>Instruction</h3>
        {!editing && (
          <button
            onClick={() => { setDraft(currentInstruction); setEditing(true); }}
            className="text-xs px-2 py-0.5 rounded cursor-pointer"
            style={{ color: 'var(--color-accent)', border: '1px solid var(--color-accent)', opacity: 0.8 }}
          >
            Edit
          </button>
        )}
      </div>
      {editing ? (
        <div className="space-y-2">
          <textarea
            autoFocus
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={3}
            className="w-full px-3 py-2 rounded-lg text-sm bg-transparent resize-none"
            style={{ border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
          />
          <div className="flex gap-2">
            <button onClick={save} className="text-xs px-3 py-1 rounded font-medium cursor-pointer" style={{ background: 'var(--color-accent)', color: 'var(--color-on-accent)' }}>Save</button>
            <button onClick={() => setEditing(false)} className="text-xs px-3 py-1 rounded cursor-pointer" style={{ color: 'var(--color-text-tertiary)', border: '1px solid var(--color-border)' }}>Cancel</button>
          </div>
        </div>
      ) : (
        <p className="text-sm" style={{ color: currentInstruction ? 'var(--color-text)' : 'var(--color-text-tertiary)' }}>
          {currentInstruction || '(No instruction set — click Edit to add one)'}
        </p>
      )}
    </div>
  );
}

function AgentConfigGrid({ agent, onAgentUpdated }: { agent: ManagedAgent; onAgentUpdated: () => void }) {
  const [editingModel, setEditingModel] = useState(false);
  const [changingModel, setChangingModel] = useState(false);
  const [models, setModels] = useState<string[]>([]);
  const currentModel = (agent.config?.model as string) || '(default)';

  // Model availability status: 'available' | 'unavailable' | 'unknown'
  const [modelAvailable, setModelAvailable] = useState<'available' | 'unavailable' | 'unknown'>('unknown');
  const [ollamaModels, setOllamaModels] = useState<string[]>([]);

  useEffect(() => {
    let cancelled = false;
    async function checkModel() {
      try {
        // Ask the backend which models are installed rather than hitting
        // Ollama directly from the browser: the backend always knows where
        // Ollama lives (incl. remote) and there's no cross-origin/CORS issue,
        // which is what made the check spuriously report "Not available".
        const installed = (await fetchModels()).map((m) => m.id);
        if (cancelled) return;
        setOllamaModels(installed);
        if (currentModel === '(default)') {
          setModelAvailable(installed.length > 0 ? 'available' : 'unknown');
        } else {
          const isInstalled = installed.some(
            (n) => n === currentModel || n.startsWith(currentModel + ':') || currentModel.startsWith(n.split(':')[0])
          );
          setModelAvailable(isInstalled ? 'available' : 'unavailable');
        }
      } catch {
        if (!cancelled) setModelAvailable('unknown');
      }
    }
    checkModel();
    return () => { cancelled = true; };
  }, [currentModel]);

  async function startEditingModel() {
    try {
      const fetched = (await fetchModels()).map((m) => m.id);
      setModels(fetched);
      // Same backend list drives both the dropdown and the availability dots.
      setOllamaModels(fetched);
    } catch { /* ignore */ }
    setEditingModel(true);
  }

  function isModelInstalled(modelId: string): boolean {
    return ollamaModels.some(
      (n) => n === modelId || n.startsWith(modelId + ':') || modelId.startsWith(n.split(':')[0])
    );
  }

  async function changeModel(newModel: string) {
    setChangingModel(true);
    try {
      const newConfig = { ...(agent.config || {}), model: newModel };
      await updateManagedAgent(agent.id, { config: newConfig });
      onAgentUpdated();
      toast.success(`Model changed to ${newModel}`);
    } catch { /* ignore */ }
    setEditingModel(false);
    setChangingModel(false);
  }

  const modelStatusDot = modelAvailable === 'available'
    ? 'var(--color-success)'
    : modelAvailable === 'unavailable'
      ? 'var(--color-error)'
      : 'var(--color-text-tertiary)';

  const rows: [string, React.ReactNode][] = [
    ['Intelligence', editingModel ? (
      changingModel ? (
        <span className="text-sm" style={{ color: 'var(--color-text-tertiary)' }}>Switching model...</span>
      ) : (
        <select
          autoFocus
          defaultValue={currentModel}
          onChange={(e) => changeModel(e.target.value)}
          onBlur={() => setEditingModel(false)}
          className="text-sm rounded px-1 py-0.5"
          style={{ background: 'var(--color-bg)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
        >
          {models.map((m) => {
            const installed = isModelInstalled(m);
            return (
              <option key={m} value={m} style={!installed ? { color: 'var(--color-text-tertiary)' } : undefined}>
                {m}{!installed ? ' (not installed)' : ''}
              </option>
            );
          })}
        </select>
      )
    ) : (
      <span className="flex items-center gap-2">
        <span
          style={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            background: modelStatusDot,
            display: 'inline-block',
            flexShrink: 0,
          }}
          title={
            modelAvailable === 'available' ? 'Model running'
              : modelAvailable === 'unavailable' ? 'Model not available'
                : 'Could not check model status'
          }
        />
        <span style={{ color: 'var(--color-text)' }}>{currentModel}</span>
        {modelAvailable === 'unavailable' && (
          <span className="text-xs" style={{ color: 'var(--color-error)' }}>Not available</span>
        )}
        <button
          onClick={startEditingModel}
          className="text-xs px-2 py-0.5 rounded cursor-pointer"
          style={{
            color: modelAvailable === 'unavailable' ? 'var(--color-error)' : 'var(--color-accent)',
            border: `1px solid ${modelAvailable === 'unavailable' ? 'var(--color-error)' : 'var(--color-accent)'}`,
            opacity: 0.8,
          }}
        >
          Change
        </button>
      </span>
    )],
    ['Agent Type', <span key="at">{agent.agent_type}</span>],
    ['Schedule', <span key="sc">{formatAgentSchedule(agent)}</span>],
    ['Last Run', <span key="lr">{formatRelativeTime(agent.last_run_at)}</span>],
    ['Budget', <span key="bg">{agent.budget ? formatCost(agent.budget) : 'Unlimited'}</span>],
    ['Learning', <span key="le">{agent.learning_enabled ? 'Enabled' : 'Disabled'}</span>],
  ];

  return (
    <div className="grid grid-cols-2 gap-x-6 gap-y-1.5">
      {rows.map(([label, value]) => (
        <div key={label as string} className="flex gap-2 items-center text-sm">
          <span className="font-medium" style={{ color: 'var(--color-text-secondary)', minWidth: 110 }}>{label}</span>
          <span style={{ color: 'var(--color-text)' }}>{value}</span>
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Detail view — Interact tab
// ---------------------------------------------------------------------------

/** One entry in the live activity feed assembled from agent events. */
type LiveItem =
  | { kind: 'note'; id: string; label: string }
  | { kind: 'tool'; id: string; tool: ToolCallInfo };

/** Convert a persisted trace step into a ToolCallInfo for ToolCallCard. */
function stepToToolCall(
  step: AgentTraceDetail['steps'][number],
  idx: number,
): ToolCallInfo {
  const input = (step.input ?? {}) as { tool?: string; args?: unknown };
  const out = step.output as unknown;
  const result =
    typeof out === 'string'
      ? out
      : out && typeof out === 'object' && 'result' in out
        ? String((out as { result: unknown }).result ?? '')
        : out != null
          ? JSON.stringify(out)
          : '';
  const args = input.args;
  return {
    id: `step-${idx}`,
    tool: input.tool || step.step_type || 'step',
    arguments:
      typeof args === 'string' ? args : args != null ? JSON.stringify(args) : '',
    status: 'success',
    result,
    latency: step.duration ? step.duration * 1000 : undefined,
  };
}

// ---------------------------------------------------------------------------
// Interact tab — trace viewer (top) + follow-up chat (bottom).
//
// The chat input doesn't open a side-channel chat; it triggers a real ad-hoc
// agent run (execute_tick) with the user's question as input. The trace area
// shows that run live (tick + tool calls over the events WebSocket) and, when
// idle, the last run's trace steps plus the agent's resulting findings — so
// users can interrogate the agent about its work ("tell me more about X").
// ---------------------------------------------------------------------------
function InteractTab({ agentId, agentStatus, onRunStateChange }: { agentId: string; agentStatus: string; onRunStateChange?: () => void }) {
  const [agent, setAgent] = useState<ManagedAgent | null>(null);
  const [activity, setActivity] = useState('');
  const [running, setRunning] = useState(agentStatus === 'running');
  const [liveItems, setLiveItems] = useState<LiveItem[]>([]);
  const [lastTrace, setLastTrace] = useState<AgentTraceDetail | null>(null);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [question, setQuestion] = useState(''); // question driving the current/last run
  const [elapsedMs, setElapsedMs] = useState(0);

  const startRef = useRef(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const runningRef = useRef(running);
  runningRef.current = running;
  const bottomRef = useRef<HTMLDivElement>(null);

  const clearTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  // Load idle snapshot: agent record (status + findings) and the latest trace.
  const loadIdle = useCallback(async () => {
    try {
      const a = await fetchManagedAgent(agentId);
      setAgent(a);
      setActivity(a.current_activity || '');
      try {
        const traces = await fetchAgentTraces(agentId, 1);
        if (traces.length > 0) {
          const detail = await fetchAgentTrace(agentId, traces[0].id);
          setLastTrace(detail);
        }
      } catch {
        /* trace store may be empty */
      }
    } catch {
      /* ignore */
    }
  }, [agentId]);

  useEffect(() => {
    loadIdle();
  }, [loadIdle]);

  // Tick the elapsed timer while running.
  useEffect(() => {
    if (!running) {
      clearTimer();
      return;
    }
    if (!startRef.current) startRef.current = Date.now();
    timerRef.current = setInterval(
      () => setElapsedMs(Date.now() - startRef.current),
      100,
    );
    return clearTimer;
  }, [running, clearTimer]);

  const finishRun = useCallback(() => {
    setRunning(false);
    startRef.current = 0;
    clearTimer();
    // Give the backend a beat to persist summary_memory + trace, then refresh
    // both this tab and the parent (so the detail/list status badge flips back
    // from "running" to "idle" without waiting for the slow background poll).
    setTimeout(() => {
      loadIdle();
      onRunStateChange?.();
    }, 500);
  }, [clearTimer, loadIdle, onRunStateChange]);

  // Live trace: assemble events from the agent events WebSocket.
  const onEvent = useCallback(
    (ev: AgentEvent) => {
      const data = ev.data || {};
      switch (ev.type) {
        case 'agent_tick_start': {
          startRef.current = Date.now();
          setElapsedMs(0);
          setRunning(true);
          setErrorMsg('');
          setLiveItems([{ kind: 'note', id: `start-${ev.timestamp}`, label: 'Run started' }]);
          break;
        }
        case 'tool_call_start': {
          const id = `tc-${ev.timestamp}-${Math.random().toString(36).slice(2, 6)}`;
          const args = data.arguments;
          const tc: ToolCallInfo = {
            id,
            tool: String(data.tool || 'tool'),
            arguments:
              typeof args === 'string' ? args : args != null ? JSON.stringify(args) : '',
            status: 'running',
          };
          setLiveItems((prev) => [...prev, { kind: 'tool', id, tool: tc }]);
          break;
        }
        case 'tool_call_end': {
          setLiveItems((prev) => {
            const next = [...prev];
            for (let i = next.length - 1; i >= 0; i--) {
              const it = next[i];
              if (
                it.kind === 'tool' &&
                it.tool.tool === String(data.tool) &&
                it.tool.status === 'running'
              ) {
                next[i] = {
                  ...it,
                  tool: {
                    ...it.tool,
                    status: data.success === false ? 'error' : 'success',
                    result:
                      typeof data.result === 'string' ? data.result : it.tool.result,
                    latency:
                      typeof data.latency === 'number'
                        ? data.latency * 1000
                        : it.tool.latency,
                  },
                };
                break;
              }
            }
            return next;
          });
          break;
        }
        case 'agent_tick_end':
        case 'agent_tick_error': {
          if (ev.type === 'agent_tick_error') {
            setErrorMsg(String(data.error || 'The run failed.'));
          }
          finishRun();
          break;
        }
      }
    },
    [finishRun],
  );

  useAgentEvents(agentId, onEvent, [
    'agent_tick_start',
    'tool_call_start',
    'tool_call_end',
    'agent_tick_end',
    'agent_tick_error',
  ]);

  // Fallback poll — WS is primary, but this catches missed tick_end events and
  // runs started elsewhere (e.g. the scheduler or the Overview "Run" button).
  useEffect(() => {
    const iv = setInterval(async () => {
      try {
        const a = await fetchManagedAgent(agentId);
        setActivity(a.current_activity || '');
        if (a.status === 'running' && !runningRef.current) {
          setRunning(true);
        } else if (a.status !== 'running' && runningRef.current) {
          finishRun();
        }
      } catch {
        /* ignore */
      }
    }, 3000);
    return () => clearInterval(iv);
  }, [agentId, finishRun]);

  // Keep pinned to the newest live item.
  useEffect(() => {
    if (running) bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [liveItems, running]);

  async function handleAsk() {
    const q = input.trim();
    if (!q || running || sending) return;
    setInput('');
    setQuestion(q);
    setErrorMsg('');
    setSending(true);
    setLiveItems([{ kind: 'note', id: 'queued', label: 'Starting run…' }]);
    startRef.current = Date.now();
    setElapsedMs(0);
    try {
      // immediate, non-streamed → triggers a real agent run that consumes the
      // question as input. tick_start over the WS confirms; poll is the backstop.
      await askAgent(agentId, q);
      setRunning(true);
      onRunStateChange?.(); // flip the parent status badge to "running" now
    } catch {
      setErrorMsg('Could not start the agent run.');
      setLiveItems([]);
    } finally {
      setSending(false);
    }
  }

  const isBusy = running || sending;
  const findings = agent?.summary_memory?.trim() || '';
  const traceSteps = lastTrace?.steps ?? [];

  return (
    <div className="flex flex-col" style={{ minHeight: 360 }}>
      {/* ── Trace area header ──────────────────────────────── */}
      <div className="flex items-center justify-between mb-2">
        <div
          className="flex items-center gap-2 text-sm font-medium"
          style={{ color: 'var(--color-text)' }}
        >
          <Activity size={14} style={{ color: 'var(--color-accent)' }} />
          Activity trace
        </div>
        <div
          className="flex items-center gap-2 text-xs"
          style={{ color: 'var(--color-text-tertiary)' }}
        >
          {isBusy ? (
            <>
              <span
                className="inline-block w-2 h-2 rounded-full animate-pulse"
                style={{ background: 'var(--color-accent)' }}
              />
              Running{elapsedMs > 0 ? ` · ${(elapsedMs / 1000).toFixed(1)}s` : ''}
            </>
          ) : (
            <>
              {agent?.last_run_at
                ? `Last run ${new Date(agent.last_run_at * 1000).toLocaleString()}`
                : 'Idle'}
              {lastTrace && ` · ${lastTrace.outcome}`}
            </>
          )}
        </div>
      </div>

      {/* ── Trace area body ────────────────────────────────── */}
      <div
        className="flex-1 overflow-y-auto rounded-lg p-3 space-y-3"
        style={{
          background: 'var(--color-bg-secondary)',
          border: '1px solid var(--color-border)',
          maxHeight: 'calc(100vh - 360px)',
          minHeight: 200,
        }}
      >
        {question && (
          <div className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
            <span style={{ color: 'var(--color-text-secondary)' }}>Question:</span> {question}
          </div>
        )}

        {errorMsg && (
          <div
            className="text-sm px-3 py-2 rounded-lg"
            style={{
              background: 'rgba(255,80,80,0.08)',
              border: '1px solid var(--color-error)',
              color: 'var(--color-error)',
            }}
          >
            {errorMsg}
          </div>
        )}

        {isBusy ? (
          /* LIVE view — current tick */
          <>
            {liveItems.map((it) =>
              it.kind === 'tool' ? (
                <ToolCallCard key={it.id} toolCall={it.tool} />
              ) : (
                <div
                  key={it.id}
                  className="flex items-center gap-2 text-sm"
                  style={{ color: 'var(--color-text-secondary)' }}
                >
                  <span
                    className="inline-block w-2 h-2 rounded-full animate-pulse"
                    style={{ background: 'var(--color-accent)' }}
                  />
                  {it.label}
                </div>
              ),
            )}
            <div
              className="flex items-center gap-2 text-sm"
              style={{ color: 'var(--color-text-secondary)' }}
            >
              <Loader2 size={13} className="animate-spin" style={{ color: 'var(--color-accent)' }} />
              {activity || 'Agent is working…'}
            </div>
          </>
        ) : (
          /* IDLE view — last run's trace + findings */
          <>
            {traceSteps.length > 0 && (
              <div className="space-y-2">
                {traceSteps.map((s, i) => (
                  <ToolCallCard key={i} toolCall={stepToToolCall(s, i)} />
                ))}
              </div>
            )}
            {findings ? (
              <div
                className="px-3 py-2 rounded-lg text-sm"
                style={{
                  background: 'var(--color-bg)',
                  border: '1px solid var(--color-border)',
                  color: 'var(--color-text)',
                }}
              >
                <div className="text-xs mb-1" style={{ color: 'var(--color-text-tertiary)' }}>
                  Result
                </div>
                <div className="prose prose-sm prose-invert max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{findings}</ReactMarkdown>
                </div>
              </div>
            ) : (
              traceSteps.length === 0 && (
                <div
                  className="text-sm text-center py-8"
                  style={{ color: 'var(--color-text-tertiary)' }}
                >
                  No runs yet. Ask a question below to run the agent.
                </div>
              )
            )}
          </>
        )}
        <div ref={bottomRef} />
      </div>

      {/* ── Follow-up chat input ───────────────────────────── */}
      <div className="mt-3 pt-3" style={{ borderTop: '1px solid var(--color-border)' }}>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleAsk();
            }
          }}
          placeholder={isBusy ? 'Agent is running…' : "Ask a follow-up about this agent's work…"}
          disabled={isBusy}
          className="w-full px-3 py-2 rounded-lg text-sm bg-transparent outline-none resize-none"
          style={{
            border: '1px solid var(--color-border)',
            color: 'var(--color-text)',
            minHeight: 64,
            opacity: isBusy ? 0.6 : 1,
          }}
        />
        <div className="flex items-center justify-between mt-2">
          <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
            Sends your question as an ad-hoc run — results appear in the trace above.
          </span>
          <button
            onClick={handleAsk}
            disabled={isBusy || !input.trim()}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm cursor-pointer font-medium"
            style={{
              background: 'var(--color-accent)',
              color: 'var(--color-on-accent)',
              opacity: isBusy || !input.trim() ? 0.5 : 1,
            }}
          >
            {isBusy ? <Loader2 size={13} className="animate-spin" /> : <Send size={13} />}
            {isBusy ? 'Running' : 'Ask'}
          </button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Channels tab component (data sources)
// ---------------------------------------------------------------------------

function ChannelsTab({ agentId }: { agentId: string }) {
  const [connectors, setConnectors] = useState<
    Array<{ connector_id: string; display_name: string; connected: boolean; chunks: number }>
  >([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // suppress unused var – agentId reserved for future per-agent source binding
  void agentId;

  const loadConnectors = useCallback(() => {
    listConnectors()
      .then((list) =>
        setConnectors(
          list.map((c) => ({
            connector_id: c.connector_id,
            display_name: c.display_name,
            connected: c.connected,
            chunks: (c as any).chunks || 0,
          })),
        ),
      )
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadConnectors();
    // Poll every 10s to catch background OAuth completions
    const interval = setInterval(loadConnectors, 10000);
    return () => clearInterval(interval);
  }, [loadConnectors]);

  const handleConnect = async (id: string, req: ConnectRequest) => {
    setLoading(true);
    try {
      await connectSource(id, req);
      setExpandedId(null);
      // Poll for connection status (OAuth flow runs in background thread)
      for (let i = 0; i < 30; i++) {
        await new Promise((r) => setTimeout(r, 3000));
        await loadConnectors();
        // Check if this connector is now connected
        const updated = await listConnectors();
        const target = updated.find((c) => c.connector_id === id);
        if (target?.connected) break;
      }
    } catch {
      // error handling
    } finally {
      setLoading(false);
    }
  };

  const connected = connectors.filter((c) => c.connected);
  const notConnected = connectors.filter((c) => !c.connected);

  // Merge with SOURCE_CATALOG for icons/descriptions
  const getMeta = (id: string) =>
    SOURCE_CATALOG.find((s) => s.connector_id === id);

  const iconMap: Record<string, string> = {
    gmail: '\u2709\uFE0F', gmail_imap: '\u2709\uFE0F', slack: '#',
    imessage: '\uD83D\uDCAC', gdrive: '\uD83D\uDCC1', notion: '\uD83D\uDCC4',
    obsidian: '\uD83D\uDCC1', granola: '\uD83C\uDF99\uFE0F', gcalendar: '\uD83D\uDCC5',
    gcontacts: '\uD83D\uDCC7', outlook: '\u2709\uFE0F', apple_notes: '\uD83C\uDF4E',
    dropbox: '\uD83D\uDCE6', whatsapp: '\uD83D\uDCF1',
  };

  return (
    <div style={{ padding: 16 }}>
      <div style={{
        color: 'var(--color-text-secondary)',
        fontSize: 12, marginBottom: 12,
      }}>
        Data sources your agent can search across
      </div>

      {/* Connected sources grid */}
      {connected.length > 0 && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 6, marginBottom: 12,
        }}>
          {connected.map((c) => {
            const meta = SOURCE_CATALOG.find(s => s.connector_id === c.connector_id);
            const unit = meta?.unitLabel || 'items';
            const isReconnecting = expandedId === c.connector_id;
            return (
            <div
              key={c.connector_id}
              style={{
                background: 'var(--color-bg-secondary)',
                border: '1px solid color-mix(in srgb, var(--color-success) 22%, transparent)',
                borderRadius: 6,
                overflow: 'hidden',
                gridColumn: isReconnecting ? '1 / -1' : undefined,
              }}
            >
              <div style={{
                padding: '12px 14px',
                display: 'flex', alignItems: 'center', gap: 8,
              }}>
                <span style={{ fontSize: 20 }}>{iconMap[c.connector_id] || '\uD83D\uDD17'}</span>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 14, fontWeight: 600 }}>
                    {c.display_name}
                  </div>
                  <div style={{ fontSize: 12, color: c.chunks > 0 ? 'var(--color-success)' : 'var(--color-warning)' }}>
                    {c.chunks > 0
                      ? `${c.chunks.toLocaleString()} ${unit}`
                      : 'Connected — no data synced yet'}
                  </div>
                </div>
                <button
                  onClick={() => setExpandedId(isReconnecting ? null : c.connector_id)}
                  style={{
                    fontSize: 10, padding: '3px 10px',
                    background: 'transparent',
                    color: 'var(--color-text-secondary)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 4, cursor: 'pointer',
                  }}
                >
                  {isReconnecting ? 'Cancel' : 'Reconnect'}
                </button>
              </div>
              {isReconnecting && meta?.steps && (
                <div style={{
                  borderTop: '1px solid var(--color-border)',
                  padding: 12,
                }}>
                  <div style={{
                    fontSize: 12, color: 'var(--color-warning)',
                    marginBottom: 8,
                  }}>
                    Re-enter credentials to reconnect this source.
                  </div>
                  {meta.steps.map((step, i) => (
                    <div
                      key={i}
                      style={{
                        background: 'var(--color-bg)',
                        border: '1px solid var(--color-border)',
                        borderRadius: 6, padding: 10,
                        marginBottom: 8,
                      }}
                    >
                      <div style={{
                        color: 'var(--color-accent-purple)', fontSize: 10,
                        fontWeight: 600, marginBottom: 3,
                      }}>
                        STEP {i + 1}
                      </div>
                      <div style={{ fontSize: 12, marginBottom: step.url ? 4 : 0 }}>
                        {step.label}
                      </div>
                      {step.url && (
                        <a
                          href={step.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{
                            color: 'var(--color-accent)', fontSize: 11,
                            textDecoration: 'underline',
                          }}
                        >
                          {step.urlLabel || 'Open'} →
                        </a>
                      )}
                    </div>
                  ))}
                  {meta.inputFields && (
                    <InlineConnectForm
                      fields={meta.inputFields}
                      loading={loading}
                      onSubmit={(req) => handleConnect(c.connector_id, req)}
                    />
                  )}
                </div>
              )}
            </div>
            );
          })}
        </div>
      )}

      {/* Not connected grid */}
      {notConnected.length > 0 && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 6,
        }}>
          {notConnected.map((c) => {
            const meta = getMeta(c.connector_id);
            const isExpanded = expandedId === c.connector_id;

            return (
              <div
                key={c.connector_id}
                style={{
                  background: 'var(--color-bg-secondary)',
                  border: '1px dashed var(--color-border)',
                  borderRadius: 6, overflow: 'hidden',
                  opacity: isExpanded ? 1 : 0.6,
                  gridColumn: isExpanded ? '1 / -1' : undefined,
                }}
              >
                <div
                  style={{
                    padding: '12px 14px', display: 'flex',
                    alignItems: 'center', gap: 8,
                    cursor: 'pointer',
                  }}
                  onClick={() =>
                    setExpandedId(isExpanded ? null : c.connector_id)
                  }
                >
                  <span style={{ fontSize: 20 }}>{iconMap[c.connector_id] || '\uD83D\uDD17'}</span>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 14, fontWeight: 600,
                      color: 'var(--color-text-secondary)' }}>
                      {c.display_name}
                    </div>
                    <div style={{ fontSize: 12,
                      color: 'var(--color-text-secondary)' }}>
                      Not connected
                    </div>
                  </div>
                  <span style={{
                    color: 'var(--color-accent-purple)', fontSize: 11, fontWeight: 500,
                  }}>
                    {isExpanded ? '\u2715 Close' : '+ Add'}
                  </span>
                </div>

                {/* Inline setup panel */}
                {isExpanded && meta?.steps && (
                  <div style={{
                    borderTop: '1px solid var(--color-border)',
                    padding: 12,
                  }}>
                    {meta.steps.map((step, i) => (
                      <div
                        key={i}
                        style={{
                          background: 'var(--color-bg)',
                          border: '1px solid var(--color-border)',
                          borderRadius: 6, padding: 10,
                          marginBottom: 8,
                        }}
                      >
                        <div style={{
                          color: 'var(--color-accent-purple)', fontSize: 10,
                          fontWeight: 600, marginBottom: 3,
                        }}>
                          STEP {i + 1}
                        </div>
                        <div style={{
                          fontSize: 12, marginBottom: step.url ? 4 : 0,
                        }}>
                          {step.label}
                        </div>
                        {step.url && (
                          <a
                            href={step.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{
                              color: 'var(--color-accent)', fontSize: 11,
                              textDecoration: 'underline',
                            }}
                          >
                            {step.urlLabel || 'Open'} {'\u2192'}
                          </a>
                        )}
                      </div>
                    ))}
                    {meta.inputFields && (
                      <InlineConnectForm
                        fields={meta.inputFields}
                        loading={loading}
                        onSubmit={(req) =>
                          handleConnect(c.connector_id, req)
                        }
                      />
                    )}
                    <div style={{
                      fontSize: 10, color: 'var(--color-text-secondary)',
                      textAlign: 'center', marginTop: 8,
                    }}>
                      {'\uD83D\uDD12'} Read-only access {'\u00B7'} No data leaves your device
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function InlineConnectForm({
  fields,
  loading,
  onSubmit,
}: {
  fields: Array<{ name: string; placeholder: string; type?: string }>;
  loading: boolean;
  onSubmit: (req: ConnectRequest) => void;
}) {
  const [inputs, setInputs] = useState<Record<string, string>>({});

  const update = (name: string, value: string) =>
    setInputs((p) => ({ ...p, [name]: value }));

  const allFilled = fields.every((f) => inputs[f.name]?.trim());

  const submit = () => {
    const req: ConnectRequest = {};
    for (const f of fields) {
      if (f.name === 'email') req.email = inputs.email;
      else if (f.name === 'password') req.password = inputs.password;
      else if (f.name === 'token') req.token = inputs.token;
      else if (f.name === 'path') req.path = inputs.path;
    }
    if (req.email && req.password) {
      req.token = `${req.email}:${req.password}`;
      req.code = req.token;
    }
    if (req.token && !req.code) req.code = req.token;
    onSubmit(req);
  };

  return (
    <div>
      {fields.map((f) => (
        <input
          key={f.name}
          value={inputs[f.name] || ''}
          onChange={(e) => update(f.name, e.target.value)}
          placeholder={f.placeholder}
          type={f.type || 'text'}
          style={{
            width: '100%', padding: '7px 10px',
            background: 'var(--color-bg)',
            border: '1px solid var(--color-border)',
            borderRadius: 4, color: 'var(--color-text)',
            fontSize: 12, marginBottom: 6,
            boxSizing: 'border-box',
          }}
        />
      ))}
      <button
        onClick={submit}
        disabled={loading || !allFilled}
        style={{
          width: '100%', padding: 8,
          background: loading || !allFilled ? 'var(--color-disabled-bg)' : 'var(--color-accent-purple)',
          color: 'var(--color-on-accent)', border: 'none',
          borderRadius: 6, fontSize: 12, cursor: 'pointer',
        }}
      >
        {loading ? 'Connecting...' : 'Connect'}
      </button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Messaging tab component
// ---------------------------------------------------------------------------

interface ChannelField {
  key: string;
  label: string;
  placeholder: string;
  type?: 'text' | 'password';
  required?: boolean;
}

interface MessagingChannelConfig {
  type: string;
  name: string;
  icon: string;
  description: string;
  setupSteps: string[];
  fields: ChannelField[];
  activeLabel: (cfg: Record<string, unknown>) => string;
  howToUse: (cfg: Record<string, unknown>) => string;
}

const MESSAGING_CHANNELS: MessagingChannelConfig[] = [
  // SendBlue (iMessage + SMS) is handled by the dedicated SendBlueWizard above.
  // These are the other supported channels.
  {
    type: 'slack',
    name: 'Slack',
    icon: '#',
    description: 'DM your agent in any Slack workspace',
    setupSteps: [
      '1. Go to api.slack.com/apps → click "Create New App" → choose "From an app manifest"',
      '2. Select your workspace. When asked for the manifest format, choose JSON. Then paste the manifest below (click "Copy" to copy it):',
      'COPYABLE:{"display_information":{"name":"OpenJarvis"},"features":{"app_home":{"home_tab_enabled":true,"messages_tab_enabled":true,"messages_tab_read_only_enabled":false},"bot_user":{"display_name":"OpenJarvis","always_online":true}},"oauth_config":{"scopes":{"bot":["chat:write","im:write","im:read","im:history","mpim:read","mpim:history","users:read","channels:read","channels:history","channels:join","groups:read","groups:history","app_mentions:read"]}},"settings":{"event_subscriptions":{"bot_events":["message.im"]},"socket_mode_enabled":true}}',
      '3. Click "Next" → review the summary → click "Create". Then go to "Install App" in the left sidebar → click "Install to Workspace" → click "Allow"',
      '4. In the left sidebar, click "OAuth & Permissions". Copy the "Bot User OAuth Token" (starts with xoxb-...)',
      '5. In the left sidebar, click "Basic Information" → scroll to "App-Level Tokens" → click "Generate Token and Scopes" → name it "socket" → click "Add Scope" → select "connections:write" → click "Generate" → copy the token (starts with xapp-...)',
      '6. (Optional) Still in "Basic Information", scroll to "Display Information" → upload the OpenJarvis icon as the app icon',
      '7. Paste both tokens below and click Connect',
    ],
    fields: [
      { key: 'bot_token', label: 'Bot Token', placeholder: 'xoxb-...', type: 'password', required: true },
      { key: 'app_token', label: 'App Token', placeholder: 'xapp-...', type: 'password', required: true },
    ],
    activeLabel: () => 'Connected to Slack',
    howToUse: () => 'Open Slack and DM @OpenJarvis to talk to your agent.',
  },
  {
    type: 'telegram',
    name: 'Telegram',
    icon: '✈️',
    description: 'Chat with your agent directly from Telegram',
    setupSteps: [
      '1. Open Telegram and message @BotFather. Use /newbot, follow the prompts, and copy the bot token.',
      '2. Open your new bot and send it /start. To find your numeric chat ID, message @userinfobot and copy the ID.',
      '3. Paste the bot token and chat ID below. The token is saved in the protected local credentials file and is never stored in the channel binding.',
    ],
    fields: [
      { key: 'bot_token', label: 'Telegram Bot Token', placeholder: '123456789:AA...', type: 'password', required: true },
      { key: 'chat_id', label: 'Your Telegram Chat ID', placeholder: '123456789', required: true },
    ],
    activeLabel: (cfg) => 'Connected to Telegram · Chat ' + String(cfg.chat_id || 'configured'),
    howToUse: () => 'Send a message to your Telegram bot. SHIVAM will process it with the selected Agent and reply in the same chat.',
  },
];

// ---------------------------------------------------------------------------
// SendBlue webhook step — ngrok tunnel + registration
// ---------------------------------------------------------------------------

function SendBlueWebhookStep({
  apiKey, apiSecret, selectedNumber,
}: {
  apiKey: string; apiSecret: string; selectedNumber: string;
}) {
  const [webhookUrl, setWebhookUrl] = useState('');
  const [webhookStatus, setWebhookStatus] = useState<'idle' | 'registering' | 'done' | 'error'>('idle');

  const registerWebhook = async () => {
    if (!webhookUrl.trim()) return;
    setWebhookStatus('registering');
    try {
      const url = webhookUrl.trim().replace(/\/+$/, '') + '/v1/channels/sendblue/webhook';
      await sendblueRegisterWebhook(apiKey, apiSecret, url);
      setWebhookStatus('done');
    } catch {
      setWebhookStatus('error');
    }
  };

  return (
    <div style={{ borderTop: '1px solid var(--color-border)', padding: 14, background: 'var(--color-bg)' }}>
      <div style={{
        background: 'color-mix(in srgb, var(--color-success) 10%, var(--color-bg))', border: '1px solid color-mix(in srgb, var(--color-success) 22%, transparent)',
        borderRadius: 6, padding: 12, marginBottom: 12, textAlign: 'center',
      }}>
        <div style={{ fontSize: 11, color: 'var(--color-success)', fontWeight: 600, marginBottom: 4 }}>
          {'\u2713'} Your agent is now reachable via iMessage / SMS
        </div>
        <div style={{ fontSize: 18, fontWeight: 700, color: 'var(--color-success)' }}>{selectedNumber}</div>
      </div>

      {/* Webhook / ngrok step */}
      <div style={{ marginTop: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <span style={{ background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)', borderRadius: '50%', width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 700, flexShrink: 0 }}>4</span>
          <span style={{ fontSize: 12, fontWeight: 600 }}>Set up webhook to receive texts</span>
        </div>
        <div style={{
          fontSize: 11, lineHeight: 1.6,
          color: 'var(--color-text-secondary)',
          padding: '8px 10px', marginBottom: 10,
          background: 'var(--color-bg-secondary)',
          borderRadius: 6,
          borderLeft: '3px solid var(--color-accent, var(--color-accent-purple))',
        }}>
          <div><strong>1.</strong> Open a terminal and run: <code style={{ color: 'var(--color-accent)', background: 'var(--color-bg)', padding: '1px 4px', borderRadius: 3 }}>ngrok http 8000</code></div>
          <div style={{ marginTop: 4 }}><strong>2.</strong> Copy the <code style={{ color: 'var(--color-accent)', background: 'var(--color-bg)', padding: '1px 4px', borderRadius: 3 }}>https://</code> forwarding URL</div>
          <div style={{ marginTop: 4 }}><strong>3.</strong> Paste it below and click "Register Webhook"</div>
        </div>
        <div style={{ display: 'flex', gap: 6 }}>
          <input
            value={webhookUrl}
            onChange={(e) => { setWebhookUrl(e.target.value); setWebhookStatus('idle'); }}
            placeholder="https://abc123.ngrok-free.app"
            style={{
              flex: 1, padding: '7px 10px', background: 'var(--color-bg-secondary)',
              border: '1px solid var(--color-border)', borderRadius: 4,
              color: 'var(--color-text)', fontSize: 12, boxSizing: 'border-box' as const,
            }}
          />
          <button
            onClick={registerWebhook}
            disabled={!webhookUrl.trim() || webhookStatus === 'registering'}
            style={{
              fontSize: 11, padding: '7px 14px', whiteSpace: 'nowrap' as const,
              background: webhookStatus === 'done' ? 'var(--color-success)' : 'var(--color-accent-purple)',
              color: 'var(--color-on-accent)', border: 'none', borderRadius: 5,
              cursor: 'pointer', fontWeight: 600,
              opacity: !webhookUrl.trim() || webhookStatus === 'registering' ? 0.5 : 1,
            }}
          >
            {webhookStatus === 'registering' ? 'Registering...'
              : webhookStatus === 'done' ? 'Registered!'
              : webhookStatus === 'error' ? 'Retry'
              : 'Register Webhook'}
          </button>
        </div>
        {webhookStatus === 'done' && (
          <div style={{ fontSize: 11, color: 'var(--color-success)', marginTop: 6 }}>
            Webhook registered! Incoming texts will be forwarded to your agent.
          </div>
        )}
        {webhookStatus === 'error' && (
          <div style={{ fontSize: 11, color: 'var(--color-error)', marginTop: 6 }}>
            Failed to register. Check your ngrok URL and try again.
          </div>
        )}
        <div style={{ fontSize: 10, color: 'var(--color-text-tertiary)', marginTop: 8 }}>
          Don't have ngrok? <a href="https://ngrok.com/download" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--color-accent)', textDecoration: 'underline' }}>Download it free</a>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// SendBlue setup wizard — guided multi-step flow
// ---------------------------------------------------------------------------

function SendBlueWizard({
  agentId,
  binding,
  onDone,
  onRemove,
}: {
  agentId: string;
  binding: ChannelBinding | undefined;
  onDone: () => void;
  onRemove: (id: string) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [step, setStep] = useState<'idle' | 'creds' | 'verifying' | 'verified' | 'connecting' | 'done' | 'test'>('idle');
  const [apiKey, setApiKey] = useState('');
  const [apiSecret, setApiSecret] = useState('');
  const [numbers, setNumbers] = useState<string[]>([]);
  const [selectedNumber, setSelectedNumber] = useState('');
  const [error, setError] = useState('');
  const [testNumber, setTestNumber] = useState('');
  const [testSent, setTestSent] = useState(false);

  const [healthy, setHealthy] = useState(true);
  const [reconnecting, setReconnecting] = useState(false);

  const isActive = !!binding;
  const activeNumber = (binding?.config?.from_number as string) || '';

  // Check health on mount when active
  useEffect(() => {
    if (!isActive) return;
    sendblueHealth().then((h) => setHealthy(h.ready)).catch(() => setHealthy(false));
  }, [isActive]);

  const handleReconnect = async () => {
    if (!binding) return;
    setReconnecting(true);
    try {
      // Re-bind to re-create the bridge
      const cfg = binding.config || {};
      await unbindAgentChannel(agentId, binding.id);
      await bindAgentChannel(agentId, 'sendblue', cfg as Record<string, unknown>);
      setHealthy(true);
      onDone();
    } catch { /* */ } finally { setReconnecting(false); }
  };

  const cardStyle: React.CSSProperties = {
    background: 'var(--color-bg-secondary)',
    border: isActive ? '1px solid color-mix(in srgb, var(--color-success) 22%, transparent)' : '1px dashed var(--color-border)',
    borderRadius: 8, marginBottom: 10, overflow: 'hidden',
  };

  const btnPrimary: React.CSSProperties = {
    fontSize: 12, padding: '7px 18px', background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)',
    border: 'none', borderRadius: 5, cursor: 'pointer', fontWeight: 600,
  };

  const btnSecondary: React.CSSProperties = {
    fontSize: 11, padding: '5px 14px', background: 'transparent',
    color: 'var(--color-text-secondary)', border: '1px solid var(--color-border)',
    borderRadius: 4, cursor: 'pointer',
  };

  const inputStyle: React.CSSProperties = {
    width: '100%', padding: '7px 10px', background: 'var(--color-bg-secondary)',
    border: '1px solid var(--color-border)', borderRadius: 4,
    color: 'var(--color-text)', fontSize: 12, boxSizing: 'border-box',
  };

  const handleVerify = async () => {
    setError('');
    setStep('verifying');
    try {
      const result = await sendblueVerify(apiKey, apiSecret);
      if (result.valid && result.numbers.length > 0) {
        setNumbers(result.numbers);
        setSelectedNumber(result.numbers[0]);
        setStep('verified');
      } else if (result.valid) {
        // Free tier / shared line — no dedicated number returned
        // Move to verified step so user can enter the number manually
        setNumbers([]);
        setSelectedNumber('');
        setStep('verified');
      } else {
        setError('Invalid credentials. Check your API key and secret.');
        setStep('creds');
      }
    } catch (e) {
      setError((e as Error).message);
      setStep('creds');
    }
  };

  const handleConnect = async () => {
    setError('');
    setStep('connecting');
    try {
      // 1. Bind the channel
      await bindAgentChannel(agentId, 'sendblue', {
        api_key_id: apiKey,
        api_secret_key: apiSecret,
        from_number: selectedNumber,
      });
      // 2. Try to auto-register webhook (best effort)
      try {
        const webhookUrl = `${window.location.origin}/webhooks/sendblue`;
        await sendblueRegisterWebhook(apiKey, apiSecret, webhookUrl);
      } catch {
        // Non-fatal — user may need to set up ngrok manually
      }
      setStep('done');
      onDone();
    } catch (e) {
      setError((e as Error).message);
      setStep('verified');
    }
  };

  const handleTest = async () => {
    if (!testNumber.trim()) return;
    setError('');
    try {
      const cfg = binding?.config || {};
      await sendblueTest(
        (cfg.api_key_id as string) || apiKey,
        (cfg.api_secret_key as string) || apiSecret,
        activeNumber || selectedNumber,
        testNumber.trim(),
      );
      setTestSent(true);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  // Active state
  if (isActive && !expanded) {
    return (
      <div style={cardStyle}>
        <div style={{ display: 'flex', alignItems: 'center', padding: '12px 14px' }}>
          <span style={{ fontSize: 18, marginRight: 10 }}>{'\uD83D\uDCAC'}</span>
          <div style={{ flex: 1 }}>
            <div style={{ fontWeight: 600, fontSize: 13 }}>iMessage / SMS</div>
            <div style={{ fontSize: 11, color: healthy ? 'var(--color-success)' : 'var(--color-warning)' }}>
              {healthy ? `Active on ${activeNumber}` : `Disconnected — ${activeNumber}`}
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            {!healthy && (
              <button
                onClick={handleReconnect}
                disabled={reconnecting}
                style={{ ...btnPrimary, fontSize: 10, padding: '3px 10px' }}
              >
                {reconnecting ? '...' : 'Reconnect'}
              </button>
            )}
            <span style={{
              background: healthy ? 'color-mix(in srgb, var(--color-success) 22%, transparent)' : 'color-mix(in srgb, var(--color-warning) 18%, var(--color-bg))',
              color: healthy ? 'var(--color-success)' : 'var(--color-warning)',
              padding: '2px 8px', borderRadius: 10, fontSize: 10, fontWeight: 600,
            }}>{healthy ? 'Active' : 'Disconnected'}</span>
            <button onClick={() => setExpanded(true)} style={btnSecondary}>
              Details
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Active + expanded (show how to use + test)
  if (isActive && expanded) {
    return (
      <div style={cardStyle}>
        <div style={{ display: 'flex', alignItems: 'center', padding: '12px 14px' }}>
          <span style={{ fontSize: 18, marginRight: 10 }}>{'\uD83D\uDCAC'}</span>
          <div style={{ flex: 1 }}>
            <div style={{ fontWeight: 600, fontSize: 13 }}>iMessage / SMS</div>
            <div style={{ fontSize: 11, color: 'var(--color-success)' }}>Active on {activeNumber}</div>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            <button onClick={() => setExpanded(false)} style={btnSecondary}>Collapse</button>
            <button onClick={() => onRemove(binding!.id)} style={{ ...btnSecondary, color: 'var(--color-error)' }}>Remove</button>
          </div>
        </div>
        <div style={{ borderTop: '1px solid var(--color-border)', padding: 14, background: 'var(--color-bg)' }}>
          <div style={{ fontSize: 12, marginBottom: 10, lineHeight: 1.6 }}>
            {'\u2192'} Text <strong>{activeNumber}</strong> from any phone to talk to your agent.
            Responses arrive as iMessage (blue bubbles) when possible, SMS otherwise.
          </div>

          <div style={{ fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 8, fontWeight: 600 }}>
            Send a test message
          </div>
          <div style={{ display: 'flex', gap: 6 }}>
            <input
              value={testNumber}
              onChange={(e) => { setTestNumber(e.target.value); setTestSent(false); }}
              placeholder="Your phone number (+1...)"
              style={{ ...inputStyle, flex: 1 }}
            />
            <button
              onClick={handleTest}
              disabled={!testNumber.trim() || testSent}
              style={{ ...btnPrimary, opacity: !testNumber.trim() ? 0.5 : 1 }}
            >
              {testSent ? 'Sent!' : 'Send Test'}
            </button>
          </div>
          {error && <div style={{ color: 'var(--color-error)', fontSize: 11, marginTop: 6 }}>{error}</div>}
        </div>
      </div>
    );
  }

  // Not active — setup wizard
  return (
    <div style={cardStyle}>
      {/* Header */}
      <div
        style={{ display: 'flex', alignItems: 'center', padding: '12px 14px', cursor: 'pointer' }}
        onClick={() => setStep(step === 'idle' ? 'creds' : 'idle')}
      >
        <span style={{ fontSize: 18, marginRight: 10 }}>{'\uD83D\uDCAC'}</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600, fontSize: 13 }}>iMessage / SMS</div>
          <div style={{ fontSize: 11, color: 'var(--color-text-secondary)' }}>
            Your agent gets its own phone number — text it via iMessage or SMS
          </div>
        </div>
        <button
          onClick={(e) => { e.stopPropagation(); setStep(step === 'idle' ? 'creds' : 'idle'); }}
          style={{ fontSize: 10, padding: '3px 12px', background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)', border: 'none', borderRadius: 5, cursor: 'pointer', fontWeight: 600 }}
        >
          {step === 'idle' ? 'Set Up' : 'Cancel'}
        </button>
      </div>

      {/* Step 1: Sign up + enter credentials */}
      {(step === 'creds' || step === 'verifying') && (
        <div style={{ borderTop: '1px solid var(--color-border)', padding: 14, background: 'var(--color-bg)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
            <span style={{ background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)', borderRadius: '50%', width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 700, flexShrink: 0 }}>1</span>
            <span style={{ fontSize: 12, fontWeight: 600 }}>Create a SendBlue account</span>
          </div>
          <button
            onClick={() => window.open('https://dashboard.sendblue.com/company-signup', '_blank')}
            style={{ ...btnPrimary, marginBottom: 14, display: 'flex', alignItems: 'center', gap: 6 }}
          >
            Open SendBlue signup {'\u2192'}
          </button>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
            <span style={{ background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)', borderRadius: '50%', width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 700, flexShrink: 0 }}>2</span>
            <span style={{ fontSize: 12, fontWeight: 600 }}>Paste your API credentials</span>
          </div>
          <div style={{ fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 8 }}>
            Go to your{' '}
            <a href="https://dashboard.sendblue.co/api-credentials" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--color-accent)', textDecoration: 'underline' }}>
              SendBlue API Credentials page
            </a>{' '}
            and copy the API Key and API Secret.
          </div>

          <div style={{ marginBottom: 8 }}>
            <label style={{ display: 'block', fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 3, fontWeight: 500 }}>
              API Key ID *
            </label>
            <input value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="Your API key ID" style={inputStyle} />
          </div>
          <div style={{ marginBottom: 12 }}>
            <label style={{ display: 'block', fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 3, fontWeight: 500 }}>
              API Secret Key *
            </label>
            <input value={apiSecret} onChange={(e) => setApiSecret(e.target.value)} placeholder="Your API secret key" type="password" style={inputStyle} />
          </div>

          {error && <div style={{ color: 'var(--color-error)', fontSize: 11, marginBottom: 8 }}>{error}</div>}

          <button
            onClick={handleVerify}
            disabled={!apiKey.trim() || !apiSecret.trim() || step === 'verifying'}
            style={{ ...btnPrimary, opacity: !apiKey.trim() || !apiSecret.trim() ? 0.5 : 1 }}
          >
            {step === 'verifying' ? 'Verifying...' : 'Verify & Find Number'}
          </button>
        </div>
      )}

      {/* Step 2: Number found — confirm + connect */}
      {(step === 'verified' || step === 'connecting') && (
        <div style={{ borderTop: '1px solid var(--color-border)', padding: 14, background: 'var(--color-bg)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
            <span style={{ background: 'var(--color-success)', color: 'var(--color-on-accent)', borderRadius: '50%', width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 700, flexShrink: 0 }}>{'\u2713'}</span>
            <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--color-success)' }}>Credentials verified</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
            <span style={{ background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)', borderRadius: '50%', width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 700, flexShrink: 0 }}>3</span>
            <span style={{ fontSize: 12, fontWeight: 600 }}>Your agent's phone number</span>
          </div>

          {numbers.length > 1 ? (
            <div style={{ marginBottom: 12 }}>
              <label style={{ display: 'block', fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 3, fontWeight: 500 }}>
                Select a number for your agent
              </label>
              <select
                value={selectedNumber}
                onChange={(e) => setSelectedNumber(e.target.value)}
                style={{ ...inputStyle, padding: '8px 10px' }}
              >
                {numbers.map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </div>
          ) : numbers.length === 1 ? (
            <div style={{
              background: 'var(--color-bg-secondary)', border: '1px solid color-mix(in srgb, var(--color-success) 22%, transparent)',
              borderRadius: 6, padding: '10px 12px', marginBottom: 12,
              display: 'flex', alignItems: 'center', gap: 8,
            }}>
              <span style={{ fontSize: 20 }}>{'\uD83D\uDCF1'}</span>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--color-success)' }}>{selectedNumber}</div>
                <div style={{ fontSize: 11, color: 'var(--color-text-secondary)' }}>This will be your agent's phone number</div>
              </div>
            </div>
          ) : (
            <div style={{ marginBottom: 12 }}>
              <div style={{
                fontSize: 11, color: 'var(--color-text-secondary)',
                marginBottom: 8, lineHeight: 1.5,
                padding: '8px 10px', background: 'var(--color-bg-secondary)',
                borderRadius: 6, borderLeft: '3px solid var(--color-accent-purple)',
              }}>
                Copy the phone number shown under <strong>"Send from"</strong> in your SendBlue dashboard
                and paste it below. On the free tier this is a shared number.
              </div>
              <label style={{ display: 'block', fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 3, fontWeight: 500 }}>
                SendBlue phone number *
              </label>
              <input
                value={selectedNumber}
                onChange={(e) => setSelectedNumber(e.target.value)}
                placeholder="+16452468235"
                style={inputStyle}
              />
            </div>
          )}

          {error && <div style={{ color: 'var(--color-error)', fontSize: 11, marginBottom: 8 }}>{error}</div>}

          <button
            onClick={handleConnect}
            disabled={step === 'connecting' || !selectedNumber.trim()}
            style={{ ...btnPrimary, opacity: !selectedNumber.trim() ? 0.5 : 1 }}
          >
            {step === 'connecting' ? 'Connecting...' : 'Activate Phone Number'}
          </button>
        </div>
      )}

      {/* Step 3: Done — success + webhook setup */}
      {step === 'done' && (
        <SendBlueWebhookStep
          apiKey={apiKey}
          apiSecret={apiSecret}
          selectedNumber={selectedNumber}
        />
      )}
    </div>
  );
}


function ServiceConnectorsPanel() {
  const [items, setItems] = useState<Array<{id:string;name:string;auth:string;configured:boolean;setup_required:boolean}>>([]);
  const [values, setValues] = useState<Record<string, Record<string,string>>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<Record<string,string>>({});
  const [actionValues, setActionValues] = useState<Record<string, Record<string,string>>>({});
  const [driveFiles, setDriveFiles] = useState<Array<{id:string;name?:string;mimeType?:string;modifiedTime?:string;webViewLink?:string;size?:string;parents?:string[]}>>([]);
  const [driveSearch, setDriveSearch] = useState('');
  const [driveFolderId, setDriveFolderId] = useState('');
  const [driveNextPage, setDriveNextPage] = useState('');
  const [googleContacts, setGoogleContacts] = useState<Array<{resourceName?:string;name:string;emails:string[];phones:string[];organization:string}>>([]);
  const [googleTasks, setGoogleTasks] = useState<Array<{id:string;title:string;notes?:string;status:string;due?:string}>>([]);
  const [googleSheetValues, setGoogleSheetValues] = useState<Array<Array<string | number | boolean>>>([]);
  const [githubRepos, setGithubRepos] = useState<Array<{full_name:string;description:string;private:boolean;default_branch:string;updated_at?:string;url:string}>>([]);
  const [githubIssues, setGithubIssues] = useState<Array<{number:number;title:string;state:string;body:string;url:string;labels:string[]}>>([]);
  const [githubPulls, setGithubPulls] = useState<Array<{number:number;title:string;state:string;draft:boolean;head:string;base:string;url:string}>>([]);
  const [githubRuns, setGithubRuns] = useState<Array<{id:number;name:string;event:string;status:string;conclusion?:string|null;run_number:number;branch:string;url:string}>>([]);
  const [youtubeChannel, setYoutubeChannel] = useState<{id:string;title:string;description?:string;thumbnail_url?:string;view_count:string;subscriber_count?:string;video_count:string} | null>(null);
  const [youtubeVideos, setYoutubeVideos] = useState<Array<{id:string;title:string;published_at?:string;thumbnail_url?:string;url:string}>>([]);
  const [outlookMessages, setOutlookMessages] = useState<Array<{id:string;subject:string;from_name:string;from_address:string;received_at?:string;is_read:boolean;preview:string;web_link?:string;has_attachments:boolean}>>([]);
  const [oneDriveFiles, setOneDriveFiles] = useState<Array<{id:string;name:string;size:number;is_folder:boolean;mime_type:string;modified_at?:string;web_url?:string}>>([]);
  const [dropboxFiles, setDropboxFiles] = useState<Array<{id:string;name:string;path:string;size:number;is_folder:boolean;modified_at?:string}>>([]);
  const [asanaTasks, setAsanaTasks] = useState<Array<{id:string;title:string;notes?:string;due_on?:string;completed:boolean;url?:string}>>([]);
  const [todoistTasks, setTodoistTasks] = useState<Array<{id:string;title:string;description?:string;due?:string;priority:number;is_completed:boolean;url?:string}>>([]);
  const [microsoftTodoTasks, setMicrosoftTodoTasks] = useState<Array<{id:string;list_id:string;list_name:string;title:string;description?:string;due?:string;importance:string;status:string;is_completed:boolean}>>([]);
  const [googleKeepNotes, setGoogleKeepNotes] = useState<Array<{name:string;title:string;content:string;created_at?:string;updated_at?:string;is_trashed:boolean}>>([]);
  const [trelloBoards, setTrelloBoards] = useState<Array<{id:string;name:string;url:string;closed:boolean}>>([]);
  const [trelloCards, setTrelloCards] = useState<Array<{id:string;name:string;description:string;due?:string|null;due_complete:boolean;url:string;list_id:string;closed:boolean}>>([]);
  const [todoistHasMore, setTodoistHasMore] = useState(false);
  const [photosSession, setPhotosSession] = useState<{session_id:string;picker_uri:string;polling_config?:{pollInterval?:string;timeoutIn?:string}} | null>(null);
  const [photosReady, setPhotosReady] = useState(false);
  const [pickedPhotos, setPickedPhotos] = useState<Array<{id:string;type:string;filename:string;mime_type:string;create_time?:string;width?:number;height?:number}>>([]);
  const [mapsResult, setMapsResult] = useState<{formatted_address:string;latitude:number;longitude:number;maps_url:string} | null>(null);
  const [mapsDestination, setMapsDestination] = useState('');
  const [mapsRoute, setMapsRoute] = useState<{distance:string;duration:string;summary:string;maps_url:string;steps:Array<{instruction:string;distance:string;duration:string}>} | null>(null);
  const [mapsPlaces, setMapsPlaces] = useState<Array<{name:string;address:string;rating?:number;place_id?:string;maps_url:string}>>([]);
  const [mapsPlaceType, setMapsPlaceType] = useState('restaurant');
  const [mapsTravelMode, setMapsTravelMode] = useState('driving');
  const searchGoogleMaps = async () => {
    setBusy('google_maps');
    try {
      const result = await geocodeGoogleMapsAddress(actionValues.google_maps?.address || '');
      setMapsResult(result);
      setNotice((p) => ({...p,google_maps:'पत्ता सापडला.'}));
    } catch (e) {
      setMapsResult(null);
      setNotice((p) => ({...p,google_maps:(e as Error).message}));
    } finally { setBusy(null); }
  };
  const findGoogleMapsRoute = async () => {
    setBusy('google_maps');
    try {
      const result = await getGoogleMapsDirections(actionValues.google_maps?.address || '', mapsDestination, mapsTravelMode);
      setMapsRoute(result);
      setNotice((p) => ({...p,google_maps:'मार्ग मिळाला: ' + result.distance + ' · ' + result.duration}));
    } catch (e) { setMapsRoute(null); setNotice((p) => ({...p,google_maps:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const findGoogleMapsNearby = async () => {
    if (!mapsResult) { setNotice((p) => ({...p,google_maps:'आधी वरील पत्ता शोधा.'})); return; }
    setBusy('google_maps');
    try {
      const places = await searchGoogleMapsNearby(mapsResult.latitude, mapsResult.longitude, 2000, mapsPlaceType);
      setMapsPlaces(places);
      setNotice((p) => ({...p,google_maps:places.length + ' जवळची ठिकाणे मिळाली.'}));
    } catch (e) { setMapsPlaces([]); setNotice((p) => ({...p,google_maps:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshDriveFiles = async (pageToken='',folderOverride=driveFolderId) => {
    setBusy('google_drive');
    try {
      const result = await fetchGoogleDriveFiles(driveSearch,folderOverride,pageToken);
      setDriveFiles(pageToken ? [...driveFiles,...result.files] : result.files);
      setDriveNextPage(result.nextPageToken||'');
      setNotice((p) => ({...p,google_drive: 'Drive मधील ' + result.files.length + ' फाइल्स मिळाल्या.'}));
    } catch (e) {
      setNotice((p) => ({...p,google_drive:(e as Error).message}));
    } finally { setBusy(null); }
  };
  const saveGoogleDriveDownload = async (fileId:string) => {
    setBusy('google_drive');
    try {
      const file=await downloadGoogleDriveFile(fileId);
      const raw=atob(file.contentBase64);const bytes=new Uint8Array(raw.length);
      for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
      const url=URL.createObjectURL(new Blob([bytes],{type:file.mimeType}));
      const link=document.createElement('a');link.href=url;link.download=file.name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
      setNotice((p)=>({...p,google_drive:'फाइल डाउनलोड झाली.'}));
    } catch(e) { setNotice((p)=>({...p,google_drive:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshGoogleContacts = async () => {
    setBusy('google_contacts');
    try {
      const contacts = await fetchGoogleContacts();
      setGoogleContacts(contacts);
      setNotice((p) => ({...p,google_contacts:'Google Contacts मधील ' + contacts.length + ' संपर्क मिळाले.'}));
    } catch (e) {
      setNotice((p) => ({...p,google_contacts:(e as Error).message}));
    } finally { setBusy(null); }
  };
  const refreshOneDriveFiles = async () => {
    setBusy('microsoft_onedrive');
    try {
      const files = await fetchOneDriveFiles(50);
      setOneDriveFiles(files);
      setNotice((p) => ({...p,microsoft_onedrive:'OneDrive मधील ' + files.length + ' घटक मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,microsoft_onedrive:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const uploadOneDriveFile = async () => {
    const name = actionValues.microsoft_onedrive?.name || '';
    const content = actionValues.microsoft_onedrive?.content || '';
    if (!name.trim() || !content.trim()) { setNotice((p) => ({...p,microsoft_onedrive:'फाइलचे नाव आणि मजकूर भरा.'})); return; }
    if (!window.confirm('ही मजकूर फाइल OneDrive वर अपलोड करायची आहे का?')) return;
    setBusy('microsoft_onedrive');
    try {
      const file = await uploadOneDriveTextFile(name, content);
      setNotice((p) => ({...p,microsoft_onedrive:'OneDrive वर ' + file.name + ' अपलोड झाली.'}));
      await refreshOneDriveFiles();
    } catch (e) { setNotice((p) => ({...p,microsoft_onedrive:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshDropboxFiles = async () => {
    setBusy('dropbox');
    try {
      const files = await fetchDropboxFiles(50);
      setDropboxFiles(files);
      setNotice((p) => ({...p,dropbox:'Dropbox मधील ' + files.length + ' घटक मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,dropbox:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const uploadDropboxFile = async () => {
    const name = actionValues.dropbox?.name || '';
    const content = actionValues.dropbox?.content || '';
    if (!name.trim() || !content.trim()) { setNotice((p) => ({...p,dropbox:'फाइलचे नाव आणि मजकूर भरा.'})); return; }
    if (!window.confirm('ही मजकूर फाइल Dropbox वर अपलोड करायची आहे का?')) return;
    setBusy('dropbox');
    try {
      const file = await uploadDropboxTextFile(name, content);
      setNotice((p) => ({...p,dropbox:'Dropbox वर ' + file.name + ' अपलोड झाली.'}));
      await refreshDropboxFiles();
    } catch (e) { setNotice((p) => ({...p,dropbox:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const sendZapierEvent = async () => {
    const message = actionValues.zapier?.message || '';
    if (!message.trim()) { setNotice((p) => ({...p,zapier:'मेसेज किंवा event data भरा.'})); return; }
    if (!window.confirm('हा event Zapier कडे पाठवायचा आहे का?')) return;
    setBusy('zapier');
    try {
      const result = await triggerZapierWebhook('shivam.manual_event', {message:message.trim(), sent_at:new Date().toISOString()});
      setNotice((p) => ({...p,zapier:'Zapier ने event स्वीकारला: '+result.event}));
    } catch(e) { setNotice((p) => ({...p,zapier:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshTrelloBoards = async () => {
    setBusy('trello');
    try {
      const boards = await fetchTrelloBoards(50, actionValues.trello?.query || '');
      setTrelloBoards(boards);
      setTrelloCards([]);
      setNotice((p) => ({...p,trello:'Trello मधील ' + boards.length + ' boards मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,trello:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshTrelloCards = async (boardId:string) => {
    setBusy('trello');
    try {
      const cards = await fetchTrelloCards(boardId,100,actionValues.trello?.card_query || '');
      setTrelloCards(cards);
      setNotice((p) => ({...p,trello:'या बोर्डमधील ' + cards.length + ' cards मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,trello:(e as Error).message})); }
    finally { setBusy(null); }
  };

  const refreshGoogleKeepNotes = async () => {
    setBusy('google_keep');
    try {
      const notes = await fetchGoogleKeepNotes(50, actionValues.google_keep?.query || '');
      setGoogleKeepNotes(notes);
      setNotice((p) => ({...p,google_keep:'Google Keep मधील ' + notes.length + ' notes मिळाल्या.'}));
    } catch (e) { setNotice((p) => ({...p,google_keep:(e as Error).message})); }
    finally { setBusy(null); }
  };

  const refreshMicrosoftTodoTasks = async () => {
    setBusy('microsoft_todo');
    try {
      const tasks = await fetchMicrosoftTodoTasks(50, actionValues.microsoft_todo?.query || '');
      setMicrosoftTodoTasks(tasks);
      setNotice((p) => ({...p,microsoft_todo:'Microsoft To Do मधील ' + tasks.length + ' tasks मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,microsoft_todo:(e as Error).message})); }
    finally { setBusy(null); }
  };

  const refreshTodoistTasks = async () => {
    setBusy('todoist');
    try { const result = await fetchTodoistTasks(50, actionValues.todoist?.query || ''); setTodoistTasks(result.tasks); setTodoistHasMore(result.has_more);
      setNotice((p) => ({...p,todoist:'Todoist मधील ' + result.tasks.length + ' tasks मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,todoist:(e as Error).message})); }
    finally { setBusy(null); }
  };

  const refreshAsanaTasks = async () => {
    setBusy('asana');
    try {
      const tasks = await fetchAsanaTasks(50);
      setAsanaTasks(tasks);
      setNotice((p) => ({...p,asana:'Asana मधील ' + tasks.length + ' अपूर्ण tasks मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,asana:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const createAsanaTaskFromForm = async () => {
    const title = actionValues.asana?.title || '';
    const notes = actionValues.asana?.notes || '';
    const due_on = actionValues.asana?.due_on || '';
    if (!title.trim()) { setNotice((p) => ({...p,asana:'Task चे नाव भरा.'})); return; }
    if (!window.confirm('हा task Asana मध्ये तयार करायचा आहे का?')) return;
    setBusy('asana');
    try {
      const task = await createAsanaTask({title,notes,due_on:due_on || undefined});
      setNotice((p) => ({...p,asana:'Asana मध्ये "' + task.title + '" task तयार झाला.'}));
      await refreshAsanaTasks();
    } catch (e) { setNotice((p) => ({...p,asana:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshOutlookInbox = async () => {
    setBusy('microsoft_outlook');
    try {
      const messages = await fetchOutlookInbox(25);
      setOutlookMessages(messages);
      setNotice((p) => ({...p,microsoft_outlook:'Outlook inbox मधील ' + messages.length + ' ईमेल मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,microsoft_outlook:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshYouTube = async () => {
    setBusy('youtube');
    try {
      const [channel, uploads] = await Promise.all([fetchYouTubeChannel(), fetchYouTubeUploads(25)]);
      setYoutubeChannel(channel);
      setYoutubeVideos(uploads.videos);
      setNotice((p) => ({...p,youtube:channel ? 'YouTube channel आणि ' + uploads.videos.length + ' व्हिडिओ मिळाले.' : 'या Google खात्यावर YouTube channel उपलब्ध नाही.'}));
    } catch (e) { setNotice((p) => ({...p,youtube:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshGoogleTasks = async () => {
    setBusy('google_tasks');
    try {
      const tasks = await fetchGoogleTasks();
      setGoogleTasks(tasks);
      setNotice((p) => ({...p,google_tasks:'Google Tasks मधील ' + tasks.length + ' कामे मिळाली.'}));
    } catch (e) {
      setNotice((p) => ({...p,google_tasks:(e as Error).message}));
    } finally { setBusy(null); }
  };
  const createTask = async () => {
    const title = actionValues.google_tasks?.title || '';
    if (!title.trim()) { setNotice((p) => ({...p,google_tasks:'कामाचे नाव लिहा.'})); return; }
    setBusy('google_tasks');
    try {
      await createGoogleTask({title, notes: actionValues.google_tasks?.notes || undefined,
        due: actionValues.google_tasks?.due ? actionValues.google_tasks.due + 'T23:59:00+05:30' : undefined});
      setNotice((p) => ({...p,google_tasks:'Google Tasks मध्ये काम तयार झाले.'}));
      setActionValues((p) => ({...p,google_tasks:{}}));
      const tasks = await fetchGoogleTasks(); setGoogleTasks(tasks);
    } catch (e) { setNotice((p) => ({...p,google_tasks:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshGoogleSheet = async () => {
    const spreadsheet_id = actionValues.google_sheets?.spreadsheet_id || '';
    const range = actionValues.google_sheets?.range || 'Sheet1!A1:D20';
    if (!spreadsheet_id.trim()) { setNotice((p) => ({...p,google_sheets:'Google Sheet ID भरा.'})); return; }
    setBusy('google_sheets');
    try {
      const result = await fetchGoogleSheetValues(spreadsheet_id, range);
      setGoogleSheetValues(result.values);
      setNotice((p) => ({...p,google_sheets:result.values.length + ' ओळी मिळाल्या.'}));
    } catch (e) { setNotice((p) => ({...p,google_sheets:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const addGoogleSheetRow = async () => {
    const spreadsheet_id = actionValues.google_sheets?.spreadsheet_id || '';
    const range = actionValues.google_sheets?.range || 'Sheet1!A:D';
    const raw = actionValues.google_sheets?.values || '';
    if (!spreadsheet_id.trim() || !raw.trim()) { setNotice((p) => ({...p,google_sheets:'Sheet ID आणि row values भरा.'})); return; }
    if (!window.confirm('ही नवीन ओळ Google Sheet मध्ये जोडायची आहे का?')) return;
    setBusy('google_sheets');
    try {
      const result = await appendGoogleSheetRow({spreadsheet_id, range, values:raw.split(',').map((value) => value.trim())});
      setNotice((p) => ({...p,google_sheets:'नोंद जोडली: ' + result.updated_range}));
      setActionValues((p) => ({...p,google_sheets:{...(p.google_sheets || {}),values:''}}));
      await refreshGoogleSheet();
    } catch (e) { setNotice((p) => ({...p,google_sheets:(e as Error).message})); }
    finally { setBusy(null); }
  };

  const githubRepository = () => (actionValues.github?.repository || '').trim();
  const refreshGitHubRepositories = async () => {
    setBusy('github');
    try {
      const repos = await fetchGitHubRepositories();
      setGithubRepos(repos);
      setNotice((p) => ({...p,github:repos.length + ' repositories मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,github:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshGitHubIssues = async () => {
    const repo = githubRepository();
    if (!repo) { setNotice((p) => ({...p,github:'Repository owner/name भरा.'})); return; }
    setBusy('github');
    try {
      const issues = await fetchGitHubIssues(repo);
      setGithubIssues(issues);
      setNotice((p) => ({...p,github:issues.length + ' open Issues मिळाल्या.'}));
    } catch (e) { setNotice((p) => ({...p,github:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshGitHubPulls = async () => {
    const repo = githubRepository();
    if (!repo) { setNotice((p) => ({...p,github:'Repository owner/name भरा.'})); return; }
    setBusy('github');
    try {
      const pulls = await fetchGitHubPullRequests(repo);
      setGithubPulls(pulls);
      setNotice((p) => ({...p,github:pulls.length + ' Pull Requests मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,github:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const refreshGitHubRuns = async () => {
    const repo = githubRepository();
    if (!repo) { setNotice((p) => ({...p,github:'Repository owner/name भरा.'})); return; }
    setBusy('github');
    try {
      const runs = await fetchGitHubWorkflowRuns(repo);
      setGithubRuns(runs);
      setNotice((p) => ({...p,github:runs.length + ' CI runs मिळाले.'}));
    } catch (e) { setNotice((p) => ({...p,github:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const addGitHubIssue = async () => {
    const repository = githubRepository();
    const title = actionValues.github?.title || '';
    const body = actionValues.github?.body || '';
    if (!repository || !title.trim()) { setNotice((p) => ({...p,github:'Repository आणि Issue शीर्षक भरा.'})); return; }
    if (!window.confirm('ही Issue GitHub repository मध्ये तयार करायची आहे का?')) return;
    setBusy('github');
    try {
      const issue = await createGitHubIssue({repository,title,body});
      setNotice((p) => ({...p,github:'Issue #' + issue.number + ' तयार झाली.'}));
      setActionValues((p) => ({...p,github:{...(p.github || {}),title:'',body:''}}));
      const issues = await fetchGitHubIssues(repository);
      setGithubIssues(issues);
    } catch (e) { setNotice((p) => ({...p,github:(e as Error).message})); }
    finally { setBusy(null); }
  };

  const startGooglePhotosPicker = async () => {
    setBusy('google_photos'); setPickedPhotos([]); setPhotosReady(false);
    try { const session = await createGooglePhotosPickerSession(50); setPhotosSession(session); setNotice((p) => ({...p,google_photos:'Google Photos निवड सत्र तयार झाले. खालील दुव्यावर फोटो निवडा.'})); }
    catch (e) { setNotice((p) => ({...p,google_photos:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const checkGooglePhotosPicker = async () => {
    if (!photosSession) return;
    setBusy('google_photos');
    try {
      const status = await getGooglePhotosPickerSession(photosSession.session_id);
      setPhotosReady(status.media_items_set);
      if (status.media_items_set) { const media = await fetchGooglePickedMedia(photosSession.session_id); setPickedPhotos(media); setNotice((p) => ({...p,google_photos:media.length + ' निवडलेले फोटो/व्हिडिओ मिळाले.'})); }
      else setNotice((p) => ({...p,google_photos:'अजून निवड पूर्ण झालेली नाही. Google Photos मध्ये Done केल्यानंतर पुन्हा तपासा.'}));
    } catch (e) { setNotice((p) => ({...p,google_photos:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const closeGooglePhotosPicker = async () => {
    if (!photosSession) return;
    setBusy('google_photos');
    try { await deleteGooglePhotosPickerSession(photosSession.session_id); setPhotosSession(null); setPhotosReady(false); setPickedPhotos([]); setNotice((p) => ({...p,google_photos:'Google Photos निवड सत्र हटवले.'})); }
    catch (e) { setNotice((p) => ({...p,google_photos:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const [jiraIssues, setJiraIssues] = useState<Array<{id:string;key:string;summary:string;project:string;status:string;issue_type:string;priority:string;updated?:string;created?:string;due_date?:string;url:string}>>([]);
  const refreshJiraIssues = async () => {
    setBusy('jira');
    try { const rows = await fetchJiraIssues(50); setJiraIssues(rows); setNotice((p) => ({...p,jira:rows.length + ' Jira issues मिळाले.'})); }
    catch(e) { setNotice((p) => ({...p,jira:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const [notionPages, setNotionPages] = useState<Array<{id:string;title:string;url:string;last_edited_time?:string}>>([]);
  const [notionQuery, setNotionQuery] = useState('');
  const refreshNotionPages = async () => {
    setBusy('notion');
    try { const rows = await fetchNotionPages(50, notionQuery); setNotionPages(rows); setNotice((p) => ({...p,notion:rows.length + ' Notion pages मिळाली.'})); }
    catch(e) { setNotice((p) => ({...p,notion:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const [evernoteQuery,setEvernoteQuery]=useState('');
  const [evernoteNotes,setEvernoteNotes]=useState<Array<{id:string;title:string;content:string;tags:string[]}>>([]);
  const refreshEvernoteNotes=async()=>{setBusy('evernote');try{const rows=await searchEvernoteNotes(evernoteQuery);setEvernoteNotes(rows);setNotice(p=>({...p,evernote:rows.length+' Evernote notes सापडल्या.'}));}catch(e){setNotice(p=>({...p,evernote:(e as Error).message}));}finally{setBusy(null);}};
  const importEvernoteFile=async(file?:File)=>{if(!file)return;setBusy('evernote');try{const result=await importEvernoteArchive(file.name,await file.text());setNotice(p=>({...p,evernote:result.message}));await refreshEvernoteNotes();}catch(e){setNotice(p=>({...p,evernote:(e as Error).message}));setBusy(null);}};
  const [linearIssues, setLinearIssues] = useState<Array<{id:string;identifier:string;title:string;url:string;priority?:number|null;status:string;team:string;team_key:string;project:string;due_date?:string|null;updated_at?:string}>>([]);
  const refreshLinearIssues = async () => {
    setBusy('linear');
    try { const rows = await fetchLinearIssues(50); setLinearIssues(rows); setNotice((p) => ({...p,linear:rows.length + ' Linear issues मिळाले.'})); }
    catch(e) { setNotice((p) => ({...p,linear:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const [spotifyPlaylists, setSpotifyPlaylists] = useState<Array<{id:string;name:string;description?:string;track_count:number;public?:boolean|null;owner?:string;url?:string}>>([]);
  const refreshSpotifyPlaylists = async () => {
    setBusy('spotify');
    try { const rows = await fetchSpotifyPlaylists(50); setSpotifyPlaylists(rows); setNotice((p) => ({...p,spotify:rows.length + ' playlists मिळाल्या.'})); }
    catch(e) { setNotice((p) => ({...p,spotify:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const [homeAssistantPlayers, setHomeAssistantPlayers] = useState<Array<{entity_id:string;name:string;state:string;source_list:string[];volume_level:number|null}>>([]);
  const [homeAssistantEntity, setHomeAssistantEntity] = useState('');
  const [homeAssistantVolume, setHomeAssistantVolume] = useState(0.3);
  const refreshHomeAssistantPlayers = async () => {
    setBusy('home_assistant');
    try { const players = await fetchHomeAssistantMediaPlayers(); setHomeAssistantPlayers(players); if (!homeAssistantEntity && players.length) setHomeAssistantEntity(players[0].entity_id); setNotice((p) => ({...p,home_assistant:players.length ? 'TV devices मिळाली.' : 'Home Assistant मध्ये media_player device सापडली नाही.'})); }
    catch(e) { setNotice((p) => ({...p,home_assistant:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const runHomeAssistantTv = async (action:'turn_on'|'turn_off'|'media_play_pause'|'volume_set'|'select_source', extra:Record<string,unknown>={}) => {
    if (!homeAssistantEntity) { setNotice((p) => ({...p,home_assistant:'आधी TV निवडा.'})); return; }
    const actionLabels = {turn_on:'TV चालू',turn_off:'TV बंद',media_play_pause:'Play / Pause',volume_set:'आवाज बदलणे',select_source:'TV App / Input बदलणे'};
    if (!window.confirm(`तुम्हाला ${homeAssistantEntity} वर "${actionLabels[action]}" आदेश पाठवायचा आहे का?`)) return;
    setBusy('home_assistant');
    try { await controlHomeAssistantTv({entity_id:homeAssistantEntity,action,...extra} as {entity_id:string;action:'turn_on'|'turn_off'|'media_play_pause'|'volume_set'|'select_source';volume_level?:number;source?:string}); setNotice((p) => ({...p,home_assistant:'TV आदेश पाठवला.'})); }
    catch(e) { setNotice((p) => ({...p,home_assistant:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const [personalWhatsAppNumber, setPersonalWhatsAppNumber] = useState('');
  const [personalWhatsAppText, setPersonalWhatsAppText] = useState('');
  const [personalWhatsAppError, setPersonalWhatsAppError] = useState('');
  const load = useCallback(() => { fetchServiceConnectors().then(setItems).catch(() => setItems([])); }, []);
  useEffect(() => { load(); }, [load]);

  const fields: Record<string, Array<{key:string;label:string;type?:string}>> = {
    google_maps: [{key:'api_key',label:'Google Maps API Key',type:'password'}],
    home_assistant: [{key:'base_url',label:'Home Assistant URL'}, {key:'token',label:'Long-lived access token',type:'password'}],
    whatsapp: [{key:'access_token',label:'WhatsApp Cloud API access token',type:'password'}, {key:'phone_number_id',label:'Phone Number ID'}],
    twilio: [{key:'account_sid',label:'Twilio Account SID'}, {key:'auth_token',label:'Twilio Auth Token',type:'password'}],
    icloud: [{key:'apple_id',label:'Apple ID'}, {key:'app_specific_password',label:'iCloud app-specific password',type:'password'}],
    zapier: [{key:'webhook_url',label:'Zapier Catch Hook URL',type:'password'}],
  };
  const oauth = (id:string) => async () => {
    setBusy(id); setNotice({});
    try { const url = await startServiceConnectorOAuth(id); window.location.assign(url); }
    catch (e) { setNotice((p) => ({...p,[id]:(e as Error).message})); setBusy(null); }
  };
  const save = (id:string) => async () => {
    setBusy(id);
    try {
      await saveServiceConnectorCredentials(id, values[id] || {});
      const result = await testServiceConnector(id);
      setNotice((p) => ({...p,[id]:result.success ? 'Connection test passed.' : 'Saved, but provider rejected the connection (' + result.status_code + ').'}));
      load();
    } catch(e) { setNotice((p) => ({...p,[id]:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const test = (id:string) => async () => {
    setBusy(id);
    try { const r = await testServiceConnector(id); setNotice((p) => ({...p,[id]:r.success ? 'Connection test passed.' : 'Provider rejected the connection (' + r.status_code + ').'})); }
    catch(e) { setNotice((p) => ({...p,[id]:(e as Error).message})); }
    finally { setBusy(null); }
  };
  const disconnect = (id:string) => async () => {
    setBusy(id);
    try { await disconnectServiceConnector(id); setNotice((p) => ({...p,[id]:'Disconnected.'})); load(); }
    catch(e) { setNotice((p) => ({...p,[id]:(e as Error).message})); }
    finally { setBusy(null); }
  };

  return (
    <section style={{ marginTop: 22 }}>
      <div style={{ fontSize: 11, color: 'var(--color-text-secondary)', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 8, fontWeight: 700 }}>
        Personal service connectors
      </div>
      <p style={{ fontSize: 11, color: 'var(--color-text-secondary)', marginBottom: 10 }}>
        Authorize accounts or enter API credentials here. Secrets are saved locally and never shown in status responses.
      </p>
      <div style={{ border: '1px solid var(--color-border)', borderRadius: 8, padding: 11, marginBottom: 10, background: 'var(--color-bg-secondary)' }}>
        <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>Regular WhatsApp app</div>
        <p style={{ fontSize: 10, color: 'var(--color-text-secondary)', marginBottom: 8 }}>
          Opens the installed WhatsApp app (or WhatsApp Web) with a recipient and draft message. You review and send it yourself; SHIVAM does not read personal chats or send in the background.
        </p>
        <input aria-label="WhatsApp recipient number" inputMode="tel" placeholder="Recipient number with country code, e.g. 919876543210" value={personalWhatsAppNumber} onChange={(e) => { setPersonalWhatsAppNumber(e.target.value); setPersonalWhatsAppError(''); }} style={{ display: 'block', width: '100%', marginBottom: 7, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)', boxSizing: 'border-box' }} />
        <textarea aria-label="Regular WhatsApp draft message" placeholder="Message to review in WhatsApp" value={personalWhatsAppText} onChange={(e) => setPersonalWhatsAppText(e.target.value)} style={{ display: 'block', width: '100%', minHeight: 58, marginBottom: 7, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)', boxSizing: 'border-box' }} />
        <button onClick={() => {
          const number = personalWhatsAppNumber.replace(/[^0-9]/g, '');
          if (number.length < 8 || number.length > 15) {
            setPersonalWhatsAppError('Enter a valid international phone number (8–15 digits).');
            return;
          }
          if (!personalWhatsAppText.trim() || personalWhatsAppText.length > 4096) {
            setPersonalWhatsAppError('Enter a message between 1 and 4096 characters.');
            return;
          }
          window.location.assign('https://wa.me/' + number + '?text=' + encodeURIComponent(personalWhatsAppText.trim()));
        }} disabled={!personalWhatsAppNumber.trim() || !personalWhatsAppText.trim()} style={{ fontSize: 10, padding: '5px 10px' }}>
          Open WhatsApp with draft
        </button>
        {personalWhatsAppError && <div role="alert" style={{ fontSize: 10, color: 'var(--color-error)', marginTop: 6 }}>{personalWhatsAppError}</div>}
      </div>
      <div style={{ border: '1px solid var(--color-border)', borderRadius: 8, padding: 11, marginBottom: 10 }}>
        <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>WhatsApp Business app — Coexistence</div>
        <div style={{ fontSize: 10, color: 'var(--color-text-secondary)' }}>
          Setup pending: Meta Tech Provider/Solution Partner eligibility, an approved Embedded Signup configuration, and a verified webhook are required before an existing Business app number can be linked alongside Cloud API. This is not shown as connected until Meta onboarding succeeds.
        </div>
      </div>
      <div style={{ border: '1px solid var(--color-border)', borderRadius: 8, padding: 11, marginBottom: 10, background: 'var(--color-bg-secondary)' }}>
      <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 5 }}>Evernote notes — ENEX import (read-only)</div>
        <p style={{ fontSize: 10, color: 'var(--color-text-secondary)', marginBottom: 8 }}>Evernote मधून Export Notes करून .enex फाइल निवडा. नोंदी SHIVAM मध्ये स्थानिकरीत्या साठवल्या जातील; मूळ Evernote खाते बदलले जाणार नाही.</p>
        <input aria-label="Evernote ENEX archive" type="file" accept=".enex,application/xml,text/xml" onChange={(e)=>{const file=e.target.files?.[0];void importEvernoteFile(file);e.currentTarget.value='';}} style={{fontSize:10,marginBottom:8,maxWidth:'100%'}} />
        <div style={{display:'flex',gap:6}}><input aria-label="Search imported Evernote notes" value={evernoteQuery} onChange={(e)=>setEvernoteQuery(e.target.value)} placeholder="आयात केलेल्या Evernote notes शोधा" style={{flex:1,minWidth:0,fontSize:10,padding:'6px 8px',border:'1px solid var(--color-border)',borderRadius:5,background:'var(--color-bg)'}}/><button onClick={refreshEvernoteNotes} disabled={busy==='evernote'} style={{fontSize:10,padding:'5px 10px'}}>शोधा</button></div>
        {evernoteNotes.length>0&&<div style={{display:'grid',gap:6,marginTop:8,fontSize:10}}>{evernoteNotes.map(note=><div key={note.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}><strong>{note.title}</strong><div style={{color:'var(--color-text-secondary)',whiteSpace:'pre-wrap'}}>{note.content.slice(0,500)}</div>{note.tags?.length>0&&<div>Tags: {note.tags.join(', ')}</div>}</div>)}</div>}
        {notice.evernote&&<div role="status" style={{fontSize:10,marginTop:6,color:'var(--color-text-secondary)'}}>{notice.evernote}</div>}
      </div>
      <div style={{ display: 'grid', gap: 8 }}>
        {items.map((item) => {
          const manual = fields[item.id] || [];
          return (
            <div key={item.id} style={{ border: '1px solid var(--color-border)', borderRadius: 8, padding: 11, background: 'var(--color-bg-secondary)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 12, fontWeight: 600 }}>{item.name}</div>
                  <div style={{ fontSize: 10, color: item.configured ? 'var(--color-success)' : 'var(--color-text-tertiary)' }}>
                    {item.configured ? 'Credentials saved' : item.setup_required ? 'Server OAuth setup required' : 'Not connected'}
                  </div>
                </div>
                {item.configured && <button onClick={test(item.id)} disabled={busy === item.id} style={{ fontSize: 10, padding: '4px 8px' }}>Test</button>}
                {item.configured && <button onClick={disconnect(item.id)} disabled={busy === item.id} style={{ fontSize: 10, padding: '4px 8px' }}>Disconnect</button>}
                {!manual.length && !item.configured && (
                  <button onClick={oauth(item.id)} disabled={busy === item.id || item.setup_required} style={{ fontSize: 10, padding: '4px 10px', opacity: item.setup_required ? .45 : 1 }}>
                    {busy === item.id ? 'Opening…' : 'Connect account'}
                  </button>
                )}
              </div>
              {manual.length > 0 && !item.configured && (
                <div style={{ display: 'grid', gap: 7, marginTop: 9 }}>
                  {manual.map((field) => (
                    <label key={field.key} style={{ fontSize: 10, color: 'var(--color-text-secondary)' }}>
                      {field.label}
                      <input type={field.type || 'text'} value={values[item.id]?.[field.key] || ''} onChange={(e) => setValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),[field.key]:e.target.value}}))}
                        style={{ display: 'block', width: '100%', marginTop: 3, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)', boxSizing: 'border-box' }} />
                    </label>
                  ))}
                  <button onClick={save(item.id)} disabled={busy === item.id || manual.some((f) => !values[item.id]?.[f.key]?.trim())} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                    {busy === item.id ? 'Saving…' : 'Save & Test'}
                  </button>
                </div>
              )}
              {item.configured && item.id === 'home_assistant' && (
                <div style={{display:'grid',gap:7,marginTop:10,paddingTop:9,borderTop:'1px solid var(--color-border)'}}>
                  <button onClick={refreshHomeAssistantPlayers} disabled={busy==='home_assistant'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>TV devices शोधा</button>
                  {homeAssistantPlayers.length>0 && <>
                    <select aria-label="Home Assistant TV" value={homeAssistantEntity} onChange={(e)=>setHomeAssistantEntity(e.target.value)} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}}>
                      {homeAssistantPlayers.map(player=><option key={player.entity_id} value={player.entity_id}>{player.name} · {player.state}</option>)}
                    </select>
                    <div style={{display:'flex',flexWrap:'wrap',gap:6}}>
                      <button onClick={()=>runHomeAssistantTv('turn_on')} disabled={busy==='home_assistant'}>TV चालू</button>
                      <button onClick={()=>runHomeAssistantTv('turn_off')} disabled={busy==='home_assistant'}>TV बंद</button>
                      <button onClick={()=>runHomeAssistantTv('media_play_pause')} disabled={busy==='home_assistant'}>Play / Pause</button>
                    </div>
                    <label style={{fontSize:10,color:'var(--color-text-secondary)'}}>आवाज: {Math.round(homeAssistantVolume*100)}%
                      <input aria-label="TV volume" type="range" min="0" max="1" step="0.05" value={homeAssistantVolume} onChange={(e)=>setHomeAssistantVolume(Number(e.target.value))} style={{display:'block',width:'100%'}} />
                    </label>
                    <button onClick={()=>runHomeAssistantTv('volume_set',{volume_level:homeAssistantVolume})} disabled={busy==='home_assistant'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>आवाज सेट करा</button>
                    {(homeAssistantPlayers.find(p=>p.entity_id===homeAssistantEntity)?.source_list?.length ?? 0)>0 && <select aria-label="TV source" defaultValue="" onChange={(e)=>{if(e.target.value)void runHomeAssistantTv('select_source',{source:e.target.value});}} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}}>
                      <option value="">TV App / Input निवडा</option>
                      {homeAssistantPlayers.find(p=>p.entity_id===homeAssistantEntity)?.source_list?.map(source=><option key={source} value={source}>{source}</option>)}
                    </select>}
                  </>}
                  {notice.home_assistant&&<div role="status" style={{fontSize:10,color:'var(--color-text-secondary)'}}>{notice.home_assistant}</div>}
                  <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>TV आणि SHIVAM/Home Assistant एकाच नेटवर्कवर असणे आवश्यक असू शकते. उपलब्ध क्रिया TV integration वर अवलंबून आहेत.</span>
                </div>
              )}
              {item.configured && item.id === 'google_maps' && (
                <div style={{ display: 'grid', gap: 7, marginTop: 10, paddingTop: 9, borderTop: '1px solid var(--color-border)' }}>
                  <input aria-label="Google Maps address" placeholder="पत्ता किंवा ठिकाण शोधा (उदा. Sitabuldi, Nagpur)" value={actionValues.google_maps?.address || ''} onChange={(e) => setActionValues((p) => ({...p,google_maps:{...(p.google_maps || {}),address:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                  <button onClick={searchGoogleMaps} disabled={busy === 'google_maps' || !actionValues.google_maps?.address?.trim()} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                    {busy === 'google_maps' ? 'शोधत आहे…' : 'Google Maps मध्ये ठिकाण शोधा'}
                  </button>
                  {mapsResult && <div style={{ display: 'grid', gap: 4, fontSize: 10 }}>
                    <strong>{mapsResult.formatted_address}</strong>
                    <span>Latitude: {mapsResult.latitude} · Longitude: {mapsResult.longitude}</span>
                    <a href={mapsResult.maps_url} target="_blank" rel="noreferrer" style={{ color: 'var(--color-accent)', overflowWrap: 'anywhere' }}>Google Maps मध्ये उघडा</a>
                  </div>}
                  <div style={{display:'grid',gap:6,borderTop:'1px solid var(--color-border)',paddingTop:8}}>
                    <strong style={{fontSize:11}}>प्रवासाचा मार्ग</strong>
                    <input aria-label="Google Maps destination" placeholder="अंतिम ठिकाण (उदा. Pune)" value={mapsDestination} onChange={(e)=>setMapsDestination(e.target.value)} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <select aria-label="Travel mode" value={mapsTravelMode} onChange={(e)=>setMapsTravelMode(e.target.value)} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}}>
                      <option value="driving">कार</option><option value="walking">पायी</option><option value="bicycling">सायकल</option><option value="transit">सार्वजनिक वाहतूक</option>
                    </select>
                    <button onClick={findGoogleMapsRoute} disabled={busy==='google_maps'||!actionValues.google_maps?.address?.trim()||!mapsDestination.trim()} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>मार्ग आणि वेळ शोधा</button>
                    {mapsRoute&&<div style={{display:'grid',gap:4,fontSize:10}}>
                      <strong>{mapsRoute.distance} · {mapsRoute.duration}</strong><span>{mapsRoute.summary}</span>
                      {mapsRoute.steps.slice(0,8).map((step,i)=><span key={i}>{i+1}. {step.instruction.replace(/<[^>]*>/g,'')} ({step.distance})</span>)}
                      <a href={mapsRoute.maps_url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>पूर्ण मार्ग Google Maps मध्ये उघडा</a>
                    </div>}
                  </div>
                  <div style={{display:'grid',gap:6,borderTop:'1px solid var(--color-border)',paddingTop:8}}>
                    <strong style={{fontSize:11}}>जवळची ठिकाणे</strong>
                    <select aria-label="Nearby place type" value={mapsPlaceType} onChange={(e)=>setMapsPlaceType(e.target.value)} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}}>
                      <option value="restaurant">रेस्टॉरंट</option><option value="hospital">रुग्णालय</option><option value="pharmacy">औषधालय</option><option value="gas_station">पेट्रोल पंप</option><option value="atm">ATM</option><option value="bank">बँक</option><option value="hotel">हॉटेल</option><option value="supermarket">सुपरमार्केट</option><option value="parking">पार्किंग</option><option value="tourist_attraction">पर्यटन स्थळ</option>
                    </select>
                    <button onClick={findGoogleMapsNearby} disabled={busy==='google_maps'||!mapsResult} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>जवळची ठिकाणे शोधा</button>
                    {mapsPlaces.map((place,i)=><div key={place.place_id||i} style={{display:'grid',gap:2,fontSize:10}}>
                      <strong>{place.name}{place.rating ? ' · ★ ' + place.rating : ''}</strong><span>{place.address}</span>
                      <a href={place.maps_url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>Maps मध्ये उघडा</a>
                    </div>)}
                  </div>
                </div>
              )}
              {item.configured && ['github','google_gmail','google_calendar','google_drive','google_contacts','google_tasks','google_sheets','google_photos','youtube','whatsapp','facebook_pages','instagram_business'].includes(item.id) && (
                <div style={{ display: 'grid', gap: 7, marginTop: 10, paddingTop: 9, borderTop: '1px solid var(--color-border)' }}>
                  {item.id === 'google_photos' && <>
                    {!photosSession && <button onClick={startGooglePhotosPicker} disabled={busy === 'google_photos'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                      {busy === 'google_photos' ? 'सत्र तयार होत आहे…' : 'Google Photos मधून फोटो निवडा'}
                    </button>}
                    {photosSession && <div style={{ display: 'grid', gap: 7, fontSize: 10 }}>
                      <a href={photosSession.picker_uri} target="_blank" rel="noreferrer" style={{ color: 'var(--color-accent)', overflowWrap: 'anywhere' }}>Google Photos उघडा आणि फोटो निवडा</a>
                      <span>सत्राची मुदत: {photosSession.polling_config?.timeoutIn || 'Google कडून ठरवली जाते'}</span>
                      <button onClick={checkGooglePhotosPicker} disabled={busy === 'google_photos'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>निवड पूर्ण झाली का तपासा</button>
                      {photosReady && <span>निवड पूर्ण झाली.</span>}
                      {pickedPhotos.map((photo) => <div key={photo.id} style={{ padding: 7, border: '1px solid var(--color-border)', borderRadius: 5 }}>
                        <strong>{photo.filename || photo.id}</strong><div>{photo.type} · {photo.mime_type}</div>
                        {photo.width && photo.height && <div>{photo.width} × {photo.height}</div>}
                      </div>)}
                      <button onClick={closeGooglePhotosPicker} disabled={busy === 'google_photos'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>निवड सत्र बंद करा</button>
                    </div>}
                  </>}
                  {item.id === 'microsoft_onedrive' && <>
                    <button onClick={refreshOneDriveFiles} disabled={busy === 'microsoft_onedrive'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>
                      {busy === 'microsoft_onedrive' ? 'OneDrive फाइल्स मिळवत आहे…' : 'OneDrive फाइल्स दाखवा'}
                    </button>
                    {oneDriveFiles.length > 0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {oneDriveFiles.map((file) => <div key={file.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <strong>{file.is_folder ? '📁 ' : '📄 '}{file.name}</strong>
                        <div>{file.is_folder ? 'फोल्डर' : file.mime_type || 'फाइल'} · {file.size} bytes</div>
                        {file.modified_at && <div>{new Date(file.modified_at).toLocaleString()}</div>}
                        {file.web_url && <a href={file.web_url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>OneDrive मध्ये उघडा</a>}
                      </div>)}
                    </div>}
                    <input aria-label="OneDrive file name" placeholder="फाइलचे नाव (उदा. notes.txt)" value={actionValues.microsoft_onedrive?.name || ''} onChange={(e) => setActionValues((p) => ({...p,microsoft_onedrive:{...(p.microsoft_onedrive || {}),name:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <textarea aria-label="OneDrive file content" placeholder="अपलोड करायचा मजकूर" value={actionValues.microsoft_onedrive?.content || ''} onChange={(e) => setActionValues((p) => ({...p,microsoft_onedrive:{...(p.microsoft_onedrive || {}),content:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={uploadOneDriveFile} disabled={busy === 'microsoft_onedrive'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>OneDrive वर मजकूर फाइल अपलोड करा</button>
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त root मधील फाइल metadata वाचतो. अपलोडपूर्वी पुष्टी घेतली जाते; सध्या फक्त UTF-8 मजकूर फाइल (कमाल 1 MB).</span>
                  </>}
                  {item.id === 'dropbox' && <>
                    <button onClick={refreshDropboxFiles} disabled={busy === 'dropbox'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>
                      {busy === 'dropbox' ? 'Dropbox फाइल्स मिळवत आहे…' : 'Dropbox फाइल्स दाखवा'}
                    </button>
                    {dropboxFiles.length > 0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {dropboxFiles.map((file) => <div key={file.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <strong>{file.is_folder ? '📁 ' : '📄 '}{file.name}</strong>
                        <div>{file.is_folder ? 'फोल्डर' : 'फाइल'} · {file.size} bytes</div>
                        {file.modified_at && <div>{new Date(file.modified_at).toLocaleString()}</div>}
                      </div>)}
                    </div>}
                    <input aria-label="Dropbox file name" placeholder="फाइलचे नाव (उदा. notes.txt)" value={actionValues.dropbox?.name || ''} onChange={(e) => setActionValues((p) => ({...p,dropbox:{...(p.dropbox || {}),name:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <textarea aria-label="Dropbox file content" placeholder="अपलोड करायचा मजकूर" value={actionValues.dropbox?.content || ''} onChange={(e) => setActionValues((p) => ({...p,dropbox:{...(p.dropbox || {}),content:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={uploadDropboxFile} disabled={busy === 'dropbox'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>Dropbox वर मजकूर फाइल अपलोड करा</button>
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त root मधील metadata वाचतो. अपलोडपूर्वी पुष्टी घेतली जाते; UTF-8 मजकूर फाइल कमाल 1 MB.</span>
                  </>}
                  {item.id === 'microsoft_todo' && <>
                    <input aria-label="Microsoft To Do task search" placeholder="कामे शोधा" value={actionValues.microsoft_todo?.query || ''} onChange={(e) => setActionValues((p) => ({...p,microsoft_todo:{...(p.microsoft_todo || {}),query:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={refreshMicrosoftTodoTasks} disabled={busy === 'microsoft_todo'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>{busy === 'microsoft_todo' ? 'Microsoft To Do tasks मिळवत आहे…' : 'Microsoft To Do tasks दाखवा'}</button>
                    {microsoftTodoTasks.map((task) => <div key={task.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5,fontSize:10}}><strong>{task.title}</strong><div>{task.list_name} · {task.is_completed ? 'पूर्ण' : 'बाकी'} · महत्त्व: {task.importance}{task.due ? ' · अंतिम तारीख: '+task.due : ''}</div>{task.description && <div>{task.description}</div>}</div>)}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त वाचन: यादी, कामे, स्थिती, महत्त्व आणि अंतिम तारीख. Microsoft खाते authorize करा.</span>
                  </>}
                  {item.id === 'zapier' && <>
                    <textarea aria-label="Zapier event message" placeholder="Zapier कडे पाठवायची माहिती" value={actionValues.zapier?.message || ''} onChange={(e) => setActionValues((p) => ({...p,zapier:{...(p.zapier || {}),message:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={sendZapierEvent} disabled={busy === 'zapier' || !actionValues.zapier?.message?.trim()} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>{busy === 'zapier' ? 'पाठवत आहे…' : 'Zapier Automation सुरू करा'}</button>
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>Zapier मधील Catch Hook URL आवश्यक. प्रत्येक event पाठवण्यापूर्वी पुष्टी घेतली जाते. SHIVAM फक्त hooks.zapier.com कडे HTTPS request पाठवतो.</span>
                  </>}
                  {item.id === 'trello' && <>
                    <input aria-label="Trello board search" placeholder="Board नाव शोधा" value={actionValues.trello?.query || ''} onChange={(e) => setActionValues((p) => ({...p,trello:{...(p.trello || {}),query:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={refreshTrelloBoards} disabled={busy === 'trello'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>{busy === 'trello' ? 'Trello boards मिळवत आहे…' : 'Trello boards दाखवा'}</button>
                    {trelloBoards.map((board) => <div key={board.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5,fontSize:10}}>
                      <strong>{board.name}</strong> <a href={board.url} target="_blank" rel="noreferrer">Trello मध्ये उघडा</a>
                      <button onClick={() => refreshTrelloCards(board.id)} disabled={busy === 'trello'} style={{display:'block',marginTop:5,fontSize:10,padding:'4px 8px'}}>या बोर्डचे cards दाखवा</button>
                    </div>)}
                    <input aria-label="Trello card search" placeholder="Card नाव किंवा मजकूर शोधा" value={actionValues.trello?.card_query || ''} onChange={(e) => setActionValues((p) => ({...p,trello:{...(p.trello || {}),card_query:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    {trelloCards.map((card) => <div key={card.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5,fontSize:10}}><strong>{card.name}</strong>{card.due && <div>अंतिम तारीख: {card.due}</div>}{card.description && <div>{card.description}</div>}<a href={card.url} target="_blank" rel="noreferrer">Card उघडा</a></div>)}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त वाचन: बोर्ड आणि cards. Trello API key/secret व खाते authorization आवश्यक; SHIVAM कोणतेही card बदलत नाही.</span>
                  </>}
                  {item.id === 'google_keep' && <>
                    <input aria-label="Google Keep note search" placeholder="नोट्सचा मजकूर किंवा शीर्षक शोधा" value={actionValues.google_keep?.query || ''} onChange={(e) => setActionValues((p) => ({...p,google_keep:{...(p.google_keep || {}),query:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={refreshGoogleKeepNotes} disabled={busy === 'google_keep'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>{busy === 'google_keep' ? 'Google Keep notes मिळवत आहे…' : 'Google Keep notes दाखवा'}</button>
                    {googleKeepNotes.map((note) => <div key={note.name} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5,fontSize:10}}><strong>{note.title || 'शीर्षक नसलेली नोट'}</strong>{note.content && <div style={{whiteSpace:'pre-wrap'}}>{note.content}</div>}</div>)}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त वाचन. Google Keep API साठी Google Workspace खाते आणि अधिकृत Keep API access आवश्यक आहे.</span>
                  </>}
                  {item.id === 'todoist' && <>
                    <input aria-label="Todoist task search" placeholder="Pending tasks शोधा" value={actionValues.todoist?.query || ''} onChange={(e) => setActionValues((p) => ({...p,todoist:{...(p.todoist || {}),query:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={refreshTodoistTasks} disabled={busy === 'todoist'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>{busy === 'todoist' ? 'Todoist tasks मिळवत आहे…' : 'Todoist tasks दाखवा'}</button>
                    {todoistTasks.map((task) => <div key={task.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5,fontSize:10}}><strong>{task.title}</strong><div>Priority: {task.priority} {task.due ? ' · अंतिम तारीख: '+task.due : ''}</div>{task.description && <div>{task.description}</div>}{task.url && <a href={task.url} target="_blank" rel="noreferrer">Todoist मध्ये उघडा</a>}</div>)}
                    {todoistHasMore && <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>अजून tasks आहेत; सुरक्षित मर्यादेमुळे या विनंतीत फक्त पहिली 10 पृष्ठे तपासली.</span>}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त वाचन: अपूर्ण tasks, शोध, अंतिम तारीख आणि priority. API token SHIVAM मध्ये जोडा.</span>
                  </>}
                  {item.id === 'asana' && <>
                    <button onClick={refreshAsanaTasks} disabled={busy === 'asana'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>
                      {busy === 'asana' ? 'Asana tasks मिळवत आहे…' : 'Asana tasks दाखवा'}
                    </button>
                    {asanaTasks.length > 0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {asanaTasks.map((task) => <div key={task.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <strong>{task.title}</strong>
                        {task.due_on && <div>अंतिम तारीख: {task.due_on}</div>}
                        {task.notes && <div>{task.notes}</div>}
                        {task.url && <a href={task.url} target="_blank" rel="noreferrer">Asana मध्ये उघडा</a>}
                      </div>)}
                    </div>}
                    <input aria-label="Asana task title" placeholder="नवीन task चे नाव" value={actionValues.asana?.title || ''} onChange={(e) => setActionValues((p) => ({...p,asana:{...(p.asana || {}),title:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <textarea aria-label="Asana task notes" placeholder="Task ची नोंद (ऐच्छिक)" value={actionValues.asana?.notes || ''} onChange={(e) => setActionValues((p) => ({...p,asana:{...(p.asana || {}),notes:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <input aria-label="Asana task due date" type="date" value={actionValues.asana?.due_on || ''} onChange={(e) => setActionValues((p) => ({...p,asana:{...(p.asana || {}),due_on:e.target.value}}))} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <button onClick={createAsanaTaskFromForm} disabled={busy === 'asana'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>Asana मध्ये task तयार करा</button>
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>पहिल्या workspace मधील तुमचे अपूर्ण tasks दाखवतो. नवीन task तयार करण्यापूर्वी पुष्टी घेतली जाते.</span>
                  </>}
                  {item.id === 'jira' && <>
                    <button onClick={refreshJiraIssues} disabled={busy === 'jira'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>
                      {busy === 'jira' ? 'Jira issues मिळवत आहे…' : 'माझे Jira issues दाखवा'}
                    </button>
                    {jiraIssues.length > 0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {jiraIssues.map((issue) => <div key={issue.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <a href={issue.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}><strong>{issue.key}</strong> · {issue.summary}</a>
                        <div>{issue.project}{issue.status ? ' · ' + issue.status : ''}{issue.priority ? ' · ' + issue.priority : ''}</div>
                        {issue.due_date && <div>अंतिम तारीख: {issue.due_date}</div>}
                        {issue.updated && <div>अपडेट: {new Date(issue.updated).toLocaleDateString()}</div>}
                      </div>)}
                    </div>}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त तुमच्या Jira खात्याला assign झालेले issues वाचले जातात. SHIVAM issue तयार किंवा बदलत नाही.</span>
                  </>}
                  {item.id === 'notion' && <>
                    <input value={notionQuery} onChange={(e) => setNotionQuery(e.target.value)} placeholder="Notion pages शोधा (ऐच्छिक)" maxLength={200} style={{fontSize:10,padding:'6px 8px',border:'1px solid var(--color-border)',borderRadius:5,background:'var(--color-bg-secondary)'}} />
                    <button onClick={refreshNotionPages} disabled={busy === 'notion'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>
                      {busy === 'notion' ? 'Notion pages मिळवत आहे…' : 'माझ्या Notion pages दाखवा'}
                    </button>
                    {notionPages.length > 0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {notionPages.map((item) => <div key={item.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <a href={item.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>{item.title}</a>
                        {item.last_edited_time && <div>शेवटचा बदल: {new Date(item.last_edited_time).toLocaleDateString()}</div>}
                      </div>)}
                    </div>}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त Notion integration सोबत share केलेली pages वाचली जातात. SHIVAM pages तयार किंवा बदलत नाही.</span>
                  </>}
                  {item.id === 'linear' && <>
                    <button onClick={refreshLinearIssues} disabled={busy === 'linear'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>
                      {busy === 'linear' ? 'Linear issues मिळवत आहे…' : 'माझे Linear issues दाखवा'}
                    </button>
                    {linearIssues.length > 0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {linearIssues.map((issue) => <div key={issue.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <a href={issue.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}><strong>{issue.identifier}</strong> · {issue.title}</a>
                        <div>{issue.team}{issue.project ? ' · ' + issue.project : ''}{issue.status ? ' · ' + issue.status : ''}</div>
                        {issue.due_date && <div>अंतिम तारीख: {issue.due_date}</div>}
                        {issue.updated_at && <div>अपडेट: {new Date(issue.updated_at).toLocaleDateString()}</div>}
                      </div>)}
                    </div>}
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>फक्त तुमच्या Linear खात्याला assign झालेले issues वाचले जातात. SHIVAM issue तयार किंवा बदलत नाही.</span>
                  </>}
                  {item.id === 'spotify' && <>
                    <button onClick={refreshSpotifyPlaylists} disabled={busy === 'spotify'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                      {busy === 'spotify' ? 'Spotify playlists मिळवत आहे…' : 'माझ्या Spotify playlists दाखवा'}
                    </button>
                    {spotifyPlaylists.length > 0 && <div style={{ display: 'grid', gap: 6, fontSize: 10 }}>
                      {spotifyPlaylists.map((playlist) => <div key={playlist.id} style={{ padding: 7, border: '1px solid var(--color-border)', borderRadius: 5 }}>
                        {playlist.url ? <a href={playlist.url} target="_blank" rel="noreferrer" style={{ color: 'var(--color-accent)' }}>{playlist.name}</a> : <strong>{playlist.name}</strong>}
                        <div>{playlist.track_count} tracks{playlist.owner ? ' · ' + playlist.owner : ''}{playlist.public === false ? ' · Private' : ''}</div>
                        {playlist.description && <div>{playlist.description}</div>}
                      </div>)}
                    </div>}
                    <span style={{ fontSize: 10, color: 'var(--color-text-secondary)' }}>फक्त playlists वाचल्या जातात. SHIVAM गाणी चालू, बदलू किंवा playlists edit करत नाही.</span>
                  </>}
                  {item.id === 'microsoft_outlook' && <>
                    <button onClick={refreshOutlookInbox} disabled={busy === 'microsoft_outlook'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                      {busy === 'microsoft_outlook' ? 'Outlook ईमेल मिळवत आहे…' : 'Outlook Inbox दाखवा'}
                    </button>
                    {outlookMessages.length > 0 && <div style={{ display: 'grid', gap: 7, fontSize: 10 }}>
                      {outlookMessages.map((mail) => <div key={mail.id} style={{ padding: 8, border: '1px solid var(--color-border)', borderRadius: 5, display: 'grid', gap: 3 }}>
                        <strong>{mail.subject}</strong>
                        <span>{mail.from_name} {mail.from_address ? '<' + mail.from_address + '>' : ''}</span>
                        {mail.received_at && <span>{new Date(mail.received_at).toLocaleString()}</span>}
                        {mail.preview && <span style={{ color: 'var(--color-text-secondary)' }}>{mail.preview}</span>}
                        <span>{mail.is_read ? 'वाचलेले' : 'न वाचलेले'}{mail.has_attachments ? ' · जोडपत्र आहे' : ''}</span>
                        {mail.web_link && <a href={mail.web_link} target="_blank" rel="noreferrer" style={{ color: 'var(--color-accent)' }}>Outlook मध्ये उघडा</a>}
                      </div>)}
                    </div>}
                    <span style={{ fontSize: 10, color: 'var(--color-text-secondary)' }}>फक्त Inbox वाचतो. ईमेल वाचलेले म्हणून चिन्हांकित, पाठवणे किंवा हटवणे होत नाही.</span>
                  </>}
                  {item.id === 'youtube' && <>
                    <button onClick={refreshYouTube} disabled={busy === 'youtube'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                      {busy === 'youtube' ? 'YouTube माहिती मिळवत आहे…' : 'माझे YouTube channel आणि व्हिडिओ दाखवा'}
                    </button>
                    {youtubeChannel && <div style={{ display: 'grid', gap: 4, fontSize: 10 }}>
                      <strong>{youtubeChannel.title}</strong>
                      <span>व्हिडिओ: {youtubeChannel.video_count} · Views: {youtubeChannel.view_count}{youtubeChannel.subscriber_count ? ' · Subscribers: ' + youtubeChannel.subscriber_count : ''}</span>
                    </div>}
                    {youtubeVideos.length > 0 && <div style={{ display: 'grid', gap: 6, fontSize: 10 }}>
                      {youtubeVideos.map((video) => <a key={video.id} href={video.url} target="_blank" rel="noreferrer" style={{ color: 'var(--color-accent)', overflowWrap: 'anywhere' }}>
                        {video.title}
                        {video.published_at && <span style={{ display: 'block', color: 'var(--color-text-secondary)' }}>{new Date(video.published_at).toLocaleDateString()}</span>}
                      </a>)}
                    </div>}
                    <span style={{ fontSize: 10, color: 'var(--color-text-secondary)' }}>फक्त स्वतःच्या channel वरील माहिती व uploads वाचले जातात; publish/edit/delete नाही.</span>
                  </>}
                  {item.id === 'google_tasks' && <>
                    <button onClick={refreshGoogleTasks} disabled={busy === 'google_tasks'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                      {busy === 'google_tasks' ? 'कामे मिळवत आहे…' : 'Google Tasks दाखवा'}
                    </button>
                    {googleTasks.length > 0 && <div style={{ display: 'grid', gap: 5, fontSize: 10 }}>
                      {googleTasks.map((task) => <div key={task.id} style={{ padding: 7, border: '1px solid var(--color-border)', borderRadius: 5 }}>
                        <strong>{task.title}</strong><div>{task.status === 'completed' ? 'पूर्ण' : 'बाकी'}</div>
                        {task.due && <div>मुदत: {new Date(task.due).toLocaleDateString()}</div>}
                        {task.notes && <div>{task.notes}</div>}
                      </div>)}
                    </div>}
                    <input aria-label="Task title" placeholder="नवीन काम" value={actionValues.google_tasks?.title || ''} onChange={(e) => setActionValues((p) => ({...p,google_tasks:{...(p.google_tasks || {}),title:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <textarea aria-label="Task notes" placeholder="कामाची नोंद (ऐच्छिक)" value={actionValues.google_tasks?.notes || ''} onChange={(e) => setActionValues((p) => ({...p,google_tasks:{...(p.google_tasks || {}),notes:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <input aria-label="Task due date" type="date" value={actionValues.google_tasks?.due || ''} onChange={(e) => setActionValues((p) => ({...p,google_tasks:{...(p.google_tasks || {}),due:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <button onClick={createTask} disabled={busy === 'google_tasks'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>Google Tasks मध्ये काम जोडा</button>
                  </>}
                  {item.id === 'google_sheets' && <>
                    <input aria-label="Google Sheet ID" placeholder="Google Sheet ID किंवा URL मधील ID" value={actionValues.google_sheets?.spreadsheet_id || ''} onChange={(e) => setActionValues((p) => ({...p,google_sheets:{...(p.google_sheets || {}),spreadsheet_id:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <input aria-label="Google Sheet range" placeholder="Sheet1!A1:D20" value={actionValues.google_sheets?.range || ''} onChange={(e) => setActionValues((p) => ({...p,google_sheets:{...(p.google_sheets || {}),range:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <button onClick={refreshGoogleSheet} disabled={busy === 'google_sheets'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>{busy === 'google_sheets' ? 'माहिती मिळवत आहे…' : 'Sheet मधील माहिती दाखवा'}</button>
                    {googleSheetValues.length > 0 && <div style={{ overflowX: 'auto', fontSize: 10 }}>
                      {googleSheetValues.map((row, index) => <div key={index} style={{ display: 'flex', gap: 8, padding: 5, borderBottom: '1px solid var(--color-border)' }}>{row.map((cell, cellIndex) => <span key={cellIndex} style={{ minWidth: 60 }}>{String(cell)}</span>)}</div>)}
                    </div>}
                    <input aria-label="Google Sheet row values" placeholder="नवीन ओळ: नाव, रक्कम, तारीख" value={actionValues.google_sheets?.values || ''} onChange={(e) => setActionValues((p) => ({...p,google_sheets:{...(p.google_sheets || {}),values:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <button onClick={addGoogleSheetRow} disabled={busy === 'google_sheets'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>Google Sheet मध्ये ओळ जोडा</button>
                    <span style={{ fontSize: 10, color: 'var(--color-text-secondary)' }}>फक्त दिलेल्या Sheet ID आणि range मध्ये माहिती वाचली/जोडली जाईल. ओळ जोडण्यापूर्वी पुष्टी विचारली जाईल.</span>
                  </>}
                  {item.id === 'github' && <>
                    <input aria-label="GitHub repository" placeholder="Repository: owner/name" value={actionValues.github?.repository || ''} onChange={(e) => setActionValues((p) => ({...p,github:{...(p.github || {}),repository:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <div style={{ display:'flex', flexWrap:'wrap', gap:6 }}>
                      <button onClick={refreshGitHubRepositories} disabled={busy === 'github'} style={{fontSize:10,padding:'5px 10px'}}>Repositories दाखवा</button>
                      <button onClick={refreshGitHubIssues} disabled={busy === 'github'} style={{fontSize:10,padding:'5px 10px'}}>Open Issues</button>
                      <button onClick={refreshGitHubPulls} disabled={busy === 'github'} style={{fontSize:10,padding:'5px 10px'}}>Pull Requests</button>
                      <button onClick={refreshGitHubRuns} disabled={busy === 'github'} style={{fontSize:10,padding:'5px 10px'}}>CI निकाल</button>
                    </div>
                    {githubRepos.length > 0 && <div style={{display:'grid',gap:5,fontSize:10}}>
                      <strong>Repositories</strong>
                      {githubRepos.map((repo) => <div key={repo.full_name}><a href={repo.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>{repo.full_name}</a> · {repo.private ? 'Private' : 'Public'}</div>)}
                    </div>}
                    {githubIssues.length > 0 && <div style={{display:'grid',gap:5,fontSize:10}}>
                      <strong>Issues</strong>
                      {githubIssues.map((issue) => <div key={issue.number}><a href={issue.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>#{issue.number} {issue.title}</a></div>)}
                    </div>}
                    {githubPulls.length > 0 && <div style={{display:'grid',gap:5,fontSize:10}}>
                      <strong>Pull Requests</strong>
                      {githubPulls.map((pr) => <div key={pr.number}><a href={pr.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>#{pr.number} {pr.title}</a> · {pr.draft ? 'Draft' : pr.state}</div>)}
                    </div>}
                    {githubRuns.length > 0 && <div style={{display:'grid',gap:5,fontSize:10}}>
                      <strong>CI runs</strong>
                      {githubRuns.map((run) => <div key={run.id}><a href={run.url} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>{run.name} #{run.run_number}</a> · {run.status}{run.conclusion ? ' / ' + run.conclusion : ''}</div>)}
                    </div>}
                    <input aria-label="GitHub issue title" placeholder="नवीन Issue शीर्षक" value={actionValues.github?.title || ''} onChange={(e) => setActionValues((p) => ({...p,github:{...(p.github || {}),title:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <textarea aria-label="GitHub issue description" placeholder="Issue चे वर्णन (ऐच्छिक)" value={actionValues.github?.body || ''} onChange={(e) => setActionValues((p) => ({...p,github:{...(p.github || {}),body:e.target.value}}))} style={{ minHeight:64,padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)' }} />
                    <button onClick={addGitHubIssue} disabled={busy === 'github'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>GitHub Issue तयार करा</button>
                    <span style={{fontSize:10,color:'var(--color-text-secondary)'}}>Issue तयार करण्यापूर्वी पुष्टी घेतली जाईल. Repository नाव owner/name स्वरूपात द्या.</span>
                  </>}
                  {item.id === 'google_contacts' && <>
                    <button onClick={refreshGoogleContacts} disabled={busy === 'google_contacts'} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                      {busy === 'google_contacts' ? 'संपर्क मिळवत आहे…' : 'Google Contacts दाखवा'}
                    </button>
                    {googleContacts.length > 0 && <div style={{ display: 'grid', gap: 7, fontSize: 10 }}>
                      {googleContacts.map((contact, index) => <div key={contact.resourceName || index} style={{ padding: 7, border: '1px solid var(--color-border)', borderRadius: 5 }}>
                        <strong>{contact.name || 'नाव उपलब्ध नाही'}</strong>
                        {contact.emails.map((email) => <div key={email}>{email}</div>)}
                        {contact.phones.map((phone) => <div key={phone}>{phone}</div>)}
                        {contact.organization && <div>{contact.organization}</div>}
                      </div>)}
                    </div>}
                  </>}
                  {item.id === 'google_drive' && <>
                    <input aria-label="Drive search" placeholder="फाइल नावाने शोधा" value={driveSearch} onChange={(e)=>setDriveSearch(e.target.value)} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <input aria-label="Drive folder ID" placeholder="Folder ID (ऐच्छिक)" value={driveFolderId} onChange={(e)=>setDriveFolderId(e.target.value)} style={{padding:'7px 8px',borderRadius:5,border:'1px solid var(--color-border)',background:'var(--color-bg)',color:'var(--color-text)'}} />
                    <div style={{display:'flex',gap:6,flexWrap:'wrap'}}>
                      <button onClick={()=>refreshDriveFiles()} disabled={busy==='google_drive'} style={{justifySelf:'start',fontSize:10,padding:'5px 10px'}}>फाइल शोधा</button>
                      {driveFolderId && <button onClick={()=>{setDriveFolderId('');void refreshDriveFiles('','');}} disabled={busy==='google_drive'}>मुख्य फोल्डर</button>}
                    </div>
                    {driveFiles.length>0 && <div style={{display:'grid',gap:6,fontSize:10}}>
                      {driveFiles.map(file=><div key={file.id} style={{padding:7,border:'1px solid var(--color-border)',borderRadius:5}}>
                        <div><strong>{file.name||file.id}</strong></div><div>{file.mimeType||'फाइल'} {file.size?('· '+file.size+' bytes'):''}</div>
                        {file.webViewLink && <a href={file.webViewLink} target="_blank" rel="noreferrer" style={{color:'var(--color-accent)'}}>Drive मध्ये उघडा</a>}
                        <button onClick={()=>saveGoogleDriveDownload(file.id)} disabled={busy==='google_drive'}>डाउनलोड</button>
                        {file.mimeType==='application/vnd.google-apps.folder' && <button onClick={()=>{setDriveFolderId(file.id);void refreshDriveFiles('',file.id);}}>फोल्डर उघडा</button>}
                      </div>)}
                      {driveNextPage && <button onClick={()=>refreshDriveFiles(driveNextPage)} disabled={busy==='google_drive'}>आणखी फाइल्स</button>}
                    </div>}
                    <input aria-label="Drive file name" placeholder="नवीन फाइलचे नाव (उदा. notes.txt)" value={actionValues[item.id]?.name || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),name:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <textarea aria-label="Drive file content" placeholder="फाइलमधील मजकूर" value={actionValues[item.id]?.content || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),content:e.target.value}}))} style={{ minHeight: 90, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                  </>}
                  {item.id === 'google_calendar' && <>
                    <input aria-label="Event title" placeholder="कार्यक्रमाचे नाव" value={actionValues[item.id]?.summary || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),summary:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <input aria-label="Event start" type="datetime-local" value={actionValues[item.id]?.start || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),start:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <input aria-label="Event end" type="datetime-local" value={actionValues[item.id]?.end || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),end:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <textarea aria-label="Event description" placeholder="वर्णन (ऐच्छिक)" value={actionValues[item.id]?.description || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),description:e.target.value}}))} style={{ minHeight: 64, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                  </>}
                  {item.id === 'google_gmail' && <>
                    <input aria-label="Email recipient" type="email" placeholder="Recipient email address" value={actionValues[item.id]?.to || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),to:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <input aria-label="Email subject" placeholder="Email subject" value={actionValues[item.id]?.subject || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),subject:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <textarea aria-label="Email message" placeholder="Email message" value={actionValues[item.id]?.body || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),body:e.target.value}}))} style={{ minHeight: 90, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                  </>}
                  {!['whatsapp','google_calendar','google_drive'].includes(item.id) && <input aria-label="Facebook Page ID" placeholder="Facebook Page ID" value={actionValues[item.id]?.page_id || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),page_id:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />}
                  {item.id === 'whatsapp' && <input aria-label="Recipient phone number" placeholder="Recipient phone (country code)" value={actionValues[item.id]?.to || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),to:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />}
                  {item.id === 'whatsapp' && <textarea aria-label="WhatsApp message" placeholder="WhatsApp text message" value={actionValues[item.id]?.text || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),text:e.target.value}}))} style={{ minHeight: 64, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />}
                  {item.id === 'facebook_pages' && <textarea aria-label="Facebook post" placeholder="Facebook Page post text" value={actionValues[item.id]?.message || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),message:e.target.value}}))} style={{ minHeight: 64, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />}
                  {item.id === 'instagram_business' && <>
                    <input aria-label="Public image URL" placeholder="Public HTTPS image URL" value={actionValues[item.id]?.image_url || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),image_url:e.target.value}}))} style={{ padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                    <textarea aria-label="Instagram caption" placeholder="Instagram caption (optional)" value={actionValues[item.id]?.caption || ''} onChange={(e) => setActionValues((p) => ({...p,[item.id]:{...(p[item.id] || {}),caption:e.target.value}}))} style={{ minHeight: 64, padding: '7px 8px', borderRadius: 5, border: '1px solid var(--color-border)', background: 'var(--color-bg)', color: 'var(--color-text)' }} />
                  </>}
                  <button onClick={async () => {
                    setBusy(item.id);
                    try {
                      const payload = actionValues[item.id] || {};
                      if (item.id === 'google_calendar') {
                        const start = new Date(payload.start), end = new Date(payload.end);
                        if (!payload.start || !payload.end || Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start) throw new Error('कार्यक्रमाची योग्य सुरुवात आणि समाप्ती वेळ द्या.');
                        if (!window.confirm('हा कार्यक्रम Google Calendar मध्ये तयार करायचा आहे?')) return;
                        payload.start = start.toISOString(); payload.end = end.toISOString();
                      }
                      if (item.id === 'google_gmail' && !window.confirm('Send this email now? Please verify the recipient and message.')) return;
                      if (item.id === 'google_drive' && !window.confirm('ही मजकूर फाइल Google Drive मध्ये तयार करायची आहे?')) return;
                      const action = item.id === 'google_calendar' ? 'create' : item.id === 'google_drive' ? 'upload' : ['whatsapp','google_gmail'].includes(item.id) ? 'send' : 'publish';
                      await performServiceConnectorAction(item.id, action, payload);
                      setNotice((p) => ({...p,[item.id]:item.id === 'google_calendar' ? 'Calendar event created.' : item.id === 'google_drive' ? 'Google Drive file created.' : item.id === 'google_gmail' ? 'Gmail accepted the email.' : item.id === 'whatsapp' ? 'Message accepted by WhatsApp.' : item.id === 'facebook_pages' ? 'Facebook post published.' : 'Instagram media published.'}));
                    } catch (e) { setNotice((p) => ({...p,[item.id]:(e as Error).message})); }
                    finally { setBusy(null); }
                  }} disabled={busy === item.id || (item.id === 'google_drive' ? !actionValues[item.id]?.name?.trim() || !actionValues[item.id]?.content?.trim() : item.id === 'google_calendar' ? !actionValues[item.id]?.summary?.trim() || !actionValues[item.id]?.start || !actionValues[item.id]?.end : item.id === 'google_gmail' ? !actionValues[item.id]?.to?.trim() || !actionValues[item.id]?.subject?.trim() || !actionValues[item.id]?.body?.trim() : item.id === 'whatsapp' ? !actionValues[item.id]?.to?.trim() || !actionValues[item.id]?.text?.trim() : !actionValues[item.id]?.page_id?.trim() || (item.id === 'facebook_pages' ? !actionValues[item.id]?.message?.trim() : !actionValues[item.id]?.image_url?.trim()))} style={{ justifySelf: 'start', fontSize: 10, padding: '5px 10px' }}>
                    {busy === item.id ? 'Working…' : item.id === 'google_calendar' ? 'Create calendar event' : item.id === 'google_drive' ? 'Create Drive text file' : item.id === 'google_gmail' ? 'Send email' : item.id === 'whatsapp' ? 'Send WhatsApp message' : item.id === 'facebook_pages' ? 'Publish Facebook post' : 'Publish Instagram image'}
                  </button>
                </div>
              )}
              {notice[item.id] && <div style={{ fontSize: 10, marginTop: 7, color: 'var(--color-text-secondary)' }}>{notice[item.id]}</div>}
            </div>
          );
        })}
      </div>
      <button onClick={load} style={{ marginTop: 8, fontSize: 10, textDecoration: 'underline' }}>Refresh connector status</button>
    </section>
  );
}

function MessagingTab({ agentId }: { agentId: string }) {
  const [bindings, setBindings] = useState<ChannelBinding[]>([]);
  const [setupType, setSetupType] = useState<string | null>(null);
  const [formValues, setFormValues] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [telegramConfigured, setTelegramConfigured] = useState(false);
  const [telegramTestBusy, setTelegramTestBusy] = useState(false);

  const loadBindings = useCallback(() => {
    fetchAgentChannels(agentId).then(setBindings).catch(() => setBindings([]));
    fetchTelegramStatus().then((status) => setTelegramConfigured(status.configured)).catch(() => setTelegramConfigured(false));
  }, [agentId]);

  useEffect(() => { loadBindings(); }, [loadBindings]);

  const setField = (key: string, value: string) => {
    setFormValues((prev) => ({ ...prev, [key]: value }));
  };

  const handleSetup = async (ch: MessagingChannelConfig) => {
    // Check required fields
    const missing = ch.fields.filter(
      (f) => f.required && !formValues[f.key]?.trim(),
    );
    if (missing.length > 0) return;

    setLoading(true);
    try {
      const config: Record<string, unknown> = {};
      if (ch.type === 'telegram') {
        // Bot credentials are stored separately; never put secrets in channel bindings.
        await saveTelegramBotToken(formValues.bot_token.trim());
        const chatId = formValues.chat_id.trim();
        const existing = bindings.find((item) => item.channel_type === 'telegram');
        if (existing) await unbindAgentChannel(agentId, existing.id);
        config.enabled = true;
        config.chat_id = chatId;
      } else {
        for (const f of ch.fields) {
          const v = formValues[f.key]?.trim();
          if (v) config[f.key] = v;
        }
      }
      await bindAgentChannel(agentId, ch.type, config);
      setSetupType(null);
      setFormValues({});
      loadBindings();
    } catch (e) {
      toast.error((e as Error).message || 'Channel connection failed');
    } finally { setLoading(false); }
  };

  const handleRemove = async (bindingId: string) => {
    try {
      await unbindAgentChannel(agentId, bindingId);
      loadBindings();
    } catch { /* */ }
  };

  const handleTelegramTest = async (chatId: string) => {
    if (!chatId.trim()) return;
    setTelegramTestBusy(true);
    try {
      await sendTelegramMessage(chatId, 'SHIVAM Telegram Connector चाचणी यशस्वी झाली.');
      toast.success('Telegram test message sent');
    } catch (e) {
      toast.error((e as Error).message || 'Telegram test message failed');
    } finally {
      setTelegramTestBusy(false);
    }
  };

  const inputStyle: React.CSSProperties = {
    width: '100%', padding: '6px 10px',
    background: 'var(--color-bg-secondary)',
    border: '1px solid var(--color-border)',
    borderRadius: 4, color: 'var(--color-text)',
    fontSize: 12, boxSizing: 'border-box',
  };

  return (
    <div style={{ padding: 16 }}>
      <div style={{
        color: 'var(--color-text-secondary)',
        fontSize: 12, marginBottom: 14,
      }}>
        Connect a messaging channel so you can talk to your agent from your phone or other devices.
      </div>

      {/* SendBlue wizard — primary option */}
      <SendBlueWizard
        agentId={agentId}
        binding={bindings.find((b) => b.channel_type === 'sendblue')}
        onDone={loadBindings}
        onRemove={(id) => { unbindAgentChannel(agentId, id).then(loadBindings).catch(() => {}); }}
      />

      {/* Divider */}
      <div style={{
        fontSize: 10, color: 'var(--color-text-secondary)',
        textTransform: 'uppercase', letterSpacing: 1,
        margin: '14px 0 8px', fontWeight: 600,
      }}>
        Other messaging channels
      </div>

      {MESSAGING_CHANNELS.map((ch) => {
        const binding = bindings.find((b) => b.channel_type === ch.type);
        const cfg = (binding?.config || {}) as Record<string, unknown>;
        const isSetup = setupType === ch.type;

        // Check if required fields are filled
        const canConnect = ch.fields.every(
          (f) => !f.required || formValues[f.key]?.trim(),
        );

        return (
          <div
            key={ch.type}
            style={{
              background: 'var(--color-bg-secondary)',
              border: binding
                ? '1px solid color-mix(in srgb, var(--color-success) 22%, transparent)'
                : '1px dashed var(--color-border)',
              borderRadius: 8, marginBottom: 10,
              overflow: 'hidden',
            }}
          >
            {/* Header row */}
            <div style={{
              display: 'flex', alignItems: 'center',
              padding: '12px 14px',
            }}>
              <span style={{ fontSize: 18, marginRight: 10 }}>{ch.icon}</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600, fontSize: 13 }}>{ch.name}</div>
                <div style={{
                  fontSize: 11,
                  color: binding ? 'var(--color-success)' : 'var(--color-text-secondary)',
                }}>
                  {binding
                    ? (ch.type === 'telegram' && !telegramConfigured ? 'Bot Token not configured' : ch.activeLabel(cfg))
                    : ch.description}
                </div>
              </div>
              {binding ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  {ch.type === 'telegram' && (
                    <button
                      onClick={() => { setSetupType(ch.type); setFormValues({}); }}
                      style={{
                        fontSize: 10, padding: '2px 8px', background: 'transparent',
                        color: 'var(--color-text-secondary)', border: '1px solid var(--color-border)',
                        borderRadius: 4, cursor: 'pointer',
                      }}
                    >Update</button>
                  )}
                  <span style={{
                    background: 'color-mix(in srgb, var(--color-success) 22%, transparent)', color: 'var(--color-success)',
                    padding: '2px 8px', borderRadius: 10,
                    fontSize: 10, fontWeight: 600,
                  }}>{ch.type === 'telegram' && !telegramConfigured ? 'Needs setup' : 'Active'}</span>
                  <button
                    onClick={() => handleRemove(binding.id)}
                    style={{
                      fontSize: 10, padding: '2px 8px',
                      background: 'transparent',
                      color: 'var(--color-text-secondary)',
                      border: '1px solid var(--color-border)',
                      borderRadius: 4, cursor: 'pointer',
                    }}
                  >Remove</button>
                </div>
              ) : (
                <button
                  onClick={() => {
                    setSetupType(isSetup ? null : ch.type);
                    setFormValues({});
                  }}
                  style={{
                    fontSize: 10, padding: '3px 12px',
                    background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)',
                    border: 'none', borderRadius: 5,
                    cursor: 'pointer', fontWeight: 600,
                  }}
                >
                  {isSetup ? 'Cancel' : 'Set Up'}
                </button>
              )}
            </div>

            {/* Active state: how to use */}
            {binding && (
              <div style={{
                borderTop: '1px solid var(--color-border)',
                padding: '10px 14px',
                background: 'var(--color-bg)',
              }}>
                <div style={{
                  fontSize: 11, color: 'var(--color-text-secondary)',
                  display: 'flex', alignItems: 'flex-start', gap: 6,
                }}>
                  <span style={{ flexShrink: 0 }}>{'\u2192'}</span>
                  <span>{ch.howToUse(cfg)}</span>
                </div>
                {ch.type === 'telegram' && (
                  <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
                    <button
                      onClick={() => handleTelegramTest(String(cfg.chat_id || ''))}
                      disabled={!telegramConfigured || telegramTestBusy || !String(cfg.chat_id || '').trim()}
                      style={{
                        fontSize: 11, padding: '6px 12px',
                        background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)',
                        border: 'none', borderRadius: 5, cursor: 'pointer',
                        opacity: !telegramConfigured || telegramTestBusy ? 0.5 : 1,
                      }}
                    >{telegramTestBusy ? 'Sending...' : 'Send Test Message'}</button>
                    {!telegramConfigured && <span style={{ fontSize: 10, color: 'var(--color-warning)' }}>Update the bot token to enable Telegram.</span>}
                  </div>
                )}
              </div>
            )}

            {/* Setup form */}
            {isSetup && (
              <div style={{
                borderTop: '1px solid var(--color-border)',
                padding: '14px',
                background: 'var(--color-bg)',
              }}>
                {/* Setup instructions */}
                <div style={{
                  fontSize: 11, lineHeight: 1.5,
                  color: 'var(--color-text-secondary)',
                  marginBottom: 12,
                  padding: '8px 10px',
                  background: 'var(--color-bg-secondary)',
                  borderRadius: 6,
                  borderLeft: '3px solid var(--color-accent, var(--color-accent-purple))',
                }}>
                  {ch.setupSteps.map((step, i) => {
                    if (step.startsWith('COPYABLE:')) {
                      const text = step.slice(9);
                      return (
                        <div key={i} style={{ marginBottom: 6, marginTop: 4 }}>
                          <div style={{
                            position: 'relative',
                            background: 'var(--color-bg)',
                            border: '1px solid var(--color-border)',
                            borderRadius: 4, padding: '8px 10px',
                            fontSize: 10, fontFamily: 'monospace',
                            wordBreak: 'break-all', lineHeight: 1.4,
                            maxHeight: 80, overflowY: 'auto',
                          }}>
                            {text}
                            <button
                              onClick={() => { navigator.clipboard.writeText(text); }}
                              style={{
                                position: 'sticky', float: 'right', top: 0,
                                fontSize: 10, padding: '2px 8px',
                                background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)',
                                border: 'none', borderRadius: 3,
                                cursor: 'pointer', fontWeight: 600,
                              }}
                            >Copy</button>
                          </div>
                        </div>
                      );
                    }
                    return (
                      <div key={i} style={{ marginBottom: i < ch.setupSteps.length - 1 ? 4 : 0 }}>
                        {step}
                      </div>
                    );
                  })}
                </div>

                {/* Form fields */}
                {ch.fields.map((field) => (
                  <div key={field.key} style={{ marginBottom: 8 }}>
                    <label style={{
                      display: 'block', fontSize: 11,
                      color: 'var(--color-text-secondary)',
                      marginBottom: 3, fontWeight: 500,
                    }}>
                      {field.label}{field.required ? ' *' : ''}
                    </label>
                    <input
                      type={field.type || 'text'}
                      value={formValues[field.key] || ''}
                      onChange={(e) => setField(field.key, e.target.value)}
                      placeholder={field.placeholder}
                      style={inputStyle}
                    />
                  </div>
                ))}

                {/* Connect button */}
                <button
                  onClick={() => handleSetup(ch)}
                  disabled={loading || !canConnect}
                  style={{
                    fontSize: 12, padding: '7px 20px',
                    background: 'var(--color-accent-purple)', color: 'var(--color-on-accent)',
                    border: 'none', borderRadius: 5,
                    cursor: 'pointer', fontWeight: 600,
                    opacity: loading || !canConnect ? 0.5 : 1,
                    marginTop: 4,
                  }}
                >
                  {loading ? 'Connecting...' : 'Connect'}
                </button>
              </div>
            )}
          </div>
        );
      })}
      <ServiceConnectorsPanel />
    </div>
  );
}

// ---------------------------------------------------------------------------
// Learning tab component
// ---------------------------------------------------------------------------

function LearningTab({ agentId, learningEnabled }: { agentId: string; learningEnabled: boolean }) {
  const [logs, setLogs] = useState<LearningLogEntry[]>([]);
  const [triggering, setTriggering] = useState(false);

  useEffect(() => {
    fetchLearningLog(agentId).then(setLogs).catch(() => {});
  }, [agentId]);

  async function handleTrigger() {
    setTriggering(true);
    try {
      await triggerLearning(agentId);
      // Refresh after a short delay
      setTimeout(() => fetchLearningLog(agentId).then(setLogs).catch(() => {}), 1000);
    } catch {
      // ignore
    } finally {
      setTriggering(false);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium" style={{ color: 'var(--color-text)' }}>Learning</span>
          <span
            className="text-xs px-2 py-0.5 rounded-full"
            style={{
              background: learningEnabled ? 'var(--color-success)20' : 'var(--color-bg-secondary)',
              color: learningEnabled ? 'var(--color-success)' : 'var(--color-text-tertiary)',
            }}
          >
            {learningEnabled ? 'Enabled' : 'Disabled'}
          </span>
        </div>
        <button
          onClick={handleTrigger}
          disabled={triggering}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs cursor-pointer font-medium"
          style={{
            background: 'var(--color-accent)',
            color: 'var(--color-on-accent)',
            opacity: triggering ? 0.6 : 1,
          }}
        >
          <RefreshCw size={12} className={triggering ? 'animate-spin' : ''} />
          Run Learning
        </button>
      </div>
      {logs.length === 0 ? (
        <div className="text-sm text-center py-8" style={{ color: 'var(--color-text-tertiary)' }}>
          No learning events yet. Run the agent or trigger learning manually.
        </div>
      ) : (
        <div className="space-y-2">
          {logs.map((entry) => (
            <div
              key={entry.id}
              className="rounded-lg p-3 text-sm"
              style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
            >
              <div className="flex items-center justify-between mb-1">
                <span
                  className="text-xs px-2 py-0.5 rounded"
                  style={{ background: 'var(--color-accent)' + '20', color: 'var(--color-accent)' }}
                >
                  {entry.event_type}
                </span>
                <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
                  {formatRelativeTime(entry.created_at)}
                </span>
              </div>
              {entry.description && (
                <p style={{ color: 'var(--color-text-secondary)' }}>{entry.description}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Logs tab component
// ---------------------------------------------------------------------------

function LogsTab({ agentId }: { agentId: string }) {
  const [traces, setTraces] = useState<AgentTrace[]>([]);
  const [learningEntries, setLearningEntries] = useState<LearningLogEntry[]>([]);
  const [expandedTrace, setExpandedTrace] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [t, l] = await Promise.all([
        fetchAgentTraces(agentId),
        fetchLearningLog(agentId),
      ]);
      setTraces(t);
      setLearningEntries(l);
    } catch {
      // ignore
    }
  }, [agentId]);

  useEffect(() => {
    loadData();
    // Fallback slow poll — WS is primary, this catches missed events
    const interval = setInterval(loadData, 30000);
    return () => clearInterval(interval);
  }, [loadData]);

  // Event-driven refresh — trace/learning entries are created by tick + tool events
  useAgentEvents(agentId, loadData, [
    'agent_tick_end',
    'agent_tick_error',
    'tool_call_end',
    'inference_end',
    'agent_learning_completed',
  ]);

  // Merge traces and learning entries into a unified timeline
  type TimelineEntry =
    | { kind: 'trace'; data: AgentTrace; ts: number }
    | { kind: 'learning'; data: LearningLogEntry; ts: number };

  const timeline: TimelineEntry[] = [
    ...traces.map((t): TimelineEntry => ({ kind: 'trace', data: t, ts: t.started_at })),
    ...learningEntries.map((e): TimelineEntry => ({ kind: 'learning', data: e, ts: e.created_at })),
  ].sort((a, b) => b.ts - a.ts);

  const learningEventColor = (eventType: string) => {
    if (eventType === 'query_start') return 'var(--color-accent)';
    if (eventType === 'query_complete') return 'var(--color-success)';
    if (eventType === 'tool_call') return 'var(--color-warning)';
    if (eventType === 'tool_result') return 'var(--color-accent-purple)';
    if (eventType === 'query_error') return 'var(--color-error)';
    return 'var(--color-text-secondary)';
  };

  const learningEventLabel = (eventType: string) => {
    if (eventType === 'query_start') return 'Query';
    if (eventType === 'query_complete') return 'Complete';
    if (eventType === 'tool_call') return 'Tool Call';
    if (eventType === 'tool_result') return 'Tool Result';
    if (eventType === 'query_error') return 'Error';
    return eventType;
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium" style={{ color: 'var(--color-text)' }}>
          Activity Log
        </span>
        <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
          {timeline.length} entr{timeline.length !== 1 ? 'ies' : 'y'} (auto-refreshing)
        </span>
      </div>
      {timeline.length === 0 ? (
        <div className="text-sm text-center py-8" style={{ color: 'var(--color-text-tertiary)' }}>
          No activity yet. Send a message or run the agent to generate logs.
        </div>
      ) : (
        <div className="space-y-2">
          {timeline.map((entry) => {
            if (entry.kind === 'learning') {
              const e = entry.data;
              return (
                <div
                  key={`learn-${e.id}`}
                  className="rounded-lg p-3 text-sm"
                  style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span
                        className="w-2 h-2 rounded-full inline-block"
                        style={{ background: learningEventColor(e.event_type) }}
                      />
                      <span
                        className="text-[10px] px-1.5 py-0.5 rounded font-medium"
                        style={{
                          background: `${learningEventColor(e.event_type)}20`,
                          color: learningEventColor(e.event_type),
                        }}
                      >
                        {learningEventLabel(e.event_type)}
                      </span>
                    </div>
                    <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
                      {formatRelativeTime(e.created_at)}
                    </span>
                  </div>
                  <div className="mt-1 text-xs" style={{ color: 'var(--color-text-secondary)' }}>
                    {e.description}
                  </div>
                </div>
              );
            }

            // Trace entry
            const t = entry.data;
            const errorDetail = t.metadata?.error_detail as
              | { error_type: string; error_message: string; suggested_action: string }
              | undefined;
            const isError = t.outcome !== 'success';
            const isExpanded = expandedTrace === t.id;

            return (
              <div
                key={`trace-${t.id}`}
                className="rounded-lg p-3 text-sm cursor-pointer"
                style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
                onClick={() => isError && errorDetail && setExpandedTrace(isExpanded ? null : t.id)}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span
                      className="w-2 h-2 rounded-full inline-block"
                      style={{ background: t.outcome === 'success' ? 'var(--color-success)' : 'var(--color-error)' }}
                    />
                    <span style={{ color: 'var(--color-text)' }}>{t.outcome}</span>
                    <span
                      className="text-[10px] px-1.5 py-0.5 rounded font-medium"
                      style={{ background: 'var(--color-bg)', color: 'var(--color-text-secondary)' }}
                    >
                      Trace
                    </span>
                    {errorDetail && (
                      <span
                        className="text-[10px] px-1.5 py-0.5 rounded font-medium"
                        style={{
                          background: errorDetail.error_type === 'fatal' ? 'var(--color-error)20' :
                            errorDetail.error_type === 'escalate' ? 'var(--color-warning)20' : 'var(--color-accent)20',
                          color: errorDetail.error_type === 'fatal' ? 'var(--color-error)' :
                            errorDetail.error_type === 'escalate' ? 'var(--color-warning)' : 'var(--color-accent)',
                        }}
                      >
                        {errorDetail.error_type}
                      </span>
                    )}
                  </div>
                  <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
                    {formatRelativeTime(t.started_at)}
                  </span>
                </div>
                <div className="flex items-center gap-3 mt-1 text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
                  <span>{t.duration.toFixed(1)}s</span>
                  <span>{t.steps} step{t.steps !== 1 ? 's' : ''}</span>
                </div>
                {isExpanded && errorDetail && (
                  <div className="mt-2 pt-2 space-y-1.5 text-xs" style={{ borderTop: '1px solid var(--color-border)' }}>
                    <div>
                      <span className="font-medium" style={{ color: 'var(--color-text-secondary)' }}>Error: </span>
                      <span style={{ color: 'var(--color-text)' }}>{errorDetail.error_message}</span>
                    </div>
                    <div>
                      <span className="font-medium" style={{ color: 'var(--color-text-secondary)' }}>Action: </span>
                      <span style={{ color: 'var(--color-text)' }}>{errorDetail.suggested_action}</span>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main page component
// ---------------------------------------------------------------------------

export function AgentsPage() {
  const managedAgents = useAppStore((s) => s.managedAgents);
  const setManagedAgents = useAppStore((s) => s.setManagedAgents);
  const selectedAgentId = useAppStore((s) => s.selectedAgentId);
  const setSelectedAgentId = useAppStore((s) => s.setSelectedAgentId);
  const savings = useAppStore((s) => s.savings);
  const [loading, setLoading] = useState(true);
  const [agentManagerAvailable, setAgentManagerAvailable] = useState<boolean | null>(null);
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [channels, setChannels] = useState<ChannelBinding[]>([]);
  const [templates, setTemplates] = useState<AgentTemplate[]>([]);
  const [showWizard, setShowWizard] = useState(false);
  const [detailTab, setDetailTab] = useState<'overview' | 'interact' | 'channels' | 'messaging' | 'tasks' | 'memory' | 'learning' | 'logs'>('interact');

  const refresh = useCallback(async () => {
    try {
      const agents = await fetchManagedAgents();
      setManagedAgents(agents);
      setAgentManagerAvailable(true);
    } catch (err: any) {
      if (err.message?.includes('404')) {
        setAgentManagerAvailable(false);
      }
      setManagedAgents([]);
    } finally {
      setLoading(false);
    }
  }, [setManagedAgents]);

  useEffect(() => {
    refresh();
    fetchTemplates().then(setTemplates).catch(() => {});
  }, [refresh]);

  const selectedAgent = managedAgents.find((a) => a.id === selectedAgentId);

  useEffect(() => {
    if (selectedAgentId) {
      fetchAgentTasks(selectedAgentId).then(setTasks).catch(() => setTasks([]));
      fetchAgentChannels(selectedAgentId).then(setChannels).catch(() => setChannels([]));
    }
  }, [selectedAgentId]);

  const handlePause = async (id: string) => {
    await pauseManagedAgent(id).catch(() => {});
    await refresh();
  };

  const handleResume = async (id: string) => {
    await resumeManagedAgent(id).catch(() => {});
    await refresh();
  };

  const handleDelete = async (id: string) => {
    await deleteManagedAgent(id).catch(() => {});
    if (selectedAgentId === id) setSelectedAgentId(null);
    await refresh();
  };

  const handleRun = async (id: string) => {
    try {
      await runManagedAgent(id);
    } catch (err: any) {
      toast.error('Failed to start agent', {
        description: err.message || 'Unknown error',
      });
      await refresh();
      return;
    }
    await refresh();
    setTimeout(async () => {
      try {
        const agent = await fetchManagedAgent(id);
        if (agent.status === 'error') {
          toast.error(`Agent "${agent.name}" failed`, {
            description: agent.summary_memory?.replace(/^ERROR: /, '') || 'Unknown error',
          });
          useAppStore.getState().addLogEntry({
            timestamp: Date.now(), level: 'error', category: 'model',
            message: `Agent "${agent.name}" failed: ${agent.summary_memory || 'Unknown error'}`,
          });
        }
      } catch {}
      await refresh();
    }, 3000);
  };

  const handleRecover = async (id: string) => {
    try {
      const result = await recoverManagedAgent(id);
      if (result.checkpoint) {
        toast.success('Agent recovered from checkpoint');
      } else {
        toast.success('Agent reset to idle (no checkpoint available)');
      }
      setDetailTab('overview');
    } catch (err: any) {
      toast.error('Recovery failed', {
        description: err.message || 'Unknown error',
      });
    }
    await refresh();
  };

  const prevStatuses = useRef<Record<string, string>>({});
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const agents = await fetchManagedAgents();
        for (const agent of agents) {
          const prev = prevStatuses.current[agent.id];
          if (prev && prev !== 'error' && agent.status === 'error') {
            toast.error(`Agent "${agent.name}" failed`, {
              description: agent.summary_memory?.replace(/^ERROR: /, '') || 'Unknown error',
            });
          }
          prevStatuses.current[agent.id] = agent.status;
        }
        // Keep the agent list — and the derived selectedAgent status badge —
        // live. This poll previously fetched statuses only to fire error
        // toasts and threw the result away, so a detail header could stay
        // stuck on "running" after a tick finished on the backend.
        setManagedAgents(agents);
      } catch {}
    }, 5000);
    return () => clearInterval(interval);
  }, [setManagedAgents]);

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center" style={{ color: 'var(--color-text-tertiary)' }}>
        Loading agents...
      </div>
    );
  }

  // ── Detail View ─────────────────────────────────────────────────────────

  if (selectedAgent) {
    const successRate =
      tasks.length > 0
        ? Math.round((tasks.filter((t) => t.status === 'completed').length / tasks.length) * 100)
        : null;

    const DETAIL_TABS = [
      { id: 'interact', label: 'Interact', icon: MessageSquare },
      { id: 'overview', label: 'Overview', icon: Activity },
      { id: 'channels', label: 'Data Sources', icon: Database },
      { id: 'messaging', label: 'Messaging Channels', icon: Wifi },
      { id: 'tasks', label: 'Tasks', icon: ListTodo },
      { id: 'memory', label: 'Memory', icon: Brain },
      { id: 'learning', label: 'Learning', icon: Settings },
      { id: 'logs', label: 'Logs', icon: FileText },
    ] as const;

    return (
      <div className="flex-1 overflow-y-auto px-6 py-10">
        <div className="max-w-5xl mx-auto">
        {/* Back button */}
        <button
          onClick={() => setSelectedAgentId(null)}
          className="flex items-center gap-1 mb-4 text-sm cursor-pointer"
          style={{ color: 'var(--color-text-secondary)' }}
        >
          <ChevronLeft size={16} /> Back to agents
        </button>

        {/* Header */}
        <div className="flex items-start justify-between mb-6">
          <div className="flex items-center gap-3">
            <Bot size={24} style={{ color: 'var(--color-accent)' }} />
            <div>
              <h1 className="text-xl font-semibold" style={{ color: 'var(--color-text)' }}>
                {selectedAgent.name}
              </h1>
              <div className="flex items-center gap-2 mt-1">
                <StatusBadge status={selectedAgent.status} />
                <span className="text-xs" style={{ color: 'var(--color-text-tertiary)' }}>
                  {selectedAgent.agent_type}
                </span>
              </div>
            </div>
          </div>
          {/* Header actions */}
          <div className="flex items-center gap-2">
            {detailTab === 'interact' ? (
              <span
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs"
                style={{ background: 'var(--color-success)20', color: 'var(--color-success)', border: '1px solid var(--color-success)40' }}
              >
                <MessageSquare size={13} /> Chat ready — just type below
              </span>
            ) : (
              <button
                onClick={() => handleRun(selectedAgent.id)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm cursor-pointer font-medium"
                style={{ background: 'var(--color-accent)', color: 'var(--color-on-accent)' }}
              >
                <Zap size={13} /> Run Now
              </button>
            )}
            {(selectedAgent.status === 'running' || selectedAgent.status === 'idle') && (
              <button
                onClick={() => handlePause(selectedAgent.id)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm cursor-pointer"
                style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)', color: 'var(--color-text)' }}
              >
                <Pause size={13} /> Pause
              </button>
            )}
            {selectedAgent.status === 'paused' && (
              <button
                onClick={() => handleResume(selectedAgent.id)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm cursor-pointer"
                style={{ background: 'var(--color-success)20', color: 'var(--color-success)', border: '1px solid var(--color-success)40' }}
              >
                <Play size={13} /> Resume
              </button>
            )}
            {(selectedAgent.status === 'error' || selectedAgent.status === 'stalled' || selectedAgent.status === 'needs_attention') && (
              <button
                onClick={() => handleRecover(selectedAgent.id)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm cursor-pointer"
                style={{ background: 'var(--color-error)20', color: 'var(--color-error)', border: '1px solid var(--color-error)40' }}
              >
                <AlertTriangle size={13} /> Recover
              </button>
            )}
            <button
              onClick={async () => {
                if (window.confirm(`Delete ${selectedAgent.name}? This cannot be undone.`)) {
                  await deleteManagedAgent(selectedAgent.id);
                  setSelectedAgentId(null);
                  await refresh();
                }
              }}
              className="p-1.5 rounded-lg cursor-pointer transition-colors"
              style={{ color: 'var(--color-error)', background: 'var(--color-error)15' }}
              title="Delete agent"
            >
              <Trash2 size={15} />
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mb-6 p-1 rounded-lg overflow-x-auto" style={{ background: 'var(--color-bg-secondary)' }}>
          {DETAIL_TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setDetailTab(id)}
              className="px-3 py-2 rounded-md text-xs flex items-center gap-1.5 whitespace-nowrap cursor-pointer transition-colors"
              style={{
                background: detailTab === id ? 'var(--color-bg)' : 'transparent',
                color: detailTab === id ? 'var(--color-text)' : 'var(--color-text-secondary)',
                fontWeight: detailTab === id ? 500 : 400,
              }}
            >
              <Icon size={13} />
              {label}
            </button>
          ))}
        </div>

        {/* Tab: Overview */}
        {detailTab === 'overview' && (
          <div className="space-y-3">
            {/* Instruction */}
            <AgentInstructionSection agent={selectedAgent} onAgentUpdated={refresh} />

            {/* Configuration */}
            <div
              className="p-3 rounded-lg"
              style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
            >
              <h3 className="text-sm font-semibold mb-2" style={{ color: 'var(--color-text)' }}>
                Configuration
              </h3>
              <AgentConfigGrid agent={selectedAgent} onAgentUpdated={refresh} />
              <div className="mt-2 pt-2" style={{ borderTop: '1px solid var(--color-border)' }}>
                <span className="text-xs font-mono" style={{ color: 'var(--color-text-tertiary)' }}>
                  ID: {selectedAgent.id}
                </span>
              </div>
            </div>

            {/* Hint for deep research agents */}
            {selectedAgent.agent_type === 'deep_research' && (
              <div
                className="flex items-start gap-3 p-3 rounded-lg text-sm"
                style={{
                  background: 'var(--color-accent-subtle)',
                  border: '1px solid var(--color-border)',
                }}
              >
                <Database size={16} style={{ color: 'var(--color-accent)', flexShrink: 0, marginTop: 2 }} />
                <div style={{ color: 'var(--color-text-secondary)' }}>
                  <strong>Tip:</strong> Connect your personal data in the{' '}
                  <button
                    onClick={() => setDetailTab('channels')}
                    className="cursor-pointer underline"
                    style={{ color: 'var(--color-accent)', background: 'none', border: 'none', padding: 0, font: 'inherit' }}
                  >Data Sources</button>{' '}
                  tab, then set up{' '}
                  <button
                    onClick={() => setDetailTab('messaging')}
                    className="cursor-pointer underline"
                    style={{ color: 'var(--color-accent)', background: 'none', border: 'none', padding: 0, font: 'inherit' }}
                  >Messaging Channels</button>{' '}
                  to talk to this agent from your phone.
                </div>
              </div>
            )}

            {/* Usage stats + savings — single compact row */}
            {(() => {
              const inTok = selectedAgent.input_tokens ?? 0;
              const outTok = selectedAgent.output_tokens ?? 0;
              const modelName = (selectedAgent.config?.model as string) || '';
              const paramMatch = modelName.match(/:(\d+(?:\.\d+)?)b/i);
              const paramsB = paramMatch ? parseFloat(paramMatch[1]) : 9;
              const flops = 2 * paramsB * 1e9 * (inTok + outTok);
              const providers = [
                { label: 'GPT-5.6 Sol', inPer1M: 5.0, outPer1M: 30.0 },
                { label: 'Claude Fable 5', inPer1M: 10.0, outPer1M: 50.0 },
                { label: 'Gemini 3.1 Pro', inPer1M: 2.0, outPer1M: 12.0 },
              ];
              const energyWh = (inTok + outTok) / 1000 * 0.4;
              const energyKj = energyWh * 3.6;
              const fmtFlops = flops >= 1e15 ? `${(flops / 1e15).toFixed(1)} PFLOPs` : `${(flops / 1e12).toFixed(1)} TFLOPs`;
              const hasSavings = inTok + outTok > 0;
              const sectionTitle = { fontSize: 11, fontWeight: 600, color: 'var(--color-text-tertiary)', textTransform: 'uppercase' as const, letterSpacing: '0.05em', marginBottom: 8 };
              return (
                <div className="p-4 rounded-xl" style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}>
                  <div className="flex gap-0 flex-wrap items-stretch">
                    {/* Agent Statistics */}
                    <div className="pr-5">
                      <p style={sectionTitle}>Agent Statistics</p>
                      <div className="flex gap-5">
                        <div>
                          <p className="text-xl font-bold leading-none" style={{ color: 'var(--color-text)' }}>{selectedAgent.total_runs ?? 0}</p>
                          <p className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)' }}>Total Queries</p>
                        </div>
                        <div>
                          <p className="text-xl font-bold leading-none" style={{ color: 'var(--color-text)' }}>{inTok.toLocaleString()}</p>
                          <p className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)' }}>Input Tokens</p>
                        </div>
                        <div>
                          <p className="text-xl font-bold leading-none" style={{ color: 'var(--color-text)' }}>{outTok.toLocaleString()}</p>
                          <p className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)' }}>Output Tokens</p>
                        </div>
                      </div>
                    </div>
                    {hasSavings && (<>
                      <div style={{ width: 1, background: 'var(--color-border)' }} />
                      {/* Local Utilization */}
                      <div className="px-5">
                        <p style={sectionTitle}>Local Utilization</p>
                        <div className="flex gap-5">
                          <div>
                            <p className="text-xl font-bold leading-none" style={{ color: 'var(--color-success)' }}>{fmtFlops}</p>
                            <p className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)' }}>Compute</p>
                          </div>
                          <div>
                            <p className="text-xl font-bold leading-none" style={{ color: 'var(--color-success)' }}>{energyKj.toFixed(2)} kJ</p>
                            <p className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)' }}>Energy</p>
                          </div>
                        </div>
                      </div>
                      <div style={{ width: 1, background: 'var(--color-border)' }} />
                      {/* Dollars Saved */}
                      <div className="pl-5">
                        <p style={sectionTitle}>Dollars Saved vs.</p>
                        <div className="flex gap-5">
                          {providers.map((p) => {
                            const cost = (inTok / 1e6) * p.inPer1M + (outTok / 1e6) * p.outPer1M;
                            return (
                              <div key={p.label}>
                                <p className="text-xl font-bold leading-none" style={{ color: 'var(--color-success)' }}>${cost.toFixed(4)}</p>
                                <p className="text-xs mt-1" style={{ color: 'var(--color-text-tertiary)' }}>{p.label}</p>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    </>)}
                  </div>
                </div>);
            })()}

            {/* Channels summary */}
            {channels.length > 0 && (
              <div
                className="p-4 rounded-lg"
                style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
              >
                <h3 className="text-sm font-medium mb-2" style={{ color: 'var(--color-text-secondary)' }}>
                  Messaging Channels
                </h3>
                {channels.map((b) => (
                  <div key={b.id} className="text-sm py-1" style={{ color: 'var(--color-text)' }}>
                    {b.channel_type}: {b.routing_mode}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Tab: Interact */}
        {detailTab === 'interact' && <InteractTab agentId={selectedAgent.id} agentStatus={selectedAgent.status} onRunStateChange={refresh} />}

        {/* Tab: Channels */}
        {detailTab === 'channels' && (
          <ChannelsTab agentId={selectedAgent.id} />
        )}

        {/* Tab: Messaging */}
        {detailTab === 'messaging' && (
          <MessagingTab agentId={selectedAgent.id} />
        )}

        {/* Tab: Tasks */}
        {detailTab === 'tasks' && (
          <div className="space-y-2">
            {tasks.map((t) => (
              <div
                key={t.id}
                className="p-3 rounded-lg"
                style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
              >
                <div className="flex justify-between items-start gap-3">
                  <span className="text-sm" style={{ color: 'var(--color-text)' }}>
                    {t.description}
                  </span>
                  <span
                    className="text-xs px-2 py-0.5 rounded flex-shrink-0"
                    style={{
                      background: statusColor(t.status) + '20',
                      color: statusColor(t.status),
                    }}
                  >
                    {t.status}
                  </span>
                </div>
              </div>
            ))}
            {tasks.length === 0 && (
              <div className="text-sm py-8 text-center" style={{ color: 'var(--color-text-tertiary)' }}>
                No tasks assigned.
              </div>
            )}
          </div>
        )}

        {/* Tab: Memory */}
        {detailTab === 'memory' && (
          <div
            className="p-4 rounded-lg"
            style={{ background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)' }}
          >
            <h3 className="text-sm font-medium mb-3 flex items-center gap-2" style={{ color: 'var(--color-text-secondary)' }}>
              <Brain size={14} /> Summary Memory
            </h3>
            <p className="whitespace-pre-wrap text-sm" style={{ color: 'var(--color-text)' }}>
              {selectedAgent.summary_memory || 'Agent has no stored memory yet.'}
            </p>
          </div>
        )}

        {/* Tab: Learning */}
        {detailTab === 'learning' && (
          <LearningTab agentId={selectedAgent.id} learningEnabled={!!selectedAgent.learning_enabled} />
        )}

        {/* Tab: Logs */}
        {detailTab === 'logs' && (
          <LogsTab agentId={selectedAgent.id} />
        )}
        </div>
      </div>
    );
  }

  // ── List View ───────────────────────────────────────────────────────────

  return (
    <div className="flex-1 overflow-y-auto px-6 py-10">
      <div className="max-w-5xl mx-auto">
      {/* Launch wizard modal */}
      {showWizard && (
        <LaunchWizard
          templates={templates}
          onClose={() => setShowWizard(false)}
          onLaunched={() => {
            setShowWizard(false);
            refresh();
          }}
        />
      )}

      <header className="mb-6">
        <div className="flex justify-between items-center">
          <h1 className="text-lg font-semibold" style={{ color: 'var(--color-text)' }}>
            Agents
          </h1>
          <button
            onClick={() => agentManagerAvailable && setShowWizard(true)}
            disabled={agentManagerAvailable === false}
            className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium cursor-pointer transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
            style={{
              background: agentManagerAvailable === false ? 'var(--color-bg-tertiary)' : 'var(--color-accent)',
              color: agentManagerAvailable === false ? 'var(--color-text-tertiary)' : 'var(--color-on-accent)',
            }}
          >
            <Plus size={15} /> New Agent
          </button>
        </div>
        <p className="text-sm mt-2 max-w-2xl" style={{ color: 'var(--color-text-secondary)' }}>
          Long-running autonomous agents that can monitor sources, run tasks on a schedule, and message you through connected channels.
        </p>
      </header>

      {agentManagerAvailable === false && (
        <div
          className="mx-4 mt-2 px-4 py-3 rounded-lg flex items-center gap-3 text-sm"
          style={{
            background: 'var(--color-accent-amber-subtle)',
            border: '1px solid color-mix(in srgb, var(--color-warning) 20%, transparent)',
            color: 'var(--color-accent-amber)',
          }}
        >
          <AlertTriangle size={16} />
          <span>Agent manager is not enabled. Set <code className="font-mono text-xs">agent_manager.enabled = true</code> in your config.</span>
        </div>
      )}

      {/* Agent cards grid */}
      <div className="grid gap-3" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))' }}>
        {managedAgents.map((a) => (
          <AgentCard
            key={a.id}
            agent={a}
            onClick={() => {
              setSelectedAgentId(a.id);
              setDetailTab('overview');
            }}
            onPause={handlePause}
            onResume={handleResume}
            onRun={handleRun}
            onRecover={handleRecover}
            onDelete={handleDelete}
            onChat={(id) => {
              setSelectedAgentId(id);
              setDetailTab('interact');
            }}
            onEdit={(id) => {
              setSelectedAgentId(id);
              setDetailTab('overview');
            }}
          />
        ))}
      </div>

      {managedAgents.length === 0 && (
        <div className="text-center py-16" style={{ color: 'var(--color-text-tertiary)' }}>
          <Bot size={48} className="mx-auto mb-4 opacity-30" />
          <p className="mb-2 font-medium" style={{ color: 'var(--color-text-secondary)' }}>
            No agents yet
          </p>
          <p className="text-sm mb-6">Create your first agent to get started with autonomous task management.</p>
          <button
            onClick={() => agentManagerAvailable && setShowWizard(true)}
            disabled={agentManagerAvailable === false}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
            style={{
              background: agentManagerAvailable === false ? 'var(--color-bg-tertiary)' : 'var(--color-accent)',
              color: agentManagerAvailable === false ? 'var(--color-text-tertiary)' : 'var(--color-on-accent)',
            }}
          >
            <Plus size={15} /> Launch your first agent
          </button>
        </div>
      )}
      </div>
    </div>
  );
}
