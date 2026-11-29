package com.openjarvis.app;

import android.graphics.*;
import android.os.*;
import android.service.wallpaper.WallpaperService;
import android.view.SurfaceHolder;
import android.content.*;
import android.os.BatteryManager;
import android.graphics.Paint;

public class ShivamLiveWallpaperService extends WallpaperService {
    @Override public Engine onCreateEngine() { return new ReactorEngine(); }

    private final class ReactorEngine extends Engine {
        private final Handler handler = new Handler(Looper.getMainLooper());
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private boolean visible = false, lowPower = false;
        private float phase = 0f;
        private int battery = 100;
        private final Runnable frame = new Runnable() {
            @Override public void run() {
                drawFrame();
                if (visible && !lowPower) {
                    phase += 0.018f;
                    handler.postDelayed(this, 80L);
                }
            }
        };
        private final BroadcastReceiver powerReceiver = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent i) {
                if (Intent.ACTION_BATTERY_CHANGED.equals(i.getAction())) {
                    int level=i.getIntExtra(BatteryManager.EXTRA_LEVEL,100);
                    int scale=i.getIntExtra(BatteryManager.EXTRA_SCALE,100);
                    battery=scale>0?Math.round(level*100f/scale):100;
                    lowPower=battery<=25 || (android.os.Build.VERSION.SDK_INT>=21 &&
                        ((android.os.PowerManager)getSystemService(POWER_SERVICE)).isPowerSaveMode());
                } else if (PowerManager.ACTION_POWER_SAVE_MODE_CHANGED.equals(i.getAction())) {
                    lowPower=battery<=25 || ((PowerManager)getSystemService(POWER_SERVICE)).isPowerSaveMode();
                }
                schedule();
            }
        };

        ReactorEngine() {
            IntentFilter f=new IntentFilter(Intent.ACTION_BATTERY_CHANGED);
            f.addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED);
            registerReceiver(powerReceiver,f);
            Intent sticky=registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
            if(sticky!=null) powerReceiver.onReceive(ShivamLiveWallpaperService.this,sticky);
        }
        @Override public void onVisibilityChanged(boolean v) { visible=v; schedule(); }
        @Override public void onSurfaceChanged(SurfaceHolder h,int f,int w,int he) { super.onSurfaceChanged(h,f,w,he); drawFrame(); }
        @Override public void onSurfaceDestroyed(SurfaceHolder h) { visible=false; handler.removeCallbacks(frame); super.onSurfaceDestroyed(h); }
        @Override public void onTouchEvent(android.view.MotionEvent e) {
            if(e.getAction()==android.view.MotionEvent.ACTION_UP) {
                try {
                    Intent launch=getPackageManager().getLaunchIntentForPackage(getPackageName());
                    if(launch!=null){ launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); startActivity(launch); }
                } catch(Exception ignored) {}
            }
            super.onTouchEvent(e);
        }
        private void schedule(){ handler.removeCallbacks(frame); if(visible){ drawFrame(); if(!lowPower) handler.postDelayed(frame,80L); } }
        private void drawFrame() {
            SurfaceHolder holder=getSurfaceHolder();
            Canvas c=null;
            try {
                c=holder.lockCanvas();
                if(c==null)return;
                int w=c.getWidth(), h=c.getHeight();
                c.drawColor(Color.rgb(2,8,22));
                // Keep Earth and its pedestal together inside the orbit ring.
                float cx=w*0.34f, cy=h*0.49f;
                float r=Math.min(w*0.145f,h*0.245f);
                float ringRx=r*2.02f, ringRy=r*1.52f;

                // Outer orbit is drawn first so the Earth and pedestal sit inside it.
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(Math.max(2f,r*.035f));
                p.setColor(Color.argb(210,75,218,255));
                c.save();
                c.rotate(lowPower?0:phase*24,cx,cy);
                c.drawOval(cx-ringRx,cy-ringRy,cx+ringRx,cy+ringRy,p);
                c.restore();
                p.setStrokeWidth(Math.max(1f,r*.012f));
                p.setColor(Color.argb(100,70,190,255));
                c.drawOval(cx-r*1.82f,cy-r*1.34f,cx+r*1.82f,cy+r*1.34f,p);

                // Globe.
                p.setStyle(Paint.Style.FILL);
                p.setShader(new RadialGradient(cx-r*.28f,cy-r*.32f,r*1.5f,
                    new int[]{Color.rgb(90,220,255),Color.rgb(12,83,160),Color.rgb(2,14,43)},null,Shader.TileMode.CLAMP));
                c.drawCircle(cx,cy-r*.12f,r,p);
                p.setShader(null);

                // Upper crown/base is aligned above the Earth, balanced with the lower pedestal.
                float upperBaseTop=cy-r*1.06f, upperBaseBottom=cy-r*.81f;
                p.setColor(Color.argb(205,5,52,91));
                c.drawRoundRect(cx-r*.72f,upperBaseTop,cx+r*.72f,upperBaseBottom,r*.12f,r*.12f,p);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(Math.max(2f,r*.022f));
                p.setColor(Color.argb(220,75,218,255));
                c.drawRoundRect(cx-r*.72f,upperBaseTop,cx+r*.72f,upperBaseBottom,r*.12f,r*.12f,p);
                p.setStyle(Paint.Style.FILL);
                p.setColor(Color.argb(155,0,190,255));
                c.drawRoundRect(cx-r*.84f,upperBaseBottom-r*.035f,cx+r*.84f,upperBaseBottom+r*.045f,r*.07f,r*.07f,p);

                // Pedestal is visually attached to the globe and remains within the ring.
                float baseTop=cy+r*.70f, baseBottom=cy+r*1.04f;
                p.setColor(Color.argb(210,5,52,91));
                c.drawRoundRect(cx-r*.88f,baseTop,cx+r*.88f,baseBottom,r*.13f,r*.13f,p);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(Math.max(2f,r*.025f));
                p.setColor(Color.argb(220,75,218,255));
                c.drawRoundRect(cx-r*.88f,baseTop,cx+r*.88f,baseBottom,r*.13f,r*.13f,p);
                p.setStyle(Paint.Style.FILL);
                p.setColor(Color.argb(170,0,190,255));
                c.drawRoundRect(cx-r*1.02f,baseBottom-r*.05f,cx+r*1.02f,baseBottom+r*.09f,r*.08f,r*.08f,p);

                float panelX=w*.62f;
                p.setColor(Color.argb(170,8,28,54)); c.drawRoundRect(panelX,h*.20f,w*.96f,h*.80f,24,24,p);
                p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(2); p.setColor(Color.argb(190,70,210,255));
                c.drawRoundRect(panelX,h*.20f,w*.96f,h*.80f,24,24,p); p.setStyle(Paint.Style.FILL);
                p.setColor(Color.WHITE); p.setTextSize(Math.max(20,w*.027f)); c.drawText("SHIVAM",panelX+24,h*.31f,p);
                p.setColor(Color.rgb(90,220,255)); p.setTextSize(Math.max(13,w*.016f)); c.drawText("REACTOR  •  SYSTEM",panelX+24,h*.38f,p);
                p.setColor(Color.LTGRAY); p.setTextSize(Math.max(12,w*.014f));
                c.drawText("BATTERY     "+battery+"%",panelX+24,h*.49f,p);
                c.drawText(lowPower?"POWER SAVE  •  ON":"POWER SAVE  •  READY",panelX+24,h*.57f,p);
                c.drawText("Tap anywhere to open SHIVAM",panelX+24,h*.70f,p);
                p.setColor(Color.argb(120,70,190,255)); c.drawRect(0,h*.94f,w,h,p);
            } catch(Exception ignored) { } finally { if(c!=null) try{holder.unlockCanvasAndPost(c);}catch(Exception ignored){} }
        }
        @Override public void onDestroy(){ handler.removeCallbacks(frame); try{unregisterReceiver(powerReceiver);}catch(Exception ignored){} super.onDestroy(); }
    }
}
