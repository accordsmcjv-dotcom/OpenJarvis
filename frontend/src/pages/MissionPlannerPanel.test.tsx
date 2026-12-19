import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

vi.mock('../lib/mission-planner', () => ({
  fetchMissions: vi.fn().mockResolvedValue([]),
  createMission: vi.fn(),
  deleteMission: vi.fn(),
  setMissionStatus: vi.fn(),
  updateMissionStep: vi.fn(),
}));
import { MissionPlannerPanel } from './MissionPlannerPanel';

describe('MissionPlannerPanel', () => {
  it('renders mission creation and step planning controls', () => {
    const html = renderToStaticMarkup(<MissionPlannerPanel />);
    expect(html).toContain('नवीन मोहीम तयार करा');
    expect(html).toContain('कामाचे टप्पे');
    expect(html).toContain('मोहीम तयार करा');
    expect(html).toContain('टप्पा जोडा');
  });
});
