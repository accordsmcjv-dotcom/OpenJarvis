package com.shivam.assistant.net;

import org.junit.Test;
import static org.junit.Assert.*;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;

@RunWith(RobolectricTestRunner.class)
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

    @Test public void normalizesTavilySearchResults() throws Exception {
        org.json.JSONObject raw=new org.json.JSONObject()
            .put("answer","ही चाचणी सारांश आहे.")
            .put("response_time","0.8")
            .put("results",new org.json.JSONArray().put(new org.json.JSONObject()
                .put("title","विश्वसनीय स्रोत").put("url","https://example.org/page")
                .put("content","स्रोतामधील माहिती.")));
        org.json.JSONObject report=DeepResearchClient.normalizeResponse(raw);
        assertEquals("ही चाचणी सारांश आहे.",report.getString("summary"));
        assertEquals(1,report.getJSONArray("findings").length());
        assertEquals("https://example.org/page",report.getJSONArray("findings").getJSONObject(0).getString("url"));
    }

    @Test public void rejectsNonHttpsSourceUrls() throws Exception {
        org.json.JSONObject raw=new org.json.JSONObject()
            .put("results",new org.json.JSONArray().put(new org.json.JSONObject()
                .put("title","अविश्वसनीय").put("url","http://example.org").put("content","मजकूर")));
        try { DeepResearchClient.normalizeResponse(raw); fail("Expected empty safe source rejection"); }
        catch (Exception expected) { assertTrue(expected.getMessage().contains("संबंधित स्रोत")); }
    }
}
