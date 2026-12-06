package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.List;
import org.junit.Test;

public class ProactiveSuggestionsTest {
    @Test public void suggestsNextStepsForPendingTasksAndReminders(){
        TasksStore.Task task=new TasksStore.Task(1,"सादरीकरण तयार करा","","काम","high","मुद्दे गोळा करा",0,false,1,1);
        ReminderStore.Reminder reminder=new ReminderStore.Reminder(2,"औषध आणा","",1000,"pending",1);
        List<ProactiveSuggestions.Suggestion> result=ProactiveSuggestions.build(Arrays.asList(task),Arrays.asList(reminder));
        assertEquals(2,result.size());
        assertEquals("मुद्दे गोळा करा",result.get(0).action);
        assertEquals("reminder",result.get(1).kind);
    }
    @Test public void excludesCompletedTasksAndClosedRemindersAndCapsAtTwelve(){
        TasksStore.Task done=new TasksStore.Task(1,"पूर्ण काम","","","normal","",0,true,1,1);
        ReminderStore.Reminder closed=new ReminderStore.Reminder(2,"पूर्ण आठवण","",1000,"done",1);
        java.util.ArrayList<TasksStore.Task> tasks=new java.util.ArrayList<>();
        tasks.add(done);
        for(int i=0;i<20;i++)tasks.add(new TasksStore.Task(i+3,"काम "+i,"","","normal","",0,false,1,1));
        assertEquals(12,ProactiveSuggestions.build(tasks,Arrays.asList(closed)).size());
        assertTrue(ProactiveSuggestions.build(Arrays.asList(done),Arrays.asList(closed)).isEmpty());
    }
}
