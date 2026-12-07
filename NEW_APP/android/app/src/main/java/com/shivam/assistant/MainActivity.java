package com.shivam.assistant;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.database.Cursor;
import android.database.sqlite.SQLiteOpenHelper;
import android.app.AlertDialog;
import android.os.Bundle;
import android.graphics.Color;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Spinner;
import android.widget.ArrayAdapter;
import android.widget.CheckBox;
import android.widget.ImageView;
import android.widget.SeekBar;
import android.widget.Toast;
import android.speech.RecognizerIntent;
import android.text.TextWatcher;
import android.text.Editable;
import com.shivam.assistant.data.GovernmentSchemeCatalog;
import com.shivam.assistant.data.RiskPredictor;
import com.shivam.assistant.data.ProactiveSuggestions;
import com.shivam.assistant.data.PredictiveIntelligence;
import com.shivam.assistant.data.LifeContextMatcher;
import com.shivam.assistant.data.SmartActions;
import com.shivam.assistant.data.TravelPlanStore;
import com.shivam.assistant.data.WorkflowStore;
import com.shivam.assistant.data.OfflineStatus;
import com.shivam.assistant.data.DocumentComposer;
import com.shivam.assistant.data.MemoryDashboardSummary;
import com.shivam.assistant.data.CostComparison;
import com.shivam.assistant.data.MemoryConflictScanner;
import com.shivam.assistant.data.CommunicationActions;
import android.graphics.pdf.PdfDocument;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import com.shivam.assistant.data.ApprovalStore;
import com.shivam.assistant.data.KnowledgeGraphStore;
import com.shivam.assistant.data.EmailDraftStore;
import com.shivam.assistant.data.LocalEventLog;
import com.shivam.assistant.data.NotesStore;
import com.shivam.assistant.data.ReminderStore;
import com.shivam.assistant.data.SiteVisitStore;
import com.shivam.assistant.data.TasksStore;
import com.shivam.assistant.data.FinanceStore;
import com.shivam.assistant.data.CalendarStore;
import com.shivam.assistant.data.GoalsStore;
import com.shivam.assistant.data.FollowUpStore;
import com.shivam.assistant.data.DecisionMemoryStore;
import com.shivam.assistant.data.AttentionFilter;
import com.shivam.assistant.data.PrivacyScanner;
import com.shivam.assistant.data.FileVaultStore;
import com.shivam.assistant.data.LocalBackupManager;
import com.shivam.assistant.data.DigitalTwinStore;
import com.shivam.assistant.data.SelfLearningStore;
import com.shivam.assistant.data.SmartRecallStore;
import com.shivam.assistant.data.AgentStore;
import com.shivam.assistant.data.AgentScheduleManager;
import com.shivam.assistant.data.AgentNotification;
import com.shivam.assistant.data.AgentToolExecutor;
import com.shivam.assistant.data.ReminderScheduler;
import com.shivam.assistant.security.CredentialStore;
import com.shivam.assistant.net.GeminiClient;
import com.shivam.assistant.net.DeepResearchClient;
import com.shivam.assistant.net.ElevenLabsSpeechClient;
import com.shivam.assistant.net.WeatherClient;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.List;
import java.util.ArrayList;
import java.util.Arrays;
import java.io.InputStream;
import java.io.OutputStream;

