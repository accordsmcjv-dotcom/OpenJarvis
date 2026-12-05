package com.shivam.assistant.wake;

import android.content.Context;
import android.content.SharedPreferences;

/** Small, private diagnostics store; never records microphone samples or commands. */
public final class WakeDiagnostics {
    private static final String STORE = "shivam_new_wake_diagnostics";
    private final SharedPreferences prefs;

    public WakeDiagnostics(Context context) {
        prefs = context.getApplicationContext().getSharedPreferences(STORE, Context.MODE_PRIVATE);
    }
    public void state(WakeState state) {
        prefs.edit().putString("state", state.name())
            .putLong("state_at_ms", System.currentTimeMillis()).apply();
    }
    public void failure(String stage, String detail) {
        prefs.edit().putString("state", WakeState.ERROR.name())
            .putString("last_stage", stage)
            .putString("last_error", detail == null ? "Unknown error" : detail)
            .putLong("error_at_ms", System.currentTimeMillis()).apply();
    }
    public String summary() {
        return "स्थिती: " + prefs.getString("state", WakeState.OFF.name())
            + "\nटप्पा: " + prefs.getString("last_stage", "—")
            + "\nशेवटची त्रुटी: " + prefs.getString("last_error", "नाही");
    }
}
