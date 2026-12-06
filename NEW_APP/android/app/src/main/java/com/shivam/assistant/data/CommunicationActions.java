package com.shivam.assistant.data;

/** Validation for user-confirmed phone dial/SMS handoffs. */
public final class CommunicationActions {
    private CommunicationActions(){}
    public static String validatePhone(String phone){
        if(phone==null)throw new IllegalArgumentException("फोन क्रमांक आवश्यक आहे.");
        String clean=phone.trim().replaceAll("[\\s()-]","");
        if(!clean.matches("\\+?[0-9]{6,15}"))throw new IllegalArgumentException("फोन क्रमांक ६ ते १५ अंकांचा असावा.");
        return clean;
    }
    public static String validateMessage(String message){
        if(message==null||message.trim().isEmpty()||message.length()>2000)throw new IllegalArgumentException("संदेश रिकामा किंवा २,००० अक्षरांपेक्षा मोठा नसावा.");
        return message.trim();
    }
}
