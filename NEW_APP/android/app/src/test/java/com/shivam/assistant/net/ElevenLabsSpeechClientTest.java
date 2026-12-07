package com.shivam.assistant.net;

import static org.junit.Assert.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;

@RunWith(RobolectricTestRunner.class)
public class ElevenLabsSpeechClientTest {
    @Test public void usesConfiguredSwapnilJMarathiVoice() {
        assertEquals("sY45IbgHsqwL3lqU9fLk",ElevenLabsSpeechClient.VOICE_ID);
        assertTrue(ElevenLabsSpeechClient.VOICE_NAME.contains("Swapnil J"));
    }
    @Test public void trimsAndBoundsSpeechText() {
        assertEquals("नमस्कार",ElevenLabsSpeechClient.normalizeText("  नमस्कार  "));
        String longText=new String(new char[5000]).replace('\0','अ');
        assertEquals(4500,ElevenLabsSpeechClient.normalizeText(longText).length());
    }
    @Test public void acceptsAudioContentTypesOnly() {
        assertTrue(ElevenLabsSpeechClient.isAudioContentType("audio/mpeg"));
        assertTrue(ElevenLabsSpeechClient.isAudioContentType("audio/mp3; charset=binary"));
        assertFalse(ElevenLabsSpeechClient.isAudioContentType("application/json"));
        assertFalse(ElevenLabsSpeechClient.isAudioContentType(null));
    }
    @Test public void rejectsMissingSpeechTextAndApiKey() {
        try{ElevenLabsSpeechClient.validateApiKey(" ");fail("empty key accepted");}
        catch(IllegalArgumentException expected){}
        try{ElevenLabsSpeechClient.normalizeText(" ");fail("empty text accepted");}
        catch(IllegalArgumentException expected){}
    }
}
