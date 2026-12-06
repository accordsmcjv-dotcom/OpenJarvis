package com.shivam.assistant.data;

/** Local document draft validation and plain-text statistics. */
public final class DocumentComposer {
    private DocumentComposer(){}
    public static void validate(String title,String body){
        if(title==null||title.trim().isEmpty()||title.trim().length()>120)throw new IllegalArgumentException("दस्तऐवजाचे शीर्षक आवश्यक आहे (कमाल १२० अक्षरे).");
        if(body==null||body.trim().isEmpty()||body.length()>100000)throw new IllegalArgumentException("मजकूर रिकामा किंवा १,००,००० अक्षरांपेक्षा मोठा नसावा.");
    }
    public static int wordCount(String body){
        if(body==null||body.trim().isEmpty())return 0;
        return body.trim().split("\\s+").length;
    }
    public static String textContent(String title,String body){
        validate(title,body);return title.trim()+"\n\n"+body;
    }
    public static String safeFilename(String title){
        if(title==null)return "SHIVAM_Document";
        String clean=title.trim().replaceAll("[\\\\/:*?\"<>|]","_").replaceAll("\\s+","_");
        if(clean.isEmpty())clean="SHIVAM_Document";
        return clean.length()>80?clean.substring(0,80):clean;
    }
}
