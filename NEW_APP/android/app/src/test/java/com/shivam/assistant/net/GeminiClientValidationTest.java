package com.shivam.assistant.net;

import static org.junit.Assert.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;

@RunWith(RobolectricTestRunner.class)
public class GeminiClientValidationTest {
    @Test
    public void acceptsValidConversationHistory() {
        java.util.List<GeminiClient.Turn> turns=new java.util.ArrayList<>();
        turns.add(new GeminiClient.Turn("user","नमस्कार"));
        turns.add(new GeminiClient.Turn("model","नमस्कार!"));
        GeminiClient.validateConversationHistory(turns);
    }

    @Test
    public void rejectsInvalidConversationHistory() {
        java.util.List<GeminiClient.Turn> turns=new java.util.ArrayList<>();
        turns.add(new GeminiClient.Turn("system","अवैध भूमिका"));
        try {
            GeminiClient.validateConversationHistory(turns);
            org.junit.Assert.fail("अपेक्षित IllegalArgumentException");
        } catch(IllegalArgumentException expected) { }
    }

    @Test public void usesCurrentGeminiFlashModel() {
        assertEquals("gemini-3.8-flash",GeminiClient.MODEL_ID);
    }
    @Test public void acceptsValidChatRequest() {
        GeminiClient.validateChatRequest("AIzaSyExampleKey123456789", "नमस्कार SHIVAM");
    }
    @Test public void rejectsMissingOrShortApiKeys() {
        for(String key:new String[]{null,"","short","   "}){
            try{GeminiClient.validateApiKey(key);fail("invalid key accepted");}
            catch(IllegalArgumentException expected){}
        }
    }
    @Test public void rejectsEmptyAndOversizedPrompts() {
        try{GeminiClient.validateChatRequest("AIzaSyExampleKey123456789","  ");fail("empty prompt accepted");}
        catch(IllegalArgumentException expected){}
        try{GeminiClient.validateChatRequest("AIzaSyExampleKey123456789",new String(new char[12001]).replace('\0','x'));fail("oversized prompt accepted");}
        catch(IllegalArgumentException expected){}
    }
}
