package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Groups locally recorded expenses by category for a simple cost comparison. */
public final class CostComparison {
    public static final class CategoryTotal {
        public final String category;public final double amount;public final int entries;
        CategoryTotal(String category,double amount,int entries){this.category=category;this.amount=amount;this.entries=entries;}
    }
    private CostComparison(){}
    public static List<CategoryTotal> summarize(List<FinanceStore.Entry> entries){
        Map<String,double[]> totals=new LinkedHashMap<>();
        if(entries!=null)for(FinanceStore.Entry e:entries){
            if(e==null||!"expense".equals(e.type)||Double.isNaN(e.amount)||Double.isInfinite(e.amount)||e.amount<=0)continue;
            String category=e.category==null||e.category.trim().isEmpty()?"इतर":e.category.trim();
            double[] value=totals.get(category);if(value==null){value=new double[2];totals.put(category,value);}value[0]+=e.amount;value[1]++;
        }
        ArrayList<CategoryTotal> out=new ArrayList<>();for(Map.Entry<String,double[]> e:totals.entrySet())out.add(new CategoryTotal(e.getKey(),e.getValue()[0],(int)e.getValue()[1]));
        Collections.sort(out,(a,b)->Double.compare(b.amount,a.amount));return out;
    }
}
