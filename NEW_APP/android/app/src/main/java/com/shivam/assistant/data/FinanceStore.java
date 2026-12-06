package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.text.ParsePosition;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/** Private offline-first income and expense ledger. */
public final class FinanceStore extends SQLiteOpenHelper {
    private static final String DB="shivam_finance.db";
    public static final class Entry {
        public final long id, createdAt;
        public final String type, category, note, date;
        public final double amount;
        Entry(long id,String type,double amount,String category,String note,String date,long createdAt){
            this.id=id;this.type=type;this.amount=amount;this.category=category;this.note=note;this.date=date;this.createdAt=createdAt;
        }
    }
    public static final class Summary {
        public final int count; public final double income,expense,balance;
        Summary(int count,double income,double expense){this.count=count;this.income=income;this.expense=expense;this.balance=income-expense;}
    }
    public FinanceStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE finance_entries(id INTEGER PRIMARY KEY AUTOINCREMENT,type TEXT NOT NULL CHECK(type IN ('income','expense')),amount REAL NOT NULL CHECK(amount>0),category TEXT NOT NULL,note TEXT NOT NULL DEFAULT '',date TEXT NOT NULL,created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX finance_date_idx ON finance_entries(date DESC,id DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    public synchronized long create(String type,double amount,String category,String note,String date){
        validate(type,amount,category,note,date);ContentValues v=values(type,amount,category,note,date);
        v.put("created_at",System.currentTimeMillis());return getWritableDatabase().insertOrThrow("finance_entries",null,v);
    }
    public synchronized boolean update(long id,String type,double amount,String category,String note,String date){
        validate(type,amount,category,note,date);return getWritableDatabase().update("finance_entries",values(type,amount,category,note,date),"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("finance_entries","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Entry> list(String filter,int limit){
        String where=null;if("income".equals(filter)||"expense".equals(filter))where="type=?";
        ArrayList<Entry> out=new ArrayList<>();String[] args=where==null?null:new String[]{filter};
        try(Cursor c=getReadableDatabase().query("finance_entries",new String[]{"id","type","amount","category","note","date","created_at"},where,args,null,null,null,"date DESC,id DESC",String.valueOf(Math.max(1,Math.min(2000,limit))))){
            while(c.moveToNext())out.add(new Entry(c.getLong(0),c.getString(1),c.getDouble(2),c.getString(3),c.getString(4),c.getString(5),c.getLong(6)));
        }return out;
    }
    public synchronized Summary summary(){
        int count=0;double income=0,expense=0;
        try(Cursor c=getReadableDatabase().rawQuery("SELECT COUNT(*),COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE 0 END),0),COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END),0) FROM finance_entries",null)){
            if(c.moveToFirst()){count=c.getInt(0);income=c.getDouble(1);expense=c.getDouble(2);}
        }return new Summary(count,income,expense);
    }
    private static ContentValues values(String type,double amount,String category,String note,String date){
        ContentValues v=new ContentValues();v.put("type",type);v.put("amount",amount);v.put("category",category.trim());v.put("note",note==null?"":note.trim());v.put("date",date.trim());return v;
    }
    private static void validate(String type,double amount,String category,String note,String date){
        if(!"income".equals(type)&&!"expense".equals(type))throw new IllegalArgumentException("उत्पन्न किंवा खर्च निवडा.");
        if(Double.isNaN(amount)||Double.isInfinite(amount)||amount<=0||amount>1000000000d)throw new IllegalArgumentException("रक्कम ० पेक्षा जास्त आणि मर्यादेत असावी.");
        if(category==null||category.trim().isEmpty()||category.trim().length()>100)throw new IllegalArgumentException("वर्ग आवश्यक आहे (कमाल १०० अक्षरे).");
        if(note!=null&&note.length()>2000)throw new IllegalArgumentException("नोंद खूप मोठी आहे.");
        if(date==null||!validDate(date.trim()))throw new IllegalArgumentException("तारीख yyyy-MM-dd स्वरूपात द्या.");
    }
    private static boolean validDate(String value){
        SimpleDateFormat f=new SimpleDateFormat("yyyy-MM-dd",Locale.US);f.setLenient(false);
        ParsePosition p=new ParsePosition(0);Date d=f.parse(value,p);return d!=null&&p.getIndex()==value.length();
    }
}
