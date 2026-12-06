package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Collections;
import java.util.List;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import android.content.Context;

@RunWith(RobolectricTestRunner.class)
public class PrivacyScannerTest {
    @Test public void detectsAndMasksEmailAndPhone() {
        List<PrivacyScanner.Finding> found=PrivacyScanner.inspect("नोंद",7,"माझा email user@example.com आणि फोन 9876543210");
        assertEquals("Findings detected: "+found.size()+"; kinds: "+found.stream().map(f->f.kind).collect(java.util.stream.Collectors.joining(",")),2,found.size());
        for(PrivacyScanner.Finding f:found)assertFalse(f.maskedPreview.contains("user@example.com")||f.maskedPreview.contains("9876543210"));
    }
    @Test public void detectsIdentityAndLikelyApiSecrets() {
        assertEquals(1,PrivacyScanner.inspect("नोंद",1,"ओळख ABCDE1234F").size());
        assertEquals("संभाव्य गुप्त कळ",PrivacyScanner.inspect("नोंद",1,"api_key=abcdefghijklmnop").get(0).kind);
    }
    @Test public void scansOnlySuppliedLocalNotesAndTasks() {
        NotesStore.Note note=new NotesStore.Note(2,"संपर्क","user@example.com",1,1);
        TasksStore.Task task=new TasksStore.Task(3,"फोन","9876543210","वैयक्तिक","normal","",0,false,1,1);
        List<PrivacyScanner.Finding> found=PrivacyScanner.scan(Collections.singletonList(note),Collections.singletonList(task));
        assertEquals(2,found.size());
        assertEquals("नोंद",found.get(0).source);
        assertEquals("काम",found.get(1).source);
    }
    @Test public void everyPreviewMasksAllSensitiveValuesInTheSameRecord() {
        String email="user@example.com",phone="9876543210",aadhaar="1234 5678 9012",pan="ABCDE1234F",secret="api_key=abcdefghijklmnop";
        String source="संपर्क "+email+" "+phone+" "+aadhaar+" "+pan+" "+secret;
        List<PrivacyScanner.Finding> found=PrivacyScanner.inspect("नोंद",9,source);
        assertTrue("all five patterns should be detected",found.size()>=5);
        for(PrivacyScanner.Finding finding:found){
            assertFalse(finding.maskedPreview.contains(email));
            assertFalse(finding.maskedPreview.contains(phone));
            assertFalse(finding.maskedPreview.contains(aadhaar));
            assertFalse(finding.maskedPreview.contains(pan));
            assertFalse(finding.maskedPreview.contains(secret));
        }
    }
    @Test public void scansDigitalTwinAndConsentedLearningRecords() {
        DigitalTwinStore.Entry twin=new DigitalTwinStore.Entry(11,"contact","ईमेल","user@example.com",1,1);
        SelfLearningStore.Entry learning=new SelfLearningStore.Entry(12,"preference","फोन","9876543210",1);
        List<PrivacyScanner.Finding> found=PrivacyScanner.scan(null,null,
                Collections.singletonList(twin),Collections.singletonList(learning));
        assertEquals(2,found.size());
        assertEquals("Digital Twin",found.get(0).source);
        assertEquals("Self Learning",found.get(1).source);
        for(PrivacyScanner.Finding item:found){
            assertFalse(item.maskedPreview.contains("user@example.com"));
            assertFalse(item.maskedPreview.contains("9876543210"));
        }
    }

