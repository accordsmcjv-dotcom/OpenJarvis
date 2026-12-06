package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Exact-title conflict candidates only; users review them, no record is changed. */
public final class MemoryConflictScanner {
    public static final class Record {
        public final String source,title,content;
        public Record(String source,String title,String content){this.source=source==null?"स्थानिक":source;this.title=title==null?"":title;this.content=content==null?"":content;}
    }
    public static final class Conflict {
        public final Record first,second;
        Conflict(Record first,Record second){this.first=first;this.second=second;}
    }
    private MemoryConflictScanner(){}
    public static List<Conflict> scan(List<Record> records,int limit){
        ArrayList<Conflict> out=new ArrayList<>();if(records==null)return out;
        int cap=Math.max(1,Math.min(100,limit));
        for(int i=0;i<records.size()&&out.size()<cap;i++){
            Record a=records.get(i);String key=normalize(a.title);if(key.isEmpty()||a.content.trim().isEmpty())continue;
            for(int j=i+1;j<records.size()&&out.size()<cap;j++){
                Record b=records.get(j);if(key.equals(normalize(b.title))&&!normalize(a.content).equals(normalize(b.content)))out.add(new Conflict(a,b));
            }
        }
        return out;
    }
    private static String normalize(String value){return value==null?"":value.trim().toLowerCase(Locale.ROOT).replaceAll("\\s+"," ");}
}
