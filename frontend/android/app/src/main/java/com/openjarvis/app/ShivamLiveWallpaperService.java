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
                // Responsive Reactor: central Earth, four independent orbit rings, one satellite per ring.
                boolean portrait = h > w;
                float cx = portrait ? w * 0.50f : w * 0.29f;
                float cy = portrait ? h * 0.32f : h * 0.49f;
                float r = portrait ? Math.min(w * 0.105f, h * 0.085f) : Math.min(w * 0.115f, h * 0.235f);
                float[] ringRx = {r * 2.02f, r * 1.86f, r * 2.02f, r * 1.86f};
                float[] ringRy = {r * 1.34f, r * 1.52f, r * 1.34f, r * 1.52f};
                float[] ringTilt = {0f, 42f, 90f, 138f};

                // Draw four complete elliptical orbits around the Earth.
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeCap(Paint.Cap.ROUND);
                for (int i = 0; i < 4; i++) {
                    c.save();
                    c.rotate(ringTilt[i], cx, cy);
                    p.setStrokeWidth(Math.max(2f, r * (i == 0 ? 0.030f : 0.018f)));
                    p.setColor(Color.argb(i == 0 ? 225 : 145, 65, 205, 255));
                    c.drawOval(cx - ringRx[i], cy - ringRy[i], cx + ringRx[i], cy + ringRy[i], p);
                    c.restore();
                }

                // Earth stays in the center; no upper crown or lower pedestal is drawn.
                p.setStyle(Paint.Style.FILL);
                p.setShader(new RadialGradient(cx - r * 0.30f, cy - r * 0.34f, r * 1.48f,
                    new int[]{Color.rgb(115, 230, 255), Color.rgb(18, 105, 190), Color.rgb(2, 14, 43)},
                    null, Shader.TileMode.CLAMP));
                c.drawCircle(cx, cy, r, p);
                p.setShader(null);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(Math.max(1.5f, r * 0.025f));
                p.setColor(Color.argb(190, 100, 225, 255));
                c.drawCircle(cx, cy, r, p);

                // Four satellites orbit independently, exactly one on each ring.
                for (int i = 0; i < 4; i++) {
                    float angle = phase * (i % 2 == 0 ? 1.0f : -0.82f) + i * 1.5707963f;
                    float ox = (float) Math.cos(angle) * ringRx[i];
                    float oy = (float) Math.sin(angle) * ringRy[i];
                    double tilt = Math.toRadians(ringTilt[i]);
                    float sx = cx + ox * (float) Math.cos(tilt) - oy * (float) Math.sin(tilt);
                    float sy = cy + ox * (float) Math.sin(tilt) + oy * (float) Math.cos(tilt);
                    float sr = Math.max(4f, r * 0.105f);
                    c.save();
                    c.rotate((float) Math.toDegrees(angle) + ringTilt[i], sx, sy);
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(Math.max(1.2f, sr * 0.22f));
                    p.setColor(Color.argb(220, 95, 225, 255));
                    c.drawLine(sx - sr * 2.5f, sy, sx + sr * 2.5f, sy, p);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(Color.rgb(45, 175, 235));
                    c.drawRoundRect(sx - sr * 2.4f, sy - sr * 0.48f, sx - sr * 0.65f, sy + sr * 0.48f, sr * 0.12f, sr * 0.12f, p);
                    c.drawRoundRect(sx + sr * 0.65f, sy - sr * 0.48f, sx + sr * 2.4f, sy + sr * 0.48f, sr * 0.12f, sr * 0.12f, p);
                    p.setColor(Color.WHITE);
                    c.drawCircle(sx, sy, sr * 0.72f, p);
                    p.setColor(Color.rgb(70, 225, 255));
                    c.drawCircle(sx, sy, sr * 0.42f, p);
                    c.restore();
                }

                // Keep the Glass Panel's information and styling; only place it responsively.
                float panelX = portrait ? w * 0.05f : w * 0.62f;
                float panelTop = portrait ? h * 0.64f : h * 0.20f;
                float panelBottom = portrait ? h * 0.96f : h * 0.80f;
                float panelRight = portrait ? w * 0.95f : w * 0.96f;
                p.setStyle(Paint.Style.FILL);
                p.setColor(Color.argb(170, 8, 28, 54));
                c.drawRoundRect(panelX, panelTop, panelRight, panelBottom, 24, 24, p);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(2);
                p.setColor(Color.argb(190, 70, 210, 255));
                c.drawRoundRect(panelX, panelTop, panelRight, panelBottom, 24, 24, p);
                p.setStyle(Paint.Style.FILL);
                p.setColor(Color.WHITE);
                p.setTextSize(Math.max(20, w * (portrait ? 0.045f : 0.027f)));
                c.drawText("SHIVAM", panelX + 24, panelTop + (panelBottom - panelTop) * 0.18f, p);
                p.setColor(Color.rgb(90, 220, 255));
                p.setTextSize(Math.max(13, w * (portrait ? 0.026f : 0.016f)));
                c.drawText("REACTOR  •  SYSTEM", panelX + 24, panelTop + (panelBottom - panelTop) * 0.34f, p);
                p.setColor(Color.LTGRAY);
                p.setTextSize(Math.max(12, w * (portrait ? 0.023f : 0.014f)));
                c.drawText("BATTERY     " + battery + "%", panelX + 24, panelTop + (panelBottom - panelTop) * 0.54f, p);
                c.drawText(lowPower ? "POWER SAVE  •  ON" : "POWER SAVE  •  READY", panelX + 24, panelTop + (panelBottom - panelTop) * 0.68f, p);
                c.drawText("Tap anywhere to open SHIVAM", panelX + 24, panelTop + (panelBottom - panelTop) * 0.86f, p);
                p.setColor(Color.argb(120, 70, 190, 255));
                c.drawRect(0, h * 0.985f, w, h, p);
            } catch(Exception ignored) { } finally { if(c!=null) try{holder.unlockCanvasAndPost(c);}catch(Exception ignored){} }
        }
        @Override public void onDestroy(){ handler.removeCallbacks(frame); try{unregisterReceiver(powerReceiver);}catch(Exception ignored){} super.onDestroy(); }
    }
}
