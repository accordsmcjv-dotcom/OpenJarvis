package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.List;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class CostComparisonTest {
    @Test public void groupsExpensesAndSortsLargestFirst(){
        FinanceStore store=new FinanceStore(RuntimeEnvironment.getApplication());
        store.create("expense",1200,"वीज","", "2026-12-01");
        store.create("expense",800,"वीज","", "2026-12-02");
        store.create("expense",500,"प्रवास","", "2026-12-03");
        store.create("income",9000,"पगार","", "2026-12-04");
        List<CostComparison.CategoryTotal> result=CostComparison.summarize(store.list("all",100));
        assertEquals(2,result.size());assertEquals("वीज",result.get(0).category);assertEquals(2000d,result.get(0).amount,0.001);assertEquals(2,result.get(0).entries);
        store.close();
    }
}
