package com.shivam.assistant.security;

import android.content.Context;
import android.content.SharedPreferences;

/** Stores only encrypted credential ciphertext in app-private preferences. */
public final class CredentialStore {
    private static final String PREFS = "shivam_encrypted_credentials";
    private final SharedPreferences prefs;

    public CredentialStore(Context context) {
        prefs = context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    public void put(String name, String secret) throws Exception {
        if (name == null || !name.matches("[a-zA-Z0-9_.-]{1,64}")) {
            throw new IllegalArgumentException("Invalid credential name");
        }
        String encrypted = SecretVault.encrypt(secret == null ? "" : secret);
        prefs.edit().putString(name, encrypted).apply();
    }

    public String get(String name) throws Exception {
        String encrypted = prefs.getString(name, "");
        return SecretVault.decrypt(encrypted);
    }

    public void remove(String name) { prefs.edit().remove(name).apply(); }
}
