package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** On-device pattern scan. It never uploads or persists matched text. */
    private static final Pattern EMAIL=Pattern.compile("(?i)(?<![A-Z0-9._%+-])[A-Z0-9._%+-]{1,64}@[A-Z0-9.-]{1,190}\\.[A-Z]{2,}(?![A-Z0-9.-])");
    private static final Pattern PHONE=Pattern.compile("(?<!\\d)(?:\\+91[\\s-]?)?[6-9]\\d{9}(?!\\d)");
    private static final Pattern AADHAAR=Pattern.compile("(?<!\\d)\\d{4}[\\s-]?\\d{4}[\\s-]?\\d{4}(?!\\d)");
    private static final Pattern PAN=Pattern.compile("(?i)(?<![A-Z])([A-Z]{5}\\d{4}[A-Z])(?![A-Z])");
    private static final Pattern SECRET=Pattern.compile("(?i)(?:AIza[0-9A-Za-z_-]{25,}|sk-[0-9A-Za-z_-]{20,}|(?:api[_-]?key|secret|token)\\s*[:=]\\s*['\"]?[A-Za-z0-9_./+=-]{12,})");
    private static final Pattern SECRET=Pattern.compile("(?i)(?:AIza[0-9A-Za-z_-]{25,}|sk-[0-9A-Za-z_-]{20,}|(?:api[_-]?key|secret|token)\\\\s*[:=]\\\\s*['\\\\\"]?[A-Za-z0-9_./+=-]{12,})");

    public static final class Finding {
        public final String kind,source,maskedPreview;
        public final long recordId;
        Finding(String kind,String source,long recordId,String preview){this.kind=kind;this.source=source;this.recordId=recordId;this.maskedPreview=preview;}
    }
    private PrivacyScanner(){}
    public static List<Finding> scan(List<NotesStore.Note> notes,List<TasksStore.Task> tasks){
        ArrayList<Finding> out=new ArrayList<>();
        if(notes!=null)for(NotesStore.Note n:notes){add(out,"नोंद",n.id,n.title+" "+n.content);}
        if(tasks!=null)for(TasksStore.Task t:tasks){add(out,"काम",t.id,t.title+" "+t.details+" "+t.nextStep);}
        return out;
    }
    public static List<Finding> inspect(String source,long id,String text){
        ArrayList<Finding> out=new ArrayList<>();add(out,source,id,text);return out;
    }
    private static void add(List<Finding> out,String source,long id,String text){
        if(text==null||out.size()>=100)return;
        detect(out,source,id,text,EMAIL,"ईमेल");
        detect(out,source,id,text,PHONE,"फोन क्रमांक");
        detect(out,source,id,text,AADHAAR,"ओळख क्रमांक");
        detect(out,source,id,text,PAN,"ओळख क्रमांक");
        detect(out,source,id,text,SECRET,"संभाव्य गुप्त कळ");
    }
    private static void detect(List<Finding> out,String source,long id,String text,Pattern pattern,String kind){
        if(out.size()>=100)return;
        Matcher m=pattern.matcher(text);
        if(m.find()){
            String masked=m.replaceAll("[लपवले]");
            if(masked.length()>180)masked=masked.substring(0,180)+"…";
            out.add(new Finding(kind,source,id,masked));
        }
    }
}
