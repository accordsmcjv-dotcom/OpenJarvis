package com.shivam.assistant.data;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/** Read-only, local risk signals. These are reminders for review, not predictions of certain outcomes. */
public final class RiskPredictor {
    public static final class Risk {
        public final String type, severity, title, reason, nextAction;
        public final long dueAt;
        Risk(String type,String severity,String title,String reason,String nextAction,long dueAt) {
            this.type=type;this.severity=severity;this.title=title;this.reason=reason;this.nextAction=nextAction;this.dueAt=dueAt;
        }
    }
    private RiskPredictor() {}

    public static List<Risk> analyze(List<TasksStore.Task> tasks,
                                     List<ReminderStore.Reminder> reminders,
                                     List<SiteVisitStore.Visit> visits,long now) {
        ArrayList<Risk> out=new ArrayList<>();
        if(tasks!=null) for(TasksStore.Task t:tasks) {
            if(t==null||t.done||t.title==null||t.title.trim().isEmpty()) continue;
            String severity="normal", reason="काम अपूर्ण आहे.";
            if(t.dueAt>0&&t.dueAt<now) { severity="high";reason="कामाची अंतिम वेळ निघून गेली आहे."; }
            else if(t.dueAt>0&&t.dueAt-now<=86400000L) { severity="medium";reason="कामाची अंतिम वेळ पुढील २४ तासांत आहे."; }
            else if(t.dueAt<=0) reason="अंतिम तारीख दिलेली नाही; वेळेचा धोका ठरवता येत नाही.";
            out.add(new Risk("task",severity,t.title,reason,
                    t.nextStep==null||t.nextStep.trim().isEmpty()?"पुढची छोटी कृती ठरवा.":t.nextStep,t.dueAt));
        }
        if(reminders!=null) for(ReminderStore.Reminder r:reminders) {
            if(r==null||!"pending".equals(r.status)||r.title==null||r.title.trim().isEmpty()) continue;
            if(r.dueAt<now) out.add(new Risk("overdue_reminder","high",r.title,
                    "आठवणीची निर्धारित वेळ निघून गेली आहे.","आठवण पूर्ण झाली आहे का ते तपासा.",r.dueAt));
            else if(r.dueAt-now<=72L*60L*60L*1000L) out.add(new Risk("upcoming_reminder","medium",r.title,
                    "आठवणीची वेळ पुढील ७२ तासांत आहे.","आवश्यक तयारी तपासा.",r.dueAt));
        }
        if(visits!=null) for(SiteVisitStore.Visit v:visits) {
            if(v==null||!"planned".equals(v.status)||v.plannedAt<=0||v.plannedAt>=now) continue;
            out.add(new Risk("site_follow_up","normal",v.siteName,
                    "नियोजित साइट भेटीची वेळ निघून गेली आहे; स्थिती तपासणे आवश्यक आहे.",
                    "भेट झाली असल्यास पूर्ण म्हणून चिन्हांकित करा किंवा पुन्हा नियोजित करा.",v.plannedAt));
        }
        Collections.sort(out,new Comparator<Risk>() {
            @Override public int compare(Risk a,Risk b) {
                int sa=rank(a.severity),sb=rank(b.severity);
                if(sa!=sb)return Integer.compare(sa,sb);
                if(a.dueAt<=0)return b.dueAt<=0?0:1;
                if(b.dueAt<=0)return -1;
                return Long.compare(a.dueAt,b.dueAt);
            }
        });
        if(out.size()>50)return new ArrayList<>(out.subList(0,50));
        return out;
    }
    private static int rank(String severity) {
        if("high".equals(severity))return 0;
        if("medium".equals(severity))return 1;
        return 2;
    }
}
