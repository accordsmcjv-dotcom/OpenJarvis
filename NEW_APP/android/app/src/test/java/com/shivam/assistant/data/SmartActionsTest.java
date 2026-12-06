package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.List;
import org.junit.Test;

public class SmartActionsTest {
    @Test public void includesPendingTasksAndRemindersDueWithin24Hours(){
        long now=1_800_000_000_000L;
        TasksStore.Task task=new TasksStore.Task(1,"काम बाकी","","","normal","",0,false,1,1);
        ReminderStore.Reminder soon=new ReminderStore.Reminder(2,"लवकर आठवण","",now+3600000L,"pending",1);
        ReminderStore.Reminder late=new ReminderStore.Reminder(3,"नंतर आठवण","",now+48*3600000L,"pending",1);
        List<SmartActions.Action> result=SmartActions.build(Arrays.asList(task),Arrays.asList(soon,late),now);
        assertEquals(2,result.size());
        assertTrue(result.get(0).approvalRequired);
        assertEquals("reminder",result.get(1).kind);
    }
    @Test public void excludesCompletedAndClosedItemsAndCapsAtTwenty(){
        long now=1_800_000_000_000L;
        TasksStore.Task done=new TasksStore.Task(1,"पूर्ण","","","normal","",0,true,1,1);
        ReminderStore.Reminder closed=new ReminderStore.Reminder(2,"पूर्ण आठवण","",now,"done",1);
        java.util.ArrayList<TasksStore.Task> tasks=new java.util.ArrayList<>();
        for(int i=0;i<30;i++)tasks.add(new TasksStore.Task(i+3,"काम "+i,"","","normal","",0,false,1,1));
        assertEquals(20,SmartActions.build(tasks,Arrays.asList(closed),now).size());
        assertTrue(SmartActions.build(Arrays.asList(done),Arrays.asList(closed),now).isEmpty());
    }
}
