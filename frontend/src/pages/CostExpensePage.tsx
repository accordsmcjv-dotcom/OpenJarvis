import { useCallback, useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import { ArrowDownLeft, ArrowUpRight, Plus, Pencil, Trash2, Wallet, Target, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import { apiFetch } from '../lib/api';
import type { FinanceBudget, FinanceRecord } from '../lib/finance';
import { formatRupees, getBudgetStatus, summarizeFinance } from '../lib/finance';

const today = () => {
  const date = new Date();
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
};
const currentMonth = () => today().slice(0, 7);
const categories = ['घरखर्च', 'किराणा', 'प्रवास', 'इंधन', 'वीज-पाणी', 'आरोग्य', 'शिक्षण', 'बिल/रिचार्ज', 'खरेदी', 'मनोरंजन', 'पगार', 'व्यवसाय', 'इतर'];

type FormState = { type: 'income' | 'expense'; amount: string; category: string; note: string; date: string };
const emptyForm = (): FormState => ({ type: 'expense', amount: '', category: 'घरखर्च', note: '', date: today() });

export function CostExpensePage() {
  const [items, setItems] = useState<FinanceRecord[]>([]);
  const [budgets, setBudgets] = useState<FinanceBudget[]>([]);
  const [month, setMonth] = useState(currentMonth());
  const [form, setForm] = useState<FormState>(emptyForm());
  const [editing, setEditing] = useState<string | null>(null);
  const [budgetCategory, setBudgetCategory] = useState('एकूण खर्च');
  const [budgetAmount, setBudgetAmount] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const response = await apiFetch('/v1/finance');
      if (!response.ok) throw new Error('खर्च माहिती मिळाली नाही.');
      const data = await response.json();
      setItems(Array.isArray(data.items) ? data.items : []);
      setBudgets(Array.isArray(data.budgets) ? data.budgets : []);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'माहिती मिळाली नाही.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const summary = useMemo(() => summarizeFinance(items, month), [items, month]);
  const monthItems = useMemo(
    () => items.filter((item) => item.date?.startsWith(month)).sort((a, b) => b.date.localeCompare(a.date)),
    [items, month],
  );
  const monthBudgets = budgets.filter((budget) => budget.month === month);
  const spendFor = (category: string) => monthItems
    .filter((item) => item.type === 'expense' && (category === 'एकूण खर्च' || item.category === category))
    .reduce((sum, item) => sum + item.amount, 0);
  const budgetRows = monthBudgets.map((budget) => {
    const spent = spendFor(budget.category);
    return { budget, spent, status: getBudgetStatus(budget, spent) };
  });

  const submitRecord = async (event: FormEvent) => {
    event.preventDefault();
    const amount = Number(form.amount);
    if (!Number.isFinite(amount) || amount <= 0 || amount > 1000000000) {
      toast.error('योग्य रक्कम भरा.');
      return;
    }
    if (!form.category.trim() || !form.date) {
      toast.error('वर्ग आणि तारीख आवश्यक आहे.');
      return;
    }
    setSaving(true);
    try {
      const response = await apiFetch('/v1/finance', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...form, amount, action: editing ? 'update' : 'create', id: editing }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'नोंद जतन झाली नाही.');
      toast.success(editing ? 'नोंद बदलली.' : 'नोंद जतन झाली.');
      setForm(emptyForm());
      setEditing(null);
      await refresh();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'नोंद जतन झाली नाही.');
    } finally {
      setSaving(false);
    }
  };

  const editRecord = (item: FinanceRecord) => {
    setEditing(item.id);
    setForm({ type: item.type, amount: String(item.amount), category: item.category, note: item.note || '', date: item.date });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const deleteRecord = async (id: string) => {
    if (!window.confirm('ही खर्च नोंद कायमची हटवायची आहे का?')) return;
    try {
      const response = await apiFetch('/v1/finance', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'delete', id }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'हटवता आले नाही.');
      toast.success('नोंद हटवली.');
      await refresh();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'हटवता आले नाही.');
    }
  };

  const saveBudget = async (event: FormEvent) => {
    event.preventDefault();
    const amount = Number(budgetAmount);
    if (!Number.isFinite(amount) || amount <= 0 || amount > 1000000000) {
      toast.error('योग्य बजेट रक्कम भरा.');
      return;
    }
    try {
      const response = await apiFetch('/v1/finance', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'budget', month, category: budgetCategory, amount }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'बजेट जतन झाले नाही.');
      setBudgetAmount('');
      toast.success('मासिक बजेट जतन झाले.');
      await refresh();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'बजेट जतन झाले नाही.');
    }
  };

  const card = 'hud-panel rounded-2xl border p-4';
  return (
    <main className="flex-1 min-h-0 overflow-y-auto p-3 sm:p-6">
      <div className="mx-auto max-w-5xl space-y-5">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs tracking-[.25em] opacity-60">SHIVAM · SMART FINANCE</p>
            <h1 className="text-2xl font-bold">Cost & Expense Intelligence</h1>
            <p className="text-sm opacity-65">खर्च, उत्पन्न आणि मासिक बजेट — सर्व नोंदी तुमच्या स्थानिक SHIVAM मध्ये.</p>
          </div>
          <button onClick={() => void refresh()} className="rounded-xl border px-3 py-2 text-sm flex items-center gap-2">
            <RefreshCw size={15} /> ताजे करा
          </button>
        </header>

        <div className="flex items-center gap-3">
          <label className="text-sm opacity-70" htmlFor="finance-month">महिना</label>
          <input id="finance-month" type="month" value={month} onChange={(event) => setMonth(event.target.value)} className="rounded-lg border bg-transparent px-3 py-2" />
        </div>

        <section className="grid gap-3 sm:grid-cols-3">
          <div className={card}>
            <div className="flex items-center gap-2 text-sm opacity-65"><ArrowDownLeft size={17} /> एकूण उत्पन्न</div>
            <p className="mt-2 text-2xl font-semibold text-emerald-400">{formatRupees(summary.income)}</p>
          </div>
          <div className={card}>
            <div className="flex items-center gap-2 text-sm opacity-65"><ArrowUpRight size={17} /> एकूण खर्च</div>
            <p className="mt-2 text-2xl font-semibold text-rose-400">{formatRupees(summary.expense)}</p>
          </div>
          <div className={card}>
            <div className="flex items-center gap-2 text-sm opacity-65"><Wallet size={17} /> शिल्लक</div>
            <p className="mt-2 text-2xl font-semibold">{formatRupees(summary.balance)}</p>
          </div>
        </section>

        <section className="grid gap-4 lg:grid-cols-2">
          <form onSubmit={submitRecord} className={card + ' space-y-3'}>
            <h2 className="font-semibold flex items-center gap-2"><Plus size={17} />{editing ? 'नोंद बदला' : 'नवीन नोंद'}</h2>
            <div className="grid grid-cols-2 gap-2">
              <button type="button" onClick={() => setForm((state) => ({ ...state, type: 'expense' }))} className={'rounded-lg border p-2 text-sm ' + (form.type === 'expense' ? 'bg-rose-500/15 border-rose-400' : '')}>खर्च</button>
              <button type="button" onClick={() => setForm((state) => ({ ...state, type: 'income' }))} className={'rounded-lg border p-2 text-sm ' + (form.type === 'income' ? 'bg-emerald-500/15 border-emerald-400' : '')}>उत्पन्न</button>
            </div>
            <label className="block text-sm">रक्कम (₹)
              <input required type="number" min="0.01" max="1000000000" step="0.01" value={form.amount} onChange={(event) => setForm((state) => ({ ...state, amount: event.target.value }))} className="mt-1 w-full rounded-lg border bg-transparent px-3 py-2" />
            </label>
            <label className="block text-sm">वर्ग
              <select value={form.category} onChange={(event) => setForm((state) => ({ ...state, category: event.target.value }))} className="mt-1 w-full rounded-lg border bg-[var(--color-bg-secondary)] px-3 py-2 text-[var(--color-text)]">
                {categories.map((category) => <option key={category}>{category}</option>)}
              </select>
            </label>
            <label className="block text-sm">तारीख
              <input required type="date" value={form.date} onChange={(event) => setForm((state) => ({ ...state, date: event.target.value }))} className="mt-1 w-full rounded-lg border bg-transparent px-3 py-2" />
            </label>
            <label className="block text-sm">तपशील (ऐच्छिक)
              <input maxLength={2000} value={form.note} onChange={(event) => setForm((state) => ({ ...state, note: event.target.value }))} placeholder="उदा. महिन्याचे किराणा सामान" className="mt-1 w-full rounded-lg border bg-transparent px-3 py-2" />
            </label>
            <div className="flex gap-2">
              <button disabled={saving} className="flex-1 rounded-xl border p-2 font-medium" style={{ background: 'var(--color-accent-subtle)' }}>{saving ? 'जतन होत आहे…' : editing ? 'बदल जतन करा' : 'नोंद जतन करा'}</button>
              {editing && <button type="button" onClick={() => { setEditing(null); setForm(emptyForm()); }} className="rounded-xl border px-4">रद्द</button>}
            </div>
          </form>

          <div className="space-y-4">
            <form onSubmit={saveBudget} className={card + ' space-y-3'}>
              <h2 className="font-semibold flex items-center gap-2"><Target size={17} /> मासिक बजेट ठरवा</h2>
              <label className="block text-sm">बजेटचा प्रकार
                <select value={budgetCategory} onChange={(event) => setBudgetCategory(event.target.value)} className="mt-1 w-full rounded-lg border bg-[var(--color-bg-secondary)] px-3 py-2 text-[var(--color-text)]">
                  {['एकूण खर्च', ...categories.filter((category) => !['पगार', 'व्यवसाय'].includes(category))].map((category) => <option key={category}>{category}</option>)}
                </select>
              </label>
              <label className="block text-sm">बजेट मर्यादा (₹)
                <input required type="number" min="0.01" max="1000000000" step="0.01" value={budgetAmount} onChange={(event) => setBudgetAmount(event.target.value)} className="mt-1 w-full rounded-lg border bg-transparent px-3 py-2" />
              </label>
              <button className="w-full rounded-xl border p-2" style={{ background: 'var(--color-accent-subtle)' }}>बजेट जतन करा</button>
              <p className="text-xs opacity-55">बजेट निवडलेल्या महिन्यासाठी आणि प्रकारासाठी जतन होईल.</p>
            </form>

            <section className={card + ' space-y-3'}>
              <h2 className="font-semibold">बजेट वापर</h2>
              {budgetRows.length ? budgetRows.map(({ budget, spent, status }) => (
                <div key={budget.category} className="space-y-1">
                  <div className="flex justify-between gap-2 text-sm"><span>{budget.category}</span><span>{formatRupees(spent)} / {formatRupees(budget.amount)}</span></div>
                  <div className="h-2 overflow-hidden rounded-full bg-white/10">
                    <div className="h-full rounded-full" style={{ width: status.percent + '%', background: status.exceeded ? '#ef4444' : 'var(--color-accent)' }} />
                  </div>
                  <p className={'text-xs ' + (status.exceeded ? 'text-rose-400' : 'opacity-60')}>{status.exceeded ? 'बजेटपेक्षा ' + formatRupees(Math.abs(status.remaining)) + ' जास्त' : formatRupees(status.remaining) + ' शिल्लक'}</p>
                </div>
              )) : <p className="text-sm opacity-55">या महिन्यासाठी बजेट ठरवलेले नाही.</p>}
            </section>
          </div>
        </section>

        <section className={card + ' space-y-3'}>
          <h2 className="font-semibold">खर्चाचे विश्लेषण</h2>
          {summary.byCategory.length ? summary.byCategory.map((row) => (
            <div key={row.category} className="space-y-1">
              <div className="flex justify-between text-sm"><span>{row.category}</span><span>{formatRupees(row.amount)} · {row.percent.toFixed(1)}%</span></div>
              <div className="h-2 rounded-full bg-white/10 overflow-hidden"><div className="h-full rounded-full" style={{ width: row.percent + '%', background: 'var(--color-accent)' }} /></div>
            </div>
          )) : <p className="text-sm opacity-55">या महिन्यात खर्चाची नोंद नाही.</p>}
        </section>

        <section className={card + ' space-y-3'}>
          <div className="flex items-center justify-between"><h2 className="font-semibold">खर्च आणि उत्पन्न नोंदी</h2><span className="text-xs opacity-60">{monthItems.length} नोंदी</span></div>
          {loading ? <p className="text-sm opacity-60">माहिती आणत आहे…</p> : monthItems.length ? monthItems.map((item) => (
            <div key={item.id} className="flex items-center gap-3 border-t py-3">
              <div className={'rounded-xl p-2 ' + (item.type === 'income' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400')}>{item.type === 'income' ? <ArrowDownLeft size={17} /> : <ArrowUpRight size={17} />}</div>
              <div className="min-w-0 flex-1"><p className="font-medium text-sm">{item.category}</p><p className="text-xs opacity-55 truncate">{item.date}{item.note ? ' · ' + item.note : ''}</p></div>
              <strong className="text-sm whitespace-nowrap">{item.type === 'income' ? '+' : '−'}{formatRupees(item.amount)}</strong>
              <button aria-label="नोंद बदला" title="बदला" onClick={() => editRecord(item)} className="rounded-lg border p-2"><Pencil size={14} /></button>
              <button aria-label="नोंद हटवा" title="हटवा" onClick={() => void deleteRecord(item.id)} className="rounded-lg border p-2 text-rose-400"><Trash2 size={14} /></button>
            </div>
          )) : <p className="text-sm opacity-55">या महिन्यात अजून नोंद नाही.</p>}
        </section>
        <p className="text-xs opacity-50">टीप: हे वैयक्तिक खर्च व्यवस्थापन आहे. बँक खात्याशी जोडणी किंवा व्यवहार आपोआप वाचणे यात समाविष्ट नाही.</p>
      </div>
    </main>
  );
}
