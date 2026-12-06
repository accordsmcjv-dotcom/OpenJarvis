package com.shivam.assistant.data;

import android.content.Context;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import java.util.List;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
public class TasksStoreTest {
    private Context context;
    private TasksStore store;

    @Before public void setUp() {
        context=RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_tasks.db");
        store=new TasksStore(context);
    }

    @Test public void createUpdateCompleteReopenAndDelete() {
        long id=store.create("प्रवास नियोजन","तिकीट तपासा","वैयक्तिक","high","तिकीट तपासणे",123456789L);
        TasksStore.Task item=store.list(false,20).get(0);
        assertEquals("वैयक्तिक",item.category);
        assertEquals("high",item.priority);
        assertEquals("तिकीट तपासणे",item.nextStep);
        assertEquals(123456789L,item.dueAt);
        assertTrue(store.update(id,"प्रवास पूर्ण करा","तपशील","काम","medium","पुढील पाऊल",0));
        assertTrue(store.setDone(id,true));
        assertEquals(1,store.list(true,20,"completed").size());
        assertEquals(0,store.list(true,20,"pending").size());
        assertTrue(store.setDone(id,false));
        assertEquals(1,store.list(true,20,"pending").size());
        assertTrue(store.delete(id));
        assertTrue(store.list(true,20,"all").isEmpty());
    }

    @Test public void sortsByPriorityThenDueDateAndFilters() {
        store.create("सामान्य","", "घर","normal","",0);
        store.create("उद्याचे काम","", "घर","medium","",3000);
        store.create("तातडीचे काम","", "काम","high","",5000);
        store.create("मध्यम आधी","", "काम","medium","",1000);
        List<TasksStore.Task> list=store.list(true,20,"all");
        assertEquals("तातडीचे काम",list.get(0).title);
        assertEquals("मध्यम आधी",list.get(1).title);
        assertEquals("उद्याचे काम",list.get(2).title);
        assertEquals("सामान्य",list.get(3).title);
    }

    @Test public void rejectsInvalidTitleCategoryPriorityAndDueDate() {
        try { store.create(" ","","घर","normal","",0); fail(); }
        catch(IllegalArgumentException expected) { }
        try { store.create("काम","","","normal","",0); fail(); }
        catch(IllegalArgumentException expected) { }
        try { store.create("काम","","घर","urgent","",0); fail(); }
        catch(IllegalArgumentException expected) { }
        try { store.create("काम","","घर","high","",-1); fail(); }
        catch(IllegalArgumentException expected) { }
    }

    @Test public void preservesOldRowsWhenDatabaseUpgrades() {
        store.create("जुने काम","जुना तपशील");
        assertEquals("सामान्य",store.list(true,10).get(0).category);
        assertEquals("normal",store.list(true,10).get(0).priority);
    }
}