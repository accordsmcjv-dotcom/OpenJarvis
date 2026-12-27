import { ChatArea } from '../components/Chat/ChatArea';
import { DailyBriefingPanel } from '../components/Chat/DailyBriefingPanel';
import { DailyBriefingExtensions } from '../components/Chat/DailyBriefingExtensions';
import { FollowUpsPanel } from '../components/Chat/FollowUpsPanel';
import { WhatsAppSharePanel } from '../components/Chat/WhatsAppSharePanel';
import { DeviceActionsPanel } from '../components/Chat/DeviceActionsPanel';
import { VisualScreenIntelligencePanel } from '../components/Chat/VisualScreenIntelligencePanel';
import { SystemPanel } from '../components/Chat/SystemPanel';
import { WorkspaceIntelligencePanel } from '../components/Chat/WorkspaceIntelligencePanel';
import { WorkspaceReflectionPanel } from '../components/Chat/WorkspaceReflectionPanel';
import { WorkspaceAssistPanel } from '../components/Chat/WorkspaceAssistPanel';
import { WorkspaceDecisionPanel } from '../components/Chat/WorkspaceDecisionPanel';
import { ReactorConsole } from '../components/ReactorConsole';
import { useAppStore } from '../lib/store';

export function ChatPage() {
  const systemPanelOpen = useAppStore((s) => s.systemPanelOpen);

  return (
    <div className="flex h-full overflow-hidden">
      <div className="flex-1 min-w-0 min-h-0 flex flex-col overflow-hidden">
        <ReactorConsole />
        <div className="flex-1 min-h-0 overflow-y-auto">
          <ChatArea />
          <DailyBriefingPanel />
          <DailyBriefingExtensions />
          <FollowUpsPanel />
          <WhatsAppSharePanel />
          <DeviceActionsPanel />
          <VisualScreenIntelligencePanel />
          <WorkspaceIntelligencePanel />
          <WorkspaceReflectionPanel />
          <WorkspaceAssistPanel />
          <WorkspaceDecisionPanel />
        </div>
      </div>
      {systemPanelOpen && <SystemPanel />}
    </div>
  );
}
