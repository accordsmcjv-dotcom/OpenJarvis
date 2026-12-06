package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.util.ArrayList;
import java.util.List;

/** Offline-first private notes store. Data stays in the app's private database. */
public final class NotesStore extends SQLiteOpenHelper {
    private static final String DB_NAME = "shivam_private_data.db";
    private static final int DB_VERSION = 1;
    private static final String TABLE = "notes";

    public static final class Note {
        public final long id;
        public final String title;
        public final String content;
        public final long createdAt;
        public final long updatedAt;
        Note(long id, String title, String content, long createdAt, long updatedAt) {
            this.id=id; this.title=title; this.content=content;
            this.createdAt=createdAt; this.updatedAt=updatedAt;
        }
    }

    public NotesStore(Context context) { super(context.getApplicationContext(), DB_NAME, null, DB_VERSION); }

    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE " + TABLE + " (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX notes_updated_idx ON " + TABLE + "(updated_at DESC)");
    }

    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        // Future schema migrations must be additive; never drop user notes here.
    }

    public synchronized long create(String title, String content) {
        validate(title, content);
        long now = System.currentTimeMillis();
        ContentValues values = new ContentValues();
        values.put("title", title.trim()); values.put("content", content);
        values.put("created_at", now); values.put("updated_at", now);
        return getWritableDatabase().insertOrThrow(TABLE, null, values);
    }

    public synchronized boolean update(long id, String title, String content) {
        validate(title, content);
        ContentValues values = new ContentValues();
        values.put("title", title.trim()); values.put("content", content);
        values.put("updated_at", System.currentTimeMillis());
        return getWritableDatabase().update(TABLE, values, "id=?", new String[]{String.valueOf(id)}) == 1;
    }

    public synchronized boolean delete(long id) {
        return getWritableDatabase().delete(TABLE, "id=?", new String[]{String.valueOf(id)}) == 1;
    }

    public synchronized List<Note> search(String query, int limit) {
        int safeLimit = Math.max(1, Math.min(limit, 5000));
        String q = query == null ? "" : query.trim();
        String selection = q.isEmpty() ? null : "title LIKE ? OR content LIKE ?";
        String[] args = q.isEmpty() ? null : new String[]{"%" + q + "%", "%" + q + "%"};
        ArrayList<Note> result = new ArrayList<>();
        try (Cursor c = getReadableDatabase().query(TABLE,
                new String[]{"id","title","content","created_at","updated_at"},
                selection, args, null, null, "updated_at DESC", String.valueOf(safeLimit))) {
            while (c.moveToNext()) result.add(new Note(c.getLong(0),c.getString(1),c.getString(2),c.getLong(3),c.getLong(4)));
        }
        return result;
    }

    private static void validate(String title, String content) {
        if (title == null || title.trim().isEmpty() || title.length() > 200)
            throw new IllegalArgumentException("शीर्षक आवश्यक आहे (कमाल २०० अक्षरे).");
        if (content == null || content.trim().isEmpty() || content.length() > 20000)
            throw new IllegalArgumentException("नोंदीचा मजकूर आवश्यक आहे (कमाल २०,००० अक्षरे).");
    }
}