    @Test public void scansAgentPromptsMessagesRunsLearningAndTraces() {
        Context context=RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_agents.db");
        AgentStore store=new AgentStore(context);
        long id=store.create("Agent test","Use user@example.com for contact.");
        store.addMessage(id,"user","Phone 9876543210");
        long task=store.createTask(id,"Review account details");
        long run=store.startRun(id,task,"Review account details");
        store.finishRun(run,"api_key=abcdefghijklmnop",null);
        store.addLearning(id,"Contact at user@example.com","test",true);
        store.addTrace(id,run,"note","PAN ABCDE1234F");
        store.setChannel(id,"in_app","9876543210",true);
        List<PrivacyScanner.Finding> found=PrivacyScanner.scanAgents(store);
        assertTrue(found.stream().anyMatch(f->"Agent सूचना".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Agent संवाद".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Agent Run".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Agent Learning Log".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Agent Trace".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Agent Channel".equals(f.source)));
        for(PrivacyScanner.Finding finding:found) {
            assertFalse(finding.maskedPreview.contains("user@example.com"));
            assertFalse(finding.maskedPreview.contains("9876543210"));
            assertFalse(finding.maskedPreview.contains("api_key=abcdefghijklmnop"));
            assertFalse(finding.maskedPreview.contains("ABCDE1234F"));
            assertFalse(finding.maskedPreview.contains("9876543210"));
        }
        store.close();
    }

    @Test public void scansAdditionalLocalStoresBeyondNotesAndAgents() {
        List<PrivacyScanner.Finding> found=new java.util.ArrayList<>();
        found.addAll(PrivacyScanner.scanReminders(Collections.singletonList(new ReminderStore.Reminder(20,"reminder","phone 9876543210",1,"pending",1))));
        found.addAll(PrivacyScanner.scanEmailDrafts(Collections.singletonList(new EmailDraftStore.Draft(21,"user@example.com","","subject","body",1))));
        found.addAll(PrivacyScanner.scanFinance(Collections.singletonList(new FinanceStore.Entry(22,"expense",10,"category","PAN ABCDE1234F","2026-12-06",1))));
        found.addAll(PrivacyScanner.scanCalendar(Collections.singletonList(new CalendarStore.Event(23,"event","details","phone 9876543210",1,2,1))));
        found.addAll(PrivacyScanner.scanFollowUps(Collections.singletonList(new FollowUpStore.FollowUp(24,"9876543210","org","topic","call",1,"open","private note",1))));
        found.addAll(PrivacyScanner.scanDecisions(Collections.singletonList(new DecisionMemoryStore.Decision(25,"decision","context","options","chosen","api_key=abcdefghijklmnop","outcome",0,1,1))));
        found.addAll(PrivacyScanner.scanGoals(Collections.singletonList(new GoalsStore.Goal(26,"goal","user@example.com",10,1,"active",1))));
        WorkflowStore.Step step=new WorkflowStore.Step("s1","step user@example.com",false);
        found.addAll(PrivacyScanner.scanWorkflows(Collections.singletonList(new WorkflowStore.Workflow(27,"workflow","template",Collections.singletonList(step),1,1))));
        found.addAll(PrivacyScanner.scanTravelPlans(Collections.singletonList(new TravelPlanStore.Plan(28,"origin","destination","date","train","phone 9876543210",Collections.singletonList("check"),1))));
        found.addAll(PrivacyScanner.scanSiteVisits(Collections.singletonList(new SiteVisitStore.Visit(29,"site","https://example.com","purpose","email user@example.com",1,0,"planned",1,0))));
        found.addAll(PrivacyScanner.scanKnowledgeGraph(Collections.singletonList(new KnowledgeGraphStore.Link(30,"source","relation","target","api_key=abcdefghijklmnop",1))));
        found.addAll(PrivacyScanner.scanApprovals(Collections.singletonList(new ApprovalStore.Request(31,"approval","details 9876543210","pending",1,1))));
        assertTrue(found.stream().anyMatch(f->"Email Draft".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Finance".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Calendar".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Business Follow-up".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Decision Memory".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Goals".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Workflow".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Travel Plan".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Site Visit".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Knowledge Graph".equals(f.source)));
        assertTrue(found.stream().anyMatch(f->"Approval".equals(f.source)));
        for(PrivacyScanner.Finding item:found){
            assertFalse(item.maskedPreview.contains("user@example.com"));
            assertFalse(item.maskedPreview.contains("9876543210"));
            assertFalse(item.maskedPreview.contains("ABCDE1234F"));
            assertFalse(item.maskedPreview.contains("api_key=abcdefghijklmnop"));
        }
    }

    @Test public void emptyInputReturnsNoFindings() {
        assertTrue(PrivacyScanner.scan(null,null).isEmpty());
        assertTrue(PrivacyScanner.inspect("नोंद",1,"सामान्य मजकूर").isEmpty());
    }
}
