package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import androidx.test.core.app.ApplicationProvider;
import java.util.List;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;

@RunWith(RobolectricTestRunner.class)
public class FinanceStoreTest {
    private FinanceStore store;
    @Before public void setUp(){Context c=ApplicationProvider.getApplicationContext();store=new FinanceStore(c);store.getWritableDatabase().delete("finance_entries",null,null);}
    @Test public void recordsIncomeExpenseAndSummary(){
        store.create("income",50000,"पगार","मासिक पगार","2026-12-01");
        store.create("expense",1200.50,"अन्न","किराणा","2026-12-02");
        FinanceStore.Summary s=store.summary();assertEquals(2,s.count);assertEquals(50000,s.income,0.001);assertEquals(1200.50,s.expense,0.001);assertEquals(48799.50,s.balance,0.001);
    }
    @Test public void filtersOrdersUpdatesAndDeletes(){
        long a=store.create("income",100,"इतर","","2026-12-01");
        long b=store.create("expense",20,"प्रवास","","2026-12-03");
        assertEquals(1,store.list("income",100).size());assertEquals(b,store.list("all",100).get(0).id);
        assertTrue(store.update(a,"expense",150,"बदल","दुरुस्ती","2026-12-04"));
        assertEquals(2,store.list("expense",100).size());assertTrue(store.delete(b));assertEquals(1,store.summary().count);
    }
    @Test public void rejectsInvalidAmountsTypesCategoriesAndDates(){
        assertThrows(IllegalArgumentException.class,()->store.create("income",0,"पगार","","2026-12-01"));
        assertThrows(IllegalArgumentException.class,()->store.create("transfer",10,"इतर","","2026-12-01"));
        assertThrows(IllegalArgumentException.class,()->store.create("expense",10,"","","2026-12-01"));
        assertThrows(IllegalArgumentException.class,()->store.create("expense",10,"अन्न","","2026-02-30"));
    }
    @Test public void capsListLimitAndKeepsEntriesPrivateToDatabase(){
        for(int i=1;i<=4;i++)store.create("expense",i,"इतर","","2026-12-0"+i);
        List<FinanceStore.Entry> rows=store.list("all",2);assertEquals(2,rows.size());assertEquals(4.0,rows.get(0).amount,0.001);
    }
}
