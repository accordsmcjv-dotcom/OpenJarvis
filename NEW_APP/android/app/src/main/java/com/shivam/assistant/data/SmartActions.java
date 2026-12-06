package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.List;

/** Local, approval-gated action prompts; this class never executes an action. */
public final class SmartActions {
    public static final class Action {
        public final String kind,title,suggestion;
        public final long dueAt;
        public final boolean approvalRequired;
        Action(String kind,String title,String suggestion,long dueAt){
            this.kind=kind;this.title=title;this.suggestion=suggestion;this.dueAt=dueAt;this.approvalRequired=true;
        }
    }
    private SmartActions(){}
    public static List<Action> build(List<TasksStore.Task> tasks,List<ReminderStore.Reminder> reminders,long now){
        ArrayList<Action> out=new ArrayList<>();
        if(tasks!=null)for(TasksStore.Task t:tasks){
            if(t==null||t.done||t.title==null||t.title.trim().isEmpty())continue;
            out.add(new Action("task",t.title,"या कामाची पुढची छोटी कृती ठरवा.",t.dueAt));
            if(out.size()>=20)return out;
        }
        if(reminders!=null)for(ReminderStore.Reminder r:reminders){
            if(r==null||!"pending".equals(r.status)||r.dueAt<=0||r.title==null||r.title.trim().isEmpty())continue;
            if(r.dueAt-now>86400000L)continue;
            String suggestion=r.dueAt<now?"आठवणीची वेळ तपासा आणि आवश्यक असल्यास स्थिती बदला.":"वेळेपूर्वी आवश्यक तयारी करून ठेवा.";
            out.add(new Action("reminder",r.title,suggestion,r.dueAt));
            if(out.size()>=20)return out;
        }
        return out;
    }
}
