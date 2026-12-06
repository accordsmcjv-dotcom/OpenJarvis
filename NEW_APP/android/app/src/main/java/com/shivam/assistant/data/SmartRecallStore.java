package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;

/** Local Smart Recall over notes, the Digital Twin profile and consented learning entries. */
public final class SmartRecallStore {
    public static final class Match {
        public final String source,category,title,body;
        public final int score;
        Match(String source,String category,String title,String body,int score){
            this.source=source;this.category=category;this.title=title;this.body=body;this.score=score;
        }
    }
    private final NotesStore notes;
    private final DigitalTwinStore twin;
    private final SelfLearningStore learning;
    public SmartRecallStore(NotesStore notes,DigitalTwinStore twin,SelfLearningStore learning){
        this.notes=notes;this.twin=twin;this.learning=learning;
    }
    public List<Match> search(String query,int limit){
        if(query==null||query.trim().length()<2||query.trim().length()>100)throw new IllegalArgumentException("शोध २ ते १०० अक्षरांचा असावा.");
        String clean=query.trim();String q=clean.toLowerCase(Locale.ROOT);
        ArrayList<Match> out=new ArrayList<>();
        for(NotesStore.Note n:notes.search("",5000)){
            int score=score(q,n.title,n.content);
            if(score>0)out.add(new Match("नोंद","notes",n.title,n.content,score));
        }
        for(DigitalTwinStore.Entry e:twin.list(500)){
            int score=score(q,e.category+" "+e.title,e.details);
            if(score>0){score+=categoryWeight(e.category);out.add(new Match("Digital Twin",e.category,e.title,e.details,score));}
        }
        if(learning.isEnabled())for(SelfLearningStore.Entry e:learning.list(200)){
            int score=score(q,e.category+" "+e.title,e.value);
            if(score>0){score+=categoryWeight(e.category);out.add(new Match("Self Learning",e.category,e.title,e.value,score));}
        }
        Collections.sort(out,Comparator.comparingInt((Match m)->m.score).reversed());
        ArrayList<Match> ranked=new ArrayList<>();int notesSeen=0,twinSeen=0,learningSeen=0;
        for(Match match:out){
            if("नोंद".equals(match.source)){if(notesSeen++>=10)continue;}
            else if("Digital Twin".equals(match.source)){if(twinSeen++>=10)continue;}
            else if("Self Learning".equals(match.source)){if(learningSeen++>=10)continue;}
            ranked.add(match);
            if(ranked.size()>=Math.max(1,Math.min(30,limit)))break;
        }
        return ranked;
    }
    private static int categoryWeight(String category){
        if("preference".equals(category))return 4;
        if("project".equals(category)||"routine".equals(category)||"workflow".equals(category))return 3;
        if("personal_context".equals(category))return 2;
        return 1;
    }
    static int score(String q,String title,String body){
        String t=title==null?"":title.toLowerCase(Locale.ROOT), b=body==null?"":body.toLowerCase(Locale.ROOT);
        int score=t.equals(q)?120:t.contains(q)?80:0;
        if(b.contains(q))score+=30;
        boolean matched=t.contains(q)||b.contains(q);
        for(String token:q.split("\\s+"))if(token.length()>1){
            if(t.contains(token)){score+=12;matched=true;}
            if(b.contains(token)){score+=3;matched=true;}
        }
        return matched?score:0;
    }
}
