package com.openjarvis.app;

import android.content.Intent;
import android.net.Uri;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/** Opens turn-by-turn directions in Google Maps or another installed maps app. */
@CapacitorPlugin(name = "ShivamNavigation")
public class ShivamNavigationPlugin extends Plugin {
    @PluginMethod
    public void startNavigation(PluginCall call) {
        String origin = call.getString("origin", "").trim();
        String destination = call.getString("destination");
        String mode = call.getString("mode", "car");
        String waypoints = call.getString("waypoints", "").trim();
        if (destination == null || destination.trim().isEmpty()) {
            call.reject("कृपया जाण्याचे ठिकाण भरा.");
            return;
        }
        String travelMode;
        switch (mode) {
            case "bike": travelMode = "bicycling"; break;
            case "walk": travelMode = "walking"; break;
            case "bus":
            case "train": travelMode = "transit"; break;
            case "flight": travelMode = null; break;
            default: travelMode = "driving";
        }
        try {
            Uri.Builder builder = Uri.parse("https://www.google.com/maps/dir/").buildUpon()
                .appendQueryParameter("api", "1")
                .appendQueryParameter("destination", destination.trim());
            if (!origin.isEmpty()) builder.appendQueryParameter("origin", origin);
            if (!waypoints.isEmpty()) builder.appendQueryParameter("waypoints", waypoints);
            if (travelMode != null) builder.appendQueryParameter("travelmode", travelMode);
            Uri uri = builder.build();
            Intent intent = new Intent(Intent.ACTION_VIEW, uri);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (intent.resolveActivity(getContext().getPackageManager()) == null) {
                call.reject("या फोनमध्ये नकाशा उघडण्यासाठी अॅप उपलब्ध नाही.");
                return;
            }
            getContext().startActivity(intent);
            call.resolve();
        } catch (Exception error) {
            call.reject("मार्गदर्शन सुरू करता आले नाही.", error);
        }
    }
}
