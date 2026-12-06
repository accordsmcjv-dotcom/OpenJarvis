package com.shivam.assistant.data;

import android.content.Context;
import android.content.SharedPreferences;

/** User-controlled quiet filter for SHIVAM-generated notifications only. */
public final class AttentionFilter {
    private static final String PREFS = "shivam_attention_filter";
    private AttentionFilter() {}

    public static boolean isMuted(Context context, String category) {
        String key = normalize(category);
        return prefs(context).getBoolean(key, false);
    }

    public static void setMuted(Context context, String category, boolean muted) {
        prefs(context).edit().putBoolean(normalize(category), muted).apply();
    }

    public static boolean shouldDeliver(Context context, String category) {
        return !isMuted(context, category);
    }

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    private static String normalize(String category) {
        if ("reminder".equals(category) || "agent".equals(category) || "system".equals(category)) return category;
        throw new IllegalArgumentException("अनोळखी सूचना प्रकार.");
    }
}
