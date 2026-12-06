package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.junit.Test;

public class RiskPredictorTest {
    @Test public void flagsOverdueAndSoonTasksAndSortsBySeverity() {
        long now=1_800_000_000_000L;
        TasksStore.Task overdue=task(1,"उशीर झालेले काम",now-1000,false, "normal");
        TasksStore.Task soon=task(2,"आजचे काम",now+60_000,false,"normal");
        TasksStore.Task ordinary=task(3,"सामान्य काम",0,false,"normal");
        List<RiskPredictor.Risk> risks=RiskPredictor.analyze(Arrays.asList(ordinary,soon,overdue),null,null,now);
        assertEquals(3,risks.size());
        assertEquals("high",risks.get(0).severity);
        assertEquals("उशीर झालेले काम",risks.get(0).title);
        assertEquals("medium",risks.get(1).severity);
        assertEquals("normal",risks.get(2).severity);
    }
    @Test public void flagsOverdueAndUpcomingPendingRemindersOnly() {
        long now=1_800_000_000_000L;
        ReminderStore.Reminder overdue=new ReminderStore.Reminder(1,"जुनी आठवण","",now-1000,"pending",now-10000);
        ReminderStore.Reminder soon=new ReminderStore.Reminder(2,"लवकरची आठवण","",now+1000,"pending",now);
        ReminderStore.Reminder done=new ReminderStore.Reminder(3,"पूर्ण आठवण","",now-1000,"done",now-10000);
        List<RiskPredictor.Risk> risks=RiskPredictor.analyze(null,Arrays.asList(overdue,soon,done),null,now);
        assertEquals(2,risks.size());
        assertEquals("high",risks.get(0).severity);
        assertEquals("medium",risks.get(1).severity);
    }
    @Test public void flagsOnlyPastPlannedSiteVisitsAndCapsResults() {
        long now=1_800_000_000_000L;
        SiteVisitStore.Visit past=new SiteVisitStore.Visit(1,"जुनी भेट","","","",now-1000,0,"planned",now,0);
        SiteVisitStore.Visit future=new SiteVisitStore.Visit(2,"पुढील भेट","","","",now+1000,0,"planned",now,0);
        SiteVisitStore.Visit done=new SiteVisitStore.Visit(3,"पूर्ण भेट","","","",now-1000,now-500,"visited",now,0);
        List<RiskPredictor.Risk> risks=RiskPredictor.analyze(null,null,Arrays.asList(past,future,done),now);
        assertEquals(1,risks.size());
        assertEquals("site_follow_up",risks.get(0).type);
    }
    @Test public void ignoresCompletedTasksAndCapsOutputAtFifty() {
        long now=1_800_000_000_000L;
        TasksStore.Task completed=task(1,"पूर्ण",now-1,true,"high");
        java.util.ArrayList<TasksStore.Task> many=new java.util.ArrayList<>();
        many.add(completed);
        for(int i=0;i<60;i++)many.add(task(i+2,"काम "+i,0,false,"normal"));
        assertEquals(50,RiskPredictor.analyze(many,null,null,now).size());
    }
    private static TasksStore.Task task(long id,String title,long due,boolean done,String priority) {
        return new TasksStore.Task(id,title,"","सामान्य",priority,"",due,done,1,1);
    }
}
