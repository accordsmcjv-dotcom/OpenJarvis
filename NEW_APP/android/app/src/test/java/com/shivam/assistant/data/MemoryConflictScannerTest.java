package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.Collections;
import org.junit.Test;

public class MemoryConflictScannerTest {
    @Test public void findsSameTitleWithDifferentContentOnly(){
        MemoryConflictScanner.Record a=new MemoryConflictScanner.Record("नोंदी","पत्ता","लातूर");
        MemoryConflictScanner.Record b=new MemoryConflictScanner.Record("Digital Twin"," पत्ता ","पुणे");
        MemoryConflictScanner.Record c=new MemoryConflictScanner.Record("नोंदी","काम","अहवाल");
        assertEquals(1,MemoryConflictScanner.scan(Arrays.asList(a,b,c),20).size());
        assertEquals(0,MemoryConflictScanner.scan(Arrays.asList(a,new MemoryConflictScanner.Record("इतर","पत्ता","लातूर")),20).size());
    }
    @Test public void respectsLimitAndNullInput(){
        MemoryConflictScanner.Record a=new MemoryConflictScanner.Record("A","same","one");
        MemoryConflictScanner.Record b=new MemoryConflictScanner.Record("B","same","two");
        MemoryConflictScanner.Record c=new MemoryConflictScanner.Record("C","same","three");
        assertEquals(1,MemoryConflictScanner.scan(Arrays.asList(a,b,c),1).size());
        assertTrue(MemoryConflictScanner.scan(null,10).isEmpty());
        assertTrue(MemoryConflictScanner.scan(Collections.emptyList(),10).isEmpty());
    }
}
