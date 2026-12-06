package com.shivam.assistant.net;

import org.junit.Test;
import static org.junit.Assert.*;

public class DeepResearchClientTest {
    @Test public void acceptsValidQueryAndKey() {
        DeepResearchClient.validate("tavily-test-key","भारतामधील सौरऊर्जा");
    }
    @Test public void rejectsMissingKey() {
        try { DeepResearchClient.validate(" ","कृत्रिम बुद्धिमत्ता"); fail("Expected invalid key"); }
        catch (IllegalArgumentException expected) { assertTrue(expected.getMessage().contains("Tavily")); }
    }
    @Test public void rejectsQueryBelowMinimumLength() {
        try { DeepResearchClient.validate("valid-key","अ"); fail("Expected short query rejection"); }
        catch (IllegalArgumentException expected) { assertTrue(expected.getMessage().contains("३ ते ५००")); }
    }
    @Test public void rejectsQueryAboveMaximumLength() {
        try { DeepResearchClient.validate("valid-key",new String(new char[501]).replace('\0','क')); fail("Expected long query rejection"); }
        catch (IllegalArgumentException expected) { assertTrue(expected.getMessage().contains("३ ते ५००")); }
    }
    @Test public void rejectsOversizedKey() {
        try { DeepResearchClient.validate(new String(new char[501]).replace('\0','k'),"संशोधन विषय"); fail("Expected long key rejection"); }
        catch (IllegalArgumentException expected) { assertTrue(expected.getMessage().contains("Tavily")); }
    }
}
