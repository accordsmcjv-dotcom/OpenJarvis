import { describe, expect, it } from 'vitest';
import { summarizeDailyBriefing } from './DailyBriefingPanel';

describe('summarizeDailyBriefing', () => {
  const now = Date.parse('2026-12-11T10:00:00Z');

  it('counts completed and pending tasks and selects the next three reminders', () => {
    const result = summarizeDailyBriefing(
      [
        { id: '1', description: 'A', status: 'completed' },
        { id: '2', description: 'B', status: 'pending' },
        { id: '3', description: 'C', status: 'running' },
      ],
      [
        { id: 'late', title: 'Late', due_at: '2026-12-11T09:00:00Z' },
        { id: 'soon', title: 'Soon', due_at: '2026-12-11T11:00:00Z' },
        { id: 'later', title: 'Later', due_at: '2026-12-12T11:00:00Z' },
        { id: 'last', title: 'Last', due_at: '2026-12-13T11:00:00Z' },
      ],
      now,
    );

    expect(result.taskTotal).toBe(3);
    expect(result.taskCompleted).toBe(1);
    expect(result.taskPending).toBe(2);
    expect(result.overdueCount).toBe(1);
    expect(result.reminderTotal).toBe(4);
    expect(result.reminders.map((item) => item.id)).toEqual(['late', 'soon', 'later']);
  });

  it('handles empty data and ignores invalid reminder dates', () => {
    const result = summarizeDailyBriefing([], [
      { id: 'bad', title: 'Bad date', due_at: 'not-a-date' },
    ], now);

    expect(result).toEqual({
      taskTotal: 0,
      taskCompleted: 0,
      taskPending: 0,
      reminders: [],
      overdueCount: 0,
      reminderTotal: 0,
    });
  });
});
