package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.List;

/** Local, read-only next-step suggestions. The caller must request approval before any action. */
public final class ProactiveSuggestions {
    public static final class Suggestion {
        public final String kind,title,action;
        Suggestion(String kind,String title,String action){this.kind=kind;this.title=title;this.action=action;}
    }
    private ProactiveSuggestions(){}
    public static List<Suggestion> build(List<TasksStore.Task> tasks,List<ReminderStore.Reminder> reminders){
        ArrayList<Suggestion> out=new ArrayList<>();
        if(tasks!=null)for(TasksStore.Task t:tasks){
            if(t==null||t.done||t.title==null||t.title.trim().isEmpty())continue;
            String action=t.nextStep==null||t.nextStep.trim().isEmpty()
                ?"हे काम पूर्ण करण्यासाठी पुढची छोटी पायरी ठरवा.":t.nextStep;
            out.add(new Suggestion("task",t.title,action));
            if(out.size()>=12)return out;
        }
        if(reminders!=null)for(ReminderStore.Reminder r:reminders){
            if(r==null||!"pending".equals(r.status)||r.title==null||r.title.trim().isEmpty())continue;
            out.add(new Suggestion("reminder",r.title,"या आठवणीसाठी तयारी किंवा आवश्यक वस्तू तपासा."));
            if(out.size()>=12)return out;
        }
        return out;
    }
}
