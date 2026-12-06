package com.shivam.assistant.data;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;
import javax.crypto.Cipher;
import javax.crypto.CipherInputStream;
import javax.crypto.CipherOutputStream;
import javax.crypto.SecretKey;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/** Password-encrypted backup of SHIVAM SQLite data only; credentials/preferences are intentionally excluded. */
public final class LocalBackupManager {
    private static final byte[] MAGIC="SHIVAMBK1".getBytes(StandardCharsets.US_ASCII);
    private static final int SALT_BYTES=16, IV_BYTES=12, ITERATIONS=150000;
    private static final long MAX_ENTRY_BYTES=32L*1024*1024, MAX_TOTAL_BYTES=64L*1024*1024;
    private LocalBackupManager(){}

    public static int createEncryptedBackup(Context context,List<? extends SQLiteOpenHelper> stores,String password,OutputStream destination) throws Exception {
        validatePassword(password);
        closeStores(stores);
        ArrayList<File> databases=new ArrayList<>();
        for(String name:context.databaseList()){
            if(isDatabaseName(name)){
                File f=context.getDatabasePath(name);
                if(f.isFile()&&f.length()>0)databases.add(f);
            }
        }
        if(databases.isEmpty())throw new IOException("बॅकअपसाठी SHIVAM डेटा सापडला नाही.");
        byte[] salt=new byte[SALT_BYTES],iv=new byte[IV_BYTES];
        SecureRandom random=new SecureRandom();random.nextBytes(salt);random.nextBytes(iv);
        destination.write(MAGIC);destination.write(salt);destination.write(iv);destination.flush();
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,derive(password,salt),new GCMParameterSpec(128,iv));
        int count=0;long totalBytes=0;
        try(ZipOutputStream zip=new ZipOutputStream(new BufferedOutputStream(new CipherOutputStream(destination,cipher)))){
            byte[] buffer=new byte[8192];
            for(File db:databases){
                if(db.length()>MAX_ENTRY_BYTES)throw new IOException("डेटाबेस बॅकअप मर्यादेपेक्षा मोठा आहे.");
                if(db.length()>MAX_TOTAL_BYTES-totalBytes)throw new IOException("एकूण बॅकअपचा आकार मर्यादेपेक्षा मोठा आहे.");
                totalBytes+=db.length();
                zip.putNextEntry(new ZipEntry(db.getName()));
                try(InputStream in=new BufferedInputStream(new FileInputStream(db))){
                    int n;while((n=in.read(buffer))!=-1)zip.write(buffer,0,n);
                }
                zip.closeEntry();count++;
            }
        }
        return count;
    }

    public static int restoreEncryptedBackup(Context context,List<? extends SQLiteOpenHelper> stores,String password,InputStream source) throws Exception {
        validatePassword(password);
        File stage=new File(context.getCacheDir(),"shivam_restore_stage");
        deleteTree(stage);if(!stage.mkdirs())throw new IOException("Restore तात्पुरती जागा तयार झाली नाही.");
        ArrayList<File> staged=new ArrayList<>();
        try(DataInputStream input=new DataInputStream(new BufferedInputStream(source))){
            byte[] magic=new byte[MAGIC.length],salt=new byte[SALT_BYTES],iv=new byte[IV_BYTES];
            input.readFully(magic);if(!java.util.Arrays.equals(magic,MAGIC))throw new IOException("ही SHIVAM Backup फाइल नाही.");
            input.readFully(salt);input.readFully(iv);
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE,derive(password,salt),new GCMParameterSpec(128,iv));
            long total=0;
            try(ZipInputStream zip=new ZipInputStream(new BufferedInputStream(new CipherInputStream(input,cipher)))){
                ZipEntry entry;
                while((entry=zip.getNextEntry())!=null){
                    String name=entry.getName();
                    if(entry.isDirectory()||!isDatabaseName(name))throw new IOException("बॅकअपमध्ये अवैध फाइल नाव आहे.");
                    File out=new File(stage,name);
                    if(out.exists())throw new IOException("बॅकअपमध्ये एकाच डेटाबेसची पुनरावृत्ती आहे.");
                    long written=0;byte[] buffer=new byte[8192];
                    try(OutputStream os=new BufferedOutputStream(new FileOutputStream(out))){
                        int n;while((n=zip.read(buffer))!=-1){
                            written+=n;total+=n;
                            if(written>MAX_ENTRY_BYTES||total>MAX_TOTAL_BYTES)throw new IOException("बॅकअपचा आकार मर्यादेपेक्षा मोठा आहे.");
                            os.write(buffer,0,n);
                        }
                    }
                    zip.closeEntry();validateDatabase(out);staged.add(out);
                }
            }
        }catch(Exception e){deleteTree(stage);throw e;}
        if(staged.isEmpty()){deleteTree(stage);throw new IOException("बॅकअपमध्ये डेटाबेस आढळले नाहीत.");}

        closeStores(stores);
        ArrayList<File> replaced=new ArrayList<>(),rollback=new ArrayList<>();
        ArrayList<File[]> sidecarBackups=new ArrayList<>();
        try{
            for(File incoming:staged){
                File target=context.getDatabasePath(incoming.getName());
                File old=new File(target.getPath()+".restore-old");
                File fresh=new File(target.getPath()+".restore-new");
                old.delete();fresh.delete();
                File oldCopy=null;
                if(target.exists()){
                    copy(target,old);
                    oldCopy=old;
                }
                copy(incoming,fresh);
                replaced.add(target);
                rollback.add(oldCopy);
                for(String suffix:new String[]{"-wal","-shm"}){
                    File sidecar=new File(target.getPath()+suffix);
                    File saved=new File(sidecar.getPath()+".restore-old");
                    saved.delete();
                    if(sidecar.exists()){
                        moveFile(sidecar,saved);
                        sidecarBackups.add(new File[]{sidecar,saved});
                    }
                }
                if(target.exists()&&!target.delete())throw new IOException("जुना डेटाबेस बदलता आला नाही.");
                if(!fresh.renameTo(target))throw new IOException("नवीन डेटाबेस जागेवर ठेवता आला नाही.");
            }
            for(File old:rollback)if(old!=null)old.delete();
            for(File[] pair:sidecarBackups)pair[1].delete();
        }catch(Exception e){
            for(int i=replaced.size()-1;i>=0;i--){
                File target=replaced.get(i);target.delete();
                File old=rollback.get(i);if(old!=null&&!old.renameTo(target))copy(old,target);
            }
            for(int i=sidecarBackups.size()-1;i>=0;i--){
                File[] pair=sidecarBackups.get(i);
                pair[0].delete();
                if(pair[1].exists()&&!pair[1].renameTo(pair[0]))copy(pair[1],pair[0]);
            }
            throw e;
        }finally{deleteTree(stage);}
        return staged.size();
    }

    private static boolean isDatabaseName(String name){
        return name!=null&&name.startsWith("shivam_")&&name.endsWith(".db")&&name.matches("[A-Za-z0-9_-]+\\.db");
    }
    private static void validatePassword(String password){
        if(password==null||password.length()<8||password.length()>128)throw new IllegalArgumentException("बॅकअप पासवर्ड ८ ते १२८ अक्षरांचा असावा.");
    }
    private static SecretKey derive(String password,byte[] salt)throws Exception{
        PBEKeySpec spec=new PBEKeySpec(password.toCharArray(),salt,ITERATIONS,256);
        try{return new SecretKeySpec(SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded(),"AES");}
        finally{spec.clearPassword();}
    }
    private static void closeStores(List<? extends SQLiteOpenHelper> stores){
        if(stores!=null)for(SQLiteOpenHelper store:stores)if(store!=null)store.close();
    }
    private static void validateDatabase(File file)throws Exception{
        SQLiteDatabase db=SQLiteDatabase.openDatabase(file.getAbsolutePath(),null,SQLiteDatabase.OPEN_READONLY);
        try(Cursor c=db.rawQuery("PRAGMA integrity_check",null)){
            if(!c.moveToFirst()||!"ok".equalsIgnoreCase(c.getString(0)))throw new IOException("बॅकअपमधील डेटाबेसची तपासणी अयशस्वी.");
        }finally{db.close();}
    }
    private static void moveFile(File from,File to)throws IOException{
        if(from.renameTo(to))return;
        copy(from,to);
        if(!from.delete()){to.delete();throw new IOException("डेटाबेसची तात्पुरती फाइल सुरक्षित हलवता आली नाही.");}
    }
    private static void copy(File from,File to)throws IOException{
        try(InputStream in=new FileInputStream(from);OutputStream out=new FileOutputStream(to)){
            byte[] buffer=new byte[8192];int n;while((n=in.read(buffer))!=-1)out.write(buffer,0,n);
            out.flush();
        }
    }
    private static void deleteTree(File file){
        if(file==null||!file.exists())return;
        File[] children=file.listFiles();if(children!=null)for(File child:children)deleteTree(child);
        file.delete();
    }
}
