package com.shivam.assistant.data;

import static org.junit.Assert.*;
import org.junit.Test;

public class MemoryDashboardSummaryTest {
    @Test public void totalsAllLocalMemoryCategoriesWithoutExposingContent(){
        MemoryDashboardSummary s=new MemoryDashboardSummary(2,3,4,5,6,1,7,8,9,10);
        assertEquals(55,s.total());assertTrue(s.asMarathi().contains("ज्ञान-जाळे संबंध: 8"));assertFalse(s.asMarathi().contains("secret"));
    }
    @Test public void clampsNegativeCounts(){
        MemoryDashboardSummary s=new MemoryDashboardSummary(-1,0,0,0,0,0,0,0,0,0);
        assertEquals(0,s.notes);assertEquals(0,s.total());
    }
}
