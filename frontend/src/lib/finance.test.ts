import { describe, expect, it } from 'vitest';
import { getBudgetStatus, summarizeFinance } from './finance';
const records = [
 {id:'1',type:'income' as const,amount:50000,category:'पगार',note:'',date:'2026-12-01'},
 {id:'2',type:'expense' as const,amount:1200,category:'किराणा',note:'',date:'2026-12-02'},
 {id:'3',type:'expense' as const,amount:800,category:'प्रवास',note:'',date:'2026-12-03'},
 {id:'4',type:'expense' as const,amount:400,category:'किराणा',note:'',date:'2026-11-30'},
];
describe('finance intelligence',()=>{
 it('summarizes only the selected month and groups expenses by category',()=>{
  const result=summarizeFinance(records,'2026-12');
  expect(result.income).toBe(50000); expect(result.expense).toBe(2000); expect(result.balance).toBe(48000);
  expect(result.byCategory[0]).toMatchObject({category:'किराणा',amount:1200,percent:60});
 });
 it('reports remaining budget and over-budget state',()=>{
  expect(getBudgetStatus({month:'2026-12',category:'एकूण खर्च',amount:1000},1200)).toMatchObject({remaining:-200,exceeded:true,percent:100});
 });
 it('handles zero spending safely',()=>expect(summarizeFinance([],'2026-12').byCategory).toEqual([]));
});
