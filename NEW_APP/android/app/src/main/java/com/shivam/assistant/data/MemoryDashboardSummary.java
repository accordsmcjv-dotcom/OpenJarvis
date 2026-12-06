package com.shivam.assistant.data;

/** Counts only; never exposes stored memory contents. */
public final class MemoryDashboardSummary {
    public final int notes,tasks,reminders,profileEntries,learningEntries,agents,agentMessages,knowledgeLinks,workflows,pendingApprovals;
    public MemoryDashboardSummary(int notes,int tasks,int reminders,int profileEntries,int learningEntries,int agents,int agentMessages,int knowledgeLinks,int workflows,int pendingApprovals){
        this.notes=safe(notes);this.tasks=safe(tasks);this.reminders=safe(reminders);this.profileEntries=safe(profileEntries);this.learningEntries=safe(learningEntries);this.agents=safe(agents);this.agentMessages=safe(agentMessages);this.knowledgeLinks=safe(knowledgeLinks);this.workflows=safe(workflows);this.pendingApprovals=safe(pendingApprovals);
    }
    private static int safe(int n){return Math.max(0,n);}
    public int total(){return notes+tasks+reminders+profileEntries+learningEntries+agents+agentMessages+knowledgeLinks+workflows+pendingApprovals;}
    public String asMarathi(){
        return "नोंदी: "+notes+"\nकामे: "+tasks+"\nप्रलंबित आठवणी: "+reminders+"\nDigital Twin नोंदी: "+profileEntries+"\nसंमतीने शिकलेल्या नोंदी: "+learningEntries+"\nAgents: "+agents+"\nAgent संदेश: "+agentMessages+"\nज्ञान-जाळे संबंध: "+knowledgeLinks+"\nWorkflows: "+workflows+"\nप्रलंबित मंजुरी: "+pendingApprovals+"\n\nएकूण नोंद घटक: "+total();
    }
}
