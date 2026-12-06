package com.shivam.assistant.data;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.HashSet;

/** Keeps user-selected Storage Access Framework document references, not copies of files. */
public final class FileVaultStore {
    private final SharedPreferences prefs;
    public FileVaultStore(Context context) {
        prefs=context.getApplicationContext().getSharedPreferences("shivam_file_vault",Context.MODE_PRIVATE);
    }
    public synchronized boolean add(String uri) {
        if(uri==null||uri.trim().isEmpty()) throw new IllegalArgumentException("फाइलचा पत्ता रिकामा आहे.");
        Set<String> values=new HashSet<>(prefs.getStringSet("uris",Collections.emptySet()));
        boolean changed=values.add(uri);
        if(changed) prefs.edit().putStringSet("uris",values).apply();
        return changed;
    }
    public synchronized boolean remove(String uri) {
        Set<String> values=new HashSet<>(prefs.getStringSet("uris",Collections.emptySet()));
        boolean changed=values.remove(uri);
        if(changed) prefs.edit().putStringSet("uris",values).apply();
        return changed;
    }
    public synchronized List<String> list() {
        ArrayList<String> values=new ArrayList<>(prefs.getStringSet("uris",Collections.emptySet()));
        Collections.sort(values,String.CASE_INSENSITIVE_ORDER);
        return values;
    }
    public synchronized boolean contains(String uri) {
        return prefs.getStringSet("uris",Collections.emptySet()).contains(uri);
    }
    public synchronized void clear() { prefs.edit().remove("uris").apply(); }
}
