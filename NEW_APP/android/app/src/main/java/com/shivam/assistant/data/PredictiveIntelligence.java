package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.List;

/** Local reminders about unfinished work and reminders due within 72 hours. */
public final class PredictiveIntelligence {
    public static final class Prediction {
        public final String kind,title,reason;
        public final long dueAt;
        Prediction(String kind,String title,String reason,long dueAt){this.kind=kind;this.title=title;this.reason=reason;this.dueAt=dueAt;}
    }
    private PredictiveIntelligence(){}
    public static List<Prediction> build(List<TasksStore.Task> tasks,List<ReminderStore.Reminder> reminders,long now){
        ArrayList<Prediction> out=new ArrayList<>();
        if(tasks!=null)for(TasksStore.Task t:tasks){
            if(t==null||t.done||t.title==null||t.title.trim().isEmpty())continue;
            out.add(new Prediction("task",t.title,"काम अजून बाकी आहे.",t.dueAt));
            if(out.size()>=20)return out;
        }
        if(reminders!=null)for(ReminderStore.Reminder r:reminders){
            if(r==null||!"pending".equals(r.status)||r.title==null||r.title.trim().isEmpty())continue;
            if(r.dueAt<=0)continue;
            long hours=(r.dueAt-now)/3600000L;
            if(hours<=72)out.add(new Prediction("reminder",r.title,
                r.dueAt<now?"आठवणीची वेळ निघून गेली आहे.":"आठवणीची वेळ पुढील ७२ तासांत आहे.",r.dueAt));
            if(out.size()>=20)return out;
        }
        return out;
    }
}