public final class MainActivity extends Activity {
    private LinearLayout root, content;
    private NotesStore notes;
    private ReminderStore reminders;
    private SiteVisitStore siteVisits;
    private TravelPlanStore travelPlans;
    private WorkflowStore workflows;
    private TasksStore tasks;
    private FinanceStore finance;
    private CalendarStore calendar;
    private GoalsStore goals;
    private FollowUpStore followUps;
    private DecisionMemoryStore decisions;
    private EmailDraftStore emailDrafts;
    private ApprovalStore approvals;
    private KnowledgeGraphStore knowledgeGraph;
    private String financeFilter="all";
    private DigitalTwinStore digitalTwin;
    private SelfLearningStore selfLearning;
    private SmartRecallStore smartRecall;
    private AgentStore agents;
    private CredentialStore credentials;
    private FileVaultStore fileVault;
    private Uri pendingRestoreUri;
    private String pendingBackupPassword;
    private static final int REQUEST_PICK_PHOTO=2301, REQUEST_SAVE_PHOTO=2302;
    private Bitmap photoOriginal,photoRendered;
    private ImageView photoPreview;
    private int photoBrightness=100,photoContrast=100,photoSaturation=100,photoRotation=0;
    private boolean photoFlip=false;
    private String photoOverlayText="";
    private static final int REQUEST_IMPORT_DOCUMENT=2305, REQUEST_EXPORT_DOCUMENT=2306;
    private EditText documentTitleField,documentBodyField;
    private String pendingDocumentTitle="",pendingDocumentBody="",pendingDocumentFormat="txt";
    private static final int REQUEST_VOICE_INPUT=2307;
    private EditText pendingVoicePrompt;
    private String taskFilter="pending";
    private final String[] modules = {
        "संवाद व Gemini","Communication Tools / संपर्क साधने","Cloud Status / क्लाउड स्थिती","Memory Conflict Scan / विसंगती तपासणी","Cost Comparison / खर्च तुलना","Train Live Data / रेल्वे माहिती","Memory Dashboard / स्मृती आढावा","Offline Status / ऑफलाइन स्थिती","Document Studio / दस्तऐवज","SHIVAM Wake Word","Swapnil J आवाज","स्मरणशक्ती व नोंदी",
        "आठवणी व नियोजन","Digital Twin","Smart Recall","Life Context / जीवन संदर्भ","Work Organizer","Deep Research","फोनवरील कामे",
        "हवामान व उपकरण माहिती","Live Device Telemetry / उपकरण स्थिती","सेटिंग्ज व सुरक्षितता","Agents","Data Sources / जोडण्या","Finance / आर्थिक नोंदी","Calendar / कार्यक्रम","Quick Capture / झटपट नोंद","Missions & Goals / ध्येय","Daily Briefing / आजचा आढावा","Time Optimizer / वेळ नियोजन","Night Review / दिवसाचा आढावा","Priority Manager / प्राधान्य","Risk Predictor / जोखीम तपासणी","Predictive Intelligence / पूर्वसूचना","Smart Actions / मंजुरीसह कृती","Proactive Suggestions / पुढील सूचना","Business Follow-ups / व्यावसायिक पाठपुरावा","Decision Memory / निर्णय नोंद","Attention Filter / सूचना नियंत्रण","Privacy Scan / गोपनीयता तपासणी",
        "Site Management","Government Schemes","Smart Calculator","Smart Converter",
        "Photo Editor","File Manager व Backup","Smart Travel Planner / प्रवास",
        "Email Drafts / ईमेल मसुदे","Approval Manager / कृती मंजुरी","Knowledge Graph / ज्ञान-जाळे","Workflow Automation","Logs व Diagnostics","Self Health व Daily Briefing"
    };

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        notes=new NotesStore(this); reminders=new ReminderStore(this); siteVisits=new SiteVisitStore(this); travelPlans=new TravelPlanStore(this); workflows=new WorkflowStore(this); tasks=new TasksStore(this); finance=new FinanceStore(this); calendar=new CalendarStore(this); goals=new GoalsStore(this); followUps=new FollowUpStore(this); decisions=new DecisionMemoryStore(this); emailDrafts=new EmailDraftStore(this); approvals=new ApprovalStore(this); knowledgeGraph=new KnowledgeGraphStore(this); digitalTwin=new DigitalTwinStore(this); selfLearning=new SelfLearningStore(this); smartRecall=new SmartRecallStore(notes,digitalTwin,selfLearning); agents=new AgentStore(this); credentials=new CredentialStore(this); fileVault=new FileVaultStore(this);
        getWindow().setStatusBarColor(Color.rgb(3,13,28));
        getWindow().setNavigationBarColor(Color.rgb(3,13,28));
        buildHome();
    }
    private GradientDrawable panel(int color,int stroke) {
        GradientDrawable d=new GradientDrawable(); d.setColor(color); d.setCornerRadius(24);
        d.setStroke(1,stroke); return d;
    }
    private TextView text(String s,int size,int color,boolean bold) {
        TextView v=new TextView(this); v.setText(s); v.setTextSize(size); v.setTextColor(color);
        v.setGravity(Gravity.CENTER); if(bold)v.setTypeface(Typeface.DEFAULT,Typeface.BOLD); return v;
    }
    private Button button(String label,Runnable action) {
        Button b=new Button(this); b.setText(label); b.setOnClickListener(v->action.run()); return b;
    }
    private void base(String heading) {
        root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(16,12,16,12); root.setBackgroundColor(Color.rgb(3,13,28)); setContentView(root);
        root.addView(text(heading,20,Color.rgb(93,220,255),true),new LinearLayout.LayoutParams(-1,56));
    }
    private void buildHome() {
        base("S H I V A M");
        root.addView(text("PERSONAL INTELLIGENCE • LOCAL FIRST",10,Color.rgb(119,157,187),true),new LinearLayout.LayoutParams(-1,28));
        TextView reactor=text("◉\n\nSHIVAM\n\nREACTOR • HUD\n\nनवीन स्वतंत्र प्रणाली",24,Color.rgb(125,231,255),true);
        reactor.setBackground(panel(Color.rgb(7,28,51),Color.rgb(25,118,164)));
        LinearLayout.LayoutParams rp=new LinearLayout.LayoutParams(-1,0,1); rp.setMargins(0,14,0,14); root.addView(reactor,rp);
        TextView liveStatus=text("",12,Color.rgb(177,207,227),false);
        liveStatus.setBackground(panel(Color.rgb(5,21,39),Color.rgb(25,118,164)));
        liveStatus.setPadding(10,8,10,8);
        root.addView(liveStatus,new LinearLayout.LayoutParams(-1,78));
        Runnable refreshHomeStatus=()->{
            String now=new SimpleDateFormat("EEE, dd MMM • HH:mm",Locale.getDefault()).format(new Date());
            android.content.Intent bi=registerReceiver(null,new android.content.IntentFilter(android.content.Intent.ACTION_BATTERY_CHANGED));
            String battery="बॅटरी माहिती उपलब्ध नाही";
            if(bi!=null){int lv=bi.getIntExtra(android.os.BatteryManager.EXTRA_LEVEL,-1),sc=bi.getIntExtra(android.os.BatteryManager.EXTRA_SCALE,100);
                if(lv>=0&&sc>0)battery="बॅटरी "+(lv*100/sc)+"%";}
            liveStatus.setText(now+"\n"+battery+"  •  "+(hasValidatedInternet()?"इंटरनेट जोडलेले":"ऑफलाइन")+"\nनोंदी/आठवणी स्थानिक • Wake Word मॉडेल प्रशिक्षण बाकी");
        };
        refreshHomeStatus.run();
        root.addView(button("स्थिती Refresh",refreshHomeStatus),new LinearLayout.LayoutParams(-1,42));
        root.addView(button("SHIVAM शी संवाद",()->showChat()),new LinearLayout.LayoutParams(-1,52));
        root.addView(button("सर्व सुविधा",()->showModules()),new LinearLayout.LayoutParams(-1,52));
        root.addView(button("वेळ नियोजन",()->showTimeOptimizer()),new LinearLayout.LayoutParams(-1,48));
        root.addView(button("आजचा आढावा",()->showDailyBriefing()),new LinearLayout.LayoutParams(-1,48));
        root.addView(button("झटपट नोंद",()->showQuickCapture()),new LinearLayout.LayoutParams(-1,48));
        root.addView(button("नोंदी उघडा",()->showNotes()),new LinearLayout.LayoutParams(-1,48));
        root.addView(button("आठवणी उघडा",()->showReminders()),new LinearLayout.LayoutParams(-1,48));
        root.addView(button("खाजगी API सेटिंग्ज",()->showSettings()),new LinearLayout.LayoutParams(-1,48));
    }
    private void showModules() {
        base("SHIVAM • सर्व सुविधा");
        ScrollView scroll=new ScrollView(this); content=new LinearLayout(this); content.setOrientation(LinearLayout.VERTICAL);
        for(String name:modules) {
            TextView item=text(name+"   ›",15,Color.WHITE,true); item.setGravity(Gravity.CENTER_VERTICAL); item.setPadding(16,0,12,0);
            item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,56); p.setMargins(0,4,0,4); content.addView(item,p);
            item.setOnClickListener(v->{ LocalEventLog.record(this,"module_opened: "+name); if(name.contains("नोंदी"))showNotes(); else if(name.contains("आठवणी"))showReminders(); else if(name.contains("सेटिंग्ज"))showSettings(); else if(name.contains("Communication Tools"))showCommunicationTools(); else if(name.contains("Cloud Status"))showCloudStatus(); else if(name.contains("Memory Conflict Scan"))showMemoryConflicts(); else if(name.contains("Cost Comparison"))showCostComparison(); else if(name.contains("Train Live Data"))showTrainLiveData(); else if(name.contains("हवामान"))showWeather(); else if(name.contains("Live Device Telemetry"))showDeviceTelemetry(); else if(name.contains("Memory Dashboard"))showMemoryDashboard(); else if(name.contains("Offline Status"))showOfflineStatus(); else if(name.contains("Document Studio"))showDocumentStudio(); else if(name.contains("Gemini")||name.contains("संवाद"))showChat(); else if(name.contains("Work Organizer")||name.contains("नियोजन"))showTasks(); else if(name.contains("Digital Twin"))showDigitalTwin(); else if(name.contains("Smart Recall"))showSmartRecall(); else if(name.contains("Life Context"))showLifeContext(); else if(name.contains("Deep Research"))showDeepResearch(); else if(name.contains("Agents"))showAgents(); else if(name.contains("Data Sources"))showCloudStatus(); else if(name.contains("Email Drafts"))showEmailDrafts(); else if(name.contains("Approval Manager"))showApprovals(ApprovalStore.PENDING); else if(name.contains("Knowledge Graph"))showKnowledgeGraph(""); else if(name.contains("Finance"))showFinance(); else if(name.contains("Calendar"))showCalendar(); else if(name.contains("Quick Capture"))showQuickCapture(); else if(name.contains("Missions"))showGoals(); else if(name.contains("Daily Briefing"))showDailyBriefing(); else if(name.contains("Time Optimizer"))showTimeOptimizer(); else if(name.contains("Night Review"))showNightReview(); else if(name.contains("Priority Manager"))showPriorityManager(); else if(name.contains("Risk Predictor"))showRiskPredictor(); else if(name.contains("Predictive Intelligence"))showPredictiveIntelligence(); else if(name.contains("Smart Actions"))showSmartActions(); else if(name.contains("Proactive Suggestions"))showProactiveSuggestions(); else if(name.contains("Business Follow-ups"))showFollowUps(); else if(name.contains("Decision Memory"))showDecisions(); else if(name.contains("Attention Filter"))showAttentionFilter(); else if(name.contains("Privacy Scan"))showPrivacyScan(); else if(name.contains("Site Management"))showSiteManagement(); else if(name.contains("Travel Planner"))showTravelPlanner(); else if(name.contains("Workflow Automation"))showWorkflowAutomation(); else if(name.contains("फोनवरील कामे"))showPhoneApps(); else if(name.contains("Wake Word"))showWakeWordStatus(); else if(name.contains("Government Schemes"))showGovernmentSchemes(); else if(name.contains("Smart Calculator"))showSmartCalculator(); else if(name.contains("Smart Converter"))showSmartConverter(); else if(name.contains("Photo Editor"))showPhotoEditor(); else if(name.contains("Logs"))showLocalLogs(); else if(name.contains("Self Health"))showDiagnostics(); else if(name.contains("File Manager"))showFileManager(); else if(name.contains("Swapnil J"))showSwapnilVoice(); else showInfo(name); });
        }
        scroll.addView(content); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void speakSwapnil(String message){
        String key;try{key=credentials.get("elevenlabs_api_key");}catch(Exception e){key="";}
        ElevenLabsSpeechClient.speak(this,key,message,error->{if(error!=null)Toast.makeText(this,"Swapnil J आवाज: "+error,Toast.LENGTH_LONG).show();});
    }
    private void showSwapnilVoice(){
        base("SHIVAM • Swapnil J मराठी आवाज");
        root.addView(text("निवडलेला आवाज: "+ElevenLabsSpeechClient.VOICE_NAME+"\nपुरुष मराठी • ElevenLabs multilingual v2\nVoice ID: "+ElevenLabsSpeechClient.VOICE_ID,14,Color.WHITE,false));
        root.addView(text("आवाज वापरण्यासाठी ElevenLabs API Key सुरक्षित सेटिंग्जमध्ये जतन करा. API Key शिवाय आवाज तयार होणार नाही.",13,Color.LTGRAY,false));
        EditText sample=editor("SHIVAM काय बोलणार ते लिहा",3);sample.setText("नमस्कार! मी SHIVAM आहे. सांगा, मी आपली काय मदत करू?");root.addView(sample);
        root.addView(button("Swapnil J आवाजाची चाचणी",()->{
            String text=sample.getText().toString().trim();if(text.isEmpty())return;
            String key;try{key=credentials.get("elevenlabs_api_key");}catch(Exception e){key="";}
            if(key==null||key.trim().isEmpty()){Toast.makeText(this,"आधी सुरक्षित सेटिंग्जमध्ये ElevenLabs API Key जतन करा.",Toast.LENGTH_LONG).show();return;}
            ElevenLabsSpeechClient.speak(this,key,text,error->{if(error!=null)Toast.makeText(this,"आवाज त्रुटी: "+error,Toast.LENGTH_LONG).show();});
        }));
        root.addView(button("आवाज थांबवा",ElevenLabsSpeechClient::stop));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }


    private void showAttentionFilter() {
        base("Attention Filter • सूचना नियंत्रण");
        root.addView(text("फक्त SHIVAM कडून तयार होणाऱ्या सूचना नियंत्रित होतात. Android मधील इतर अॅप्सच्या सूचना बदलल्या जात नाहीत.",13,Color.LTGRAY,false));
        CheckBox remindersMute=new CheckBox(this);
        remindersMute.setText("आठवणींच्या सूचना शांत करा");
        remindersMute.setTextColor(Color.WHITE);
        remindersMute.setChecked(AttentionFilter.isMuted(this,"reminder"));
        remindersMute.setOnCheckedChangeListener((v,checked)->{
            AttentionFilter.setMuted(this,"reminder",checked);
            Toast.makeText(this,checked?"आठवणींच्या सूचना शांत केल्या.":"आठवणींच्या सूचना सुरू केल्या.",Toast.LENGTH_SHORT).show();
        });
        root.addView(remindersMute);
        CheckBox agentsMute=new CheckBox(this);
        agentsMute.setText("Agent पूर्णता सूचना शांत करा");
        agentsMute.setTextColor(Color.WHITE);
        agentsMute.setChecked(AttentionFilter.isMuted(this,"agent"));
        agentsMute.setOnCheckedChangeListener((v,checked)->{
            AttentionFilter.setMuted(this,"agent",checked);
            Toast.makeText(this,checked?"Agent सूचना शांत केल्या.":"Agent सूचना सुरू केल्या.",Toast.LENGTH_SHORT).show();
        });
        root.addView(agentsMute);
        root.addView(text("शांत केलेल्या सूचना स्थानिक नोंदीत राहतात; फक्त सूचना दाखवली जाणार नाही.",12,Color.LTGRAY,false));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }


    private void showPrivacyScan() {
        base("Privacy Scan • खाजगी माहिती तपासणी");
        root.addView(text("ही तपासणी Notes, Tasks, Digital Twin, संमती दिलेले Self Learning, Email Drafts, Finance, Calendar, Reminders, Business Follow-ups, Decision Memory, Goals, Workflows, Travel Plans, Site Visits, Knowledge Graph, Approvals आणि Agent सूचना/संवाद/कामे/Run History/Learning Log/Trace History/चॅनेल तपासते. बंद असलेले Self Learning वाचले जात नाही. तपासणी फोनवरच होते; माहिती इंटरनेटवर पाठवली जात नाही.",13,Color.LTGRAY,false));
        List<PrivacyScanner.Finding> findings=new ArrayList<>(PrivacyScanner.scan(notes.search("",500),tasks.list(true,500),digitalTwin.list(500),selfLearning.isEnabled()?selfLearning.list(200):java.util.Collections.emptyList()));
        findings.addAll(PrivacyScanner.scanAgents(agents));
        findings.addAll(PrivacyScanner.scanEmailDrafts(emailDrafts.list(200)));
        findings.addAll(PrivacyScanner.scanReminders(reminders.upcoming(System.currentTimeMillis(),500)));
        findings.addAll(PrivacyScanner.scanFinance(finance.list("all",500)));
        findings.addAll(PrivacyScanner.scanCalendar(calendar.list(0,Long.MAX_VALUE,500)));
        findings.addAll(PrivacyScanner.scanFollowUps(followUps.list("all",300)));
        findings.addAll(PrivacyScanner.scanDecisions(decisions.search("",500)));
        findings.addAll(PrivacyScanner.scanGoals(goals.list("all",300)));
        findings.addAll(PrivacyScanner.scanWorkflows(workflows.list(300)));
        findings.addAll(PrivacyScanner.scanTravelPlans(travelPlans.list(300)));
        findings.addAll(PrivacyScanner.scanSiteVisits(siteVisits.list("all",300)));
        findings.addAll(PrivacyScanner.scanKnowledgeGraph(knowledgeGraph.search("",300)));
        findings.addAll(PrivacyScanner.scanApprovals(approvals.list("",200)));
        int emails=0,phones=0,ids=0,secrets=0;
        for(PrivacyScanner.Finding f:findings){
            if("ईमेल".equals(f.kind))emails++; else if("फोन क्रमांक".equals(f.kind))phones++; else if("ओळख क्रमांक".equals(f.kind))ids++; else secrets++;
        }
        root.addView(text("तपासले: SHIVAM मधील स्थानिक डेटा विभाग\\nआढळले: "+findings.size()+" संभाव्य संवेदनशील नोंदी",15,Color.WHITE,true));
        root.addView(text("ईमेल: "+emails+"   फोन: "+phones+"\nओळख क्रमांक: "+ids+"   संभाव्य API/गुप्त कळ: "+secrets,13,Color.rgb(125,231,255),false));
        ScrollView scroll=new ScrollView(this); LinearLayout list=new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL);
        for(PrivacyScanner.Finding f:findings){
            TextView item=text(f.kind+" • "+f.source+"\n"+f.maskedPreview,13,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,4,0,4);list.addView(item,p);
        }
        if(findings.isEmpty())list.addView(text("तपासलेल्या स्थानिक मजकुरात ठरवलेल्या नमुन्यांशी जुळणारी माहिती आढळली नाही.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("पुन्हा तपासा",()->showPrivacyScan()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private static final int REQUEST_PICK_FILE=8102, REQUEST_CREATE_BACKUP=8103, REQUEST_RESTORE_BACKUP=8104, REQUEST_READ_CALENDAR=8105;

    private void showFileManager() {
        base("File Manager • सुरक्षित फाइल यादी");
        root.addView(text("फाइल्स Android च्या अधिकृत निवड विंडोद्वारे निवडा. SHIVAM फाइलची प्रत बनवत नाही; फक्त निवडलेल्या फाइलचा प्रवेश-पत्ता खाजगीरीत्या जतन करतो. पासवर्ड-सुरक्षित स्थानिक Backup/Restore उपलब्ध आहे. API Keys बॅकअपमध्ये नसतात.",13,Color.LTGRAY,false));
        root.addView(button("🔐 सुरक्षित बॅकअप तयार करा",()->backupPasswordDialog(false)));
        root.addView(button("♻️ बॅकअप पुनर्स्थापित करा",()->{
            Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT);pick.addCategory(Intent.CATEGORY_OPENABLE);pick.setType("*/*");pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            try{startActivityForResult(pick,REQUEST_RESTORE_BACKUP);}catch(Exception e){Toast.makeText(this,"बॅकअप निवडता आला नाही.",Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("+ फोनमधून फाइल निवडा",()->{
            Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT);
            pick.addCategory(Intent.CATEGORY_OPENABLE);
            pick.setType("*/*");
            pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
            try { startActivityForResult(pick,REQUEST_PICK_FILE); }
            catch(Exception e){Toast.makeText(this,"फाइल निवड विंडो उघडता आली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        List<String> uris=fileVault.list();
        root.addView(text("जतन केलेल्या फाइल्स: "+uris.size(),15,Color.rgb(125,231,255),true));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(String raw:uris){
            Uri uri=Uri.parse(raw);String name=displayFileName(uri);String meta=fileMetadata(uri);
            TextView item=text(name+"\\n"+meta,13,Color.WHITE,false);
            item.setGravity(Gravity.START);item.setPadding(14,12,14,12);
            item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);list.addView(item,lp);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(name)
                .setItems(new String[]{"फाइल उघडा","यादीतून काढा"},(d,w)->{
                    if(w==0)openVaultFile(uri);
                    else new AlertDialog.Builder(this).setMessage("फक्त SHIVAM च्या यादीतून काढायचे? मूळ फाइल हटवली जाणार नाही.")
                        .setNegativeButton("रद्द",null).setPositiveButton("काढा",(x,y)->{
                            fileVault.remove(raw);
                            try{getContentResolver().releasePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);}catch(Exception ignored){}
                            showFileManager();
                        }).show();
                }).show());
        }
        if(uris.isEmpty())list.addView(text("अजून फाइल निवडलेली नाही.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private List<SQLiteOpenHelper> backupStores(){
        return Arrays.asList(notes,reminders,siteVisits,tasks,finance,calendar,goals,followUps,decisions,emailDrafts,approvals,knowledgeGraph,digitalTwin,selfLearning,agents,travelPlans,workflows);
    }
    private void backupPasswordDialog(boolean restore){
        EditText password=editor("किमान ८ अक्षरांचा पासवर्ड",1);
        password.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        new AlertDialog.Builder(this).setTitle(restore?"बॅकअप पासवर्ड":"नवीन बॅकअप पासवर्ड").setMessage("पासवर्ड फक्त या प्रक्रियेसाठी वापरला जाईल. SHIVAM तो जतन करणार नाही.")
            .setView(password).setNegativeButton("रद्द",(d,w)->{if(restore)pendingRestoreUri=null;}).setPositiveButton("पुढे",(d,w)->{
                String value=password.getText().toString();
                if(value.length()<8||value.length()>128){Toast.makeText(this,"पासवर्ड ८ ते १२८ अक्षरांचा असावा.",Toast.LENGTH_LONG).show();return;}
                if(restore){
                    new AlertDialog.Builder(this).setTitle("डेटा पुनर्स्थापित करायचा?")
                        .setMessage("बॅकअपमधील SHIVAM डेटाबेस सध्याच्या संबंधित डेटाबेसच्या जागी बसवले जातील. सध्याचा डेटा बदलू शकतो. API Keys आणि इतर सुरक्षित सेटिंग्ज बॅकअपमध्ये नसतात.")
                        .setNegativeButton("रद्द",null).setPositiveButton("पुनर्स्थापित करा",(x,y)->restoreBackup(value)).show();
                }else{
                    pendingBackupPassword=value;
                    Intent create=new Intent(Intent.ACTION_CREATE_DOCUMENT);create.addCategory(Intent.CATEGORY_OPENABLE);
                    create.setType("application/octet-stream");
                    create.putExtra(Intent.EXTRA_TITLE,"SHIVAM-backup-"+new SimpleDateFormat("yyyyMMdd-HHmm",Locale.US).format(new Date())+".shivambak");
                    try{startActivityForResult(create,REQUEST_CREATE_BACKUP);}catch(Exception e){pendingBackupPassword=null;Toast.makeText(this,"बॅकअप फाइल तयार करता आली नाही.",Toast.LENGTH_LONG).show();}
                }
            }).show();
    }
    private void writeBackup(Uri destination){
        String password=pendingBackupPassword;pendingBackupPassword=null;
        try(OutputStream out=getContentResolver().openOutputStream(destination)){
            if(out==null)throw new IllegalStateException("बॅकअप फाइल लिहिता आली नाही.");
            int count=LocalBackupManager.createEncryptedBackup(this,backupStores(),password,out);
            Toast.makeText(this,count+" डेटाबेसचा एन्क्रिप्टेड बॅकअप तयार झाला.",Toast.LENGTH_LONG).show();
        }catch(Exception e){Toast.makeText(this,"बॅकअप अयशस्वी: "+e.getMessage(),Toast.LENGTH_LONG).show();}
    }
    private void restoreBackup(String password){
        Uri source=pendingRestoreUri;pendingRestoreUri=null;
        if(source==null)return;
        new Thread(()->{
            try(InputStream in=getContentResolver().openInputStream(source)){
                if(in==null)throw new IllegalStateException("बॅकअप फाइल वाचता आली नाही.");
                int count=LocalBackupManager.restoreEncryptedBackup(this,backupStores(),password,in);
                runOnUiThread(()->{Toast.makeText(this,count+" डेटाबेस पुनर्स्थापित झाले.",Toast.LENGTH_LONG).show();buildHome();});
            }catch(Exception e){runOnUiThread(()->Toast.makeText(this,"पुनर्स्थापना अयशस्वी. पासवर्ड किंवा बॅकअप तपासा: "+e.getMessage(),Toast.LENGTH_LONG).show());}
        }).start();
    }

    private String displayFileName(Uri uri) {
        try(Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){
            if(c!=null&&c.moveToFirst()){int i=c.getColumnIndex(OpenableColumns.DISPLAY_NAME);if(i>=0)return c.getString(i);}
        }catch(Exception ignored){}
        return uri.getLastPathSegment()==null?"नाव नसलेली फाइल":uri.getLastPathSegment();
    }
    private String fileMetadata(Uri uri) {
        String type="प्रकार अज्ञात",size="आकार अज्ञात";
        try{String t=getContentResolver().getType(uri);if(t!=null)type=t;}catch(Exception ignored){}
        try(Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.SIZE},null,null,null)){
            if(c!=null&&c.moveToFirst()){int i=c.getColumnIndex(OpenableColumns.SIZE);if(i>=0&&!c.isNull(i)){long n=c.getLong(i);size=n<1024?n+" B":n<1048576?(n/1024)+" KB":String.format(Locale.getDefault(),"%.1f MB",n/1048576.0);}}
        }catch(Exception ignored){}
        return type+" • "+size;
    }
    private void openVaultFile(Uri uri) {
        try{
            Intent view=new Intent(Intent.ACTION_VIEW);view.setDataAndType(uri,getContentResolver().getType(uri));
            view.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);startActivity(view);
        }catch(Exception e){Toast.makeText(this,"फाइल उघडता आली नाही. परवानगी किंवा संबंधित अॅप तपासा.",Toast.LENGTH_LONG).show();}
    }
    @Override protected void onActivityResult(int requestCode,int resultCode,Intent data) {
        super.onActivityResult(requestCode,resultCode,data);
        if(requestCode==REQUEST_VOICE_INPUT&&resultCode==RESULT_OK&&data!=null){
            ArrayList<String> results=data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
            if(results!=null&&!results.isEmpty()&&pendingVoicePrompt!=null){pendingVoicePrompt.setText(results.get(0));pendingVoicePrompt.setSelection(pendingVoicePrompt.length());}
        } else if(requestCode==REQUEST_IMPORT_DOCUMENT&&resultCode==RESULT_OK&&data!=null&&data.getData()!=null){
            try{String imported=readImportedText(data.getData());if(documentBodyField!=null)documentBodyField.setText(imported);Toast.makeText(this,"मजकूर आयात झाला.",Toast.LENGTH_SHORT).show();}
            catch(Exception e){Toast.makeText(this,"फाइल आयात झाली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        } else if(requestCode==REQUEST_EXPORT_DOCUMENT&&resultCode==RESULT_OK&&data!=null&&data.getData()!=null){
            try(OutputStream out=getContentResolver().openOutputStream(data.getData())){
                if(out==null)throw new IllegalStateException("फाइल लिहिण्यासाठी उपलब्ध नाही.");
                if("pdf".equals(pendingDocumentFormat))writePdfDocument(pendingDocumentTitle,pendingDocumentBody,out);
                else out.write(("csv".equals(pendingDocumentFormat)?pendingDocumentBody:DocumentComposer.textContent(pendingDocumentTitle,pendingDocumentBody)).getBytes(java.nio.charset.StandardCharsets.UTF_8));
                Toast.makeText(this,"दस्तऐवज नवीन फाइलमध्ये जतन झाला.",Toast.LENGTH_LONG).show();
            }catch(Exception e){Toast.makeText(this,"दस्तऐवज जतन झाला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        } else if(requestCode==REQUEST_PICK_PHOTO&&resultCode==RESULT_OK&&data!=null&&data.getData()!=null){
            try{
                Bitmap loaded=readPhoto(data.getData());if(loaded==null)throw new IllegalArgumentException("फोटो वाचता आला नाही.");
                if(photoOriginal!=null&&!photoOriginal.isRecycled())photoOriginal.recycle();
                if(photoRendered!=null&&photoRendered!=photoOriginal&&!photoRendered.isRecycled())photoRendered.recycle();
                photoOriginal=loaded;photoRendered=null;photoBrightness=100;photoContrast=100;photoSaturation=100;photoRotation=0;photoFlip=false;photoOverlayText="";if(photoRendered!=null&&photoRendered!=photoOriginal&&!photoRendered.isRecycled())photoRendered.recycle();photoRendered=null;showPhotoEditor();
            }catch(Exception e){Toast.makeText(this,"फोटो उघडता आला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        } else if(requestCode==REQUEST_SAVE_PHOTO&&resultCode==RESULT_OK&&data!=null&&data.getData()!=null){
            try(OutputStream out=getContentResolver().openOutputStream(data.getData())){
                renderPhoto();if(photoRendered==null||out==null||!photoRendered.compress(Bitmap.CompressFormat.JPEG,92,out))throw new IllegalStateException("फोटो लिहिता आला नाही.");
                Toast.makeText(this,"संपादित फोटो नवीन फाइलमध्ये जतन झाला. मूळ फोटो सुरक्षित आहे.",Toast.LENGTH_LONG).show();
            }catch(Exception e){Toast.makeText(this,"फोटो जतन झाला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        } else if(requestCode==REQUEST_PICK_FILE&&resultCode==RESULT_OK&&data!=null&&data.getData()!=null){
            Uri uri=data.getData();
            try{
                int flags=data.getFlags()&Intent.FLAG_GRANT_READ_URI_PERMISSION;
                getContentResolver().takePersistableUriPermission(uri,flags);
                fileVault.add(uri.toString());
                Toast.makeText(this,"फाइलची नोंद सुरक्षितपणे जतन झाली.",Toast.LENGTH_SHORT).show();
            }catch(Exception e){Toast.makeText(this,"फाइलची कायमची परवानगी मिळाली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
            showFileManager();
        } else if(requestCode==REQUEST_CREATE_BACKUP){
            if(resultCode==RESULT_OK&&data!=null&&data.getData()!=null)writeBackup(data.getData());
            else pendingBackupPassword=null;
        } else if(requestCode==REQUEST_RESTORE_BACKUP&&resultCode==RESULT_OK&&data!=null&&data.getData()!=null){
            pendingRestoreUri=data.getData();backupPasswordDialog(true);
        }
    }

    private void showInfo(String module) {
        base(module);
        TextView info=text("या सुविधेची नव्याने अंमलबजावणी सुरू आहे.\n\nजुन्या अॅपमधील कार्यपद्धती तपासून स्वतंत्र कोड तयार केला जाईल. ही माहिती स्क्रीन अद्याप कार्यरत सुविधा नाही.",15,Color.WHITE,false);
        info.setPadding(18,18,18,18); info.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        root.addView(info,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("सुविधा सूची",()->showModules()));
    }
    private EditText editor(String hint,int lines) {
        EditText e=new EditText(this); e.setHint(hint); e.setTextColor(Color.WHITE); e.setHintTextColor(Color.LTGRAY);
        e.setMinLines(lines); e.setGravity(Gravity.TOP); return e;
    }
    private void showNotes() {
        base("ऑफलाइन नोंदी");
        root.addView(button("+ नवीन नोंद",()->noteDialog(null,null,null)));
        ScrollView scroll=new ScrollView(this); LinearLayout list=new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL);
        for(NotesStore.Note n:notes.search("",300)) {
            TextView item=text(n.title+"\n"+n.content,14,Color.WHITE,false); item.setGravity(Gravity.START); item.setPadding(14,12,14,12);
            item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2); p.setMargins(0,5,0,5); list.addView(item,p);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(n.title)
                .setItems(new String[]{"बदल करा","हटवा"},(d,w)->{if(w==0)noteDialog(n.id,n.title,n.content);else new AlertDialog.Builder(this).setMessage("ही नोंद हटवायची?").setNegativeButton("नाही",null).setPositiveButton("हो", (x,y)->{notes.delete(n.id);showNotes();}).show();}).show());
        }
        if(list.getChildCount()==0)list.addView(text("अजून नोंदी नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void noteDialog(Long id,String oldTitle,String oldBody) {
        LinearLayout form=new LinearLayout(this); form.setPadding(20,4,20,4); form.setOrientation(LinearLayout.VERTICAL);
        EditText title=editor("नोंदीचे शीर्षक",1), body=editor("मजकूर",5);
        if(oldTitle!=null)title.setText(oldTitle); if(oldBody!=null)body.setText(oldBody);
        form.addView(title); form.addView(body);
        new AlertDialog.Builder(this).setTitle(id==null?"नवीन नोंद":"नोंद बदला").setView(form)
            .setNegativeButton("रद्द",null).setPositiveButton("जतन", (d,w)->{
                try { if(id==null)notes.create(title.getText().toString(),body.getText().toString());
                    else notes.update(id,title.getText().toString(),body.getText().toString()); showNotes();
                } catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
    }
    private void showReminders() {
        base("आठवणी व नियोजन");
        root.addView(button("+ नवीन आठवण",()->reminderDialog()));
        ScrollView scroll=new ScrollView(this); LinearLayout list=new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL);
        for(ReminderStore.Reminder r:reminders.upcoming(System.currentTimeMillis(),300)) {
            String when=new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(r.dueAt));
            TextView item=text(r.title+"\n"+when+"\n"+r.note,14,Color.WHITE,false); item.setGravity(Gravity.START); item.setPadding(14,12,14,12);
            item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2); p.setMargins(0,5,0,5); list.addView(item,p);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(r.title)
                .setItems(new String[]{"पूर्ण झाले","हटवा"},(d,w)->{if(w==0){reminders.setStatus(r.id,"done");ReminderScheduler.cancel(this,r.id);}else{reminders.delete(r.id);ReminderScheduler.cancel(this,r.id);}showReminders();}).show());
        }
        if(list.getChildCount()==0)list.addView(text("सध्या पुढील आठवणी नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void ensureReminderNotificationPermission() {
        if(android.os.Build.VERSION.SDK_INT>=33
                && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},7302);
        }
    }

    private void reminderDialog() {
        LinearLayout form=new LinearLayout(this); form.setPadding(20,4,20,4); form.setOrientation(LinearLayout.VERTICAL);
        EditText title=editor("आठवणीचे शीर्षक",1), note=editor("अतिरिक्त माहिती (ऐच्छिक)",2);
        EditText due=editor("वेळ: yyyy-MM-dd HH:mm",1);
        due.setText(new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.US).format(new Date(System.currentTimeMillis()+3600000)));
        form.addView(title); form.addView(note); form.addView(due);
        new AlertDialog.Builder(this).setTitle("नवीन आठवण").setView(form).setNegativeButton("रद्द",null)
            .setPositiveButton("सूचना ठेवा",(d,w)->{
                try {
                    long at=new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.US).parse(due.getText().toString()).getTime();
                    if(at<=System.currentTimeMillis())throw new IllegalArgumentException("भविष्यातील वेळ निवडा.");
                    long id=reminders.create(title.getText().toString(),note.getText().toString(),at);
                    ReminderScheduler.schedule(this,id,title.getText().toString(),note.getText().toString(),at);
                    ensureReminderNotificationPermission();
                    showReminders();
                } catch(Exception e){Toast.makeText(this,"आठवण जतन झाली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
    }


    private void showTasks() {
        base("Work Organizer • कामांचे नियोजन");
        root.addView(button("+ नवीन काम",()->taskDialog()));
        LinearLayout filters=new LinearLayout(this); filters.setOrientation(LinearLayout.HORIZONTAL);
        filters.addView(button("बाकी",()->{taskFilter="pending";showTasks();}),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("पूर्ण",()->{taskFilter="completed";showTasks();}),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("सर्व",()->{taskFilter="all";showTasks();}),new LinearLayout.LayoutParams(0,48,1));
        root.addView(filters);
        java.util.List<TasksStore.Task> taskItems=tasks.list(true,1000,taskFilter);
        int pending=0,completed=0;for(TasksStore.Task x:tasks.list(true,1000,"all")){if(x.done)completed++;else pending++;}
        root.addView(text("बाकी: "+pending+" • पूर्ण: "+completed+" • प्राधान्य व अंतिम तारखेनुसार क्रम",12,Color.LTGRAY,false),new LinearLayout.LayoutParams(-1,32));
        ScrollView scroll=new ScrollView(this); LinearLayout list=new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL);
        long now=System.currentTimeMillis();
        for(TasksStore.Task t:taskItems) {
            String priority="high".equals(t.priority)?"तातडीचे":"medium".equals(t.priority)?"मध्यम":"सामान्य";
            String due=t.dueAt>0?new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(t.dueAt)):"तारीख दिलेली नाही";
            String timing=t.dueAt>0?(t.dueAt<now&&!t.done?" • मुदत संपली":t.dueAt-now<86400000L&&!t.done?" • पुढील २४ तासांत":""):"";
            String summary=(t.done?"✓ पूर्ण":"○ बाकी")+" • "+priority+" • "+t.category+"\n"+t.title+"\n"+t.details+(t.nextStep.isEmpty()?"":"\nपुढील पाऊल: "+t.nextStep)+"\nअंतिम तारीख: "+due+timing;
            TextView item=text(summary,14,Color.WHITE,false);
            item.setGravity(Gravity.START); item.setPadding(14,12,14,12); item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2); lp.setMargins(0,5,0,5); list.addView(item,lp);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(t.title).setItems(new String[]{t.done?"पुन्हा सुरू करा":"पूर्ण झाले","बदल करा","हटवा"},(d,w)->{
                if(w==0){tasks.setDone(t.id,!t.done);showTasks();} else if(w==1)taskDialog(t);
                else new AlertDialog.Builder(this).setMessage("हे काम हटवायचे?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{tasks.delete(t.id);showTasks();}).show();
            }).show());
        }
        if(list.getChildCount()==0)list.addView(text("या गाळणीत कामे नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1)); root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void taskDialog(){taskDialog((TasksStore.Task)null);}
    private void taskDialog(TasksStore.Task old){
        LinearLayout form=new LinearLayout(this); form.setPadding(20,4,20,4); form.setOrientation(LinearLayout.VERTICAL);
        EditText title=editor("कामाचे नाव",1), details=editor("वर्णन",2), category=editor("विभाग (उदा. वैयक्तिक, कार्यालय)",1);
        EditText next=editor("पुढील छोटी कृती",2), due=editor("अंतिम तारीख (yyyy-MM-dd HH:mm) ऐच्छिक",1);
        android.widget.Spinner priority=new android.widget.Spinner(this);
        String[] labels={"सामान्य","मध्यम","तातडीचे"};String[] values={"normal","medium","high"};
        priority.setAdapter(new android.widget.ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));
        if(old!=null){
            title.setText(old.title);details.setText(old.details);category.setText(old.category);next.setText(old.nextStep);
            if(old.dueAt>0)due.setText(new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.US).format(new Date(old.dueAt)));
            for(int i=0;i<values.length;i++)if(values[i].equals(old.priority))priority.setSelection(i);
        } else category.setText("सामान्य");
        form.addView(title);form.addView(details);form.addView(category);form.addView(priority);form.addView(next);form.addView(due);
        new AlertDialog.Builder(this).setTitle(old==null?"नवीन काम":"काम बदला").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{
                String date=due.getText().toString().trim();long dueAt=0;
                if(!date.isEmpty()){java.util.Date parsed=new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.US).parse(date);if(parsed==null)throw new IllegalArgumentException("अंतिम तारीख तपासा.");dueAt=parsed.getTime();}
                String p=values[priority.getSelectedItemPosition()];
                if(old==null)tasks.create(title.getText().toString(),details.getText().toString(),category.getText().toString(),p,next.getText().toString(),dueAt);
                else tasks.update(old.id,title.getText().toString(),details.getText().toString(),category.getText().toString(),p,next.getText().toString(),dueAt);
                showTasks();
            }catch(Exception e){Toast.makeText(this,"काम जतन झाले नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }

    private void digitalTwinDialog(Long id,String oldCategory,String oldTitle,String oldDetails) {
        LinearLayout form=new LinearLayout(this);
        form.setPadding(20,4,20,4);
        form.setOrientation(LinearLayout.VERTICAL);
        EditText category=editor("विभाग (उदा. वैयक्तिक, काम, आवड)",1);
        EditText title=editor("माहितीचे शीर्षक",1);
        EditText details=editor("तपशील",4);
        if(oldCategory!=null)category.setText(oldCategory);
        if(oldTitle!=null)title.setText(oldTitle);
        if(oldDetails!=null)details.setText(oldDetails);
        form.addView(category);form.addView(title);form.addView(details);
        new AlertDialog.Builder(this).setTitle(id==null?"Digital Twin माहिती जोडा":"Digital Twin माहिती बदला")
            .setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
                try {
                    if(id==null)digitalTwin.add(category.getText().toString(),title.getText().toString(),details.getText().toString());
                    else digitalTwin.update(id,category.getText().toString(),title.getText().toString(),details.getText().toString());
                    showDigitalTwin();
                } catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
    }

    private void showDigitalTwin() {
        base("Digital Twin • वैयक्तिक माहिती");
        TextView privacy=text("प्रोफाइल माहिती या फोनमध्ये ऑफलाइन साठवली जाते. Self Learning स्वतंत्रपणे, तुमच्या स्पष्ट संमतीनंतरच सुरू होते.",13,Color.LTGRAY,false);
        privacy.setPadding(8,8,8,8); root.addView(privacy,new LinearLayout.LayoutParams(-1,76));
        root.addView(text("वैयक्तिक प्रोफाइल • "+digitalTwin.count()+" नोंदी",13,Color.rgb(135,225,255),true),new LinearLayout.LayoutParams(-1,36));
        root.addView(button("+ प्रोफाइल माहिती जोडा",()->digitalTwinDialog(null,null,null,null)));
        root.addView(button("Smart Recall • आठवणी शोधा",()->showSmartRecall()));
        root.addView(text("Self Learning नोंदी: "+(selfLearning.isEnabled()?selfLearning.list(200).size():0)+" • स्वयंचलित अंदाज: बंद",12,Color.LTGRAY,false),new LinearLayout.LayoutParams(-1,30));
        ScrollView scroll=new ScrollView(this); LinearLayout list=new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL);
        for(DigitalTwinStore.Entry entry:digitalTwin.list(300)) {
            TextView item=text(entry.category+" • "+entry.title+"\n"+entry.details,14,Color.WHITE,false);
            item.setGravity(Gravity.START); item.setPadding(14,12,14,12); item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2); p.setMargins(0,5,0,5); list.addView(item,p);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(entry.title).setItems(new String[]{"बदल करा","हटवा"},(d,w)->{
                if(w==0)digitalTwinDialog(entry.id,entry.category,entry.title,entry.details);
                else new AlertDialog.Builder(this).setMessage("ही माहिती हटवायची?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{digitalTwin.delete(entry.id);showDigitalTwin();}).show();
            }).show());
        }
        if(list.getChildCount()==0)list.addView(text("प्रोफाइलमध्ये अजून माहिती नाही.",14,Color.LTGRAY,false));
        scroll.addView(list); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        boolean enabled=selfLearning.isEnabled();
        root.addView(text("Self Learning • "+(enabled?"सुरू आहे":"बंद आहे"),15,enabled?Color.rgb(100,230,170):Color.LTGRAY,true),new LinearLayout.LayoutParams(-1,38));
        java.util.Map<String,Integer> categoryCounts=new java.util.TreeMap<>();
        if(enabled)for(SelfLearningStore.Entry learned:selfLearning.list(200))
            categoryCounts.put(learned.category,categoryCounts.containsKey(learned.category)?categoryCounts.get(learned.category)+1:1);
        StringBuilder categorySummary=new StringBuilder("Digital Twin नोंदी: ").append(enabled?selfLearning.list(200).size():0).append(" / २००");
        for(java.util.Map.Entry<String,Integer> item:categoryCounts.entrySet())categorySummary.append("\n").append(item.getKey()).append(": ").append(item.getValue());
        root.addView(text(categorySummary.toString(),12,Color.LTGRAY,false),new LinearLayout.LayoutParams(-1,-2));
        root.addView(button(enabled?"Self Learning बंद करा":"Self Learning सुरू करा",()->{
            if(selfLearning.isEnabled()) new AlertDialog.Builder(this).setTitle("Self Learning बंद करायचे?")
                .setMessage("बंद केल्यावर Self Learning मधील सर्व शिकवलेल्या नोंदी हटतील. प्रोफाइलमधील नोंदी कायम राहतील.")
                .setNegativeButton("रद्द",null).setPositiveButton("बंद करा",(d,w)->{selfLearning.setEnabled(false);showDigitalTwin();}).show();
            else new AlertDialog.Builder(this).setTitle("Self Learning साठी स्पष्ट संमती")
                .setMessage("तुम्ही स्वतः निवडून दिलेल्या आवडी, दिनक्रम आणि कामाच्या पद्धती या फोनमध्ये ऑफलाइन जतन होतील. संवेदनशील माहिती जतन करू नये. कधीही बंद करून शिकवलेल्या नोंदी हटवू शकता. सुरू करायचे?")
                .setNegativeButton("नको",null).setPositiveButton("मी संमती देतो/देते",(d,w)->{selfLearning.setEnabled(true);showDigitalTwin();}).show();
        }));
        root.addView(button("+ शिकवलेली माहिती जोडा",()->{
            if(!selfLearning.isEnabled()){Toast.makeText(this,"आधी Self Learning सुरू करून संमती द्या.",Toast.LENGTH_LONG).show();return;}
            selfLearningDialog();
        }));
        if(enabled)for(SelfLearningStore.Entry entry:selfLearning.list(50)){
            TextView learned=text(entry.category+" • "+entry.title+"\n"+entry.value,14,Color.WHITE,false);
            learned.setGravity(Gravity.START); learned.setPadding(14,10,14,10);
            learned.setBackground(panel(Color.rgb(12,38,48),Color.rgb(35,105,112)));
            learned.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(entry.title)
                .setMessage("ही शिकवलेली नोंद हटवायची?").setNegativeButton("नाही",null)
                .setPositiveButton("हटवा",(d,w)->{selfLearning.delete(entry.id);showDigitalTwin();}).show());
            root.addView(learned,new LinearLayout.LayoutParams(-1,-2));
        }
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void showSmartRecall() {
        base("Smart Recall • माहिती शोध");
        TextView hint=text("नोंदी, Digital Twin प्रोफाइल आणि संमतीने शिकवलेल्या माहितीमध्ये स्थानिक शोध. इंटरनेट किंवा क्लाउडची गरज नाही.",13,Color.LTGRAY,false);
        hint.setPadding(8,8,8,8);root.addView(hint,new LinearLayout.LayoutParams(-1,70));
        EditText query=editor("शोधायचा शब्द किंवा वाक्य (किमान २ अक्षरे)",1);root.addView(query);
        LinearLayout results=new LinearLayout(this);results.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroll=new ScrollView(this);scroll.addView(results);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("शोधा",()->{
            String q=query.getText().toString().trim();
            try{
                results.removeAllViews();
                java.util.List<SmartRecallStore.Match> matches=smartRecall.search(q,30);
                results.addView(text("आढळलेल्या नोंदी: "+matches.size(),13,Color.rgb(135,225,255),true));
                if(matches.isEmpty())results.addView(text("या शब्दाशी जुळणारी माहिती सापडली नाही.",14,Color.LTGRAY,false));
                for(SmartRecallStore.Match m:matches){
                    TextView item=text(m.source+" • "+m.category+"\n"+m.title+"\n"+m.body,14,Color.WHITE,false);
                    item.setGravity(Gravity.START);item.setPadding(14,12,14,12);
                    item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                    LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,5,0,5);results.addView(item,p);
                }
            }catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("Digital Twin कडे परत",()->showDigitalTwin()));
    }

    private void selfLearningDialog() {
        LinearLayout form=new LinearLayout(this); form.setPadding(20,4,20,4); form.setOrientation(LinearLayout.VERTICAL);
        android.widget.Spinner kind=new android.widget.Spinner(this);
        String[] labels={"आवड / पसंती","दिनक्रम","कामाची पद्धत"};
        String[] values={"preference","routine","workflow"};
        kind.setAdapter(new android.widget.ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));
        EditText title=editor("शीर्षक (उदा. उत्तर मराठीत द्यावे)",1);
        EditText value=editor("तपशील (उदा. नेहमी साध्या मराठीत उत्तर द्या)",3);
        form.addView(kind); form.addView(title); form.addView(value);
        new AlertDialog.Builder(this).setTitle("SHIVAM ला शिकवा").setView(form).setNegativeButton("रद्द",null)
            .setPositiveButton("जतन",(d,w)->{
                try { selfLearning.add(values[kind.getSelectedItemPosition()],title.getText().toString(),value.getText().toString()); showDigitalTwin(); }
                catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
    }
    private void showChat() {
        base("SHIVAM • AI संवाद");
        TextView status=text("Gemini सुरक्षित HTTPS जोडणी • API Key सेटिंग्जमध्ये जतन करा",12,Color.LTGRAY,false);
        root.addView(status,new LinearLayout.LayoutParams(-1,42));
        ScrollView scroll=new ScrollView(this); LinearLayout transcript=new LinearLayout(this); transcript.setOrientation(LinearLayout.VERTICAL);
        restoreChatHistory(transcript);
        scroll.addView(transcript); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        EditText prompt=editor("तुमचा संदेश लिहा…",2); pendingVoicePrompt=prompt; root.addView(prompt);
        root.addView(button("मराठीत बोला",()->{
            try{Intent voice=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);voice.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);voice.putExtra(RecognizerIntent.EXTRA_LANGUAGE,"mr-IN");voice.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE,"mr-IN");voice.putExtra(RecognizerIntent.EXTRA_PROMPT,"मराठीत बोला");voice.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS,1);startActivityForResult(voice,REQUEST_VOICE_INPUT);}
            catch(Exception e){Toast.makeText(this,"या फोनवर आवाज ओळखण्याची सुविधा उपलब्ध नाही.",Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("Clipboard मधून मजकूर घ्या",()->{
            try{android.content.ClipboardManager clipboard=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);if(clipboard==null||!clipboard.hasPrimaryClip()||clipboard.getPrimaryClip().getItemCount()==0){Toast.makeText(this,"Clipboard रिकामा आहे.",Toast.LENGTH_SHORT).show();return;}CharSequence copied=clipboard.getPrimaryClip().getItemAt(0).coerceToText(this);if(copied!=null){prompt.setText(copied);prompt.setSelection(prompt.length());}}
            catch(Exception e){Toast.makeText(this,"Clipboard वाचता आला नाही.",Toast.LENGTH_SHORT).show();}
        }));
        root.addView(button("संदेश पाठवा",()->{
            String q=prompt.getText().toString().trim(); if(q.isEmpty())return;
            String key; try{key=credentials.get("gemini_api_key");}catch(Exception e){key="";}
            if(key.isEmpty()){Toast.makeText(this,"आधी सुरक्षित सेटिंग्जमध्ये Gemini API Key जतन करा.",Toast.LENGTH_LONG).show();return;}
            addChatLine(transcript,"आपण: "+q,false); persistChatLine("user",q); prompt.setText(""); status.setText("SHIVAM विचार करत आहे…");
            GeminiClient.sendWithHistory(key,loadChatHistoryForGemini(),(answer,error)->{
                if(error!=null){addChatLine(transcript,"जोडणी त्रुटी: "+error,true);status.setText("जोडणी पूर्ण झाली नाही");}
                else{addChatLine(transcript,"SHIVAM: "+answer,true);persistChatLine("model",answer);status.setText("उत्तर मिळाले");speakSwapnil(answer);}
                scroll.post(()->scroll.fullScroll(ScrollView.FOCUS_DOWN));
            });
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void restoreChatHistory(LinearLayout transcript) {
        try {
            String raw=getSharedPreferences("shivam_chat_history",MODE_PRIVATE).getString("turns","[]");
            JSONArray turns=new JSONArray(raw);
            int start=Math.max(0,turns.length()-40);
            for(int i=start;i<turns.length();i++){
                JSONObject turn=turns.optJSONObject(i); if(turn==null)continue;
                String role=turn.optString("role",""); String body=turn.optString("text","");
                if(body.trim().isEmpty())continue;
                addChatLine(transcript,("model".equals(role)?"SHIVAM: ":"आपण: ")+body,"model".equals(role));
            }
        } catch(Exception ignored) { }
    }
    private List<GeminiClient.Turn> loadChatHistoryForGemini() {
        ArrayList<GeminiClient.Turn> history=new ArrayList<>();
        try {
            JSONArray turns=new JSONArray(getSharedPreferences("shivam_chat_history",MODE_PRIVATE).getString("turns","[]"));
            int start=Math.max(0,turns.length()-16);
            for(int i=start;i<turns.length();i++){
                JSONObject turn=turns.optJSONObject(i);if(turn==null)continue;
                String role=turn.optString("role","");
                String body=turn.optString("text","");
                if(("user".equals(role)||"model".equals(role))&&!body.trim().isEmpty())
                    history.add(new GeminiClient.Turn(role,body));
            }
        } catch(Exception ignored) { }
        return history;
    }

    private void persistChatLine(String role,String body) {
        try {
            android.content.SharedPreferences prefs=getSharedPreferences("shivam_chat_history",MODE_PRIVATE);
            JSONArray turns=new JSONArray(prefs.getString("turns","[]"));
            turns.put(new JSONObject().put("role",role).put("text",body));
            JSONArray recent=new JSONArray();
            for(int i=Math.max(0,turns.length()-40);i<turns.length();i++)recent.put(turns.getJSONObject(i));
            prefs.edit().putString("turns",recent.toString()).apply();
        } catch(Exception ignored) { }
    }

    private void addChatLine(LinearLayout transcript,String message,boolean assistant) {
        TextView line=text(message,15,assistant?Color.rgb(135,225,255):Color.WHITE,false);
        line.setGravity(Gravity.START);line.setPadding(12,12,12,12);
        line.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,5,0,5);transcript.addView(line,p);
    }


    private void showAgents() {
        base("Agents • स्थानिक AI सहाय्यक");
        TextView note=text("प्रत्येक Agent ची स्वतंत्र सूचना व संवाद या फोनमध्ये जतन होतात. उत्तरांसाठी Gemini API वापरली जाते. Agent ला फोनवरील कृती किंवा बाह्य सेवा वापरण्याची परवानगी सध्या दिलेली नाही.",13,Color.LTGRAY,false);
        note.setPadding(8,8,8,8);root.addView(note,new LinearLayout.LayoutParams(-1,94));
        root.addView(button("+ नवीन Agent तयार करा",()->agentDialog(null)));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(AgentStore.Agent a:agents.list()){
            TextView item=text(a.name+"  •  "+(a.enabled?"सक्रिय":"थांबवले")+
                "\n"+a.instructions,14,Color.WHITE,false);
            item.setGravity(Gravity.START);item.setPadding(14,12,14,12);
            item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,5,0,5);list.addView(item,p);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(a.name)
                .setItems(new String[]{"संवाद सुरू करा","कामे व Run History","वेळापत्रक, Learning, Channels व Tools","Agent बदला",a.enabled?"Agent थांबवा":"Agent सुरू करा","संवाद इतिहास पुसा","Agent हटवा"},(d,w)->{
                    if(w==0)showAgentChat(a.id);
                    else if(w==1)showAgentTasks(a.id);
                    else if(w==2)showAgentControlCenter(a.id);
                    else if(w==3)agentDialog(a);
                    else if(w==4){
                        boolean enable=!a.enabled;agents.setEnabled(a.id,enable);
                        for(AgentStore.Schedule schedule:agents.schedules(a.id)){
                            if(enable&&schedule.enabled)AgentScheduleManager.enqueue(this,schedule.id,Math.max(schedule.dueAt,System.currentTimeMillis()+60000));
                            else AgentScheduleManager.cancel(this,schedule.id);
                        }
                        showAgents();
                    }
                    else if(w==5)new AlertDialog.Builder(this).setMessage("या Agent चा संवाद इतिहास पुसायचा?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{agents.clearMessages(a.id);showAgents();}).show();
                    else new AlertDialog.Builder(this).setMessage("हा Agent आणि त्याचा संवाद इतिहास कायमचा हटवायचा?").setNegativeButton("नाही",null).setPositiveButton("हटवा",(x,y)->{agents.delete(a.id);showAgents();}).show();
                }).show());
        }
        if(list.getChildCount()==0)list.addView(text("अजून Agent तयार केलेला नाही.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("सुविधा सूची",()->showModules()));
    }

    private void agentDialog(AgentStore.Agent existing) {
        LinearLayout form=new LinearLayout(this);form.setPadding(20,4,20,4);form.setOrientation(LinearLayout.VERTICAL);
        EditText name=editor("Agent चे नाव (उदा. अभ्यास सहाय्यक)",1);
        EditText instructions=editor("या Agent ने कोणती भूमिका पार पाडावी? स्पष्ट सूचना लिहा.",5);
        if(existing!=null){name.setText(existing.name);instructions.setText(existing.instructions);}
        form.addView(name);form.addView(instructions);
        new AlertDialog.Builder(this).setTitle(existing==null?"नवीन Agent":"Agent मध्ये बदल").setView(form)
            .setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
                try {
                    if(existing==null)agents.create(name.getText().toString(),instructions.getText().toString());
                    else agents.update(existing.id,name.getText().toString(),instructions.getText().toString());
                    showAgents();
                }catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
    }

    private void showAgentChat(long agentId) {
        AgentStore.Agent agent=agents.get(agentId);
        if(agent==null){showAgents();return;}
        if(!agent.enabled){Toast.makeText(this,"हा Agent थांबवलेला आहे. आधी सुरू करा.",Toast.LENGTH_LONG).show();showAgents();return;}
        base("Agent • "+agent.name);
        TextView status=text("Gemini द्वारे सुरक्षित HTTPS संवाद • इतिहास फोनमध्ये जतन",12,Color.LTGRAY,false);
        root.addView(status,new LinearLayout.LayoutParams(-1,42));
        ScrollView scroll=new ScrollView(this);LinearLayout transcript=new LinearLayout(this);transcript.setOrientation(LinearLayout.VERTICAL);
        List<AgentStore.Message> saved=agents.messages(agentId,30);
        for(AgentStore.Message m:saved)addChatLine(transcript,("user".equals(m.role)?"आपण: ":"Agent: ")+m.content,"model".equals(m.role));
        scroll.addView(transcript);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        EditText prompt=editor("Agent ला संदेश लिहा…",2);root.addView(prompt);
        Button send=new Button(this);send.setText("संदेश पाठवा");
        send.setOnClickListener(v->{
            String q=prompt.getText().toString().trim();if(q.isEmpty())return;
            String key;try{key=credentials.get("gemini_api_key");}catch(Exception e){key="";}
            if(key==null||key.trim().isEmpty()){Toast.makeText(this,"आधी सुरक्षित सेटिंग्जमध्ये Gemini API Key जतन करा.",Toast.LENGTH_LONG).show();return;}
            try{
                agents.addMessage(agentId,"user",q);prompt.setText("");addChatLine(transcript,"आपण: "+q,false);
                List<AgentStore.Message> history=agents.messages(agentId,24);
                ArrayList<GeminiClient.Turn> turns=new ArrayList<>();
                for(AgentStore.Message m:history)turns.add(new GeminiClient.Turn(m.role,m.content));
                status.setText("Agent विचार करत आहे…");send.setEnabled(false);
                GeminiClient.sendAgent(key,agent.instructions,turns,(answer,error)->{
                    send.setEnabled(true);
                    if(error!=null){status.setText("उत्तर मिळाले नाही.");Toast.makeText(MainActivity.this,error,Toast.LENGTH_LONG).show();}
                    else{
                        try{agents.addMessage(agentId,"model",answer);addChatLine(transcript,"Agent: "+answer,true);status.setText("उत्तर मिळाले");speakSwapnil(answer);}
                        catch(Exception e){Toast.makeText(MainActivity.this,"उत्तर जतन करता आले नाही.",Toast.LENGTH_LONG).show();}
                    }
                    scroll.post(()->scroll.fullScroll(ScrollView.FOCUS_DOWN));
                });
            }catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
        });
        root.addView(send,new LinearLayout.LayoutParams(-1,52));
        root.addView(button("Agent सूची",()->showAgents()));
    }

    private void showAgentTasks(long agentId) {
        AgentStore.Agent agent=agents.get(agentId);
        if(agent==null){showAgents();return;}
        base("Agent कामे • "+agent.name);
        root.addView(text("कामे फोनमध्ये जतन होतात. Run केल्यावर Agent Gemini कडून मजकूर-आधारित उत्तर तयार करतो; कोणतेही फोन नियंत्रण किंवा बाह्य टूल चालत नाही.",12,Color.LTGRAY,false));
        root.addView(button("+ नवीन काम",()->agentTaskDialog(agentId)));
        root.addView(button("Run History पाहा",()->showAgentRuns(agentId)));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(AgentStore.Task task:agents.tasks(agentId)){
            TextView item=text(task.status.toUpperCase(Locale.ROOT)+"\n"+task.description,14,Color.WHITE,false);
            item.setGravity(Gravity.START);item.setPadding(13,12,13,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);list.addView(item,lp);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle("काम व्यवस्थापन")
                .setItems(new String[]{"हे काम Run करा","पूर्ण झाले असे चिन्हांकित करा","पुन्हा प्रलंबित करा","काम हटवा"},(d,w)->{
                    if(w==0)runAgentTask(agentId,task.id,task.description);
                    else if(w==1){agents.setTaskStatus(task.id,"completed");showAgentTasks(agentId);}
                    else if(w==2){agents.setTaskStatus(task.id,"pending");showAgentTasks(agentId);}
                    else new AlertDialog.Builder(this).setMessage("हे काम आणि त्याचे Run records हटवायचे?").setNegativeButton("नाही",null).setPositiveButton("हटवा",(x,y)->{agents.deleteTask(task.id);showAgentTasks(agentId);}).show();
                }).show());
        }
        if(list.getChildCount()==0)list.addView(text("या Agent साठी अजून कामे नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Agent सूची",()->showAgents()));
    }

    private void agentTaskDialog(long agentId) {
        EditText description=editor("कामाचे स्पष्ट वर्णन लिहा…",4);
        new AlertDialog.Builder(this).setTitle("नवीन Agent काम").setView(description)
            .setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
                try{agents.createTask(agentId,description.getText().toString());showAgentTasks(agentId);}
                catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
    }

    private void runAgentTask(long agentId,long taskId,String description) {
        AgentStore.Agent agent=agents.get(agentId);
        if(agent==null||!agent.enabled){Toast.makeText(this,"Agent उपलब्ध नाही किंवा थांबवलेला आहे.",Toast.LENGTH_LONG).show();return;}
        String key;try{key=credentials.get("gemini_api_key");}catch(Exception e){key="";}
        if(key==null||key.trim().isEmpty()){Toast.makeText(this,"आधी सुरक्षित सेटिंग्जमध्ये Gemini API Key जतन करा.",Toast.LENGTH_LONG).show();return;}
        long runId;
        try{agents.setTaskStatus(taskId,"active");runId=agents.startRun(agentId,taskId,description);}
        catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();return;}
        base("Agent काम सुरू • "+agent.name);
        TextView state=text("काम Gemini कडे पाठवले आहे…\n"+description,14,Color.rgb(135,225,255),false);
        root.addView(state,new LinearLayout.LayoutParams(-1,100));
        root.addView(button("कामे आणि इतिहास",()->showAgentTasks(agentId)));
        ArrayList<GeminiClient.Turn> turns=new ArrayList<>();
        agents.addTrace(agentId,runId,"manual_started","वापरकर्त्याने काम Run केले.");
        String toolContext=AgentToolExecutor.buildContext(this,agents,description);
        turns.add(new GeminiClient.Turn("user","खालील काम पूर्ण करण्यासाठी उपयुक्त, स्पष्ट आणि कृतीयोग्य उत्तर द्या. तुम्ही फक्त मजकूर उत्तर तयार करू शकता; परवानगी दिलेल्या स्थानिक वाचन-Tools चा संदर्भ खाली दिला आहे. कोणतीही फोन कृती किंवा बाह्य सेवा स्वतःहून चालवू नका.\n\n"+toolContext+"\n\nकाम:\n"+description));
        GeminiClient.sendAgent(key,agent.instructions,turns,(answer,error)->{
            if(error==null){agents.finishRun(runId,answer,null);agents.setTaskStatus(taskId,"completed");agents.addTrace(agentId,runId,"completed","Gemini उत्तर यशस्वीरीत्या जतन झाले.");state.setText("काम पूर्ण झाले.\n\n"+answer);AgentNotification.sendIfEnabled(this,agents,agentId,agent.name,"Agent चे काम पूर्ण झाले.");}
            else{agents.finishRun(runId,null,error);agents.setTaskStatus(taskId,"failed");agents.addTrace(agentId,runId,"failed",error);state.setText("काम पूर्ण झाले नाही.\n"+error);AgentNotification.sendIfEnabled(this,agents,agentId,agent.name,"Agent चे काम अयशस्वी झाले.");}
            root.addView(button("Run History पाहा",()->showAgentRuns(agentId)));
        });
    }

    private void showAgentRuns(long agentId) {
        AgentStore.Agent agent=agents.get(agentId);
        if(agent==null){showAgents();return;}
        base("Run History • "+agent.name);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        List<AgentStore.Run> history=agents.runs(agentId,100);
        for(AgentStore.Run run:history){
            String when=new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(run.startedAt));
            String detail=run.status.toUpperCase(Locale.ROOT)+" • "+when+"\n"+run.taskDescription;
            String result=run.status.equals("completed")?run.output:run.error;
            if(result!=null&&!result.isEmpty())detail+="\n\n"+result;
            TextView card=text(detail,13,Color.WHITE,false);card.setGravity(Gravity.START);card.setPadding(13,12,13,12);
            card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);list.addView(card,lp);
            if("completed".equals(run.status)&&run.output!=null&&!run.output.isEmpty())card.setOnClickListener(v->new AlertDialog.Builder(this).setTitle("Learning Log")
                .setMessage("या Run मधील उत्तर Learning Log मध्ये जतन करायचे? संवेदनशील माहिती असल्यास जतन करू नका.")
                .setNegativeButton("नको",null).setPositiveButton("संमती देऊन जतन",(d,w)->{try{agents.addLearning(agentId,run.output,"run:"+run.id,true);Toast.makeText(this,"Learning जतन झाले.",Toast.LENGTH_SHORT).show();}catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}}).show());
        }
        if(history.isEmpty())list.addView(text("अजून Run History उपलब्ध नाही.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Agent कामे",()->showAgentTasks(agentId)));
    }

    private void showAgentControlCenter(long agentId) {
        AgentStore.Agent agent=agents.get(agentId);if(agent==null){showAgents();return;}
        base("Agent नियंत्रण • "+agent.name);
        root.addView(button("स्वयंचलित वेळापत्रक",()->showAgentSchedules(agentId)));
        root.addView(button("Learning Log",()->showAgentLearning(agentId)));
        root.addView(button("Trace History",()->showAgentTraces(agentId)));
        root.addView(button("Channels / सूचना",()->showAgentChannels(agentId)));
        root.addView(button("सुरक्षित Tools",()->showAgentTools(agentId)));
        root.addView(button("Agent कामे व Run History",()->showAgentTasks(agentId)));
        root.addView(button("Agent सूची",()->showAgents()));
    }

    private void showAgentSchedules(long agentId) {
        AgentStore.Agent agent=agents.get(agentId);if(agent==null){showAgents();return;}
        base("स्वयंचलित वेळापत्रक • "+agent.name);
        root.addView(text("ठरलेल्या वेळी Gemini काम चालेल. इंटरनेट, Gemini Key आणि Agent सक्रिय असणे आवश्यक. पुनरावृत्ती किमान १५ मिनिटांची.",12,Color.LTGRAY,false));
        root.addView(button("+ वेळापत्रक तयार करा",()->agentScheduleDialog(agentId)));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(AgentStore.Schedule item:agents.schedules(agentId)){
            String date=new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(item.dueAt));
            TextView card=text((item.enabled?"सक्रिय":"बंद")+" • "+date+"\n"+item.prompt+"\nपुनरावृत्ती: "+(item.intervalMs==0?"एकदाच":(item.intervalMs/60000)+" मिनिटांनी"),13,Color.WHITE,false);
            card.setGravity(Gravity.START);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);list.addView(card,lp);
            card.setOnClickListener(v->new AlertDialog.Builder(this).setTitle("वेळापत्रक")
                .setItems(new String[]{item.enabled?"बंद करा":"पुन्हा सुरू करा","हटवा"},(d,w)->{
                    if(w==0){boolean enabled=!item.enabled;agents.setScheduleEnabled(item.id,enabled);if(enabled)AgentScheduleManager.enqueue(this,item.id,Math.max(item.dueAt,System.currentTimeMillis()+60000));else AgentScheduleManager.cancel(this,item.id);}
                    else{agents.deleteSchedule(item.id);AgentScheduleManager.cancel(this,item.id);}
                    showAgentSchedules(agentId);
                }).show());
        }
        if(list.getChildCount()==0)list.addView(text("वेळापत्रक तयार केलेले नाही.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Agent नियंत्रण",()->showAgentControlCenter(agentId)));
    }

    private void agentScheduleDialog(long agentId) {
        LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);
        EditText prompt=editor("वेळ आल्यावर Agent ने कोणते काम करावे?",3);
        EditText when=editor("वेळ: yyyy-MM-dd HH:mm",1);
        Spinner repeat=new Spinner(this);repeat.setAdapter(new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"एकदाच","दर १५ मिनिटांनी","दर तासाला","दररोज","दर आठवड्याला"}));
        form.addView(prompt);form.addView(when);form.addView(repeat);
        new AlertDialog.Builder(this).setTitle("नवीन वेळापत्रक").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{
                Date due=new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.getDefault()).parse(when.getText().toString().trim());
                if(due==null)throw new IllegalArgumentException("तारीख व वेळ योग्य लिहा.");
                long[] intervals={0,15*60000L,60*60000L,24*60*60000L,7*24*60*60000L};
                long id=agents.createSchedule(agentId,prompt.getText().toString(),due.getTime(),intervals[repeat.getSelectedItemPosition()]);
                AgentScheduleManager.enqueue(this,id,due.getTime());showAgentSchedules(agentId);
            }catch(Exception e){Toast.makeText(this,e.getMessage()==null?"तारीख व वेळ तपासा.":e.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }

    private void showAgentLearning(long agentId) {
        base("Learning Log");
        root.addView(text("फक्त तुम्ही संमती देऊन जतन केलेली माहिती. गुपिते किंवा संवेदनशील माहिती साठवली जात नाही.",12,Color.LTGRAY,false));
        root.addView(button("+ स्वतः Learning जोडा",()->{
            EditText entry=editor("जतन करायची माहिती लिहा…",4);
            new AlertDialog.Builder(this).setTitle("Learning जतन").setView(entry).setNegativeButton("रद्द",null).setPositiveButton("संमती देऊन जतन",(d,w)->{
                try{agents.addLearning(agentId,entry.getText().toString(),"manual",true);showAgentLearning(agentId);}catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
            }).show();
        }));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(AgentStore.Learning item:agents.learning(agentId,100)){
            TextView card=text(item.content+"\nस्रोत: "+item.source,13,Color.WHITE,false);card.setGravity(Gravity.START);card.setPadding(12,10,12,10);
            card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(card);
            card.setOnClickListener(v->new AlertDialog.Builder(this).setMessage("ही Learning नोंद हटवायची?").setNegativeButton("नाही",null).setPositiveButton("हटवा",(d,w)->{agents.deleteLearning(item.id);showAgentLearning(agentId);}).show());
        }
        if(list.getChildCount()==0)list.addView(text("Learning Log रिकामी आहे.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Agent नियंत्रण",()->showAgentControlCenter(agentId)));
    }

    private void showAgentTraces(long agentId) {
        base("Trace History");
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(AgentStore.Trace trace:agents.traces(agentId,200)){
            String when=new SimpleDateFormat("dd-MM-yyyy HH:mm:ss",Locale.getDefault()).format(new Date(trace.createdAt));
            TextView card=text(trace.event+" • "+when+"\nRun #"+trace.runId+"\n"+trace.detail,13,Color.WHITE,false);
            card.setGravity(Gravity.START);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(card);
        }
        if(list.getChildCount()==0)list.addView(text("अजून Trace नोंदी नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Agent नियंत्रण",()->showAgentControlCenter(agentId)));
    }

    private void showAgentChannels(long agentId) {
        base("Agent Channels");
        root.addView(text("स्थानिक चॅनेल चालू/बंद करा. बाह्य SendBlue संदेश पाठवण्याची जोडणी उपलब्ध सर्व्हर API करार नसल्यामुळे सध्या निष्क्रिय आहे.",12,Color.LTGRAY,false));
        boolean inApp=false,androidNotice=false;
        for(AgentStore.Channel c:agents.channels(agentId)){if("in_app".equals(c.type))inApp=c.enabled;if("android_notification".equals(c.type))androidNotice=c.enabled;}
        CheckBox local=new CheckBox(this);local.setText("अॅपमधील Run History (नेहमी जतन)");local.setTextColor(Color.WHITE);local.setChecked(true);local.setEnabled(false);root.addView(local);
        CheckBox notification=new CheckBox(this);notification.setText("Android सूचना (परवानगी आवश्यक)");notification.setTextColor(Color.WHITE);notification.setChecked(androidNotice);root.addView(notification);
        root.addView(button("चॅनेल जतन करा",()->{
            try{agents.setChannel(agentId,"in_app","",true);agents.setChannel(agentId,"android_notification","",notification.isChecked());if(notification.isChecked()&&android.os.Build.VERSION.SDK_INT>=33)requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},7301);Toast.makeText(this,"Channel सेटिंग्ज जतन झाल्या.",Toast.LENGTH_SHORT).show();}
            catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(text("SendBlue / बाह्य मेसेजिंग: सर्व्हरवरील verify, webhook, send आणि health API चे चालणारे करार मिळाल्यावरच जोडता येईल. बनावट जोडणी दाखवलेली नाही.",12,Color.LTGRAY,false));
        root.addView(button("Agent नियंत्रण",()->showAgentControlCenter(agentId)));
    }

    private void showAgentTools(long agentId) {
        base("सुरक्षित Agent Tools");
        root.addView(text("या फोनवरील सर्व Agent साठी परवानगी यादी. फक्त वाचनापुरती स्थानिक साधने; Run दाबल्यावरच चालतात. बाह्य API किंवा फोनवरील बदल नाहीत.",12,Color.LTGRAY,false));
        for(AgentStore.Tool tool:agents.tools()){
            CheckBox check=new CheckBox(this);check.setText(tool.label+"\n"+tool.description);check.setTextColor(Color.WHITE);check.setChecked(tool.enabled);root.addView(check);
            check.setOnCheckedChangeListener((button,checked)->{try{agents.setToolEnabled(tool.key,checked);}catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}});
        }
        root.addView(button("Agent नियंत्रण",()->showAgentControlCenter(agentId)));
    }


    private void showDeepResearch() {
        base("Deep Research • सखोल ऑनलाइन संशोधन");
        TextView privacy=text("हे वैशिष्ट्य Tavily शोध सेवेकडे विषय पाठवते. प्रत्येक शोधापूर्वी तुमची संमती घेतली जाईल. API Key फोनच्या सुरक्षित सेटिंग्जमधून थेट HTTPS ने वापरली जाईल.",13,Color.LTGRAY,false);
        privacy.setPadding(8,8,8,8);
        root.addView(privacy,new LinearLayout.LayoutParams(-1,92));
        EditText query=editor("संशोधनाचा विषय (३ ते ५०० अक्षरे)",3);
        root.addView(query);
        TextView status=text("संशोधन सुरू केलेले नाही.",13,Color.rgb(135,225,255),false);
        root.addView(status,new LinearLayout.LayoutParams(-1,42));
        ScrollView scroll=new ScrollView(this);
        LinearLayout results=new LinearLayout(this);results.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(results);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("संशोधन सुरू करा",()->{
            String q=query.getText().toString().trim();
            if(q.length()<3||q.length()>500){Toast.makeText(this,"विषय ३ ते ५०० अक्षरांचा असावा.",Toast.LENGTH_LONG).show();return;}
            new AlertDialog.Builder(this).setTitle("ऑनलाइन संशोधनाची संमती")
                .setMessage("SHIVAM हा विषय Tavily शोध सेवेकडे पाठवेल. शोधासाठी इंटरनेट आणि फोनमध्ये सुरक्षित जतन केलेली Tavily Key वापरली जाईल. पुढे जायचे?")
                .setNegativeButton("रद्द",null).setPositiveButton("संमती देऊन शोधा",(dialog,which)->{
                    String key;
                    try{key=credentials.get("tavily_api_key");}
                    catch(Exception e){key="";}
                    if(key==null||key.trim().isEmpty()){
                        Toast.makeText(this,"सेटिंग्जमध्ये Tavily API Key जतन करा.",Toast.LENGTH_LONG).show();return;
                    }
                    results.removeAllViews();status.setText("संशोधन सुरू आहे… कृपया थांबा.");
                    try{
                        DeepResearchClient research=new DeepResearchClient();
                        research.research(key,q,new DeepResearchClient.Callback(){
                            @Override public void onSuccess(JSONObject report){
                                status.setText("संशोधन पूर्ण • "+report.optString("generated_at",""));
                                String summary=report.optString("summary","");
                                TextView summaryView=text("सारांश\n"+summary,15,Color.WHITE,false);
                                summaryView.setGravity(Gravity.START);summaryView.setPadding(14,14,14,14);
                                summaryView.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                                results.addView(summaryView);
                                JSONArray findings=report.optJSONArray("findings");
                                int count=findings==null?0:findings.length();
                                results.addView(text("स्रोत व निष्कर्ष • "+count,14,Color.rgb(135,225,255),true));
                                for(int i=0;i<count;i++){
                                    JSONObject item=findings.optJSONObject(i);if(item==null)continue;
                                    String title=item.optString("title","स्रोत");
                                    String body=item.optString("summary","");
                                    String url=item.optString("url","");
                                    TextView card=text(title+"\n"+body+"\n"+url,13,Color.WHITE,false);
                                    card.setGravity(Gravity.START);card.setPadding(12,12,12,12);
                                    card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                                    LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);results.addView(card,lp);
                                    Uri uri=Uri.parse(url);
                                    if("https".equalsIgnoreCase(uri.getScheme())&&uri.getHost()!=null){
                                        card.setOnClickListener(v->{try{startActivity(new Intent(Intent.ACTION_VIEW,uri));}catch(Exception e){Toast.makeText(MainActivity.this,"स्रोत उघडता आला नाही.",Toast.LENGTH_LONG).show();}});
                                    }
                                }
                                String note=report.optString("note","");
                                if(!note.isEmpty())results.addView(text(note,12,Color.LTGRAY,false));
                            }
                            @Override public void onError(String message){status.setText("संशोधन पूर्ण झाले नाही.");Toast.makeText(MainActivity.this,message,Toast.LENGTH_LONG).show();}
                        });
                    }catch(Exception e){status.setText("संशोधन सुरू करता आले नाही.");Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
                }).show();
        }));
        root.addView(button("सुविधा सूची",()->showModules()));
    }


    private void showFinance() {
        base("आर्थिक व्यवस्थापन • Finance");
        FinanceStore.Summary s=finance.summary();
        TextView summary=text("एकूण नोंदी: "+s.count+"\nउत्पन्न: ₹"+money(s.income)+"\nखर्च: ₹"+money(s.expense)+"\nशिल्लक: ₹"+money(s.balance),16,Color.WHITE,true);
        summary.setPadding(14,16,14,16);summary.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        root.addView(summary,new LinearLayout.LayoutParams(-1,-2));
        root.addView(button("+ उत्पन्न / खर्च नोंदवा",()->financeDialog(null)));
        LinearLayout filters=new LinearLayout(this);filters.setOrientation(LinearLayout.HORIZONTAL);
        filters.addView(button("सर्व",()->{financeFilter="all";showFinance();}),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("उत्पन्न",()->{financeFilter="income";showFinance();}),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("खर्च",()->{financeFilter="expense";showFinance();}),new LinearLayout.LayoutParams(0,48,1));
        root.addView(filters);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(FinanceStore.Entry e:finance.list(financeFilter,1000)){
            String kind="income".equals(e.type)?"उत्पन्न":"खर्च";
            TextView card=text(kind+" • ₹"+money(e.amount)+"\n"+e.category+" • "+e.date+"\n"+e.note,14,"income".equals(e.type)?Color.rgb(120,235,170):Color.rgb(255,174,150),true);
            card.setGravity(Gravity.START);card.setPadding(14,12,14,12);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);list.addView(card,lp);
            card.setOnClickListener(v->new AlertDialog.Builder(this).setTitle("आर्थिक नोंद").setItems(new String[]{"बदल करा","हटवा"},(d,w)->{
                if(w==0)financeDialog(e);else new AlertDialog.Builder(this).setMessage("ही नोंद हटवायची?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{finance.delete(e.id);showFinance();}).show();
            }).show());
        }
        if(list.getChildCount()==0)list.addView(text("अजून आर्थिक नोंदी नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private String money(double value){return String.format(Locale.US,"%.2f",value);}
    private void financeDialog(FinanceStore.Entry old){
        LinearLayout form=new LinearLayout(this);form.setPadding(20,4,20,4);form.setOrientation(LinearLayout.VERTICAL);
        Spinner type=new Spinner(this);ArrayAdapter<String> types=new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"उत्पन्न","खर्च"});type.setAdapter(types);
        EditText amount=editor("रक्कम (₹)",1),category=editor("वर्ग (उदा. पगार, अन्न, प्रवास)",1),note=editor("नोंद (ऐच्छिक)",2),date=editor("तारीख yyyy-MM-dd",1);
        date.setText(new SimpleDateFormat("yyyy-MM-dd",Locale.US).format(new Date()));
        if(old!=null){type.setSelection("income".equals(old.type)?0:1);amount.setText(money(old.amount));category.setText(old.category);note.setText(old.note);date.setText(old.date);}
        form.addView(type);form.addView(amount);form.addView(category);form.addView(note);form.addView(date);
        new AlertDialog.Builder(this).setTitle(old==null?"नवीन आर्थिक नोंद":"आर्थिक नोंद बदला").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{
                String kind=type.getSelectedItemPosition()==0?"income":"expense";
                double value=Double.parseDouble(amount.getText().toString().trim());
                if(old==null)finance.create(kind,value,category.getText().toString(),note.getText().toString(),date.getText().toString());
                else finance.update(old.id,kind,value,category.getText().toString(),note.getText().toString(),date.getText().toString());
                showFinance();
            }catch(Exception e){Toast.makeText(this,"नोंद जतन झाली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }

    private void showSettings() {
        base("खाजगी जोडणी व सुरक्षितता");
        TextView warning=text("API Keys या फक्त या नवीन अॅपमध्ये तुम्ही स्वतः भरायच्या आहेत. त्या Android Keystore वापरून कूटबद्ध साठवल्या जातात. जुन्या अॅपमधील Keys आपोआप कॉपी होत नाहीत.",13,Color.LTGRAY,false);
        warning.setPadding(8,8,8,8); root.addView(warning);
        ScrollView scroll=new ScrollView(this);
        LinearLayout form=new LinearLayout(this); form.setOrientation(LinearLayout.VERTICAL);
        EditText gemini=editor("Gemini API Key",1), eleven=editor("ElevenLabs API Key",1), tavily=editor("Tavily API Key • Deep Research",1);
        EditText server=editor("SHIVAM HTTPS Server URL",1), token=editor("SHIVAM Session Token (ऐच्छिक)",1);
        gemini.setInputType(129); eleven.setInputType(129); tavily.setInputType(129); token.setInputType(129);
        form.addView(gemini); form.addView(eleven); form.addView(tavily); form.addView(server); form.addView(token);
        try { gemini.setText(credentials.get("gemini_api_key")); eleven.setText(credentials.get("elevenlabs_api_key"));
            tavily.setText(credentials.get("tavily_api_key")); server.setText(credentials.get("server_url")); token.setText(credentials.get("session_token")); }
        catch(Exception e){Toast.makeText(this,"सुरक्षित माहिती वाचता आली नाही.",Toast.LENGTH_LONG).show();}
        scroll.addView(form); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("कूटबद्ध करून जतन करा",()->{
            try { credentials.put("gemini_api_key",gemini.getText().toString());
                credentials.put("elevenlabs_api_key",eleven.getText().toString());
                credentials.put("tavily_api_key",tavily.getText().toString());
                credentials.put("server_url",server.getText().toString());
                credentials.put("session_token",token.getText().toString());
                Toast.makeText(this,"माहिती या फोनमध्ये सुरक्षितपणे जतन केली.",Toast.LENGTH_LONG).show();
            } catch(Exception e){Toast.makeText(this,"जतन करता आले नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }








    private void showFollowUps(){
        base("Business Follow-ups • व्यावसायिक पाठपुरावा");
        root.addView(button("+ संपर्क / पाठपुरावा नोंद",()->followUpDialog()));
        root.addView(text("ग्राहक, भागीदार किंवा कामाशी संबंधित पुढील कृतींची खाजगी सूची.",12,Color.LTGRAY,false));
        ScrollView sc=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(FollowUpStore.FollowUp f:followUps.list("all",250)){
            String due=f.dueAt>0?new SimpleDateFormat("dd-MM-yyyy",Locale.getDefault()).format(new Date(f.dueAt)):"तारीख नाही";
            TextView item=text(f.contact+(f.organization.isEmpty()?"":" • "+f.organization)+"\\n"+f.topic+"\\nपुढील कृती: "+f.nextAction+"\\n"+due+" • "+f.status+(f.notes.isEmpty()?"":"\\n"+f.notes),14,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(item,new LinearLayout.LayoutParams(-1,-2));
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(f.contact).setItems(new String[]{"पूर्ण","उत्तराची प्रतीक्षा","पुन्हा उघडा","हटवा"},(d,w)->{if(w<3){followUps.updateStatus(f.id,w==0?"done":w==1?"waiting":"open");showFollowUps();}else new AlertDialog.Builder(this).setMessage("ही नोंद हटवायची?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{followUps.delete(f.id);showFollowUps();}).show();}).show());
        }
        if(list.getChildCount()==0)list.addView(text("पाठपुराव्याच्या नोंदी नाहीत.",14,Color.LTGRAY,false));sc.addView(list);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void followUpDialog(){
        LinearLayout f=new LinearLayout(this);f.setPadding(16,4,16,4);f.setOrientation(LinearLayout.VERTICAL);
        EditText contact=editor("संपर्क / व्यक्ती",1),org=editor("संस्था / ग्राहक (ऐच्छिक)",1),topic=editor("विषय",1),action=editor("पुढील कृती",2),date=editor("अंतिम तारीख yyyy-MM-dd (ऐच्छिक)",1),notesField=editor("खाजगी संदर्भ नोंदी",2);
        f.addView(contact);f.addView(org);f.addView(topic);f.addView(action);f.addView(date);f.addView(notesField);
        new AlertDialog.Builder(this).setTitle("नवीन पाठपुरावा").setView(f).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{try{long due=0;String ds=date.getText().toString().trim();if(!ds.isEmpty())due=new SimpleDateFormat("yyyy-MM-dd",Locale.US).parse(ds).getTime();followUps.create(contact.getText().toString(),org.getText().toString(),topic.getText().toString(),action.getText().toString(),due,notesField.getText().toString());showFollowUps();}catch(Exception ex){Toast.makeText(this,"पाठपुरावा जतन झाला नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}}).show();
    }

    private void showDecisions(){
        base("Decision Memory • निर्णय नोंद");
        root.addView(button("+ नवीन निर्णय",()->decisionDialog()));
        root.addView(text("परिस्थिती, पर्याय, निवड, कारण आणि पुनरावलोकनाची तारीख खाजगीपणे जतन करा.",12,Color.LTGRAY,false));
        EditText query=editor("निर्णय शोधा",1);root.addView(query);
        LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);ScrollView sc=new ScrollView(this);sc.addView(list);
        final Runnable[] refresh=new Runnable[1];refresh[0]=()->{list.removeAllViews();for(DecisionMemoryStore.Decision d:decisions.search(query.getText().toString(),250)){
            String review=d.reviewAt>0?new SimpleDateFormat("dd-MM-yyyy",Locale.getDefault()).format(new Date(d.reviewAt)):"तारीख नाही";
            TextView item=text(d.title+"\nनिवड: "+d.chosen+"\nकारण: "+d.rationale+"\nपुनरावलोकन: "+review+(d.outcome.isEmpty()?"":"\nपरिणाम: "+d.outcome),14,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(item,new LinearLayout.LayoutParams(-1,-2));
            item.setOnClickListener(v->{EditText outcome=editor("निर्णयाचा परिणाम / नंतरची नोंद",3);outcome.setText(d.outcome);new AlertDialog.Builder(this).setTitle(d.title).setMessage("परिस्थिती: "+d.context+"\nपर्याय: "+d.options+"\nनिवडीचे कारण: "+d.rationale).setView(outcome).setNegativeButton("बंद",null).setNeutralButton("हटवा",(a,b)->{decisions.delete(d.id);refresh[0].run();}).setPositiveButton("परिणाम जतन",(a,b)->{decisions.updateOutcome(d.id,outcome.getText().toString());refresh[0].run();}).show();});
        }if(list.getChildCount()==0)list.addView(text("अजून निर्णय नोंदवलेले नाहीत.",14,Color.LTGRAY,false));};
        query.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){}public void onTextChanged(CharSequence s,int st,int before,int count){refresh[0].run();}public void afterTextChanged(android.text.Editable e){}});
        refresh[0].run();root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void decisionDialog(){
        LinearLayout form=new LinearLayout(this);form.setPadding(16,4,16,4);form.setOrientation(LinearLayout.VERTICAL);
        EditText title=editor("निर्णय / विषय",1),context=editor("परिस्थिती व उद्देश",2),options=editor("विचार केलेले पर्याय",2),chosen=editor("निवडलेला पर्याय",1),reason=editor("निवडीमागचे कारण",3),review=editor("पुनरावलोकन तारीख yyyy-MM-dd (ऐच्छिक)",1);
        form.addView(title);form.addView(context);form.addView(options);form.addView(chosen);form.addView(reason);form.addView(review);
        new AlertDialog.Builder(this).setTitle("नवीन निर्णय नोंद").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{try{long at=0;String date=review.getText().toString().trim();if(!date.isEmpty())at=new SimpleDateFormat("yyyy-MM-dd",Locale.US).parse(date).getTime();decisions.create(title.getText().toString(),context.getText().toString(),options.getText().toString(),chosen.getText().toString(),reason.getText().toString(),at);showDecisions();}catch(Exception e){Toast.makeText(this,"निर्णय जतन झाला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}}).show();
    }

    private void showPriorityManager(){
        base("Priority Manager • प्राधान्य");
        root.addView(text("तातडीची व मुदत ओलांडलेली कामे प्रथम दाखवली आहेत.",12,Color.LTGRAY,false));
        long now=System.currentTimeMillis();ScrollView sc=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);int shown=0;
        for(TasksStore.Task t:tasks.list(true,500,"pending")){boolean overdue=t.dueAt>0&&t.dueAt<now;boolean urgent="high".equals(t.priority);if(!overdue&&!urgent)continue;shown++;
            TextView item=text((overdue?"⚠ मुदत संपली • ":"")+"तातडी • "+t.title+"\\n"+t.category+" • "+t.priority,14,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(item,new LinearLayout.LayoutParams(-1,-2));item.setOnClickListener(v->taskDialog(t));
        }
        if(shown==0)list.addView(text("तातडीची किंवा मुदत ओलांडलेली कामे नाहीत.",14,Color.LTGRAY,false));sc.addView(list);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("सर्व कामे",()->showTasks()));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showRiskPredictor(){
        base("Risk Predictor • जोखीम तपासणी");
        root.addView(text("स्थानिक कामे, आठवणी आणि नियोजित साइट भेटींवर आधारित संकेत. हे निश्चित भविष्यवाणी नाहीत; SHIVAM कोणतीही कृती आपोआप करत नाही.",12,Color.LTGRAY,false));
        long now=System.currentTimeMillis();
        List<RiskPredictor.Risk> risks=RiskPredictor.analyze(
            tasks.list(true,1000,"pending"),reminders.pendingAll(500),siteVisits.list("planned",500),now);
        root.addView(text("तपासणीतील संकेत: "+risks.size()+" • लाल: उच्च • पिवळा: मध्यम • सामान्य: लक्ष द्या",12,Color.rgb(93,220,255),true));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(RiskPredictor.Risk risk:risks){
            String level="high".equals(risk.severity)?"उच्च":("medium".equals(risk.severity)?"मध्यम":"सामान्य");
            String detail="["+level+"] "+risk.title+"\n"+risk.reason+"\nपुढील पाऊल: "+risk.nextAction;
            if(risk.dueAt>0)detail+="\nवेळ: "+new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(risk.dueAt));
            TextView card=text(detail,14,Color.WHITE,false);card.setGravity(Gravity.START);card.setPadding(14,12,14,12);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(card,lp);
        }
        if(risks.isEmpty())list.addView(text("सध्या तपासणीसाठी जोखीम संकेत आढळले नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("पुन्हा तपासा",()->showRiskPredictor()));
        root.addView(button("कामे उघडा",()->showTasks()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showProactiveSuggestions(){
        base("Proactive Suggestions • पुढील सूचना");
        root.addView(text("कामे व आठवणींवरून पुढची उपयुक्त पायरी सुचवली आहे. कृती आपोआप होत नाही; मंजुरी विनंती तयार केल्यास ती Approval Manager मध्ये फक्त नोंदवली जाईल.",12,Color.LTGRAY,false));
        List<ProactiveSuggestions.Suggestion> suggestions=ProactiveSuggestions.build(
            tasks.list(true,1000,"pending"),reminders.pendingAll(500));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(ProactiveSuggestions.Suggestion suggestion:suggestions){
            LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            TextView detail=text(("task".equals(suggestion.kind)?"काम":"आठवण")+" • "+suggestion.title+"\nसुचवलेली पुढील कृती: "+suggestion.action,14,Color.WHITE,false);detail.setGravity(Gravity.START);card.addView(detail);
            card.addView(button("मंजुरी विनंती तयार करा",()->{
                try{approvals.create("सूचना: "+suggestion.title,suggestion.action+"\nही नोंद फक्त मंजुरीसाठी आहे; कृती स्वयंचलितपणे चालणार नाही.");Toast.makeText(this,"मंजुरी विनंती Approval Manager मध्ये नोंदवली.",Toast.LENGTH_SHORT).show();}
                catch(Exception e){Toast.makeText(this,"विनंती नोंदवता आली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
            }));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(card,lp);
        }
        if(suggestions.isEmpty())list.addView(text("सध्या पुढील सूचना नाहीत. आधी कामे किंवा आठवणी जोडा.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Approval Manager उघडा",()->showApprovals(ApprovalStore.PENDING)));
        root.addView(button("पुन्हा तपासा",()->showProactiveSuggestions()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showPredictiveIntelligence(){
        base("Predictive Intelligence • पूर्वसूचना");
        root.addView(text("बाकी कामे आणि पुढील ७२ तासांतील आठवणी एकत्र दाखवल्या आहेत. ही स्थानिक वेळाधारित सूचना आहे; निश्चित भविष्यवाणी किंवा स्वयंचलित कृती नाही.",12,Color.LTGRAY,false));
        List<PredictiveIntelligence.Prediction> predictions=PredictiveIntelligence.build(
            tasks.list(true,1000,"pending"),reminders.pendingAll(500),System.currentTimeMillis());
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(PredictiveIntelligence.Prediction p:predictions){
            String detail=("task".equals(p.kind)?"काम":"आठवण")+" • "+p.title+"\n"+p.reason;
            if(p.dueAt>0)detail+="\nवेळ: "+new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(p.dueAt));
            TextView item=text(detail,14,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(item,lp);
        }
        if(predictions.isEmpty())list.addView(text("सध्या दाखवण्यासारखी पूर्वसूचना नाही.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("पुन्हा तपासा",()->showPredictiveIntelligence()));
        root.addView(button("कामे उघडा",()->showTasks()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showLifeContext(){
        base("Life Context • जीवन संदर्भ");
        root.addView(text("नोंदी, Digital Twin, संमतीने जतन केलेले Self Learning, कामे, आठवणी, साइट भेटी, ज्ञान-जाळे आणि Agent संभाषणांमध्ये स्थानिक शोध.",12,Color.LTGRAY,false));
        EditText query=editor("किमान २ अक्षरांचा शोध",1);root.addView(query);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);scroll.addView(list);
        final Runnable[] refresh=new Runnable[1];
        refresh[0]=()->{
            list.removeAllViews();String q=query.getText().toString().trim();
            if(q.length()<2||q.length()>100){list.addView(text("शोधण्यासाठी २ ते १०० अक्षरे लिहा.",13,Color.LTGRAY,false));return;}
            int count=0;
            for(NotesStore.Note n:notes.search(q,30)){addLifeContextItem(list,"नोंद",n.title,n.content);count++;}
            for(SmartRecallStore.Match match:smartRecall.search(q,30)){
                if(!"नोंद".equals(match.source)){addLifeContextItem(list,match.source,match.title,match.body);count++;}
            }
            for(TasksStore.Task t:tasks.list(true,500,"all")){
                if(LifeContextMatcher.matches(q,t.title,t.details,t.category,t.nextStep)){addLifeContextItem(list,"काम • "+(t.done?"पूर्ण":"बाकी"),t.title,t.details+" "+t.nextStep);count++;}
            }
            for(ReminderStore.Reminder r:reminders.pendingAll(300)){
                if(LifeContextMatcher.matches(q,r.title,r.note)){addLifeContextItem(list,"आठवण",r.title,r.note);count++;}
            }
            for(SiteVisitStore.Visit v:siteVisits.list("all",300)){
                if(LifeContextMatcher.matches(q,v.siteName,v.purpose,v.notes)){addLifeContextItem(list,"साइट भेट • "+v.status,v.siteName,v.purpose+" "+v.notes);count++;}
            }
            for(KnowledgeGraphStore.Link link:knowledgeGraph.search(q,100)){
                addLifeContextItem(list,"ज्ञान-जाळे",link.source+" — "+link.relation+" — "+link.target,link.notes);count++;
            }
            for(AgentStore.Agent agent:agents.list()){
                for(AgentStore.Message message:agents.messages(agent.id,100)){
                    if(LifeContextMatcher.matches(q,message.content)){addLifeContextItem(list,"Agent संभाषण • "+agent.name,message.role,message.content);count++;}
                }
            }
            if(count==0)list.addView(text("या शब्दाशी जुळणारा स्थानिक संदर्भ सापडला नाही.",13,Color.LTGRAY,false));
        };
        query.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){}public void onTextChanged(CharSequence s,int st,int before,int count){refresh[0].run();}public void afterTextChanged(Editable e){}});
        refresh[0].run();root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Smart Recall उघडा",()->showSmartRecall()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void addLifeContextItem(LinearLayout list,String source,String title,String body){
        String detail=source+"\n"+title+(body==null||body.trim().isEmpty()?"":"\n"+body);
        TextView item=text(detail,13,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(12,10,12,10);
        item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,3,0,3);list.addView(item,lp);
    }

    private void showSmartActions(){
        base("Smart Actions • मंजुरीसह कृती");
        root.addView(text("बाकी कामे आणि पुढील २४ तासांतील आठवणींवर आधारित कृती सूचना. प्रत्येक सूचना फक्त मंजुरी विनंती म्हणून नोंदवली जाते; कोणतीही कृती आपोआप चालत नाही.",12,Color.LTGRAY,false));
        List<SmartActions.Action> actions=SmartActions.build(tasks.list(true,1000,"pending"),reminders.pendingAll(500),System.currentTimeMillis());
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(SmartActions.Action action:actions){
            LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            TextView detail=text(("task".equals(action.kind)?"काम":"आठवण")+" • "+action.title+"\nसूचना: "+action.suggestion+"\nमंजुरी आवश्यक",14,Color.WHITE,false);detail.setGravity(Gravity.START);card.addView(detail);
            card.addView(button("Approval Manager मध्ये नोंदवा",()->{
                try{approvals.create("Smart Action: "+action.title,action.suggestion+"\nमंजुरी आवश्यक. कोणतीही कृती आपोआप चालणार नाही.");Toast.makeText(this,"मंजुरी विनंती नोंदवली.",Toast.LENGTH_SHORT).show();}
                catch(Exception e){Toast.makeText(this,"नोंदवता आले नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
            }));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(card,lp);
        }
        if(actions.isEmpty())list.addView(text("सध्या मंजुरीसाठी कृती सूचना नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("Approval Manager उघडा",()->showApprovals(ApprovalStore.PENDING)));
        root.addView(button("पुन्हा तपासा",()->showSmartActions()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showNightReview(){
        base("Night Review • दिवसाचा आढावा");
        java.util.Calendar cal=java.util.Calendar.getInstance();cal.set(java.util.Calendar.HOUR_OF_DAY,0);cal.set(java.util.Calendar.MINUTE,0);cal.set(java.util.Calendar.SECOND,0);cal.set(java.util.Calendar.MILLISECOND,0);long midnight=cal.getTimeInMillis();
        int finished=0,remaining=0;StringBuilder summary=new StringBuilder("आज पूर्ण केलेली कामे\\n");
        for(TasksStore.Task t:tasks.list(true,500,"completed"))if(t.updatedAt>=midnight){finished++;summary.append("✓ ").append(t.title).append("\n");}
        if(finished==0)summary.append("आज पूर्ण झालेली कामे नोंदलेली नाहीत.\\n");
        summary.append("\\nउद्या / पुढील कृतीसाठी बाकी कामे\\n");
        for(TasksStore.Task t:tasks.list(true,500,"pending")){remaining++;summary.append("○ ").append(t.title).append(" • ").append(t.priority).append("\n");}
        if(remaining==0)summary.append("बाकी कामे नाहीत.\\n");
        summary.append("\\nआज पूर्ण: ").append(finished).append(" • बाकी: ").append(remaining);
        TextView stats=text(summary.toString(),14,Color.WHITE,false);stats.setGravity(Gravity.START);stats.setPadding(15,12,15,12);stats.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(stats,new LinearLayout.LayoutParams(-1,0,1));
        EditText reflection=editor("आज काय चांगले झाले? उद्यासाठी एक सुधारणा किंवा महत्त्वाची आठवण…",4);root.addView(reflection,new LinearLayout.LayoutParams(-1,130));
        root.addView(button("दिवसाचा विचार जतन करा",()->{try{String value=reflection.getText().toString().trim();if(value.isEmpty())throw new IllegalArgumentException("आढावा रिकामा आहे.");String date=new SimpleDateFormat("yyyy-MM-dd",Locale.US).format(new Date());notes.create("Night Review • "+date,value);Toast.makeText(this,"दिवसाचा आढावा खाजगी नोंदीत जतन केला.",Toast.LENGTH_SHORT).show();reflection.setText("");}catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}}));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showTimeOptimizer(){
        base("Time Optimizer • वेळ नियोजन");
        root.addView(text("स्थानिक कामांवर आधारित लक्ष केंद्रित आराखडा",13,Color.LTGRAY,false));
        List<TasksStore.Task> pending=tasks.list(true,200,"pending");long now=System.currentTimeMillis();int urgent=0,dueToday=0;
        StringBuilder plan=new StringBuilder("१. सर्वप्रथम तातडीची कामे\\n");
        for(TasksStore.Task t:pending)if("high".equals(t.priority)){urgent++;plan.append("• ").append(t.title).append("\n");}
        if(urgent==0)plan.append("तातडीचे काम नाही.\\n");
        plan.append("\\n२. आज / मुदत जवळची कामे\\n");
        for(TasksStore.Task t:pending)if(t.dueAt>0&&t.dueAt-now<86400000L){dueToday++;plan.append("• ").append(t.title).append("\n");}
        if(dueToday==0)plan.append("आजची जवळची अंतिम तारीख नाही.\\n");
        plan.append("\\n३. काम करण्याची पद्धत\\n• एकावेळी एक काम निवडा.\\n• २५ मिनिटे लक्ष केंद्रित करा, नंतर ५ मिनिटे विश्रांती.\\n• समान विभागातील कामे एकत्र करा.\\n• पूर्ण झाल्यावर Work Organizer मध्ये स्थिती बदला.\\n\\nबाकी कामे: ").append(pending.size()).append(" • तातडीची: ").append(urgent);
        TextView body=text(plan.toString(),14,Color.WHITE,false);body.setGravity(Gravity.START);body.setPadding(16,14,16,14);body.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(body,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("कामे उघडा",()->showTasks()));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showDailyBriefing(){
        base("Daily Briefing • आजचा आढावा");
        String today=new SimpleDateFormat("EEEE, dd MMMM yyyy",new Locale("mr","IN")).format(new Date());
        root.addView(text(today,16,Color.rgb(93,220,255),true));
        long now=System.currentTimeMillis(),dayEnd=now+86400000L;
        int tasksDue=0;StringBuilder out=new StringBuilder("कामे • पुढील कृती\\n");
        for(TasksStore.Task t:tasks.list(true,300,"pending")){if(t.dueAt>0&&t.dueAt<=dayEnd){tasksDue++;out.append("• ").append(t.title).append(t.dueAt<now?" (मुदत संपली)":" (आज)").append("\n");}}
        if(tasksDue==0)out.append("आज अंतिम तारीख असलेली बाकी कामे नाहीत.\\n");
        out.append("\\nआठवणी • पुढील २४ तास\\n");int remindersCount=0;
        for(ReminderStore.Reminder r:reminders.upcoming(now,100)){if(r.dueAt<=dayEnd){remindersCount++;out.append("• ").append(r.title).append(" — ").append(new SimpleDateFormat("HH:mm",Locale.getDefault()).format(new Date(r.dueAt))).append("\n");}}
        if(remindersCount==0)out.append("आजच्या आठवणी नाहीत.\\n");
        out.append("\\nकार्यक्रम • पुढील २४ तास\\n");int eventCount=0;
        for(CalendarStore.Event e:calendar.list(now,dayEnd,100)){eventCount++;out.append("• ").append(e.title).append(" — ").append(new SimpleDateFormat("HH:mm",Locale.getDefault()).format(new Date(e.startAt))).append("\n");}
        if(eventCount==0)out.append("आजचे कार्यक्रम नाहीत.\\n");
        TextView summary=text(out.toString(),14,Color.WHITE,false);summary.setGravity(Gravity.START);summary.setPadding(16,14,16,14);summary.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(summary,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("कामे उघडा",()->showTasks()));root.addView(button("आठवणी उघडा",()->showReminders()));root.addView(button("दिनदर्शिका उघडा",()->showCalendar()));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showGoals(){
        base("Missions & Goals • ध्येय");
        root.addView(button("+ नवीन ध्येय",()->goalDialog()));
        ScrollView sc=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(GoalsStore.Goal g:goals.list("all",200)){
            int pct=(int)Math.min(100,(g.current*100L)/g.target);TextView item=text(g.title+"\\n"+g.details+"\\nप्रगती: "+g.current+" / "+g.target+" ("+pct+"%) • "+g.status,14,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(item,new LinearLayout.LayoutParams(-1,-2));
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(g.title).setItems(new String[]{"प्रगती बदला","थांबवा / पुन्हा सुरू","हटवा"},(d,w)->{if(w==0){EditText p=editor("सध्याची प्रगती (संख्या)",1);p.setText(""+g.current);new AlertDialog.Builder(this).setTitle("प्रगती").setView(p).setNegativeButton("रद्द",null).setPositiveButton("जतन",(x,y)->{try{goals.updateProgress(g.id,Long.parseLong(p.getText().toString().trim()));showGoals();}catch(Exception ex){Toast.makeText(this,"प्रगती जतन झाली नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}}).show();}else if(w==1){goals.setStatus(g.id,"paused".equals(g.status)?"active":"paused");showGoals();}else new AlertDialog.Builder(this).setMessage("ध्येय हटवायचे?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{goals.delete(g.id);showGoals();}).show();}).show());
        }
        if(list.getChildCount()==0)list.addView(text("अजून ध्येय नाहीत.",14,Color.LTGRAY,false));sc.addView(list);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void goalDialog(){
        LinearLayout f=new LinearLayout(this);f.setPadding(18,4,18,4);f.setOrientation(LinearLayout.VERTICAL);EditText title=editor("ध्येय / मिशनचे नाव",1),details=editor("विवरण व पुढील पाऊल",3),target=editor("मोजता येणारे लक्ष्य (उदा. 10)",1);target.setInputType(2);f.addView(title);f.addView(details);f.addView(target);
        new AlertDialog.Builder(this).setTitle("नवीन ध्येय").setView(f).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{try{goals.create(title.getText().toString(),details.getText().toString(),Long.parseLong(target.getText().toString().trim()));showGoals();}catch(Exception ex){Toast.makeText(this,"ध्येय जतन झाले नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}}).show();
    }

    private void showQuickCapture(){
        base("Quick Capture • झटपट नोंद");
        EditText capture=editor("विचार, काम किंवा आठवण लगेच लिहा…",5);capture.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(capture,new LinearLayout.LayoutParams(-1,150));
        root.addView(button("खाजगी नोंदीत त्वरित जतन",()->{try{String value=capture.getText().toString().trim();if(value.isEmpty())throw new IllegalArgumentException("नोंद रिकामी आहे.");String stamp=new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date());notes.create("Quick Capture • "+stamp,value);capture.setText("");Toast.makeText(this,"झटपट नोंद जतन झाली.",Toast.LENGTH_SHORT).show();}catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}}));
        root.addView(text("अलीकडील झटपट नोंदी",14,Color.rgb(93,220,255),true));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(NotesStore.Note n:notes.search("Quick Capture •",100)){TextView t=text(n.title+"\\n"+n.content,13,Color.WHITE,false);t.setGravity(Gravity.START);t.setPadding(12,10,12,10);t.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(t,new LinearLayout.LayoutParams(-1,-2));}
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showCalendar(){
        base("Calendar • कार्यक्रम व दिनदर्शिका");
        root.addView(button("+ कार्यक्रम नोंदवा",()->calendarDialog(null)));
        root.addView(button("फोन Calendar मधून कार्यक्रम आणा",()->requestPhoneCalendarImport()));
        long now=System.currentTimeMillis();
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(CalendarStore.Event e:calendar.list(now-86400000L,now+365L*86400000L,300)){
            String time=new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(e.startAt));
            String end=new SimpleDateFormat("HH:mm",Locale.getDefault()).format(new Date(e.endAt));
            TextView item=text(e.title+"\\n"+time+" – "+end+"\\n"+e.location+"\\n"+e.details,14,Color.WHITE,false);item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,5,0,5);list.addView(item,lp);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(e.title).setItems(new String[]{"फोन Calendar मध्ये जोडा","बदल करा","हटवा"},(d,w)->{if(w==0)openCalendarEvent(e);else if(w==1)calendarDialog(e);else new AlertDialog.Builder(this).setMessage("कार्यक्रम हटवायचा?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{calendar.delete(e.id);showCalendar();}).show();}).show());
        }
        if(list.getChildCount()==0)list.addView(text("आगामी कार्यक्रम नोंदवलेले नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void requestPhoneCalendarImport(){
        if(checkSelfPermission(android.Manifest.permission.READ_CALENDAR)!=android.content.pm.PackageManager.PERMISSION_GRANTED){
            requestPermissions(new String[]{android.Manifest.permission.READ_CALENDAR},REQUEST_READ_CALENDAR);
            return;
        }
        importPhoneCalendarEvents();
    }
    @Override public void onRequestPermissionsResult(int requestCode,String[] permissions,int[] grantResults){
        super.onRequestPermissionsResult(requestCode,permissions,grantResults);
        if(requestCode==REQUEST_READ_CALENDAR){
            if(grantResults.length>0&&grantResults[0]==android.content.pm.PackageManager.PERMISSION_GRANTED)importPhoneCalendarEvents();
            else Toast.makeText(this,"फोन Calendar वाचण्याची परवानगी दिलेली नाही.",Toast.LENGTH_LONG).show();
        }
    }
    private void importPhoneCalendarEvents(){
        long now=System.currentTimeMillis(),from=now-30L*86400000L,to=now+365L*86400000L;
        String[] projection={android.provider.CalendarContract.Events._ID,
            android.provider.CalendarContract.Events.TITLE,
            android.provider.CalendarContract.Events.DESCRIPTION,
            android.provider.CalendarContract.Events.EVENT_LOCATION,
            android.provider.CalendarContract.Events.DTSTART,
            android.provider.CalendarContract.Events.DTEND};
        String selection=android.provider.CalendarContract.Events.DTSTART+">=? AND "+
            android.provider.CalendarContract.Events.DTSTART+"<=? AND "+
            android.provider.CalendarContract.Events.DELETED+"=0";
        int added=0,skipped=0;
        try(Cursor cursor=getContentResolver().query(android.provider.CalendarContract.Events.CONTENT_URI,
                projection,selection,new String[]{String.valueOf(from),String.valueOf(to)},
                android.provider.CalendarContract.Events.DTSTART+" ASC")){
            if(cursor!=null){
                while(cursor.moveToNext()&&added+skipped<500){
                    String title=cursor.getString(1);if(title==null||title.trim().isEmpty()){skipped++;continue;}
                    String details=cursor.isNull(2)?"":cursor.getString(2);
                    String location=cursor.isNull(3)?"":cursor.getString(3);
                    long start=cursor.getLong(4),end=cursor.isNull(5)?0:cursor.getLong(5);
                    if(start<=0||end<start){skipped++;continue;}
                    if(calendar.existsSimilar(title,start,end,location)){skipped++;continue;}
                    calendar.create(title,details,location,start,end);added++;
                }
            }
            Toast.makeText(this,"फोन Calendar मधून "+added+" कार्यक्रम आणले. आधीचे/अवैध: "+skipped,Toast.LENGTH_LONG).show();
            showCalendar();
        }catch(SecurityException e){
            Toast.makeText(this,"Calendar परवानगी मिळाली नाही.",Toast.LENGTH_LONG).show();
        }catch(Exception e){
            Toast.makeText(this,"Calendar आयात अयशस्वी: "+e.getMessage(),Toast.LENGTH_LONG).show();
        }
    }

    private void openCalendarEvent(CalendarStore.Event event){
        try{
            Intent insert=new Intent(Intent.ACTION_INSERT);
            insert.setData(android.provider.CalendarContract.Events.CONTENT_URI);
            insert.putExtra(android.provider.CalendarContract.Events.TITLE,event.title);
            insert.putExtra(android.provider.CalendarContract.Events.DESCRIPTION,event.details);
            insert.putExtra(android.provider.CalendarContract.Events.EVENT_LOCATION,event.location);
            insert.putExtra(android.provider.CalendarContract.EXTRA_EVENT_BEGIN_TIME,event.startAt);
            insert.putExtra(android.provider.CalendarContract.EXTRA_EVENT_END_TIME,event.endAt);
            startActivity(insert);
        }catch(Exception e){Toast.makeText(this,"फोन Calendar उघडता आला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
    }

    private void calendarDialog(CalendarStore.Event old){
        LinearLayout f=new LinearLayout(this);f.setPadding(18,4,18,4);f.setOrientation(LinearLayout.VERTICAL);
        EditText title=editor("कार्यक्रमाचे शीर्षक",1),location=editor("ठिकाण (ऐच्छिक)",1),details=editor("विवरण (ऐच्छिक)",3),start=editor("सुरुवात yyyy-MM-dd HH:mm",1),end=editor("समाप्ती yyyy-MM-dd HH:mm",1);
        long base=System.currentTimeMillis()+3600000L;SimpleDateFormat fmt=new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.US);
        if(old!=null){title.setText(old.title);location.setText(old.location);details.setText(old.details);start.setText(fmt.format(new Date(old.startAt)));end.setText(fmt.format(new Date(old.endAt)));}
        else{start.setText(fmt.format(new Date(base)));end.setText(fmt.format(new Date(base+3600000L)));}
        f.addView(title);f.addView(location);f.addView(details);f.addView(start);f.addView(end);
        new AlertDialog.Builder(this).setTitle(old==null?"नवीन कार्यक्रम":"कार्यक्रम बदला").setView(f).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{long a=fmt.parse(start.getText().toString()).getTime(),b=fmt.parse(end.getText().toString()).getTime();if(old==null)calendar.create(title.getText().toString(),details.getText().toString(),location.getText().toString(),a,b);else calendar.update(old.id,title.getText().toString(),details.getText().toString(),location.getText().toString(),a,b);showCalendar();}
            catch(Exception ex){Toast.makeText(this,"कार्यक्रम जतन झाला नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }



    private void showPhoneApps(){
        base("फोनवरील कामे • अॅप उघडा");
        root.addView(text("फक्त तुम्ही निवडलेले अॅप उघडेल. SHIVAM इतर अॅपमध्ये स्वतःहून कृती करत नाही.",13,Color.LTGRAY,false));
        EditText search=editor("अॅपचे नाव शोधा",1);root.addView(search);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);scroll.addView(list);
        java.util.ArrayList<android.content.pm.ResolveInfo> apps=new java.util.ArrayList<>();
        Intent launcher=new Intent(Intent.ACTION_MAIN);launcher.addCategory(Intent.CATEGORY_LAUNCHER);
        try{apps.addAll(getPackageManager().queryIntentActivities(launcher,0));}catch(Exception ignored){}
        java.util.Collections.sort(apps,(a,b)->String.valueOf(a.loadLabel(getPackageManager())).compareToIgnoreCase(String.valueOf(b.loadLabel(getPackageManager()))));
        Runnable refresh=()->{
            list.removeAllViews();String q=search.getText().toString().trim().toLowerCase(java.util.Locale.ROOT);int count=0;
            for(android.content.pm.ResolveInfo info:apps){
                String pkg=info.activityInfo==null?"":info.activityInfo.packageName;
                if(pkg.isEmpty()||pkg.equals(getPackageName()))continue;
                String label=String.valueOf(info.loadLabel(getPackageManager()));
                if(!q.isEmpty()&&!label.toLowerCase(java.util.Locale.ROOT).contains(q)&&!pkg.toLowerCase(java.util.Locale.ROOT).contains(q))continue;
                TextView row=text(label+"\n"+pkg+"   ›",14,Color.WHITE,true);row.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);row.setPadding(14,8,14,8);
                row.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                LinearLayout.LayoutParams rp=new LinearLayout.LayoutParams(-1,60);rp.setMargins(0,3,0,3);list.addView(row,rp);count++;
                row.setOnClickListener(v->{try{Intent launch=getPackageManager().getLaunchIntentForPackage(pkg);if(launch==null){Toast.makeText(this,"या अॅपचा Launch पर्याय उपलब्ध नाही.",Toast.LENGTH_SHORT).show();return;}launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);startActivity(launch);LocalEventLog.record(this,"user_launched_app");}catch(Exception e){Toast.makeText(this,"अॅप उघडता आले नाही.",Toast.LENGTH_LONG).show();}});
            }
            if(count==0)list.addView(text("या नावाचे उघडता येणारे अॅप सापडले नाही.",14,Color.LTGRAY,false));
        };
        search.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){refresh.run();}public void afterTextChanged(Editable e){}});
        refresh.run();root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showGovernmentSchemes(){
        base("Government Schemes • सरकारी योजना");
        root.addView(text("योजना किंवा प्रकार शोधा. अर्ज, पात्रता आणि सध्याचे नियम अधिकृत सरकारी पोर्टलवर तपासा. SHIVAM पात्रता किंवा मंजुरीची हमी देत नाही.",13,Color.LTGRAY,false));
        EditText search=editor("उदा. शेती, आरोग्य, घरकुल, शिक्षण",1);
        root.addView(search);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);scroll.addView(list);
        Runnable refresh=()->{
            list.removeAllViews();
            for(GovernmentSchemeCatalog.Scheme scheme:GovernmentSchemeCatalog.search(search.getText().toString())){
                LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);card.setPadding(14,10,14,10);
                card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                TextView title=text(scheme.title,16,Color.WHITE,true);title.setGravity(Gravity.START);
                TextView details=text(scheme.category+"\n"+scheme.summary+"\nफक्त अधिकृत पोर्टल उघडेल",13,Color.LTGRAY,false);details.setGravity(Gravity.START);
                card.addView(title);card.addView(details);
                LinearLayout.LayoutParams cp=new LinearLayout.LayoutParams(-1,-2);cp.setMargins(0,5,0,5);list.addView(card,cp);
                card.setOnClickListener(v->{
                    if(!GovernmentSchemeCatalog.isOfficialHttps(scheme.url)){Toast.makeText(this,"अधिकृत URL पडताळणी अयशस्वी.",Toast.LENGTH_LONG).show();return;}
                    try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(scheme.url)));}
                    catch(Exception e){Toast.makeText(this,"वेब ब्राउझर उपलब्ध नाही.",Toast.LENGTH_LONG).show();}
                });
            }
            if(list.getChildCount()==0)list.addView(text("या शोधासाठी योजना सापडली नाही.",14,Color.LTGRAY,false));
        };
        search.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){refresh.run();}public void afterTextChanged(Editable e){}});
        refresh.run();root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("सर्व योजना शोधा • myScheme",()->{
            GovernmentSchemeCatalog.Scheme s=GovernmentSchemeCatalog.all().get(0);
            if(GovernmentSchemeCatalog.isOfficialHttps(s.url))try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(s.url)));}catch(Exception e){Toast.makeText(this,"ब्राउझर उपलब्ध नाही.",Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showSmartConverter(){
        base("Smart Converter • एकक रूपांतरण");
        root.addView(text("ऑफलाइन रूपांतरण: लांबी, वजन, वेळ आणि तापमान.\nFrom / To मध्ये एकक लिहा: km, m, mi, kg, g, lb, min, h, C, F, K इ.",13,Color.LTGRAY,false));
        EditText amount=editor("मूल्य (उदा. 12.5)",1),from=editor("From (उदा. km)",1),to=editor("To (उदा. mi)",1);
        amount.setInputType(android.text.InputType.TYPE_CLASS_NUMBER|android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL|android.text.InputType.TYPE_NUMBER_FLAG_SIGNED);
        root.addView(amount);root.addView(from);root.addView(to);
        TextView answer=text("रूपांतरित उत्तर येथे",21,Color.rgb(93,220,255),true);
        answer.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(answer,new LinearLayout.LayoutParams(-1,86));
        root.addView(button("रूपांतर करा",()->{
            try{double v=Double.parseDouble(amount.getText().toString().trim());
                double result=com.shivam.assistant.data.SmartConverter.convert(v,from.getText().toString(),to.getText().toString());
                answer.setText(java.text.NumberFormat.getNumberInstance(java.util.Locale.getDefault()).format(result));
            }catch(Exception ex){answer.setText("रूपांतर झाले नाही");Toast.makeText(this,"मूल्य किंवा एकक तपासा.",Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showCommunicationTools(){
        base("Communication Tools • संपर्क साधने");
        root.addView(text("फोन, SMS किंवा शेअर करण्यासाठी संदेश तयार करा. प्रत्येक कृती तुमच्या टॅपने उघडते; SHIVAM स्वतःहून कॉल किंवा संदेश पाठवत नाही.",12,Color.LTGRAY,false));
        EditText phone=editor("फोन क्रमांक (+91...)",1),message=editor("संदेश लिहा",4);root.addView(phone);root.addView(message);
        root.addView(button("Dialer उघडा",()->{
            try{String number=CommunicationActions.validatePhone(phone.getText().toString());startActivity(new Intent(Intent.ACTION_DIAL,Uri.parse("tel:"+Uri.encode(number))));}
            catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("SMS तयार करा",()->{
            try{String number=CommunicationActions.validatePhone(phone.getText().toString()),body=CommunicationActions.validateMessage(message.getText().toString());Intent sms=new Intent(Intent.ACTION_SENDTO,Uri.parse("smsto:"+Uri.encode(number)));sms.putExtra("sms_body",body);startActivity(sms);}
            catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("WhatsApp / इतर अॅपवर शेअर करा",()->{
            try{String body=CommunicationActions.validateMessage(message.getText().toString());Intent share=new Intent(Intent.ACTION_SEND);share.setType("text/plain");share.putExtra(Intent.EXTRA_TEXT,body);startActivity(Intent.createChooser(share,"संदेश शेअर करा"));}
            catch(Exception e){Toast.makeText(this,e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showCloudStatus(){
        base("Cloud Status • क्लाउड स्थिती");
        boolean internet=hasValidatedInternet();
        root.addView(text("इंटरनेट: "+OfflineStatus.networkLabel(internet),15,internet?Color.rgb(93,220,255):Color.rgb(255,190,100),true));
        root.addView(text("Gemini API Key: "+(credentialConfigured("gemini_api_key")?"सुरक्षितरीत्या जतन आहे":"जतन केलेली नाही"),13,Color.WHITE,false));
        root.addView(text("Tavily API Key: "+(credentialConfigured("tavily_api_key")?"सुरक्षितरीत्या जतन आहे":"जतन केलेली नाही"),13,Color.WHITE,false));
        root.addView(text("ElevenLabs API Key: "+(credentialConfigured("elevenlabs_api_key")?"सुरक्षितरीत्या जतन आहे":"जतन केलेली नाही"),13,Color.WHITE,false));
        root.addView(text("RailRadar API Key: "+(credentialConfigured("railradar_api_key")?"सुरक्षितरीत्या जतन आहे":"जतन केलेली नाही"),13,Color.WHITE,false));
        root.addView(text("Gemini मॉडेल: "+GeminiClient.MODEL_ID,12,Color.LTGRAY,false));
        TextView result=text("Gemini API प्रत्यक्ष तपासण्यासाठी खालील बटण दाबा. यामुळे एक लहान API विनंती होईल.",13,Color.WHITE,false);result.setGravity(Gravity.START);result.setPadding(12,12,12,12);result.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(result,new LinearLayout.LayoutParams(-1,0,1));
        Button[] testButton=new Button[1];testButton[0]=button("Gemini जोडणी तपासा",()->{
            String key;try{key=credentials.get("gemini_api_key");}catch(Exception e){key="";}
            if(key==null||key.trim().isEmpty()){result.setText("Gemini API Key सुरक्षित सेटिंग्जमध्ये आधी जतन करा.");return;}
            if(!hasValidatedInternet()){result.setText("इंटरनेट उपलब्ध नाही. जोडणी तपासता येणार नाही.");return;}
            testButton[0].setEnabled(false);result.setText("Gemini API ला चाचणी विनंती पाठवत आहे…");
            GeminiClient.send(key,"फक्त OK असे उत्तर द्या.",(answer,error)->{
                if(error!=null)result.setText("Gemini जोडणी अयशस्वी: "+error);
                else result.setText("Gemini API जोडणी यशस्वी. उत्तर: "+clip(answer,120));
                testButton[0].setEnabled(true);
            });
        });
        root.addView(testButton[0]);root.addView(button("Deep Research उघडा",()->showDeepResearch()));root.addView(button("RailRadar ट्रेन माहिती",()->showTrainLiveData()));root.addView(button("Swapnil J आवाज",()->showSwapnilVoice()));root.addView(button("सेटिंग्ज उघडा",()->showSettings()));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showMemoryConflicts(){
        base("Memory Conflict Scan • स्मृती विसंगती");
        root.addView(text("समान शीर्षक असलेल्या Notes, Digital Twin आणि संमतीने शिकलेल्या नोंदींमध्ये मजकूर वेगळा असल्यास संभाव्य विसंगती दाखवते. ही फक्त तपासणीची सूचना आहे; अर्थाच्या पातळीवरील विरोधाभास निश्चित करत नाही आणि कोणतीही नोंद बदलत नाही.",12,Color.LTGRAY,false));
        try{
            ArrayList<MemoryConflictScanner.Record> records=new ArrayList<>();
            for(NotesStore.Note n:notes.search("",500))records.add(new MemoryConflictScanner.Record("नोंदी",n.title,n.content));
            for(DigitalTwinStore.Entry e:digitalTwin.list(500))records.add(new MemoryConflictScanner.Record("Digital Twin",e.title,e.details));
            if(selfLearning.isEnabled())for(SelfLearningStore.Entry e:selfLearning.list(200))records.add(new MemoryConflictScanner.Record("Self Learning",e.title,e.value));
            List<MemoryConflictScanner.Conflict> conflicts=MemoryConflictScanner.scan(records,50);
            root.addView(text("तपासलेल्या नोंदी: "+records.size()+" • संभाव्य विसंगती: "+conflicts.size(),15,Color.rgb(93,220,255),true));
            ScrollView scrollView=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
            for(MemoryConflictScanner.Conflict conflict:conflicts){
                LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                card.addView(text("समान शीर्षक: "+conflict.first.title,14,Color.WHITE,true));
                card.addView(text(conflict.first.source+": "+clip(conflict.first.content,220),12,Color.LTGRAY,false));
                card.addView(text(conflict.second.source+": "+clip(conflict.second.content,220),12,Color.LTGRAY,false));
                list.addView(card);
            }
            if(conflicts.isEmpty())list.addView(text("या मर्यादित तपासणीत संभाव्य विसंगती सापडली नाही.",13,Color.LTGRAY,false));
            scrollView.addView(list);root.addView(scrollView,new LinearLayout.LayoutParams(-1,0,1));
        }catch(Exception e){root.addView(text("तपासणी करता आली नाही: "+e.getMessage(),13,Color.rgb(255,190,100),false));}
        root.addView(button("पुन्हा तपासा",()->showMemoryConflicts()));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private String clip(String value,int max){if(value==null)return "";String clean=value.replace("\\n"," ").trim();return clean.length()>max?clean.substring(0,max)+"…":clean;}

    private void showCostComparison(){
        base("Cost Comparison • खर्च तुलना");
        root.addView(text("Finance मध्ये स्वतः नोंदवलेल्या खर्चाची विभागनिहाय तुलना. ही मोजणी फक्त जतन केलेल्या खर्चावर आधारित आहे; बँक खात्यांमधून माहिती घेतली जात नाही.",12,Color.LTGRAY,false));
        try{
            List<CostComparison.CategoryTotal> rows=CostComparison.summarize(finance.list("all",2000));
            double total=0;for(CostComparison.CategoryTotal row:rows)total+=row.amount;
            root.addView(text("एकूण नोंदवलेला खर्च: ₹"+String.format(Locale.ROOT,"%.2f",total),16,Color.rgb(93,220,255),true));
            ScrollView scrollView=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
            int rank=1;for(CostComparison.CategoryTotal row:rows){
                LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
                card.addView(text(rank+". "+row.category,14,Color.WHITE,true));
                card.addView(text("₹"+String.format(Locale.ROOT,"%.2f",row.amount)+" • "+row.entries+" नोंदी",13,Color.LTGRAY,false));
                list.addView(card);rank++;if(rank>20)break;
            }
            if(rows.isEmpty())list.addView(text("तुलना करण्यासाठी Finance मध्ये खर्च नोंदवा.",13,Color.LTGRAY,false));
            scrollView.addView(list);root.addView(scrollView,new LinearLayout.LayoutParams(-1,0,1));
        }catch(Exception e){root.addView(text("खर्च तुलना करता आली नाही: "+e.getMessage(),13,Color.rgb(255,190,100),false));}
        root.addView(button("पुन्हा मोजा",()->showCostComparison()));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showTrainLiveData(){
        base("Train Live Data • रेल्वे");
        root.addView(text("RailRadar द्वारे ट्रेनची स्थिती, वेळापत्रक आणि स्थानकावरील आगमन/निर्गमन तपासा. API key सुरक्षितपणे या फोनमध्ये encrypted स्वरूपात साठवली जाईल; ती GitHub मध्ये ठेवली जाणार नाही.",12,Color.LTGRAY,false));
        EditText key=editor("RailRadar API Key (rg_...)",1);
        try{String saved=credentials.get("railradar_api_key");if(saved!=null&&!saved.isEmpty())key.setText(saved);}catch(Exception ignored){}
        root.addView(key);
        root.addView(button("API Key सुरक्षित जतन करा",()->{
            String value=key.getText().toString().trim();
            if(value.isEmpty()){Toast.makeText(this,"API Key द्या.",Toast.LENGTH_SHORT).show();return;}
            try{credentials.put("railradar_api_key",value);Toast.makeText(this,"RailRadar API Key encrypted स्वरूपात जतन झाली.",Toast.LENGTH_LONG).show();}
            catch(Exception e){Toast.makeText(this,"Key जतन झाली नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        EditText train=editor("ट्रेन क्रमांक (उदा. 12109)",1);root.addView(train);
        EditText station=editor("स्थानक कोड (उदा. PUNE)",1);root.addView(station);
        EditText from=editor("सुरुवातीचे स्थानक कोड",1);root.addView(from);
        EditText to=editor("गंतव्य स्थानक कोड",1);root.addView(to);
        TextView output=text("माहिती पाहण्यासाठी वरीलपैकी योग्य चौकशी निवडा.",13,Color.WHITE,false);
        output.setGravity(Gravity.START);output.setPadding(14,14,14,14);
        output.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        ScrollView resultScroll=new ScrollView(this);resultScroll.addView(output);
        root.addView(resultScroll,new LinearLayout.LayoutParams(-1,0,1));
        Runnable live=()->runRailQuery(output,"live",train.getText().toString().trim(),null,null);
        Runnable schedule=()->runRailQuery(output,"schedule",train.getText().toString().trim(),null,null);
        Runnable board=()->runRailQuery(output,"station",station.getText().toString().trim(),null,null);
        Runnable between=()->runRailQuery(output,"between",null,from.getText().toString().trim(),to.getText().toString().trim());
        root.addView(button("ट्रेनची चालू स्थिती",live));
        root.addView(button("ट्रेनचे वेळापत्रक",schedule));
        root.addView(button("स्थानकावरील Live Board",board));
        root.addView(button("दोन स्थानकांदरम्यान ट्रेन",between));
        root.addView(button("अधिकृत NTES उघडा",()->openOfficialRailway("https://enquiry.indianrail.gov.in/ntes/")));
        root.addView(button("अधिकृत NTES Android App",()->openOfficialRailway("https://play.google.com/store/apps/details?id=cris.icms.ntes")));
        root.addView(button("रेल्वे चौकशी 139 ला कॉल",()->{try{startActivity(new Intent(Intent.ACTION_DIAL,Uri.parse("tel:139")));}catch(Exception e){Toast.makeText(this,"Dialer उघडता आला नाही.",Toast.LENGTH_SHORT).show();}}));
        root.addView(text("RailRadar हे स्वतंत्र तृतीय-पक्ष API आहे; ते भारतीय रेल्वे/CRIS चे अधिकृत अॅप नाही. महत्त्वाची माहिती NTES वर पडताळा. API key थेट फोनवर वापरल्यास ती पूर्णपणे server-side गुप्त राहत नाही.",11,Color.rgb(255,190,100),false));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void runRailQuery(TextView output,String kind,String trainNumber,String fromCode,String toCode){
        String key;
        try{key=credentials.get("railradar_api_key");}catch(Exception e){key="";}
        if(key==null||key.trim().isEmpty()){output.setText("आधी RailRadar API Key जतन करा.");return;}
        final String apiKey=key;
        output.setText("रेल्वे माहिती मिळवत आहे…");
        new Thread(()->{
            try{
                org.json.JSONObject data=com.shivam.assistant.net.RailRadarClient.fetch(apiKey,kind,trainNumber,fromCode,toCode);
                String rendered=com.shivam.assistant.net.RailRadarClient.toMarathiSummary(kind,data);
                runOnUiThread(()->output.setText(rendered));
            }catch(Exception e){runOnUiThread(()->output.setText("माहिती मिळाली नाही: "+e.getMessage()+"\\nAPI Key, इंटरनेट आणि RailRadar quota तपासा."));}
        },"SHIVAM-RailRadar").start();
    }
    private void openOfficialRailway(String url){
        try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}
        catch(Exception e){Toast.makeText(this,"अधिकृत रेल्वे सेवा उघडता आली नाही.",Toast.LENGTH_LONG).show();}
    }

    private void showWeather(){
        base("Weather • थेट हवामान");
        root.addView(text("Badnera हे पूर्वनियोजित शहर आहे. Shrirampur निवडल्यास त्या शहराचे ताजे हवामान मिळेल. स्थान परवानगी लागत नाही; Open-Meteo सेवा आणि इंटरनेट आवश्यक आहे.",12,Color.LTGRAY,false));
        Spinner city=new Spinner(this);String[] cities={"Badnera, Maharashtra","Shrirampur, Maharashtra"};city.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,cities));root.addView(city);
        TextView output=text("हवामान मिळवण्यासाठी ‘आता तपासा’ दाबा.",15,Color.WHITE,true);output.setGravity(Gravity.START);output.setPadding(14,14,14,14);output.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(output,new LinearLayout.LayoutParams(-1,0,1));
        Button[] refreshRef=new Button[1];refreshRef[0]=button("आता तपासा",()->{
            String selected=(String)city.getSelectedItem();refreshRef[0].setEnabled(false);output.setText("हवामान माहिती मिळवत आहे…");
            new Thread(()->{
                try{
                    WeatherClient.Weather w=WeatherClient.fetch(selected);
                    runOnUiThread(()->{output.setText("ठिकाण: "+w.place+"\nस्थिती: "+w.description+"\nतापमान: "+w.temperature+"\nजाणवणारे तापमान: "+w.feelsLike+"\nआर्द्रता: "+w.humidity+"\nपर्जन्य: "+w.precipitation+"\nवाऱ्याचा वेग: "+w.wind+"\n\nमाहितीची वेळ: "+w.time+"\nस्रोत: Open-Meteo");refreshRef[0].setEnabled(true);});
                }catch(Exception e){runOnUiThread(()->{output.setText("हवामान मिळाले नाही: "+e.getMessage());refreshRef[0].setEnabled(true);});}
            },"SHIVAM-Weather").start();
        });
        root.addView(refreshRef[0]);root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showMemoryDashboard(){
        base("Memory Dashboard • स्मृती आढावा");
        root.addView(text("SHIVAM मध्ये सध्या स्थानिकरित्या किती नोंदी साठवल्या आहेत याचा एकत्रित आढावा. येथे नोंदींचा मजकूर किंवा वैयक्तिक तपशील दाखवले जात नाहीत.",12,Color.LTGRAY,false));
        try{
            int noteCount=notes.search("",500).size();
            int taskCount=tasks.list(true,500).size();
            int reminderCount=reminders.pendingAll(500).size();
            int twinCount=digitalTwin.list(500).size();
            int learningCount=selfLearning.isEnabled()?selfLearning.list(200).size():0;
            List<AgentStore.Agent> agentList=agents.list();int messageCount=0;
            for(AgentStore.Agent agent:agentList)messageCount+=agents.messages(agent.id,200).size();
            int graphCount=knowledgeGraph.search("",500).size();
            int workflowCount=workflows.list(300).size();
            int approvalCount=approvals.list(ApprovalStore.PENDING,500).size();
            MemoryDashboardSummary summary=new MemoryDashboardSummary(noteCount,taskCount,reminderCount,twinCount,learningCount,agentList.size(),messageCount,graphCount,workflowCount,approvalCount);
            TextView details=text(summary.asMarathi(),15,Color.WHITE,true);details.setGravity(Gravity.START);details.setPadding(16,14,16,14);details.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(details,new LinearLayout.LayoutParams(-1,0,1));
            root.addView(text("एकूण मोजणी ही प्रत्येक विभागातील कमाल वाचन मर्यादेपर्यंत आहे. पूर्ण डेटाबेस आकार किंवा जुना chat history यात समाविष्ट नाही. डेटा स्थानिक राहतो.",12,Color.LTGRAY,false));
        }catch(Exception e){root.addView(text("स्मृती मोजणी करता आली नाही: "+e.getMessage(),13,Color.rgb(255,190,100),false));}
        root.addView(button("पुन्हा मोजा",()->showMemoryDashboard()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showDocumentStudio(){
        base("Document Studio • दस्तऐवज");
        root.addView(text("स्थानिक मजकूर दस्तऐवज तयार करा, TXT/CSV फाइल आयात करा आणि PDF/TXT/CSV स्वरूपात नवीन फाइल जतन करा. मूळ आयात केलेली फाइल बदलली जात नाही.",12,Color.LTGRAY,false));
        documentTitleField=editor("दस्तऐवजाचे शीर्षक",1);documentTitleField.setText("SHIVAM Document");
        documentBodyField=editor("दस्तऐवजाचा मजकूर लिहा…",8);
        TextView count=text("शब्द: 0 • अक्षरे: 0",12,Color.rgb(93,220,255),true);
        documentBodyField.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){}public void onTextChanged(CharSequence s,int st,int before,int n){count.setText("शब्द: "+DocumentComposer.wordCount(s.toString())+" • अक्षरे: "+s.length());}public void afterTextChanged(Editable e){}});
        root.addView(documentTitleField);root.addView(documentBodyField,new LinearLayout.LayoutParams(-1,0,1));root.addView(count);
        Spinner format=new Spinner(this);String[] labels={"PDF","TXT","CSV"};String[] values={"pdf","txt","csv"};format.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));root.addView(format);
        root.addView(button("TXT / CSV फाइल आयात करा",()->{Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT);pick.setType("*/*");pick.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"text/plain","text/csv","application/csv"});pick.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(pick,REQUEST_IMPORT_DOCUMENT);}));
        root.addView(button("दस्तऐवज फाइल जतन करा",()->{
            try{
                String title=documentTitleField.getText().toString(),body=documentBodyField.getText().toString();DocumentComposer.validate(title,body);
                pendingDocumentTitle=title;pendingDocumentBody=body;pendingDocumentFormat=values[format.getSelectedItemPosition()];
                String mime="pdf".equals(pendingDocumentFormat)?"application/pdf":"csv".equals(pendingDocumentFormat)?"text/csv":"text/plain";
                String ext=pendingDocumentFormat;Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT);save.addCategory(Intent.CATEGORY_OPENABLE);save.setType(mime);save.putExtra(Intent.EXTRA_TITLE,DocumentComposer.safeFilename(title)+"."+ext);startActivityForResult(save,REQUEST_EXPORT_DOCUMENT);
            }catch(Exception e){Toast.makeText(this,"दस्तऐवज तयार झाला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private String readImportedText(Uri uri)throws Exception{
        StringBuilder out=new StringBuilder();
        try(InputStream in=getContentResolver().openInputStream(uri)){
            if(in==null)throw new IllegalArgumentException("फाइल वाचता आली नाही.");
            byte[] buffer=new byte[4096];int n,total=0;
            while((n=in.read(buffer))!=-1){total+=n;if(total>100000)throw new IllegalArgumentException("फाइल १०० KB पेक्षा मोठी आहे.");out.append(new String(buffer,0,n,java.nio.charset.StandardCharsets.UTF_8));}
        }
        if(out.toString().trim().isEmpty())throw new IllegalArgumentException("फाइल रिकामी आहे.");
        return out.toString();
    }
    private void writePdfDocument(String title,String body,OutputStream out)throws Exception{
        PdfDocument pdf=new PdfDocument();int width=595,height=842,margin=42,lineHeight=19,pageNo=1;Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);paint.setTextSize(12);paint.setColor(Color.BLACK);
        PdfDocument.Page page=pdf.startPage(new PdfDocument.PageInfo.Builder(width,height,pageNo).create());Canvas canvas=page.getCanvas();int y=margin+12;
        paint.setTextSize(19);paint.setTypeface(Typeface.create(Typeface.DEFAULT,Typeface.BOLD));canvas.drawText(title,margin,y,paint);y+=34;
        paint.setTextSize(12);paint.setTypeface(Typeface.create(Typeface.DEFAULT,Typeface.NORMAL));
        for(String paragraph:body.split("\\r?\\n",-1)){
            StringBuilder line=new StringBuilder();
            for(String word:paragraph.split("\\s+")){
                String candidate=line.length()==0?word:line+" "+word;
                if(paint.measureText(candidate)>width-2*margin&&line.length()>0){
                    if(y>height-margin){pdf.finishPage(page);page=pdf.startPage(new PdfDocument.PageInfo.Builder(width,height,++pageNo).create());canvas=page.getCanvas();y=margin;}
                    canvas.drawText(line.toString(),margin,y,paint);y+=lineHeight;line.setLength(0);line.append(word);
                }else{if(line.length()>0)line.append(' ');line.append(word);}
            }
            if(line.length()>0){if(y>height-margin){pdf.finishPage(page);page=pdf.startPage(new PdfDocument.PageInfo.Builder(width,height,++pageNo).create());canvas=page.getCanvas();y=margin;}canvas.drawText(line.toString(),margin,y,paint);y+=lineHeight;}
            y+=6;
        }
        pdf.finishPage(page);pdf.writeTo(out);pdf.close();
    }

    private boolean hasValidatedInternet(){
        try{
            ConnectivityManager manager=(ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
            if(manager==null)return false;Network network=manager.getActiveNetwork();if(network==null)return false;
            NetworkCapabilities capabilities=manager.getNetworkCapabilities(network);
            return capabilities!=null&&capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)&&capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED);
        }catch(Exception ignored){return false;}
    }
    private void showOfflineStatus(){
        base("Offline Status • ऑफलाइन स्थिती");
        boolean online=hasValidatedInternet();
        root.addView(text(OfflineStatus.networkLabel(online),18,online?Color.rgb(93,220,255):Color.rgb(255,190,100),true));
        root.addView(text(OfflineStatus.aiLabel(online),13,Color.WHITE,false));
        root.addView(text("इंटरनेट नसतानाही उपलब्ध स्थानिक सुविधा",14,Color.rgb(93,220,255),true));
        TextView local=text(OfflineStatus.localFeatures(),14,Color.WHITE,false);local.setGravity(Gravity.START);local.setPadding(14,12,14,12);local.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));root.addView(local,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(text("हा तपास Android च्या validated network स्थितीवर आधारित आहे; प्रत्यक्ष API सर्व्हरची उपलब्धता स्वतंत्र असते. कोणताही डेटा आपोआप sync होत नाही.",12,Color.LTGRAY,false));
        root.addView(button("पुन्हा तपासा",()->showOfflineStatus()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showPhotoEditor(){
        base("Photo Editor • फोटो संपादन");
        root.addView(text("मूळ फोटोतील चेहरा आणि ओळख पुन्हा तयार किंवा बदलली जात नाही. येथे फक्त संपूर्ण फोटोवर brightness, contrast, saturation, rotation, flip आणि तुमचा मजकूर लागू होतो. AI face retouch किंवा face regeneration नाही.",12,Color.LTGRAY,false));
        root.addView(button("फोटो निवडा",()->{Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT);pick.setType("image/*");pick.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(pick,REQUEST_PICK_PHOTO);}));
        if(photoOriginal==null){root.addView(text("संपादन सुरू करण्यासाठी फोनमधून फोटो निवडा. मूळ फाइल बदलली जाणार नाही.",14,Color.WHITE,false));root.addView(button("मुख्य स्क्रीन",()->buildHome()));return;}
        photoPreview=new ImageView(this);photoPreview.setAdjustViewBounds(true);photoPreview.setScaleType(ImageView.ScaleType.FIT_CENTER);photoPreview.setImageBitmap(photoRendered==null?photoOriginal:photoRendered);
        LinearLayout.LayoutParams imageLp=new LinearLayout.LayoutParams(-1,0,1);imageLp.setMargins(0,8,0,8);root.addView(photoPreview,imageLp);
        addPhotoSlider("Brightness",photoBrightness,value->{photoBrightness=value;renderPhoto();});
        addPhotoSlider("Contrast",photoContrast,value->{photoContrast=value;renderPhoto();});
        addPhotoSlider("Saturation",photoSaturation,value->{photoSaturation=value;renderPhoto();});
        EditText overlay=editor("फोटोवर लिहायचा मजकूर (ऐच्छिक)",1);overlay.setText(photoOverlayText);root.addView(overlay);
        overlay.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){}public void onTextChanged(CharSequence s,int st,int before,int count){photoOverlayText=s.toString();renderPhoto();}public void afterTextChanged(Editable e){}});
        LinearLayout actions=new LinearLayout(this);actions.setOrientation(LinearLayout.HORIZONTAL);
        actions.addView(button("↻ फिरवा",()->{photoRotation=(photoRotation+90)%360;renderPhoto();}),new LinearLayout.LayoutParams(0,48,1));
        actions.addView(button("Flip",()->{photoFlip=!photoFlip;renderPhoto();}),new LinearLayout.LayoutParams(0,48,1));
        actions.addView(button("Reset",()->{photoBrightness=100;photoContrast=100;photoSaturation=100;photoRotation=0;photoFlip=false;photoOverlayText="";showPhotoEditor();}),new LinearLayout.LayoutParams(0,48,1));
        root.addView(actions);
        root.addView(button("संपादित फोटो जतन करा",()->{
            try{renderPhoto();Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT);save.addCategory(Intent.CATEGORY_OPENABLE);save.setType("image/jpeg");save.putExtra(Intent.EXTRA_TITLE,"SHIVAM_edited_photo.jpg");startActivityForResult(save,REQUEST_SAVE_PHOTO);}
            catch(Exception e){Toast.makeText(this,"फोटो जतन करता आला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private interface PhotoValueChanged{void changed(int value);}
    private void addPhotoSlider(String name,int current,PhotoValueChanged changed){
        TextView label=text(name+" • "+current+"%",12,Color.LTGRAY,false);root.addView(label);
        SeekBar bar=new SeekBar(this);bar.setMax(150);bar.setProgress(Math.max(0,Math.min(150,current)));root.addView(bar);
        bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar seek,int value,boolean fromUser){label.setText(name+" • "+value+"%");if(fromUser)changed.changed(value);}
            public void onStartTrackingTouch(SeekBar seek){}
            public void onStopTrackingTouch(SeekBar seek){}
        });
    }
    private void renderPhoto(){
        if(photoOriginal==null)return;
        try{
            ColorMatrix saturation=new ColorMatrix();saturation.setSaturation(photoSaturation/100f);
            float contrast=photoContrast/100f,offset=128f*(1f-contrast)+(photoBrightness-100)*2.55f;
            ColorMatrix tone=new ColorMatrix(new float[]{contrast,0,0,0,offset,0,contrast,0,0,offset,0,0,contrast,0,offset,0,0,0,1,0});
            saturation.postConcat(tone);
            Bitmap filtered=Bitmap.createBitmap(photoOriginal.getWidth(),photoOriginal.getHeight(),Bitmap.Config.ARGB_8888);
            Canvas canvas=new Canvas(filtered);Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);paint.setColorFilter(new ColorMatrixColorFilter(saturation));canvas.drawBitmap(photoOriginal,0,0,paint);
            Matrix matrix=new Matrix();if(photoRotation!=0)matrix.postRotate(photoRotation);if(photoFlip)matrix.postScale(-1,1);
            Bitmap transformed=(photoRotation!=0||photoFlip)?Bitmap.createBitmap(filtered,0,0,filtered.getWidth(),filtered.getHeight(),matrix,true):filtered;
            if(transformed!=filtered)filtered.recycle();
            if(!photoOverlayText.trim().isEmpty()){
                Canvas textCanvas=new Canvas(transformed);Paint textPaint=new Paint(Paint.ANTI_ALIAS_FLAG);textPaint.setColor(Color.WHITE);textPaint.setTextSize(Math.max(24,transformed.getWidth()/22f));textPaint.setShadowLayer(4,2,2,Color.BLACK);
                textCanvas.drawText(photoOverlayText.trim(),24,transformed.getHeight()-32,textPaint);
            }
            if(photoRendered!=null&&photoRendered!=photoOriginal&&!photoRendered.isRecycled())photoRendered.recycle();
            photoRendered=transformed;if(photoPreview!=null)photoPreview.setImageBitmap(photoRendered);
        }catch(Exception e){Toast.makeText(this,"पूर्वदृश्य तयार करता आले नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
    }
    private Bitmap readPhoto(Uri uri)throws Exception{
        BitmapFactory.Options bounds=new BitmapFactory.Options();bounds.inJustDecodeBounds=true;
        try(InputStream in=getContentResolver().openInputStream(uri)){BitmapFactory.decodeStream(in,null,bounds);}
        int sample=1;while(bounds.outWidth/sample>2048||bounds.outHeight/sample>2048)sample*=2;
        BitmapFactory.Options options=new BitmapFactory.Options();options.inSampleSize=sample;
        try(InputStream in=getContentResolver().openInputStream(uri)){return BitmapFactory.decodeStream(in,null,options);}
    }

    private void showSmartCalculator(){
        base("Smart Calculator • सुरक्षित गणित");
        root.addView(text("ऑफलाइन गणित • + − × ÷ • दशांश • कंस\nकोड किंवा अज्ञात आदेश चालवले जात नाहीत.",13,Color.LTGRAY,false));
        EditText expression=editor("उदा. (25 + 5) * 2 / 3",2);
        expression.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        root.addView(expression);
        TextView answer=text("उत्तर येथे दिसेल",22,Color.rgb(93,220,255),true);
        answer.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        root.addView(answer,new LinearLayout.LayoutParams(-1,90));
        root.addView(button("गणना करा",()->{
            try{double value=com.shivam.assistant.data.SmartCalculator.evaluate(expression.getText().toString());
                answer.setText(java.text.NumberFormat.getNumberInstance(java.util.Locale.getDefault()).format(value));
            }catch(IllegalArgumentException ex){answer.setText("गणना झाली नाही");Toast.makeText(this,ex.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(button("पुसा",()->{expression.setText("");answer.setText("उत्तर येथे दिसेल");}));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showLocalLogs(){
        base("Logs • SHIVAM अॅप घटना");
        root.addView(text("या फोनवरच जतन केलेल्या मर्यादित अॅप घटना. संदेश, API keys, फाइल नावे किंवा वैयक्तिक नोंदी लॉगमध्ये साठवू नयेत.",13,Color.LTGRAY,false));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);scroll.addView(list);
        Runnable refresh=()->{
            list.removeAllViews();
            java.util.ArrayList<LocalEventLog.Entry> entries=LocalEventLog.recent(this);
            if(entries.isEmpty())list.addView(text("अद्याप अॅप घटना नोंदलेली नाही.",14,Color.LTGRAY,false));
            for(LocalEventLog.Entry entry:entries){
                TextView row=text(LocalEventLog.format(entry),13,Color.WHITE,false);row.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);row.setPadding(12,8,12,8);
                row.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));list.addView(row,new LinearLayout.LayoutParams(-1,-2));
            }
        };
        refresh.run();root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("घटना नोंदी पुसा",()->new AlertDialog.Builder(this).setMessage("SHIVAM च्या स्थानिक घटना नोंदी पुसायच्या?").setNegativeButton("नको",null).setPositiveButton("पुसा",(d,w)->{LocalEventLog.clear(this);refresh.run();}).show()));
        root.addView(button("Self Health तपासा",()->showDiagnostics()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private boolean credentialConfigured(String key){
        try{String value=credentials.get(key);return value!=null&&!value.trim().isEmpty();}
        catch(Exception ignored){return false;}
    }
    private void showDeviceTelemetry(){
        base("Live Device Telemetry • उपकरण स्थिती");
        root.addView(text("फोनवरील माहिती स्थानिकरीत्या वाचली जाते. कोणताही डेटा बाहेर पाठवला जात नाही.",12,Color.LTGRAY,false));
        TextView report=text("",14,Color.WHITE,false);
        report.setGravity(Gravity.START);
        report.setPadding(14,14,14,14);
        report.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        root.addView(report,new LinearLayout.LayoutParams(-1,0,1));
        Runnable refresh=()->{
            StringBuilder out=new StringBuilder();
            out.append("वेळ: ").append(new SimpleDateFormat("dd-MM-yyyy HH:mm:ss",Locale.getDefault()).format(new Date())).append("\n\n");
            out.append("डिव्हाइस: ").append(android.os.Build.MANUFACTURER).append(" ").append(android.os.Build.MODEL).append("\n");
            out.append("Android: ").append(android.os.Build.VERSION.RELEASE).append("\n\n");
            android.content.Intent battery=registerReceiver(null,new android.content.IntentFilter(android.content.Intent.ACTION_BATTERY_CHANGED));
            if(battery!=null){
                int level=battery.getIntExtra(android.os.BatteryManager.EXTRA_LEVEL,-1);
                int scale=battery.getIntExtra(android.os.BatteryManager.EXTRA_SCALE,100);
                int status=battery.getIntExtra(android.os.BatteryManager.EXTRA_STATUS,-1);
                int temp=battery.getIntExtra(android.os.BatteryManager.EXTRA_TEMPERATURE,-1);
                out.append("बॅटरी: ").append(level>=0&&scale>0?(level*100/scale)+"%":"माहिती नाही").append("\n");
                out.append("चार्जिंग: ").append(status==android.os.BatteryManager.BATTERY_STATUS_CHARGING?"होय":status==android.os.BatteryManager.BATTERY_STATUS_FULL?"पूर्ण":"नाही").append("\n");
                out.append("बॅटरी तापमान: ").append(temp>=0?String.format(Locale.ROOT,"%.1f °C",temp/10f):"माहिती नाही").append("\n\n");
            }else out.append("बॅटरी: माहिती उपलब्ध नाही\n\n");
            android.app.ActivityManager am=(android.app.ActivityManager)getSystemService(ACTIVITY_SERVICE);
            if(am!=null){
                android.app.ActivityManager.MemoryInfo mem=new android.app.ActivityManager.MemoryInfo();
                am.getMemoryInfo(mem);
                out.append("RAM उपलब्ध: ").append(android.text.format.Formatter.formatFileSize(this,mem.availMem)).append("\n");
                out.append("RAM एकूण: ").append(android.text.format.Formatter.formatFileSize(this,mem.totalMem)).append("\n");
                out.append("RAM कमी स्थिती: ").append(mem.lowMemory?"होय":"नाही").append("\n");
            }
            try{
                android.os.StatFs fs=new android.os.StatFs(android.os.Environment.getDataDirectory().getPath());
                out.append("स्टोरेज उपलब्ध: ").append(android.text.format.Formatter.formatFileSize(this,fs.getAvailableBytes())).append("\n");
                out.append("स्टोरेज एकूण: ").append(android.text.format.Formatter.formatFileSize(this,fs.getTotalBytes())).append("\n");
            }catch(Exception e){out.append("स्टोरेज: माहिती उपलब्ध नाही\n");}
            out.append("\nइंटरनेट: ").append(hasValidatedInternet()?"जोडलेले":"उपलब्ध नाही").append("\n");
            android.net.ConnectivityManager cm=(android.net.ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
            android.net.Network active=cm==null?null:cm.getActiveNetwork();
            android.net.NetworkCapabilities caps=cm==null||active==null?null:cm.getNetworkCapabilities(active);
            String network="माहिती उपलब्ध नाही";
            if(caps!=null){
                if(caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI))network="Wi-Fi";
                else if(caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_CELLULAR))network="मोबाइल डेटा";
                else if(caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_ETHERNET))network="Ethernet";
                else network="इतर नेटवर्क";
            }
            out.append("नेटवर्क प्रकार: ").append(network).append("\n");
            android.os.PowerManager pm=(android.os.PowerManager)getSystemService(POWER_SERVICE);
            out.append("स्क्रीन सक्रिय: ").append(pm!=null&&pm.isInteractive()?"होय":"नाही").append("\n");
            android.app.KeyguardManager km=(android.app.KeyguardManager)getSystemService(KEYGUARD_SERVICE);
            out.append("स्क्रीन लॉक: ").append(km!=null&&km.isKeyguardLocked()?"लॉक":"अनलॉक").append("\n");
            android.media.AudioManager audio=(android.media.AudioManager)getSystemService(AUDIO_SERVICE);
            if(audio!=null){
                int ring=audio.getRingerMode();
                out.append("रिंगर: ").append(ring==android.media.AudioManager.RINGER_MODE_SILENT?"Silent":ring==android.media.AudioManager.RINGER_MODE_VIBRATE?"Vibrate":"Normal").append("\n");
                boolean wired=audio.isWiredHeadsetOn();
                boolean bluetooth=audio.isBluetoothA2dpOn();
                out.append("हेडफोन: ").append(wired||bluetooth?"जोडलेले":"जोडलेले नाहीत").append("\n");
            }
            android.app.NotificationManager nm=(android.app.NotificationManager)getSystemService(NOTIFICATION_SERVICE);
            out.append("DND प्रवेश: ").append(nm!=null&&nm.isNotificationPolicyAccessGranted()?"परवानगी आहे":"परवानगी नाही").append("\n");
            out.append("सूचना वाचन: Android Notification Listener परवानगी आवश्यक; सध्या वाचल्या जात नाहीत.\\n");
            report.setText(out.toString());
        };
        refresh.run();
        root.addView(button("माहिती पुन्हा तपासा",refresh));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showDiagnostics(){
        base("Self Health • Logs व Diagnostics");
        root.addView(text("फक्त या फोनवरील सिस्टम माहिती व अॅपची स्थानिक स्थिती. कोणताही लॉग किंवा वैयक्तिक डेटा बाहेर पाठवला जात नाही.",12,Color.LTGRAY,false));
        TextView report=text("",13,Color.WHITE,false);report.setGravity(Gravity.START);report.setPadding(14,14,14,14);report.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        root.addView(report,new LinearLayout.LayoutParams(-1,0,1));
        Runnable refresh=()->{
            StringBuilder out=new StringBuilder();
            out.append("डिव्हाइस\n");
            out.append("मॉडेल: ").append(android.os.Build.MANUFACTURER).append(" ").append(android.os.Build.MODEL).append("\n");
            out.append("Android: ").append(android.os.Build.VERSION.RELEASE).append(" • API ").append(android.os.Build.VERSION.SDK_INT).append("\n");
            try{android.content.pm.PackageInfo p=getPackageManager().getPackageInfo(getPackageName(),0);out.append("SHIVAM आवृत्ती: ").append(p.versionName).append(" (").append(p.versionCode).append(")\n");}catch(Exception ignored){out.append("SHIVAM आवृत्ती: उपलब्ध नाही\n");}
            out.append("\nमेमरी\n");
            android.app.ActivityManager.MemoryInfo mem=new android.app.ActivityManager.MemoryInfo();
            android.app.ActivityManager am=(android.app.ActivityManager)getSystemService(ACTIVITY_SERVICE);
            if(am!=null){am.getMemoryInfo(mem);out.append("उपलब्ध RAM: ").append(android.text.format.Formatter.formatFileSize(this,mem.availMem)).append("\n");out.append("एकूण RAM: ").append(android.text.format.Formatter.formatFileSize(this,mem.totalMem)).append("\n");out.append("RAM कमी: ").append(mem.lowMemory?"होय":"नाही").append("\n");}
            android.os.StatFs fs=new android.os.StatFs(android.os.Environment.getDataDirectory().getPath());
            out.append("उपलब्ध अंतर्गत जागा: ").append(android.text.format.Formatter.formatFileSize(this,fs.getAvailableBytes())).append("\n");
            out.append("\nबॅटरी\n");
            android.content.Intent battery=registerReceiver(null,new android.content.IntentFilter(android.content.Intent.ACTION_BATTERY_CHANGED));
            if(battery!=null){int level=battery.getIntExtra(android.os.BatteryManager.EXTRA_LEVEL,-1),scale=battery.getIntExtra(android.os.BatteryManager.EXTRA_SCALE,100),status=battery.getIntExtra(android.os.BatteryManager.EXTRA_STATUS,-1);out.append("चार्ज: ").append(level>=0&&scale>0?(level*100/scale)+"%":"माहिती नाही").append("\n");out.append("स्थिती: ").append(status==android.os.BatteryManager.BATTERY_STATUS_CHARGING?"चार्ज होत आहे":status==android.os.BatteryManager.BATTERY_STATUS_FULL?"पूर्ण": "बॅटरीवर").append("\n");int temp=battery.getIntExtra(android.os.BatteryManager.EXTRA_TEMPERATURE,-1),voltage=battery.getIntExtra(android.os.BatteryManager.EXTRA_VOLTAGE,-1),plugged=battery.getIntExtra(android.os.BatteryManager.EXTRA_PLUGGED,0);out.append("बॅटरी तापमान: ").append(temp>=0?String.format(Locale.ROOT,"%.1f °C",temp/10f):"माहिती नाही").append("\n");out.append("व्होल्टेज: ").append(voltage>0?(voltage+" mV"):"माहिती नाही").append("\n");out.append("चार्जर: ").append(plugged==0?"जोडलेला नाही":plugged==android.os.BatteryManager.BATTERY_PLUGGED_USB?"USB":plugged==android.os.BatteryManager.BATTERY_PLUGGED_AC?"AC":plugged==android.os.BatteryManager.BATTERY_PLUGGED_WIRELESS?"Wireless":"जोडलेला").append("\n");}
            out.append("\nउपकरण स्थिती\n");
            out.append("वेळ: ").append(new SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.getDefault()).format(new Date())).append("\n");
            try{
                android.net.ConnectivityManager cm=(android.net.ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
                android.net.Network nw=cm==null?null:cm.getActiveNetwork();android.net.NetworkCapabilities caps=cm==null||nw==null?null:cm.getNetworkCapabilities(nw);
                out.append("नेटवर्क: ").append(caps==null?"ऑफलाइन":caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI)?"Wi-Fi":caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_CELLULAR)?"मोबाइल डेटा":caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_ETHERNET)?"Ethernet":"जोडलेले").append("\n");
            }catch(Exception ignored){out.append("नेटवर्क: तपासता आले नाही\n");}
            try{
                android.media.AudioManager audio=(android.media.AudioManager)getSystemService(AUDIO_SERVICE);
                int mode=audio==null?-1:audio.getRingerMode();
                out.append("रिंगर: ").append(mode==android.media.AudioManager.RINGER_MODE_NORMAL?"आवाज":mode==android.media.AudioManager.RINGER_MODE_VIBRATE?"कंपन":mode==android.media.AudioManager.RINGER_MODE_SILENT?"सायलेंट":"माहिती नाही").append("\n");
                boolean headset=false;if(audio!=null)for(android.media.AudioDeviceInfo device:audio.getDevices(android.media.AudioManager.GET_DEVICES_OUTPUTS)){int type=device.getType();if(type==android.media.AudioDeviceInfo.TYPE_WIRED_HEADPHONES||type==android.media.AudioDeviceInfo.TYPE_WIRED_HEADSET||type==android.media.AudioDeviceInfo.TYPE_BLUETOOTH_A2DP||type==android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO||type==android.media.AudioDeviceInfo.TYPE_USB_HEADSET)headset=true;}
                out.append("हेडफोन: ").append(headset?"जोडलेले":"जोडलेले नाहीत").append("\n");
            }catch(Exception ignored){out.append("ऑडिओ स्थिती: तपासता आली नाही\n");}
            try{
                android.os.PowerManager power=(android.os.PowerManager)getSystemService(POWER_SERVICE);
                out.append("स्क्रीन: ").append(power!=null&&power.isInteractive()?"चालू":"बंद/निष्क्रिय").append("\n");
                android.app.KeyguardManager lock=(android.app.KeyguardManager)getSystemService(KEYGUARD_SERVICE);
                out.append("लॉक स्क्रीन: ").append(lock!=null&&lock.isKeyguardLocked()?"लॉक":"अनलॉक").append("\n");
                if(android.os.Build.VERSION.SDK_INT>=29&&power!=null){int thermal=power.getCurrentThermalStatus();String[] levels={"सामान्य","हलका उष्ण","मध्यम उष्ण","गंभीर उष्ण","अतिगंभीर","आपत्कालीन","बंद"};out.append("Thermal: ").append(thermal>=0&&thermal<levels.length?levels[thermal]:"माहिती नाही").append("\n");}
            }catch(Exception ignored){out.append("Power स्थिती: तपासता आली नाही\n");}
            try{
                android.app.NotificationManager nm=(android.app.NotificationManager)getSystemService(NOTIFICATION_SERVICE);
                out.append("DND परवानगी: ").append(nm!=null&&nm.isNotificationPolicyAccessGranted()?"मिळाली":"नाही").append("\n");
                out.append("SHIVAM सक्रिय सूचना: ").append(nm==null?"माहिती नाही":nm.getActiveNotifications().length).append("\n");
            }catch(Exception ignored){out.append("DND: तपासता आले नाही\n");}
            out.append("\nखाजगी API सेटिंग्ज\n");
            out.append("Gemini Key: ").append(credentialConfigured("gemini_api_key")?"जतन आहे":"नाही").append("\n");
            out.append("ElevenLabs Key: ").append(credentialConfigured("elevenlabs_api_key")?"जतन आहे":"नाही").append("\n");
            out.append("Tavily Key: ").append(credentialConfigured("tavily_api_key")?"जतन आहे":"नाही").append("\n");
            out.append("Server URL: ").append(credentialConfigured("server_url")?"जतन आहे":"नाही").append("\n");
            out.append("\nसेवा स्थिती\n");
            out.append("स्थानीय नोंदी/डेटाबेस: ").append(notes!=null&&reminders!=null&&siteVisits!=null?"उघडलेले":"तपासणी आवश्यक").append("\n");
            out.append("Wake Word: मॉडेल उपलब्धतेची स्वतंत्र तपासणी बाकी\n");
            out.append("फोनवरील प्रत्यक्ष सेवा चाचणी: अद्याप केलेली नाही");
            report.setText(out.toString());
        };
        refresh.run();
        root.addView(button("अॅप घटना Logs",()->showLocalLogs()));
        root.addView(button("माहिती पुन्हा तपासा",refresh));
        root.addView(button("Agents व्यवस्थापन",()->showAgents()));
        root.addView(button("सर्व सुविधा",()->showModules()));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void clearSiteVisitReminder(SiteVisitStore.Visit visit){
        if(visit!=null&&visit.reminderId>0){ReminderScheduler.cancel(this,visit.reminderId);reminders.delete(visit.reminderId);siteVisits.setReminderId(visit.id,0);}
    }
    private void showTravelPlanner(){
        base("Smart Travel Planner • प्रवास नियोजन");
        root.addView(text("प्रवासाचे ठिकाण, तारीख, वाहनप्रकार, टिपा आणि सामानाची यादी फोनमध्ये खाजगीपणे जतन करा. Navigation सुरू करणे स्वतंत्रपणे तुमच्या टॅपनेच होईल.",12,Color.LTGRAY,false));
        root.addView(button("रेल्वेची Live माहिती तपासा",()->showTrainLiveData()));
        LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);
        EditText origin=editor("कोठून निघणार?",1),destination=editor("कोठे जाणार?",1),date=editor("तारीख YYYY-MM-DD",1),notesField=editor("प्रवासाच्या टिपा",2),packing=editor("सामानाची यादी — प्रत्येक वस्तू नवीन ओळीत",3);
        Spinner mode=new Spinner(this);String[] labels={"कार","दुचाकी","बस","रेल्वे","विमान","पायी"};String[] values={"car","bike","bus","train","flight","walk"};
        mode.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));
        form.addView(origin);form.addView(destination);form.addView(date);form.addView(mode);form.addView(notesField);form.addView(packing);
        root.addView(form);
        root.addView(button("प्रवास जतन करा",()->{
            try{
                ArrayList<String> checklist=new ArrayList<>();
                for(String item:packing.getText().toString().split("\\r?\\n"))if(!item.trim().isEmpty())checklist.add(item.trim());
                travelPlans.create(origin.getText().toString(),destination.getText().toString(),date.getText().toString().trim(),values[mode.getSelectedItemPosition()],notesField.getText().toString(),checklist);
                Toast.makeText(this,"प्रवास जतन झाला.",Toast.LENGTH_SHORT).show();showTravelPlanner();
            }catch(Exception e){Toast.makeText(this,"प्रवास जतन झाला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(text("जतन केलेले प्रवास",14,Color.rgb(93,220,255),true));
        ScrollView sc=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(TravelPlanStore.Plan plan:travelPlans.list(200)){
            String modeLabel=plan.mode.equals("car")?"कार":plan.mode.equals("bike")?"दुचाकी":plan.mode.equals("bus")?"बस":plan.mode.equals("train")?"रेल्वे":plan.mode.equals("flight")?"विमान":"पायी";
            String detail=plan.origin+" → "+plan.destination+"\n"+plan.date+" • "+modeLabel;
            if(!plan.notes.isEmpty())detail+="\n"+plan.notes;
            if(!plan.checklist.isEmpty())detail+="\nसामान: "+android.text.TextUtils.join(", ",plan.checklist);
            TextView card=text(detail,13,Color.WHITE,false);card.setGravity(Gravity.START);card.setPadding(13,12,13,12);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(card,lp);
            card.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(plan.destination).setItems(new String[]{"Navigation सुरू करा","प्रवास हटवा"},(d,w)->{
                if(w==0){
                    try{
                        String url="https://www.google.com/maps/dir/?api=1&origin="+Uri.encode(plan.origin)+"&destination="+Uri.encode(plan.destination);
                        if(!"flight".equals(plan.mode)){String travelMode="car".equals(plan.mode)?"driving":"bike".equals(plan.mode)?"bicycling":"walk".equals(plan.mode)?"walking":"transit";url+="&travelmode="+travelMode;}
                        startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));
                    }catch(Exception e){Toast.makeText(this,"नकाशा अॅप उघडता आले नाही.",Toast.LENGTH_LONG).show();}
                }else new AlertDialog.Builder(this).setMessage("हा प्रवास हटवायचा?").setNegativeButton("नाही",null).setPositiveButton("हो",(x,y)->{travelPlans.delete(plan.id);showTravelPlanner();}).show();
            }).show());
        }
        if(list.getChildCount()==0)list.addView(text("अजून प्रवास जतन केलेला नाही.",13,Color.LTGRAY,false));
        sc.addView(list);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showWorkflowAutomation(){
        base("Smart Workflow • कामांचे टप्पे");
        root.addView(text("तयार नमुन्यांमधून किंवा स्वतःच्या यादीतून Workflow तयार करा. टप्पे पूर्ण/अपूर्ण करता येतात. हे स्थानिक Checklist आहे; कोणतीही पार्श्वभूमीतील कृती किंवा स्वयंचलित trigger चालत नाही.",12,Color.LTGRAY,false));
        Spinner template=new Spinner(this);String[] labels={"साइट भेट","क्लायंट पाठपुरावा","दैनंदिन दिनक्रम","स्वतःचा Workflow"};template.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));
        EditText customTitle=editor("स्वतःच्या Workflow चे नाव",1),customSteps=editor("प्रत्येक टप्पा नवीन ओळीत",4);
        root.addView(template);root.addView(customTitle);root.addView(customSteps);
        template.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){
            public void onItemSelected(android.widget.AdapterView<?> p,android.view.View v,int pos,long id){boolean custom=pos==3;customTitle.setVisibility(custom?android.view.View.VISIBLE:android.view.View.GONE);customSteps.setVisibility(custom?android.view.View.VISIBLE:android.view.View.GONE);}
            public void onNothingSelected(android.widget.AdapterView<?> p){}
        });
        root.addView(button("＋ Workflow तयार करा",()->{
            try{
                int selected=template.getSelectedItemPosition();String title,templateId;ArrayList<String> steps=new ArrayList<>();
                if(selected==0){title="Site Visit";templateId="site_visit";steps.addAll(Arrays.asList("साइटवर पोहोचणे","कामाची सद्यस्थिती तपासणे","निरीक्षण आणि मोजमाप नोंदवणे","फोटो आणि आवश्यक नोंदी घेणे","पुढील काम निश्चित करणे"));}
                else if(selected==1){title="Client Follow-up";templateId="client_followup";steps.addAll(Arrays.asList("क्लायंटशी संपर्क साधणे","चर्चेतील मुद्दे नोंदवणे","आवश्यक माहिती किंवा कागदपत्रे पाठवणे","पुढील Follow-up तारीख ठरवणे"));}
                else if(selected==2){title="Daily Routine";templateId="daily_routine";steps.addAll(Arrays.asList("आजच्या कामांचे नियोजन","महत्त्वाची कामे पूर्ण करणे","प्रलंबित कामांचा आढावा","उद्याच्या कामांची तयारी"));}
                else{title=customTitle.getText().toString();templateId="custom";for(String line:customSteps.getText().toString().split("\\r?\\n"))if(!line.trim().isEmpty())steps.add(line.trim());}
                workflows.create(title,templateId,steps);Toast.makeText(this,"Workflow तयार झाला.",Toast.LENGTH_SHORT).show();showWorkflowAutomation();
            }catch(Exception e){Toast.makeText(this,"Workflow तयार झाला नाही: "+e.getMessage(),Toast.LENGTH_LONG).show();}
        }));
        root.addView(text("माझे Workflows",14,Color.rgb(93,220,255),true));
        ScrollView sc=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(WorkflowStore.Workflow w:workflows.list(200)){
            LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);card.setPadding(12,10,12,10);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            int done=0;for(WorkflowStore.Step step:w.steps)if(step.done)done++;
            TextView heading=text(w.title+" • "+done+"/"+w.steps.size()+" टप्पे पूर्ण",14,Color.WHITE,true);card.addView(heading);
            for(WorkflowStore.Step step:w.steps){
                CheckBox check=new CheckBox(this);check.setText(step.title);check.setTextColor(Color.WHITE);check.setButtonTintList(android.content.res.ColorStateList.valueOf(Color.rgb(93,220,255)));check.setChecked(step.done);
                check.setOnCheckedChangeListener((b,checked)->{workflows.setStepDone(w.id,step.id,checked);showWorkflowAutomation();});card.addView(check);
            }
            card.addView(button("Workflow हटवा",()->new AlertDialog.Builder(this).setMessage("हा Workflow हटवायचा?").setNegativeButton("नाही",null).setPositiveButton("हो",(d,x)->{workflows.delete(w.id);showWorkflowAutomation();}).show()));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(card,lp);
        }
        if(list.getChildCount()==0)list.addView(text("अजून Workflow नाही. वरून नमुना निवडा.",13,Color.LTGRAY,false));
        sc.addView(list);root.addView(sc,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }

    private void showSiteManagement(){showSiteManagementFiltered("planned");}
    private void showSiteManagementFiltered(String filter){
        base("Site Management • साइट भेटी");
        root.addView(text("साइट / वेबसाइट भेटींचे नियोजन फोनमध्ये ऑफलाइन जतन होते. वेबसाइट उघडणे ऐच्छिक आहे; कोणताही डेटा आपोआप बाहेर पाठवला जात नाही.",12,Color.LTGRAY,false));
        root.addView(button("+ नवीन साइट भेट",()->siteVisitDialog(null)));
        LinearLayout filters=new LinearLayout(this);filters.setOrientation(LinearLayout.HORIZONTAL);
        filters.addView(button("नियोजित",()->showSiteManagementFiltered("planned")),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("भेट दिलेली",()->showSiteManagementFiltered("visited")),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("रद्द",()->showSiteManagementFiltered("cancelled")),new LinearLayout.LayoutParams(0,48,1));
        filters.addView(button("सर्व",()->showSiteManagementFiltered("all")),new LinearLayout.LayoutParams(0,48,1));
        root.addView(filters);
        showSiteList(filter);
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void showSiteList(String filter){
        if(root==null)return;
        TextView heading=text("यादी: "+("all".equals(filter)?"सर्व":("planned".equals(filter)?"नियोजित":("visited".equals(filter)?"भेट दिलेली":"रद्द"))),13,Color.rgb(93,220,255),true);
        root.addView(heading);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(SiteVisitStore.Visit visit:siteVisits.list(filter,300)){
            String when=new SimpleDateFormat("dd-MM-yyyy HH:mm",Locale.getDefault()).format(new Date(visit.plannedAt));
            String status="planned".equals(visit.status)?"नियोजित":("visited".equals(visit.status)?"भेट दिली":"रद्द");
            String detail=visit.siteName+"\n"+when+" • "+status;
            if(!visit.url.isEmpty())detail+="\n"+visit.url;
            if(!visit.purpose.isEmpty())detail+="\nउद्देश: "+visit.purpose;
            if(!visit.notes.isEmpty())detail+="\nनोंद: "+visit.notes;
            TextView card=text(detail,13,Color.WHITE,false);card.setGravity(Gravity.START);card.setPadding(13,12,13,12);card.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(card,lp);
            card.setOnClickListener(v->{
                ArrayList<String> actions=new ArrayList<>();actions.add("बदल करा");
                if("planned".equals(visit.status))actions.add("भेट दिली असे चिन्हांकित करा");
                if(!"planned".equals(visit.status))actions.add("पुन्हा नियोजित करा");
                if(!"cancelled".equals(visit.status))actions.add("भेट रद्द करा");
                if(!visit.url.isEmpty())actions.add("वेबसाइट उघडा");
                actions.add("हटवा");
                new AlertDialog.Builder(this).setTitle(visit.siteName).setItems(actions.toArray(new String[0]),(d,w)->{
                    String action=actions.get(w);
                    if("बदल करा".equals(action)){siteVisitDialog(visit);return;}
                    if("भेट दिली असे चिन्हांकित करा".equals(action)){clearSiteVisitReminder(visit);siteVisits.setStatus(visit.id,"visited");showSiteManagementFiltered(filter);return;}
                    if("पुन्हा नियोजित करा".equals(action)){siteVisits.setStatus(visit.id,"planned");showSiteManagementFiltered(filter);return;}
                    if("भेट रद्द करा".equals(action)){clearSiteVisitReminder(visit);siteVisits.setStatus(visit.id,"cancelled");showSiteManagementFiltered(filter);return;}
                    if("वेबसाइट उघडा".equals(action)){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(visit.url)));}catch(Exception ex){Toast.makeText(this,"वेबसाइट उघडता आली नाही.",Toast.LENGTH_LONG).show();}return;}
                    new AlertDialog.Builder(this).setMessage("ही साइट भेट नोंद कायमची हटवायची?").setNegativeButton("नाही",null).setPositiveButton("हटवा",(x,y)->{clearSiteVisitReminder(visit);siteVisits.delete(visit.id);showSiteManagementFiltered(filter);}).show();
                }).show();
            });
        }
        if(list.getChildCount()==0)list.addView(text("या प्रकारच्या साइट भेटी नोंदवलेल्या नाहीत.",13,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
    }
    private void siteVisitDialog(SiteVisitStore.Visit old){
        LinearLayout form=new LinearLayout(this);form.setPadding(16,4,16,4);form.setOrientation(LinearLayout.VERTICAL);
        EditText name=editor("साइट / वेबसाइटचे नाव",1),url=editor("वेबसाइट पत्ता https://...",1),purpose=editor("भेटीचा उद्देश",2),notesField=editor("खाजगी नोंदी",3),when=editor("नियोजित वेळ yyyy-MM-dd HH:mm",1);
        CheckBox reminderCheck=new CheckBox(this);reminderCheck.setText("भेटीच्या वेळी Android सूचना द्या");reminderCheck.setTextColor(Color.WHITE);reminderCheck.setChecked(old==null||old.reminderId>0);
        SimpleDateFormat fmt=new SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.US);
        if(old!=null){name.setText(old.siteName);url.setText(old.url);purpose.setText(old.purpose);notesField.setText(old.notes);when.setText(fmt.format(new Date(old.plannedAt)));}
        else when.setText(fmt.format(new Date(System.currentTimeMillis()+3600000L)));
        form.addView(name);form.addView(url);form.addView(purpose);form.addView(notesField);form.addView(when);form.addView(reminderCheck);
        new AlertDialog.Builder(this).setTitle(old==null?"नवीन साइट भेट":"साइट भेट बदला").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{String siteName=name.getText().toString().trim(),siteUrl=url.getText().toString().trim(),sitePurpose=purpose.getText().toString().trim(),siteNotes=notesField.getText().toString();long at=fmt.parse(when.getText().toString().trim()).getTime();
                long siteId;if(old==null)siteId=siteVisits.create(siteName,siteUrl,sitePurpose,siteNotes,at);
                else{siteId=old.id;siteVisits.update(siteId,siteName,siteUrl,sitePurpose,siteNotes,at);clearSiteVisitReminder(old);}
                if(reminderCheck.isChecked()&&at>System.currentTimeMillis()){
                    String reminderTitle="साइट भेट: "+siteName;long reminderId=reminders.create(reminderTitle,sitePurpose,at);
                    try{ReminderScheduler.schedule(this,reminderId,reminderTitle,sitePurpose,at);siteVisits.setReminderId(siteId,reminderId);}
                    catch(Exception scheduleError){reminders.delete(reminderId);throw scheduleError;}
                }
                showSiteManagementFiltered("planned");
            }catch(Exception ex){Toast.makeText(this,"साइट भेट जतन झाली नाही: "+(ex.getMessage()==null?"तारीख तपासा.":ex.getMessage()),Toast.LENGTH_LONG).show();}
        }).show();
    }


    private void showKnowledgeGraph(String query){
        base("Knowledge Graph • ज्ञान-जाळे");
        root.addView(text("घटकांमधील संबंध तुम्ही स्वतः नोंदवता. SHIVAM कोणतेही संबंध आपोआप गृहीत धरत नाही; माहिती या फोनमध्येच राहते.",13,Color.LTGRAY,false));
        EditText search=editor("घटक किंवा संबंध शोधा",1);search.setText(query);root.addView(search);
        root.addView(button("शोधा",()->showKnowledgeGraph(search.getText().toString().trim())));
        root.addView(button("＋ नवीन संबंध जोडा",()->knowledgeLinkDialog()));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(KnowledgeGraphStore.Link link:knowledgeGraph.search(query,200)){
            TextView item=text(link.source+"  →  "+link.relation+"  →  "+link.target+(link.notes.isEmpty()?"":"\\n"+link.notes),14,Color.WHITE,false);
            item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(item,lp);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(link.source+" → "+link.target).setMessage("संबंध: "+link.relation+(link.notes.isEmpty()?"":"\\n\\n"+link.notes)).setNegativeButton("बंद",null).setPositiveButton("हटवा",(d,w)->{knowledgeGraph.delete(link.id);showKnowledgeGraph(query);}).show());
        }
        if(list.getChildCount()==0)list.addView(text("संबंध सापडले नाहीत. नवीन संबंध जोडा.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void knowledgeLinkDialog(){
        LinearLayout form=new LinearLayout(this);form.setPadding(12,4,12,4);form.setOrientation(LinearLayout.VERTICAL);
        EditText source=editor("पहिला घटक / व्यक्ती / विषय",1),relation=editor("संबंध (उदा. वापरतो, संबंधित आहे)",1),target=editor("दुसरा घटक / विषय",1),notesField=editor("अतिरिक्त नोंद (ऐच्छिक)",3);
        form.addView(source);form.addView(relation);form.addView(target);form.addView(notesField);
        new AlertDialog.Builder(this).setTitle("ज्ञान-जाळ्यात संबंध जोडा").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{knowledgeGraph.create(source.getText().toString(),relation.getText().toString(),target.getText().toString(),notesField.getText().toString());showKnowledgeGraph("");}
            catch(Exception ex){Toast.makeText(this,"संबंध जतन झाला नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }

    private void showApprovals(String filter){
        base("Approval Manager • कृती मंजुरी");
        root.addView(text("प्रत्येक विनंतीची माहिती तपासूनच मंजूर किंवा नाकारावे. मंजुरी नोंदवल्याने कोणतीही बाह्य कृती आपोआप चालत नाही.",13,Color.LTGRAY,false));
        root.addView(button("＋ नवीन मंजुरी विनंती",()->approvalDialog()));
        LinearLayout filters=new LinearLayout(this);filters.setOrientation(LinearLayout.HORIZONTAL);
        filters.addView(button("प्रलंबित",()->showApprovals(ApprovalStore.PENDING)),new LinearLayout.LayoutParams(0,52,1));
        filters.addView(button("सर्व",()->showApprovals("")),new LinearLayout.LayoutParams(0,52,1));
        root.addView(filters);
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(ApprovalStore.Request req:approvals.list(filter,200)){
            String state=ApprovalStore.PENDING.equals(req.status)?"प्रलंबित":ApprovalStore.APPROVED.equals(req.status)?"मंजूर":"नाकारले";
            TextView item=text(req.title+"\\nस्थिती: "+state+(req.details.isEmpty()?"":"\\n"+req.details),13,Color.WHITE,false);
            item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(item,lp);
            item.setOnClickListener(v->{
                if(ApprovalStore.PENDING.equals(req.status)){
                    new AlertDialog.Builder(this).setTitle(req.title).setMessage(req.details.isEmpty()?"तपशील दिलेला नाही.":req.details)
                        .setNeutralButton("हटवा",(d,w)->new AlertDialog.Builder(this).setMessage("ही विनंती हटवायची?").setNegativeButton("रद्द",null).setPositiveButton("हटवा",(x,y)->{approvals.delete(req.id);showApprovals(filter);}).show())
                        .setNegativeButton("नकारा",(d,w)->{approvals.decide(req.id,ApprovalStore.REJECTED);showApprovals(filter);})
                        .setPositiveButton("मंजूर करा",(d,w)->{approvals.decide(req.id,ApprovalStore.APPROVED);showApprovals(filter);}).show();
                }else new AlertDialog.Builder(this).setTitle(req.title).setMessage((req.details.isEmpty()?"तपशील दिलेला नाही.":req.details)+"\\n\\nस्थिती: "+state).setPositiveButton("ठीक",null).setNeutralButton("हटवा",(d,w)->{approvals.delete(req.id);showApprovals(filter);}).show();
            });
        }
        if(list.getChildCount()==0)list.addView(text("या विभागात विनंत्या नाहीत.",14,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void approvalDialog(){
        LinearLayout form=new LinearLayout(this);form.setPadding(12,4,12,4);form.setOrientation(LinearLayout.VERTICAL);
        EditText title=editor("कृती / विनंतीचे नाव",1),details=editor("तपशील आणि आवश्यक कारण",4);
        form.addView(title);form.addView(details);
        new AlertDialog.Builder(this).setTitle("नवीन मंजुरी विनंती").setMessage("ही फक्त मंजुरीसाठी नोंद आहे; कृती आपोआप होणार नाही.").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(d,w)->{
            try{approvals.create(title.getText().toString(),details.getText().toString());showApprovals(ApprovalStore.PENDING);}
            catch(Exception ex){Toast.makeText(this,"विनंती जतन झाली नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }

    private void showEmailDrafts(){
        base("Email Drafts • ईमेल मसुदे");
        root.addView(text("ईमेल मसुदे फोनमध्ये खाजगीरीत्या जतन होतात. पाठवण्याची कृती नेहमी तुमच्या निवडलेल्या ईमेल अॅपमध्येच होईल; SHIVAM स्वतःहून ईमेल पाठवत नाही.",13,Color.LTGRAY,false));
        root.addView(button("＋ नवीन ईमेल मसुदा",()->emailDraftDialog(null)));
        ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);
        for(EmailDraftStore.Draft d:emailDrafts.list(100)){
            TextView item=text(d.subject+"\n"+(d.recipient.isEmpty()?"प्राप्तकर्ता निवडलेला नाही":d.recipient)+"\n"+d.body,13,Color.WHITE,false);
            item.setGravity(Gravity.START);item.setPadding(14,12,14,12);item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,4,0,4);list.addView(item,lp);
            item.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(d.subject).setItems(new String[]{"बदल करा","ईमेल अॅपमध्ये उघडा","हटवा"},(dlg,which)->{
                if(which==0){emailDraftDialog(d);return;}
                if(which==1){try{Intent intent=new Intent(Intent.ACTION_SENDTO,Uri.parse("mailto:"));intent.putExtra(Intent.EXTRA_EMAIL,d.recipient.trim().isEmpty()?new String[0]:d.recipient.split("\\s*[,;]\\s*"));if(!d.cc.trim().isEmpty())intent.putExtra(Intent.EXTRA_CC,d.cc.split("\\s*[,;]\\s*"));intent.putExtra(Intent.EXTRA_SUBJECT,d.subject);intent.putExtra(Intent.EXTRA_TEXT,d.body);startActivity(intent);}catch(Exception ex){Toast.makeText(this,"ईमेल अॅप उपलब्ध नाही.",Toast.LENGTH_LONG).show();}return;}
                new AlertDialog.Builder(this).setMessage("हा मसुदा हटवायचा?").setNegativeButton("नाही",null).setPositiveButton("हटवा",(x,y)->{emailDrafts.delete(d.id);showEmailDrafts();}).show();
            }).show());
        }
        if(list.getChildCount()==0)list.addView(text("अजून ईमेल मसुदे नाहीत.",13,Color.LTGRAY,false));
        scroll.addView(list);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));root.addView(button("मुख्य स्क्रीन",()->buildHome()));
    }
    private void emailDraftDialog(EmailDraftStore.Draft old){
        LinearLayout form=new LinearLayout(this);form.setPadding(12,4,12,4);form.setOrientation(LinearLayout.VERTICAL);
        EditText to=editor("प्राप्तकर्ता ईमेल",1),cc=editor("CC (ऐच्छिक)",1),subject=editor("विषय",1),body=editor("ईमेलचा मजकूर",6);
        if(old!=null){to.setText(old.recipient);cc.setText(old.cc);subject.setText(old.subject);body.setText(old.body);}
        form.addView(to);form.addView(cc);form.addView(subject);form.addView(body);
        new AlertDialog.Builder(this).setTitle(old==null?"नवीन ईमेल मसुदा":"ईमेल मसुदा बदला").setView(form).setNegativeButton("रद्द",null).setPositiveButton("जतन",(dlg,which)->{
            try{emailDrafts.save(old==null?0:old.id,to.getText().toString(),cc.getText().toString(),subject.getText().toString(),body.getText().toString());showEmailDrafts();}
            catch(Exception ex){Toast.makeText(this,"मसुदा जतन झाला नाही: "+ex.getMessage(),Toast.LENGTH_LONG).show();}
        }).show();
    }

    private void showWakeWordStatus(){
        base("SHIVAM • Wake Word स्थिती");
        root.addView(text("नवीन स्वतंत्र Wake Word प्रणाली",17,Color.rgb(93,220,255),true),new LinearLayout.LayoutParams(-1,52));
        root.addView(text("स्थिती: MODEL_REQUIRED\nSHIVAM हा ऑफलाइन शब्द ओळखणारे प्रशिक्षित मॉडेल अद्याप अॅपमध्ये समाविष्ट नाही. त्यामुळे सेवा सुरू असल्याचा किंवा स्क्रीन लॉकवर ऐकत असल्याचा दावा केला जात नाही.",14,Color.WHITE,false),new LinearLayout.LayoutParams(-1,150));
        root.addView(text("डिझाइन नियम:\n• जुन्या wake-word कोड/मॉडेलचा वापर नाही\n• प्रतीक्षेत पूर्ण शांतता\n• स्क्रीन बंद/लॉक असताना समर्थित foreground सेवा\n• शब्द ओळखल्यावरच मराठी संवाद सुरू\n• मॉडेल व फोनवरील चाचणी पूर्ण झाल्यावरच कार्यरत स्थिती दाखवली जाईल",13,Color.LTGRAY,false),new LinearLayout.LayoutParams(-1,190));
        root.addView(button("परत",()->showModules()));
    }

    @Override protected void onDestroy() {
        ElevenLabsSpeechClient.stop();
        if(notes!=null)notes.close(); if(reminders!=null)reminders.close(); if(siteVisits!=null)siteVisits.close(); if(travelPlans!=null)travelPlans.close(); if(workflows!=null)workflows.close(); if(tasks!=null)tasks.close(); if(finance!=null)finance.close(); if(calendar!=null)calendar.close(); if(goals!=null)goals.close(); if(followUps!=null)followUps.close(); if(decisions!=null)decisions.close(); if(emailDrafts!=null)emailDrafts.close(); if(approvals!=null)approvals.close(); if(knowledgeGraph!=null)knowledgeGraph.close(); if(digitalTwin!=null)digitalTwin.close(); if(selfLearning!=null)selfLearning.close(); if(agents!=null)agents.close(); super.onDestroy();
    }
}