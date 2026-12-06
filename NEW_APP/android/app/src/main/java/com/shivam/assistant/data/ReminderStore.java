package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.util.ArrayList;
import java.util.List;

/** Private offline reminder storage; scheduling/notification delivery is a separate layer. */
public final class ReminderStore extends SQLiteOpenHelper {
    private static final String DB_NAME = "shivam_reminders.db";
    private static final int DB_VERSION = 1;
    private static final String TABLE = "reminders";

    public static final class Reminder {
        public final long id, dueAt, createdAt;
        public final String title, note, status;
        Reminder(long id,String title,String note,long dueAt,String status,long createdAt) {
            this.id=id; this.title=title; this.note=note; this.dueAt=dueAt; this.status=status; this.createdAt=createdAt;
        }
    }

    public ReminderStore(Context context) { super(context.getApplicationContext(), DB_NAME, null, DB_VERSION); }

    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', due_at INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX reminders_due_idx ON reminders(status,due_at)");
    }

    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) {
        if (oldVersion < 2) {
            db.execSQL("CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', due_at INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at INTEGER NOT NULL)");
            db.execSQL("CREATE INDEX IF NOT EXISTS reminders_due_idx ON reminders(status,due_at)");
        }
    }

    public synchronized long create(String title,String note,long dueAt) {
        if(title==null || title.trim().isEmpty() || title.length()>200) throw new IllegalArgumentException("आठवणीचे शीर्षक आवश्यक आहे.");
        if(dueAt<=0) throw new IllegalArgumentException("योग्य तारीख व वेळ आवश्यक आहे.");
        ContentValues v=new ContentValues(); v.put("title",title.trim());
        v.put("note",note==null?"":note); v.put("due_at",dueAt);
        v.put("status","pending"); v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertOrThrow(TABLE,null,v);
    }

    public synchronized boolean setStatus(long id,String status) {
        if(!"pending".equals(status) && !"done".equals(status) && !"cancelled".equals(status))
            throw new IllegalArgumentException("अवैध आठवण स्थिती.");
        ContentValues v=new ContentValues(); v.put("status",status);
        return getWritableDatabase().update(TABLE,v,"id=?",new String[]{String.valueOf(id)})==1;
    }

    public synchronized boolean delete(long id) {
        return getWritableDatabase().delete(TABLE,"id=?",new String[]{String.valueOf(id)})==1;
    }

    /** Includes overdue pending reminders for local risk review; never changes their status. */
    public synchronized java.util.List<Reminder> pendingAll(int limit) {
        int safeLimit=Math.max(1,Math.min(limit,500));
        ArrayList<Reminder> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query(TABLE,
                new String[]{"id","title","note","due_at","status","created_at"},
                "status='pending'",null,null,null,"due_at ASC",String.valueOf(safeLimit))) {
            while(c.moveToNext()) out.add(new Reminder(c.getLong(0),c.getString(1),c.getString(2),c.getLong(3),c.getString(4),c.getLong(5)));
        }
        return out;
    }

    public synchronized List<Reminder> upcoming(long fromMillis,int limit) {
        int safeLimit=Math.max(1,Math.min(limit,500));
        ArrayList<Reminder> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query(TABLE,
                new String[]{"id","title","note","due_at","status","created_at"},
                "status='pending' AND due_at>=?",new String[]{String.valueOf(fromMillis)},
                null,null,"due_at ASC",String.valueOf(safeLimit))) {
            while(c.moveToNext()) out.add(new Reminder(c.getLong(0),c.getString(1),c.getString(2),c.getLong(3),c.getString(4),c.getLong(5)));
        }
        return out;
    }
}
