package com.shivam.assistant.data;

import static org.junit.Assert.*;
import org.junit.Test;

public class LifeContextMatcherTest {
    @Test public void matchesAcrossFieldsCaseInsensitively(){
        assertTrue(LifeContextMatcher.matches("meeting","घर","Client Meeting tomorrow"));
        assertTrue(LifeContextMatcher.matches("मल्हार","शाळा","मल्हारचा कार्यक्रम"));
    }
    @Test public void rejectsEmptyShortLongAndNullQueries(){
        assertFalse(LifeContextMatcher.matches(null,"value"));
        assertFalse(LifeContextMatcher.matches(" ","value"));
        assertFalse(LifeContextMatcher.matches("a","value"));
        assertFalse(LifeContextMatcher.matches(repeat('x',101),"value"));
        assertFalse(LifeContextMatcher.matches("query",(String[])null));
    }
    private static String repeat(char c,int n){StringBuilder b=new StringBuilder();for(int i=0;i<n;i++)b.append(c);return b.toString();}
}
