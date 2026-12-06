package com.shivam.assistant.data;

import static org.junit.Assert.*;
import org.junit.Test;

public class OfflineStatusTest {
    @Test public void distinguishesValidatedInternetFromOffline(){
        assertEquals("इंटरनेट उपलब्ध",OfflineStatus.networkLabel(true));
        assertEquals("ऑफलाइन / इंटरनेट उपलब्ध नाही",OfflineStatus.networkLabel(false));
        assertTrue(OfflineStatus.aiLabel(false).contains("इंटरनेट आवश्यक"));
    }
    @Test public void listsLocalFeatures(){
        assertTrue(OfflineStatus.localFeatures().contains("नोंदी"));
        assertTrue(OfflineStatus.localFeatures().contains("स्थानिक बॅकअप"));
    }
}
