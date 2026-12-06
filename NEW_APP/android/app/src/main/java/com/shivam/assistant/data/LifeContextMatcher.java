package com.shivam.assistant.data;

import java.util.Locale;

/** Small, deterministic matcher shared by the local Life Context screen and tests. */
public final class LifeContextMatcher {
    private LifeContextMatcher(){}
    public static boolean matches(String query,String... fields){
        if(query==null)return false;
        String q=query.trim().toLowerCase(Locale.ROOT);
        if(q.length()<2||q.length()>100||fields==null)return false;
        for(String field:fields)if(field!=null&&field.toLowerCase(Locale.ROOT).contains(q))return true;
        return false;
    }
}
