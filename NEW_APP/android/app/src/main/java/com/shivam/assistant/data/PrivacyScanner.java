package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** On-device pattern scan. It never uploads or persists matched text. */
public final class PrivacyScanner {
    private static final Pattern EMAIL=Pattern.compile("(?i)[A-Z0-9._%+-]{1,64}@[A-Z0-9.-]{1,190}\\.[A-Z]{2,}");
    private static final Pattern PHONE=Pattern.compile("(?:\\+91[\\s-]?)?[6-9]\\d{9}");
    private static final Pattern AADHAAR=Pattern.compile("\\b\\d{4}[\\s-]?\\d{4}[\\s-]?\\d{4}\\b");
    private static final Pattern PAN=Pattern.compile("(?i)\\b[A-Z]{5}\\d{4}[A-Z]\\b");
    private static final Pattern SECRET=Pattern.compile("(?i)(?:AIza[0-9A-Za-z_-]{25,}|sk-[0-9A-Za-z_-]{20,}|(?:api[_-]?key|password|secret|token|otp)\\s*[:=]\\s*['\"]?[A-Za-z0-9_./+=-]{6,})");

    public static final class Finding {
        public final String kind,source,maskedPreview;
        public final long recordId;
        Finding(String kind,String source,long recordId,String preview){this.kind=kind;this.source=source;this.recordId=recordId;this.maskedPreview=preview;}
    }
    private PrivacyScanner(){}
    public static List<Finding> scan(List<NotesStore.Note> notes,List<TasksStore.Task> tasks){
        return scan(notes,tasks,null,null);
    }
    public static List<Finding> scan(List<NotesStore.Note> notes,List<TasksStore.Task> tasks,
                                     List<DigitalTwinStore.Entry> twin,List<SelfLearningStore.Entry> learning){
        ArrayList<Finding> out=new ArrayList<>();
        if(notes!=null)for(NotesStore.Note n:notes)add(out,"नोंद",n.id,n.title+" "+n.content);
        if(tasks!=null)for(TasksStore.Task t:tasks)add(out,"काम",t.id,t.title+" "+t.details+" "+t.nextStep);
        if(twin!=null)for(DigitalTwinStore.Entry e:twin)add(out,"Digital Twin",e.id,e.category+" "+e.title+" "+e.details);
        if(learning!=null)for(SelfLearningStore.Entry e:learning)add(out,"Self Learning",e.id,e.category+" "+e.title+" "+e.value);
        return out;
    }
    /** Includes local Agent prompts, conversations, tasks, run outputs, Learning Log and trace details. */
    public static List<Finding> scanAgents(AgentStore store){
        ArrayList<Finding> out=new ArrayList<>();
        if(store==null)return out;
        for(AgentStore.Agent agent:store.list()){
            add(out,"Agent सूचना",agent.id,agent.name+" "+agent.instructions);
            for(AgentStore.Message message:store.messages(agent.id,100))
                add(out,"Agent संवाद",message.id,message.content);
            for(AgentStore.Task task:store.tasks(agent.id))
                add(out,"Agent काम",task.id,task.description);
            for(AgentStore.Run run:store.runs(agent.id,100)){
                add(out,"Agent Run",run.id,run.taskDescription+" "+run.output+" "+run.error);
            }
            for(AgentStore.Learning item:store.learning(agent.id,100))
                add(out,"Agent Learning Log",item.id,item.content);
            for(AgentStore.Trace trace:store.traces(agent.id,200))
                add(out,"Agent Trace",trace.id,trace.event+" "+trace.detail);
            for(AgentStore.Channel channel:store.channels(agent.id))
                add(out,"Agent Channel",channel.id,channel.type+" "+channel.destination);
            if(out.size()>=100)break;
        }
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
    private static String maskAll(String text){
        String masked=text;
        Pattern[] patterns={EMAIL,PHONE,AADHAAR,PAN,SECRET};
        for(Pattern pattern:patterns)masked=pattern.matcher(masked).replaceAll("[लपवले]");
        return masked;
    }
    private static void detect(List<Finding> out,String source,long id,String text,Pattern pattern,String kind){
        if(out.size()>=100)return;
        Matcher m=pattern.matcher(text);
        if(m.find()){
            String masked=maskAll(text);
            if(masked.length()>180)masked=masked.substring(0,180)+"…";
            out.add(new Finding(kind,source,id,masked));
        }
    }
}
