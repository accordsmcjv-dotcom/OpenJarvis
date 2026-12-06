package com.shivam.assistant.data;

import org.junit.Test;
import static org.junit.Assert.*;

/** Deterministic ranking tests for the local Smart Recall scorer. */
public class SmartRecallStoreTest {
    @Test public void exactTitleRanksHighest() {
        assertEquals(132, SmartRecallStore.score("मराठी", "मराठी", ""));
    }

    @Test public void titlePhraseRanksAboveBodyPhrase() {
        assertTrue(SmartRecallStore.score("साधी मराठी", "साधी मराठी उत्तरे", "") >
                SmartRecallStore.score("साधी मराठी", "इतर", "साधी मराठी"));
    }

    @Test public void tokenMatchesAreFound() {
        assertTrue(SmartRecallStore.score("मराठी उत्तर", "मराठी भाषेत उत्तर", "") > 0);
    }

    @Test public void unrelatedTextDoesNotMatch() {
        assertEquals(0, SmartRecallStore.score("रेल्वे वेळ", "खरेदी यादी", "घरातील कामे"));
    }

    @Test public void nullFieldsAreSafe() {
        assertEquals(0, SmartRecallStore.score("माहिती", null, null));
    }
}
