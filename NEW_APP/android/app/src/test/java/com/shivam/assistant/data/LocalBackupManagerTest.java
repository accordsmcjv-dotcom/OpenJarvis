package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.util.Collections;
import java.util.Arrays;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class LocalBackupManagerTest {
    private static final String DB="shivam_backup_test.db";
    private static final class TestStore extends SQLiteOpenHelper {
        TestStore(Context c){super(c,DB,null,1);}
        @Override public void onCreate(SQLiteDatabase db){db.execSQL("CREATE TABLE sample(value TEXT NOT NULL)");}
        @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
        void put(String value){getWritableDatabase().execSQL("INSERT INTO sample(value) VALUES(?)",new Object[]{value});}
        String read(){try(Cursor c=getReadableDatabase().rawQuery("SELECT value FROM sample LIMIT 1",null)){return c.moveToFirst()?c.getString(0):null;}}
    }
    private Context context(){Context c=RuntimeEnvironment.getApplication();c.deleteDatabase(DB);return c;}

    @Test public void encryptedBackupRestoresDatabaseContents() throws Exception {
        Context c=context();TestStore store=new TestStore(c);store.put("private note");
        SiteVisitStore visits=new SiteVisitStore(c);visits.create("Test site","https://example.com","backup test","private visit note",System.currentTimeMillis()+60000L);
        ByteArrayOutputStream output=new ByteArrayOutputStream();
        assertTrue(LocalBackupManager.createEncryptedBackup(c,Arrays.asList(store,visits),"StrongPass123",output)>0);
        c.deleteDatabase(DB);c.deleteDatabase("shivam_site_visits.db");
        int restored=LocalBackupManager.restoreEncryptedBackup(c,Arrays.asList(new TestStore(c),new SiteVisitStore(c)),"StrongPass123",new ByteArrayInputStream(output.toByteArray()));
        assertTrue(restored>=2);
        TestStore reopened=new TestStore(c);assertEquals("private note",reopened.read());reopened.close();
        SiteVisitStore restoredVisits=new SiteVisitStore(c);assertEquals("Test site",restoredVisits.list("all",10).get(0).siteName);restoredVisits.close();
    }

    @Test public void restoreRemovesStaleWalAndShmSidecarsAfterSuccessfulSwap() throws Exception {
        Context c=context();TestStore store=new TestStore(c);store.put("restored value");
        ByteArrayOutputStream output=new ByteArrayOutputStream();
        LocalBackupManager.createEncryptedBackup(c,Collections.singletonList(store),"StrongPass123",output);
        java.io.File db=c.getDatabasePath(DB);
        java.io.File wal=new java.io.File(db.getPath()+"-wal");
        java.io.File shm=new java.io.File(db.getPath()+"-shm");
        try(java.io.FileOutputStream out=new java.io.FileOutputStream(wal)){out.write(new byte[]{1,2,3});}
        try(java.io.FileOutputStream out=new java.io.FileOutputStream(shm)){out.write(new byte[]{4,5,6});}
        LocalBackupManager.restoreEncryptedBackup(c,Collections.singletonList(new TestStore(c)),"StrongPass123",new ByteArrayInputStream(output.toByteArray()));
        assertFalse(wal.exists());assertFalse(shm.exists());
        TestStore reopened=new TestStore(c);assertEquals("restored value",reopened.read());reopened.close();
    }

    @Test public void wrongPasswordCannotRestoreBackup() throws Exception {
        Context c=context();TestStore store=new TestStore(c);store.put("protected");
        ByteArrayOutputStream output=new ByteArrayOutputStream();
        LocalBackupManager.createEncryptedBackup(c,Collections.singletonList(store),"StrongPass123",output);
        try{
            LocalBackupManager.restoreEncryptedBackup(c,Collections.singletonList(new TestStore(c)),"WrongPass123",new ByteArrayInputStream(output.toByteArray()));
            fail("wrong password must fail authentication");
        }catch(Exception expected){assertNotNull(expected.getMessage());}
    }

    @Test public void tamperedBackupCannotReplaceExistingDatabase() throws Exception {
        Context c=context();TestStore store=new TestStore(c);store.put("keep this data");
        ByteArrayOutputStream output=new ByteArrayOutputStream();
        LocalBackupManager.createEncryptedBackup(c,Collections.singletonList(store),"StrongPass123",output);
        byte[] damaged=output.toByteArray();damaged[damaged.length-1]^=0x01;
        try{
            LocalBackupManager.restoreEncryptedBackup(c,Collections.singletonList(new TestStore(c)),"StrongPass123",new ByteArrayInputStream(damaged));
            fail("modified authentication tag must reject the backup");
        }catch(Exception expected){assertNotNull(expected.getMessage());}
        TestStore reopened=new TestStore(c);
        assertEquals("keep this data",reopened.read());
        reopened.close();
    }

    @Test public void rejectsShortPasswords() throws Exception {
        Context c=context();TestStore store=new TestStore(c);
        try{LocalBackupManager.createEncryptedBackup(c,Collections.singletonList(store),"short",new ByteArrayOutputStream());fail("short password must fail");}
        catch(IllegalArgumentException expected){}
        store.close();
    }
}
