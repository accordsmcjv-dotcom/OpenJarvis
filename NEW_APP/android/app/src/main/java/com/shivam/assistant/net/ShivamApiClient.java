package com.shivam.assistant.net;

import android.os.Handler;
import android.os.Looper;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Small HTTPS-only JSON client. Never logs request bodies, tokens, or provider secrets. */
public final class ShivamApiClient {
    public interface Callback {
        void onSuccess(int status, JSONObject body);
        void onError(String message);
    }

    private static final ExecutorService IO = Executors.newFixedThreadPool(3);
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private final String baseUrl;
    private final String sessionToken;

    public static String validateBaseUrl(String value) {
        if(value==null||value.trim().isEmpty()||value.length()>2048)
            throw new IllegalArgumentException("फक्त सुरक्षित HTTPS सर्व्हर पत्ता वापरा.");
        try {
            URI uri=new URI(value.trim());
            if(!"https".equalsIgnoreCase(uri.getScheme())||uri.getHost()==null||uri.getHost().trim().isEmpty()
                    ||uri.getUserInfo()!=null||uri.getQuery()!=null||uri.getFragment()!=null)
                throw new IllegalArgumentException("फक्त सुरक्षित HTTPS सर्व्हर पत्ता वापरा.");
            return uri.toASCIIString().replaceAll("/+$", "");
        } catch(java.net.URISyntaxException invalid) {
            throw new IllegalArgumentException("सर्व्हर पत्ता अवैध आहे.");
        }
    }
    public static void validatePath(String path) {
        if(path==null||!path.startsWith("/v1/")||path.contains("..")||path.contains("\\\\")
                ||path.contains("?")||path.contains("#"))
            throw new IllegalArgumentException("अवैध API मार्ग.");
    }
    public ShivamApiClient(String baseUrl, String sessionToken) {
        this.baseUrl=validateBaseUrl(baseUrl);
        this.sessionToken = sessionToken == null ? "" : sessionToken;
    }

    public void get(String path, Callback callback) { request("GET", path, null, callback); }
    public void post(String path, JSONObject payload, Callback callback) {
        request("POST", path, payload, callback);
    }

    private void request(String method, String path, JSONObject payload, Callback callback) {
        if(callback==null)return;
        try { validatePath(path); }
        catch(IllegalArgumentException invalid) {
            MAIN.post(() -> callback.onError(invalid.getMessage()));
            return;
        }
        IO.execute(() -> {
            HttpURLConnection connection = null;
            try {
                URL url = new URL(baseUrl + path);
                connection = (HttpURLConnection) url.openConnection();
                connection.setInstanceFollowRedirects(false);
                connection.setRequestMethod(method);
                connection.setConnectTimeout(12000);
                connection.setReadTimeout(45000);
                connection.setRequestProperty("Accept", "application/json");
                if (!sessionToken.isEmpty()) {
                    connection.setRequestProperty("Authorization", "Bearer " + sessionToken);
                }
                if (payload != null) {
                    connection.setDoOutput(true);
                    connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                    byte[] bytes = payload.toString().getBytes(StandardCharsets.UTF_8);
                    try (OutputStream out = connection.getOutputStream()) { out.write(bytes); }
                }
                int status = connection.getResponseCode();
                InputStream stream = status >= 400 ? connection.getErrorStream() : connection.getInputStream();
                StringBuilder response = new StringBuilder();
                if (stream != null) {
                    try (BufferedReader reader = new BufferedReader(
                            new InputStreamReader(stream, StandardCharsets.UTF_8))) {
                        String line;
                        while ((line = reader.readLine()) != null && response.length() < 1_000_000) {
                            response.append(line);
                        }
                    }
                }
                JSONObject body = response.length() == 0 ? new JSONObject() : new JSONObject(response.toString());
                if (status >= 200 && status < 300) {
                    MAIN.post(() -> callback.onSuccess(status, body));
                } else {
                    String message = body.optString("error", "सर्व्हर त्रुटी: " + status);
                    MAIN.post(() -> callback.onError(message));
                }
            } catch (Exception error) {
                MAIN.post(() -> callback.onError("सर्व्हरशी जोडणी झाली नाही. नेटवर्क व HTTPS पत्ता तपासा."));
            } finally {
                if (connection != null) connection.disconnect();
            }
        });
    }
}
