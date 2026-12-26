import { describe, expect, it } from 'vitest';
import { hasIncompleteBriefingPriorities, summarizeBriefingPriorities } from './DailyBriefingExtensions';

describe('summarizeBriefingPriorities', () => {
  const now = Date.parse('2026-12-20T10:00:00Z');

  it('includes overdue and high-priority open tasks, but excludes completed tasks', () => {
    const result = summarizeBriefingPriorities([
      { id: 'late', description: 'Late task', status: 'pending', due_at: '2026-12-20T09:00:00Z' },
      { id: 'high', description: 'High task', status: 'running', priority: 'high' },
      { id: 'done', description: 'Finished', status: 'completed', priority: 'urgent' },
      { id: 'normal', description: 'Normal', status: 'pending', priority: 'normal' },
    ], [], now);
    expect(result.map((item) => item.id)).toEqual(['task:late', 'task:high']);
    expect(result[0].reason).toBe('मुदत संपली');
    expect(result[1].reason).toBe('उच्च प्राधान्य');
  });

  it('includes reminders due within 24 hours and sorts by due time', () => {
    const result = summarizeBriefingPriorities([], [
      { id: 'tomorrow', title: 'Tomorrow', due_at: '2026-12-21T09:00:00Z' },
      { id: 'overdue', title: 'Overdue', due_at: '2026-12-20T08:00:00Z' },
      { id: 'later', title: 'Later', due_at: '2026-12-23T08:00:00Z' },
    ], now);
    expect(result.map((item) => item.id)).toEqual(['reminder:overdue', 'reminder:tomorrow']);
  });

  it('ignores reminders with invalid due dates', () => {
    expect(summarizeBriefingPriorities([], [
      { id: 'bad', title: 'Invalid date', due_at: 'not-a-date' },
    ], now)).toEqual([]);
  });

  it('limits the summary to five items', () => {
    const reminders = Array.from({ length: 8 }, (_, index) => ({
      id: String(index),
      title: `Reminder ${index}`,
      due_at: new Date(now + index * 60_000).toISOString(),
    }));
    expect(summarizeBriefingPriorities([], reminders, now)).toHaveLength(5);
  });
});

describe('hasIncompleteBriefingPriorities', () => {
  it('marks agent, reminder, or individual task request failures as incomplete', () => {
    expect(hasIncompleteBriefingPriorities(true, false, 0)).toBe(true);
    expect(hasIncompleteBriefingPriorities(false, true, 0)).toBe(true);
    expect(hasIncompleteBriefingPriorities(false, false, 1)).toBe(true);
  });

  it('keeps a complete empty result distinct from a failed request', () => {
    expect(hasIncompleteBriefingPriorities(false, false, 0)).toBe(false);
  });
});
