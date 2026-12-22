export type FinanceType = 'income' | 'expense';
export type FinanceRecord = { id: string; type: FinanceType; amount: number; category: string; note: string; date: string; created_at?: string };
export type FinanceBudget = { month: string; category: string; amount: number };
export type FinanceSummary = { income: number; expense: number; balance: number; byCategory: Array<{ category: string; amount: number; percent: number }> };

export function summarizeFinance(items: FinanceRecord[], month: string): FinanceSummary {
  const selected = items.filter((item) => item.date?.startsWith(month));
  const income = selected.filter((item) => item.type === 'income').reduce((sum, item) => sum + item.amount, 0);
  const expense = selected.filter((item) => item.type === 'expense').reduce((sum, item) => sum + item.amount, 0);
  const categories = new Map<string, number>();
  for (const item of selected) {
    if (item.type !== 'expense') continue;
    categories.set(item.category, (categories.get(item.category) ?? 0) + item.amount);
  }
  const byCategory = [...categories.entries()]
    .map(([category, amount]) => ({ category, amount, percent: expense > 0 ? (amount / expense) * 100 : 0 }))
    .sort((a, b) => b.amount - a.amount);
  return { income, expense, balance: income - expense, byCategory };
}

export function getBudgetStatus(budget: FinanceBudget, spent: number) {
  const remaining = budget.amount - spent;
  return { spent, remaining, percent: budget.amount > 0 ? Math.min(100, (spent / budget.amount) * 100) : 0, exceeded: remaining < 0 };
}

export function formatRupees(value: number): string {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(value);
}
