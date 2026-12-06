package com.shivam.assistant.data;

import android.content.Context;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/** Executes only fixed, read-only local tools explicitly enabled by the user. */
public final class AgentToolExecutor {
    private static final Pattern EMAIL=Pattern.compile("(?i)[A-Z0-9._%+-]{1,64}@[A-Z0-9.-]{1,190}\\.[A-Z]{2,}");
    private static final Pattern PHONE=Pattern.compile("(?:\\+91[\\s-]?)?[6-9]\\d{9}");
    private static final Pattern AADHAAR=Pattern.compile("\\b\\d{4}[\\s-]?\\d{4}[\\s-]?\\d{4}\\b");
    private static final Pattern PAN=Pattern.compile("(?i)\\b[A-Z]{5}\\d{4}[A-Z]\\b");
    private static final Pattern SECRET=Pattern.compile("(?i)(?:AIza[0-9A-Za-z_-]{25,}|sk-[0-9A-Za-z_-]{20,}|(?:api[_-]?key|password|secret|token|otp)\\s*[:=]\\s*['\"]?[A-Za-z0-9_./+=-]{6,})");
    private AgentToolExecutor(){}
    public static String buildContext(Context context,AgentStore agents,String prompt){
        StringBuilder out=new StringBuilder("सुरक्षित स्थानिक Tool संदर्भ:\n");
        NotesStore notes=new NotesStore(context);TasksStore tasks=new TasksStore(context);
        try{
            for(AgentStore.Tool tool:agents.tools()){
                if(!tool.enabled)continue;
                if("clock".equals(tool.key)){
                    out.append("- स्थानिक वेळ: ").append(new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date())).append("\n");
                }else if("notes_search".equals(tool.key)){
                    List<NotesStore.Note> found=notes.search(prompt,5);out.append("- जुळलेल्या सुरक्षित नोंदी:\n");
                    for(NotesStore.Note note:found){
                        String combined=note.title+" "+note.content;
                        if(isSensitive(combined))continue;
                        out.append("  • ").append(note.title).append(": ").append(note.content.substring(0,Math.min(300,note.content.length()))).append("\n");
                    }
                }else if("tasks_list".equals(tool.key)){
                    List<TasksStore.Task> found=tasks.list(false,10,"pending");out.append("- प्रलंबित कामे:\n");
                    for(TasksStore.Task task:found){
                        if(isSensitive(task.title+" "+task.details))continue;
                        out.append("  • ").append(task.title).append(" (").append(task.priority).append(")\n");
                    }
                }
                if(out.length()>3500){out.setLength(3500);out.append("\n[संदर्भ मर्यादित केला]");break;}
            }
        }finally{notes.close();tasks.close();}
        return out.toString();
    }
    private static boolean isSensitive(String value){
        if(value==null)return false;String lower=value.toLowerCase(Locale.ROOT);
        for(String word:new String[]{"password","passcode","api key","secret","token","otp","cvv","aadhaar","pan card","bank account","credit card"})
            if(lower.contains(word))return true;
        Pattern[] patterns={EMAIL,PHONE,AADHAAR,PAN,SECRET};
        for(Pattern pattern:patterns)if(pattern.matcher(value).find())return true;
        return lower.matches("(?s).*\\b\\d{12}\\b.*")||lower.matches("(?s).*\\b\\d{16}\\b.*");
    }
}
}
