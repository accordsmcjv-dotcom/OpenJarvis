package com.shivam.assistant.data;

import static org.junit.Assert.*;
import org.junit.Test;

public class DocumentComposerTest {
    @Test public void validatesAndCountsWords(){
        DocumentComposer.validate("अहवाल","पहिला परिच्छेद\nदुसरा परिच्छेद");
        assertEquals(4,DocumentComposer.wordCount("एक दोन\nतीन चार"));
        assertEquals(0,DocumentComposer.wordCount("  "));
    }
    @Test public void rejectsInvalidDocumentAndSanitizesFilename(){
        assertThrows(IllegalArgumentException.class,()->DocumentComposer.validate(" ","मजकूर"));
        assertThrows(IllegalArgumentException.class,()->DocumentComposer.validate("शीर्षक"," "));
        assertEquals("My_Report",DocumentComposer.safeFilename("My Report"));
        assertEquals("a_b_c",DocumentComposer.safeFilename("a/b:c"));
    }
}
