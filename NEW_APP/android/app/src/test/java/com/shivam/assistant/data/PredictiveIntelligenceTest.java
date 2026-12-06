package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.List;
import org.junit.Test;

public class PredictiveIntelligenceTest {
    @Test public void includesPendingTasksAndRemindersWithin72Hours(){
        long now=1_800_000_000_000L;
        TasksStore.Task pending=new TasksStore.Task(1,"काम बाकी","","","normal","",0,false,1,1);
        TasksStore.Task done=new TasksStore.Task(2,"पूर्ण काम","","","normal","",0,true,1,1);
        ReminderStore.Reminder soon=new ReminderStore.Reminder(3,"लवकरची आठवण","",now+3600000L,"pending",1);
        ReminderStore.Reminder later=new ReminderStore.Reminder(4,"नंतरची आठवण","",now+100*3600000L,"pending",1);
        List<PredictiveIntelligence.Prediction> result=PredictiveIntelligence.build(Arrays.asList(pending,done),Arrays.asList(soon,later),now);
        assertEquals(2,result.size());
        assertEquals("task",result.get(0).kind);
        assertEquals("reminder",result.get(1).kind);
    }
    @Test public void marksOverdueRemindersAndCapsAtTwenty(){
        long now=1_800_000_000_000L;
        ReminderStore.Reminder overdue=new ReminderStore.Reminder(1,"जुनी आठवण","",now-1000,"pending",1);
        java.util.ArrayList<TasksStore.Task> tasks=new java.util.ArrayList<>();
        for(int i=0;i<30;i++)tasks.add(new TasksStore.Task(i+1,"काम "+i,"","","normal","",0,false,1,1));
        List<PredictiveIntelligence.Prediction> result=PredictiveIntelligence.build(tasks,Arrays.asList(overdue),now);
        assertEquals(20,result.size());
        assertEquals("task",result.get(0).kind);
        assertFalse(result.get(0).title.isEmpty());
        assertEquals("जुनी आठवण",PredictiveIntelligence.build(null,Arrays.asList(overdue),now).get(0).title);
    }
}
