package com.shivam.assistant.data;

/** Marathi status copy for the app's local/offline capability summary. */
public final class OfflineStatus {
    private OfflineStatus(){}
    public static String networkLabel(boolean validatedInternet){return validatedInternet?"इंटरनेट उपलब्ध":"ऑफलाइन / इंटरनेट उपलब्ध नाही";}
    public static String aiLabel(boolean validatedInternet){return validatedInternet?"AI व ऑनलाइन शोधासाठी नेटवर्क उपलब्ध आहे.":"Gemini, Tavily आणि बाह्य सेवांसाठी इंटरनेट आवश्यक आहे.";}
    public static String localFeatures(){
        return "नोंदी • कामे • आठवणी • Finance • Calendar • ध्येय • साइट भेटी • प्रवास योजना • Workflow Checklist • Knowledge Graph • Email Drafts • Approval Manager • स्थानिक बॅकअप • Logs";
    }
}
