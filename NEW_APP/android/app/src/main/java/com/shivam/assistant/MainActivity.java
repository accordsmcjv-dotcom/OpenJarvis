package com.shivam.assistant;

import android.app.Activity;
import android.os.Bundle;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private LinearLayout root, content;
    private final String[] modules = {
        "संवाद व Gemini", "SHIVAM Wake Word", "Swapnil J आवाज",
        "स्मरणशक्ती व नोंदी", "आठवणी व नियोजन", "Digital Twin",
        "Work Organizer", "Deep Research", "फोनवरील कामे",
        "हवामान व उपकरण माहिती", "सेटिंग्ज व सुरक्षितता"
    };

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().setStatusBarColor(Color.rgb(3, 13, 28));
        getWindow().setNavigationBarColor(Color.rgb(3, 13, 28));
        getWindow().getDecorView().setSystemUiVisibility(0);
        buildHome();
    }

    private GradientDrawable panel(int color, int stroke) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color); d.setCornerRadius(28);
        d.setStroke(1, stroke); return d;
    }
    private TextView text(String s, int size, int color, boolean bold) {
        TextView v = new TextView(this); v.setText(s); v.setTextSize(size);
        v.setTextColor(color); v.setGravity(Gravity.CENTER);
        if (bold) v.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return v;
    }
    private void buildHome() {
        root = new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(20, 18, 20, 16); root.setBackgroundColor(Color.rgb(3,13,28));
        setContentView(root);
        TextView brand=text("S H I V A M",19,Color.rgb(93,220,255),true);
        root.addView(brand,new LinearLayout.LayoutParams(-1,48));
        TextView sub=text("PERSONAL INTELLIGENCE • LOCAL FIRST",10,Color.rgb(119,157,187),false);
        root.addView(sub,new LinearLayout.LayoutParams(-1,26));

        TextView reactor=text("◉\n\nSHIVAM\n\nनवीन प्रणाली\n\nप्रारंभिक आवृत्ती",22,Color.rgb(125,231,255),true);
        reactor.setBackground(panel(Color.rgb(7,28,51),Color.rgb(25,118,164)));
        LinearLayout.LayoutParams rp=new LinearLayout.LayoutParams(-1,0,1);
        rp.setMargins(0,14,0,14); root.addView(reactor,rp);

        TextView state=text("प्रणाली: नवीन अॅपचा पाया तयार\nWake Word / Gemini जोडणी अद्याप तपासणीमध्ये",12,Color.rgb(177,207,227),false);
        state.setBackground(panel(Color.rgb(9,23,41),Color.rgb(24,61,89)));
        root.addView(state,new LinearLayout.LayoutParams(-1,74));

        Button all=new Button(this); all.setText("सर्व सुविधा पाहा");
        root.addView(all,new LinearLayout.LayoutParams(-1,54));
        all.setOnClickListener(v -> showModules());
    }
    private void showModules() {
        root.removeAllViews();
        TextView heading=text("SHIVAM • सुविधा सूची",20,Color.rgb(93,220,255),true);
        root.addView(heading,new LinearLayout.LayoutParams(-1,58));
        ScrollView scroll=new ScrollView(this);
        content=new LinearLayout(this); content.setOrientation(LinearLayout.VERTICAL);
        for(String name:modules) {
            TextView item=text(name+"   ›",16,Color.WHITE,true);
            item.setGravity(Gravity.CENTER_VERTICAL); item.setPadding(18,0,18,0);
            item.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,62); p.setMargins(0,5,0,5);
            content.addView(item,p);
            item.setOnClickListener(v -> showDetail(name));
        }
        scroll.addView(content); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        Button back=new Button(this); back.setText("मुख्य स्क्रीन"); root.addView(back);
        back.setOnClickListener(v -> buildHome());
    }
    private void showDetail(String module) {
        root.removeAllViews();
        root.addView(text(module,20,Color.rgb(93,220,255),true),new LinearLayout.LayoutParams(-1,90));
        TextView info=text("ही सुविधा स्वतंत्र नवीन अॅपमध्ये जोडण्याच्या टप्प्यात आहे.\n\nजुन्या अॅपची जोडणी थेट कॉपी न करता, तिची कार्यपद्धती तपासून सुरक्षितपणे नव्याने तयार केली जाईल.\n\nसध्या ही स्क्रीन माहिती दर्शवते; सुविधा कार्यरत असल्याचा दावा नाही.",15,Color.WHITE,false);
        info.setPadding(18,18,18,18); info.setBackground(panel(Color.rgb(9,29,49),Color.rgb(27,83,116)));
        root.addView(info,new LinearLayout.LayoutParams(-1,0,1));
        Button back=new Button(this); back.setText("सुविधा सूची"); root.addView(back);
        back.setOnClickListener(v -> showModules());
    }
}
