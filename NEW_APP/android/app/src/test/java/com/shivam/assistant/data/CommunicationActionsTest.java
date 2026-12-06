package com.shivam.assistant.data;

import static org.junit.Assert.*;
import org.junit.Test;

public class CommunicationActionsTest {
    @Test public void normalizesPhoneAndMessage(){
        assertEquals("+919876543210",CommunicationActions.validatePhone("+91 98765-43210"));
        assertEquals("नमस्कार",CommunicationActions.validateMessage(" नमस्कार "));
    }
    @Test public void rejectsInvalidPhoneAndEmptyMessage(){
        assertThrows(IllegalArgumentException.class,()->CommunicationActions.validatePhone("123"));
        assertThrows(IllegalArgumentException.class,()->CommunicationActions.validatePhone("abc1234567"));
        assertThrows(IllegalArgumentException.class,()->CommunicationActions.validateMessage(" "));
    }
}
