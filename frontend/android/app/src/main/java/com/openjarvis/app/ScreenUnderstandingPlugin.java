package com.openjarvis.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.net.Uri;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Rect;
import android.graphics.Matrix;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import android.database.Cursor;
import android.provider.OpenableColumns;
import java.util.ArrayList;
import java.util.List;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.Document;
import org.w3c.dom.Node;
import org.w3c.dom.NodeList;
import android.graphics.pdf.PdfRenderer;
import android.os.ParcelFileDescriptor;
import com.google.mlkit.vision.label.ImageLabel;
import com.google.mlkit.vision.label.ImageLabeler;
import com.google.mlkit.vision.label.ImageLabeling;
import com.google.mlkit.vision.label.defaults.ImageLabelerOptions;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;

import androidx.activity.result.ActivityResult;

import com.getcapacitor.JSObject;
import com.getcapacitor.JSArray;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import com.google.mlkit.vision.text.devanagari.DevanagariTextRecognizerOptions;

@CapacitorPlugin(name = "ScreenUnderstanding")
public class ScreenUnderstandingPlugin extends Plugin {
    private PluginCall pendingCall;
    private BroadcastReceiver resultReceiver;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private Runnable timeout;
    private TextRecognizer imageDevanagariRecognizer;
    private TextRecognizer imageLatinRecognizer;
    private ImageLabeler imageLabeler;
    private PdfRenderer pdfRenderer;
    private ParcelFileDescriptor pdfDescriptor;
    private TextRecognizer pdfDevanagariRecognizer;
    private TextRecognizer pdfLatinRecognizer;
    private final StringBuilder pdfText = new StringBuilder();
    private int pdfPageIndex = 0;
    private int pdfPageCount = 0;
    private int pdfTotalPageCount = 0;
    private boolean capturePdfPageImages = false;
    private final List<String> pdfPageImages = new ArrayList<>();
    private int pdfImageBytes = 0;
    private boolean captureSelectedDrawingImage = false;

    @PluginMethod
    public void captureAndReadScreen(PluginCall call) {
        if (pendingCall != null) {
            call.reject("स्क्रीन वाचण्याची विनंती आधीच सुरू आहे.");
            return;
        }
        MediaProjectionManager manager = (MediaProjectionManager)
                getContext().getSystemService(Context.MEDIA_PROJECTION_SERVICE);
        if (manager == null) {
            call.reject("या Android आवृत्तीत Screen Capture उपलब्ध नाही.");
            return;
        }
        pendingCall = call;
        startActivityForResult(call, manager.createScreenCaptureIntent(), "screenPermissionResult");
    }

    @PluginMethod
    public void pickImageAndRead(PluginCall call) {
        if (pendingCall != null) {
            call.reject("दुसरी वाचन विनंती आधीच सुरू आहे.");
            return;
        }
        pendingCall = call;
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        picker.addCategory(Intent.CATEGORY_OPENABLE);
        picker.setType("image/*");
        try {
            startActivityForResult(call, picker, "imagePermissionResult");
        } catch (Exception e) {
            pendingCall = null;
            call.reject("फोटो निवडता आला नाही: " + e.getMessage());
        }
    }

    @PluginMethod
    public void pickDrawingImageAndRead(PluginCall call) {
        if (pendingCall != null) {
            call.reject("दुसरी वाचन विनंती आधीच सुरू आहे.");
            return;
        }
        pendingCall = call;
        captureSelectedDrawingImage = true;
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        picker.addCategory(Intent.CATEGORY_OPENABLE);
        picker.setType("image/*");
        try {
            startActivityForResult(call, picker, "drawingImagePermissionResult");
        } catch (Exception e) {
            captureSelectedDrawingImage = false;
            pendingCall = null;
            call.reject("Drawing फोटो निवडता आला नाही: " + e.getMessage());
        }
    }

    @PluginMethod
    public void pickTextFileAndRead(PluginCall call) {
        if (pendingCall != null) {
            call.reject("दुसरी वाचन विनंती आधीच सुरू आहे.");
            return;
        }
        pendingCall = call;
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        picker.addCategory(Intent.CATEGORY_OPENABLE);
        picker.setType("*/*");
        picker.putExtra(Intent.EXTRA_MIME_TYPES, new String[] {
                "text/plain", "text/csv", "text/markdown", "text/tab-separated-values",
                "application/json", "application/xml", "text/xml",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        });
        try {
            startActivityForResult(call, picker, "textFileDocumentResult");
        } catch (Exception e) {
            pendingCall = null;
            call.reject("मजकूर फाइल निवडता आली नाही: " + e.getMessage());
        }
    }

    @PluginMethod
    public void pickImageAndDescribe(PluginCall call) {
        if (pendingCall != null) {
            call.reject("दुसरी वाचन विनंती आधीच सुरू आहे.");
            return;
        }
        pendingCall = call;
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        picker.addCategory(Intent.CATEGORY_OPENABLE);
        picker.setType("image/*");
        try {
            startActivityForResult(call, picker, "imageDescriptionResult");
        } catch (Exception e) {
            pendingCall = null;
            call.reject("फोटो निवडता आला नाही: " + e.getMessage());
        }
    }

    @PluginMethod
    public void pickPdfAndRead(PluginCall call) {
        // Include representative page images so scanned/image-only PDFs can
        // still be understood by the vision model when OCR returns no text.
        openPdfPicker(call, true);
    }

    @PluginMethod
    public void pickDrawingPdfAndRead(PluginCall call) {
        openPdfPicker(call, true);
    }

    private void openPdfPicker(PluginCall call, boolean includePageImages) {
        if (pendingCall != null) {
            call.reject("दुसरी वाचन विनंती आधीच सुरू आहे.");
            return;
        }
        pendingCall = call;
        capturePdfPageImages = includePageImages;
        pdfPageImages.clear();
        pdfImageBytes = 0;
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        picker.addCategory(Intent.CATEGORY_OPENABLE);
        picker.setType("application/pdf");
        try {
            startActivityForResult(call, picker,
                    includePageImages ? "drawingPdfDocumentResult" : "pdfDocumentResult");
        } catch (Exception e) {
            pendingCall = null;
            capturePdfPageImages = false;
            call.reject("PDF निवडता आला नाही: " + e.getMessage());
        }
    }

    @ActivityCallback
    private void textFileDocumentResult(PluginCall call, ActivityResult result) {
        if (pendingCall == null) return;
        if (result == null || result.getResultCode() != android.app.Activity.RESULT_OK
                || result.getData() == null || result.getData().getData() == null) {
            finishWithError("फाइल निवडणे रद्द केले.");
            return;
        }
        Uri uri = result.getData().getData();
        String filename = "निवडलेली फाइल";
        try {
            Cursor cursor = getContext().getContentResolver().query(
                    uri, new String[] {OpenableColumns.DISPLAY_NAME}, null, null, null);
            if (cursor != null) {
                try {
                    if (cursor.moveToFirst()) {
                        int column = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                        if (column >= 0) filename = cursor.getString(column);
                    }
                } finally {
                    cursor.close();
                }
            }
            String lowerName = filename.toLowerCase(java.util.Locale.ROOT);
            boolean wordFile = lowerName.endsWith(".docx");
            boolean excelFile = lowerName.endsWith(".xlsx");
            boolean textFile = lowerName.endsWith(".txt") || lowerName.endsWith(".csv")
                    || lowerName.endsWith(".tsv") || lowerName.endsWith(".md")
                    || lowerName.endsWith(".json") || lowerName.endsWith(".xml")
                    || lowerName.endsWith(".log");
            if (!(wordFile || excelFile || textFile)) {
                finishWithError("TXT, CSV, TSV, Markdown, JSON, XML, LOG, DOCX आणि XLSX फाइल समर्थित आहेत. PDF साठी PDF वाचा वापरा.");
                return;
            }
            try (InputStream input = getContext().getContentResolver().openInputStream(uri);
                 ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                if (input == null) throw new IllegalStateException("फाइल उघडता आली नाही.");
                byte[] buffer = new byte[8192];
                int count;
                int total = 0;
                while ((count = input.read(buffer)) != -1) {
                    total += count;
                    if (total > 5 * 1024 * 1024) {
                        throw new IllegalStateException("फाइल 5 MB पेक्षा मोठी आहे. कृपया लहान फाइल निवडा.");
                    }
                    output.write(buffer, 0, count);
                }
                byte[] fileBytes = output.toByteArray();
                String text;
                if (wordFile) {
                    text = extractDocxText(fileBytes);
                } else if (excelFile) {
                    text = extractXlsxText(fileBytes);
                } else {
                    text = new String(fileBytes, StandardCharsets.UTF_8);
                    if (text.startsWith("\uFEFF")) text = text.substring(1);
                    if (text.indexOf('\0') >= 0) {
                        throw new IllegalStateException("ही मजकूर फाइल नाही किंवा तिचे encoding समर्थित नाही.");
                    }
                }
                if (text.trim().isEmpty()) throw new IllegalStateException("फाइलमध्ये वाचण्यासारखा मजकूर नाही किंवा फाइल रिकामी आहे.");
                JSObject response = new JSObject();
                response.put("text", text);
                response.put("filename", filename);
                response.put("message", "फाइल वाचली: " + filename);
                PluginCall pending = pendingCall;
                pendingCall = null;
                pending.resolve(response);
            }
        } catch (Exception e) {
            finishWithError("फाइल वाचता आली नाही: " + e.getMessage());
        }
    }

    @ActivityCallback
    private void drawingPdfDocumentResult(PluginCall call, ActivityResult result) {
        handlePdfDocumentResult(call, result);
    }

    @ActivityCallback
    private void pdfDocumentResult(PluginCall call, ActivityResult result) {
        handlePdfDocumentResult(call, result);
    }

    private void handlePdfDocumentResult(PluginCall call, ActivityResult result) {
        if (pendingCall == null) return;
        if (result == null || result.getResultCode() != android.app.Activity.RESULT_OK
                || result.getData() == null || result.getData().getData() == null) {
            finishWithError("PDF निवडणे रद्द केले.");
            return;
        }
        try {
            Uri uri = result.getData().getData();
            pdfDescriptor = getContext().getContentResolver().openFileDescriptor(uri, "r");
            if (pdfDescriptor == null) throw new IllegalStateException("PDF फाइल उघडता आली नाही.");
            pdfRenderer = new PdfRenderer(pdfDescriptor);
            pdfTotalPageCount = pdfRenderer.getPageCount();
            pdfPageCount = Math.min(pdfTotalPageCount, 25);
            if (pdfPageCount == 0) throw new IllegalStateException("PDF मध्ये पृष्ठे नाहीत.");
            pdfPageIndex = 0;
            pdfText.setLength(0);
            pdfDevanagariRecognizer = TextRecognition.getClient(
                    new DevanagariTextRecognizerOptions.Builder().build());
            pdfLatinRecognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
            timeout = () -> finishWithError("PDF वाचण्यासाठी वेळ लागला. कमी पानांचा किंवा स्पष्ट PDF पुन्हा निवडा.");
            handler.postDelayed(timeout, 180000);
            readNextPdfPage();
        } catch (Exception e) {
            finishWithError("PDF वाचता आला नाही: " + e.getMessage());
        }
    }

    private void readNextPdfPage() {
        if (pendingCall == null || pdfRenderer == null) return;
        if (pdfPageIndex >= pdfPageCount) {
            if (timeout != null) handler.removeCallbacks(timeout);
            String result = pdfText.toString().trim();
            closePdfResources();
            PluginCall call = pendingCall;
            pendingCall = null;
            if (result.isEmpty() && (!capturePdfPageImages || pdfPageImages.isEmpty())) {
                call.reject("PDF मधून वाचता येण्याजोगा मजकूर किंवा प्रतिमा मिळाली नाही.");
                return;
            }
            JSObject response = new JSObject();
            response.put("text", result);
            response.put("message", "PDF मधील मजकूर वाचला.");
            response.put("pagesRead", pdfPageCount);
            response.put("totalPages", pdfTotalPageCount);
            if (capturePdfPageImages) {
                JSArray images = new JSArray();
                for (String image : pdfPageImages) images.put(image);
                response.put("pageImages", images);
            }
            pdfPageImages.clear();
            pdfImageBytes = 0;
            capturePdfPageImages = false;
            call.resolve(response);
            return;
        }
        PdfRenderer.Page page = null;
        try {
            page = pdfRenderer.openPage(pdfPageIndex);
            float scale = Math.min(2f, Math.min(2200f / page.getWidth(), 3000f / page.getHeight()));
            int width = Math.max(1, Math.round(page.getWidth() * scale));
            int height = Math.max(1, Math.round(page.getHeight() * scale));
            Bitmap bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888);
            bitmap.eraseColor(Color.WHITE);
            page.render(bitmap, new Rect(0, 0, width, height), null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
            page.close();
            final int currentPage = pdfPageIndex + 1;
            final Bitmap pageBitmap = bitmap;
            final String[] devanagari = {""};
            final String[] latin = {""};
            final int[] completed = {0};
            Runnable finishPage = () -> {
                completed[0]++;
                if (completed[0] != 2) return;
                if (pdfText.length() > 0) pdfText.append("\n\n");
                pdfText.append("पृष्ठ ").append(currentPage).append("\n");
                if (!devanagari[0].isEmpty()) pdfText.append(devanagari[0]).append("\n");
                if (!latin[0].isEmpty() && !latin[0].equals(devanagari[0])) pdfText.append(latin[0]);
                if (capturePdfPageImages && shouldCapturePdfPage(currentPage)) {

                    String pageImage = encodePdfPageImage(pageBitmap);

                    if (pageImage != null && pdfImageBytes + pageImage.length() <= 1100000) {

                        pdfPageImages.add(pageImage);

                        pdfImageBytes += pageImage.length();

                    }

                }

                pageBitmap.recycle();
                pdfPageIndex++;
                readNextPdfPage();
            };
            InputImage input = InputImage.fromBitmap(pageBitmap, 0);
            pdfDevanagariRecognizer.process(input)
                    .addOnSuccessListener(value -> devanagari[0] = value.getText())
                    .addOnCompleteListener(task -> finishPage.run());
            pdfLatinRecognizer.process(input)
                    .addOnSuccessListener(value -> latin[0] = value.getText())
                    .addOnCompleteListener(task -> finishPage.run());
        } catch (Exception e) {
            if (page != null) page.close();
            finishWithError("PDF पृष्ठ वाचताना त्रुटी: " + e.getMessage());
        }
    }

    private boolean shouldCapturePdfPage(int pageNumber) {


        int middle = (pdfPageCount + 1) / 2;


        return pageNumber == 1 || pageNumber == middle || pageNumber == pdfPageCount;


    }



    private String encodePdfPageImage(Bitmap source) {


        Bitmap scaled = null;


        try {


            float factor = Math.min(1f, 1100f / Math.max(source.getWidth(), source.getHeight()));


            int width = Math.max(1, Math.round(source.getWidth() * factor));


            int height = Math.max(1, Math.round(source.getHeight() * factor));


            scaled = Bitmap.createScaledBitmap(source, width, height, true);


            ByteArrayOutputStream output = new ByteArrayOutputStream();


            if (!scaled.compress(Bitmap.CompressFormat.JPEG, 48, output)) return null;


            byte[] bytes = output.toByteArray();


            if (bytes.length > 260000) return null;


            return "data:image/jpeg;base64," + Base64.encodeToString(bytes, Base64.NO_WRAP);


        } catch (Exception ignored) {


            return null;


        } finally {


            if (scaled != null && scaled != source && !scaled.isRecycled()) scaled.recycle();


        }


    }



    private void closePdfResources() {
        if (pdfDevanagariRecognizer != null) { pdfDevanagariRecognizer.close(); pdfDevanagariRecognizer = null; }
        if (pdfLatinRecognizer != null) { pdfLatinRecognizer.close(); pdfLatinRecognizer = null; }
        if (pdfRenderer != null) { try { pdfRenderer.close(); } catch (Exception ignored) {} pdfRenderer = null; }
        if (pdfDescriptor != null) { try { pdfDescriptor.close(); } catch (Exception ignored) {} pdfDescriptor = null; }
    }

    @ActivityCallback
    private void imageDescriptionResult(PluginCall call, ActivityResult result) {
        if (pendingCall == null) return;
        if (result == null || result.getResultCode() != android.app.Activity.RESULT_OK
                || result.getData() == null || result.getData().getData() == null) {
            finishWithError("फोटो निवडणे रद्द केले.");
            return;
        }
        Uri selectedUri = result.getData().getData();
        try {
            InputImage image = InputImage.fromFilePath(getContext(), selectedUri);
            imageLabeler = ImageLabeling.getClient(ImageLabelerOptions.DEFAULT_OPTIONS);
            timeout = () -> finishWithError("फोटोचे विश्लेषण करण्यासाठी वेळ लागला. पुन्हा प्रयत्न करा.");
            handler.postDelayed(timeout, 20000);
            imageLabeler.process(image)
                    .addOnSuccessListener(labels -> {
                        if (timeout != null) handler.removeCallbacks(timeout);
                        StringBuilder description = new StringBuilder();
                        for (ImageLabel label : labels) {
                            if (label.getConfidence() >= 0.45f) {
                                if (description.length() > 0) description.append("\n");
                                description.append(label.getText()).append(" (")
                                        .append(Math.round(label.getConfidence() * 100)).append("%)");
                            }
                        }
                        String selectedImage = null;
                        try { selectedImage = encodeSelectedImage(selectedUri); } catch (Exception ignored) {}
                        closeImageLabeler();
                        PluginCall pending = pendingCall;
                        pendingCall = null;
                        if (pending == null) return;
                        if (description.length() == 0 && selectedImage == null) {
                            pending.reject("फोटोतील वस्तू किंवा दृश्य ओळखता आले नाही.");
                            return;
                        }
                        JSObject response = new JSObject();
                        response.put("text", description.length() == 0 ? "फोटो प्रतिमा प्रत्यक्ष पाहून विश्लेषण करा." : description.toString());
                        response.put("message", "फोटोचे दृश्य आणि प्रतिमा विश्लेषणासाठी जोडली.");
                        if (selectedImage != null) {
                            JSArray images = new JSArray();
                            images.put(selectedImage);
                            response.put("pageImages", images);
                        }
                        pending.resolve(response);
                    })
                    .addOnFailureListener(error -> finishWithError("फोटोचे विश्लेषण करता आले नाही: " + error.getMessage()));
        } catch (Exception e) {
            closeImageLabeler();
            finishWithError("फोटो उघडता आला नाही: " + e.getMessage());
        }
    }

    @ActivityCallback
    private void drawingImagePermissionResult(PluginCall call, ActivityResult result) {
        imagePermissionResult(call, result);
    }

    @ActivityCallback
    private void imagePermissionResult(PluginCall call, ActivityResult result) {
        if (pendingCall == null) return;
        if (result == null || result.getResultCode() != android.app.Activity.RESULT_OK
                || result.getData() == null || result.getData().getData() == null) {
            finishWithError("फोटो निवडणे रद्द केले.");
            return;
        }
        Uri uri = result.getData().getData();
        try {
            InputImage image = InputImage.fromFilePath(getContext(), uri);
            imageDevanagariRecognizer = TextRecognition.getClient(
                    new DevanagariTextRecognizerOptions.Builder().build());
            imageLatinRecognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
            final String[] devanagariText = {""};
            final String[] latinText = {""};
            final boolean[] success = {false};
            final int[] completed = {0};
            Runnable combine = () -> {
                completed[0]++;
                if (completed[0] != 2) return;
                if (timeout != null) handler.removeCallbacks(timeout);
                String text = (devanagariText[0] + "\n" + latinText[0]).trim();
                closeImageRecognizers();
                PluginCall pending = pendingCall;
                pendingCall = null;
                if (pending == null) return;
                String selectedImage = null;
                try { selectedImage = encodeSelectedImage(uri); } catch (Exception ignored) {}
                boolean isDrawing = captureSelectedDrawingImage;
                captureSelectedDrawingImage = false;
                if ((!success[0] || text.isEmpty()) && selectedImage == null) {
                    pending.reject("फोटोमध्ये वाचता येण्याजोगा मजकूर किंवा प्रतिमा मिळाली नाही.");
                    return;
                }
                if (isDrawing && selectedImage == null) {
                    pending.reject("Drawing प्रतिमा तयार करता आली नाही. कमी आकाराचा फोटो निवडा.");
                    return;
                }
                JSObject response = new JSObject();
                response.put("text", text);
                response.put("message", isDrawing ? "Drawing फोटो वाचला; प्रतिमा विश्लेषणासाठी जोडली." : "फोटोवरील मजकूर व प्रतिमा विश्लेषणासाठी जोडली.");
                if (selectedImage != null) {
                    JSArray images = new JSArray();
                    images.put(selectedImage);
                    response.put("pageImages", images);
                }
                pending.resolve(response);
            };
            imageDevanagariRecognizer.process(image)
                    .addOnSuccessListener(value -> { devanagariText[0] = value.getText(); success[0] = true; })
                    .addOnCompleteListener(task -> combine.run());
            imageLatinRecognizer.process(image)
                    .addOnSuccessListener(value -> { latinText[0] = value.getText(); success[0] = true; })
                    .addOnCompleteListener(task -> combine.run());
            timeout = () -> finishWithError("फोटोमधील मजकूर वाचण्यासाठी वेळ लागला. पुन्हा प्रयत्न करा.");
            handler.postDelayed(timeout, 20000);
        } catch (Exception e) {
            closeImageRecognizers();
            finishWithError("फोटो वाचता आला नाही: " + e.getMessage());
        }
    }

    @ActivityCallback
    private void screenPermissionResult(PluginCall call, ActivityResult result) {
        if (pendingCall == null) return;
        if (result == null || result.getResultCode() != android.app.Activity.RESULT_OK
                || result.getData() == null) {
            finishWithError("तुम्ही स्क्रीन पाहण्याची परवानगी दिली नाही.");
            return;
        }

        registerResultReceiver();
        Intent service = new Intent(getContext(), ShivamScreenCaptureService.class);
        service.putExtra(ShivamScreenCaptureService.EXTRA_RESULT_CODE, result.getResultCode());
        service.putExtra(ShivamScreenCaptureService.EXTRA_RESULT_DATA, result.getData());
        try {
            if (Build.VERSION.SDK_INT >= 26) getContext().startForegroundService(service);
            else getContext().startService(service);
            timeout = () -> finishWithError("स्क्रीनमधील मजकूर वाचण्यासाठी वेळ लागला. पुन्हा प्रयत्न करा.");
            handler.postDelayed(timeout, 20000);
        } catch (Exception e) {
            finishWithError("Screen Capture सुरू करता आले नाही: " + e.getMessage());
        }
    }

    private void registerResultReceiver() {
        resultReceiver = new BroadcastReceiver() {
            @Override public void onReceive(Context context, Intent intent) {
                if (timeout != null) handler.removeCallbacks(timeout);
                String text = intent.getStringExtra(ShivamScreenCaptureService.EXTRA_TEXT);
                boolean ok = intent.getBooleanExtra(ShivamScreenCaptureService.EXTRA_SUCCESS, false);
                unregisterResultReceiver();
                PluginCall call = pendingCall;
                pendingCall = null;
                if (call == null) return;
                if (!ok) {
                    call.reject(text == null ? "स्क्रीन वाचता आली नाही." : text);
                    return;
                }
                JSObject response = new JSObject();
                response.put("text", text == null ? "" : text);
                response.put("message", "स्क्रीनवरील मजकूर वाचला.");
                call.resolve(response);
            }
        };
        IntentFilter filter = new IntentFilter(ShivamScreenCaptureService.ACTION_RESULT);
        if (Build.VERSION.SDK_INT >= 33) getContext().registerReceiver(resultReceiver, filter, Context.RECEIVER_NOT_EXPORTED);
        else getContext().registerReceiver(resultReceiver, filter);
    }

    private Map<String, byte[]> unzipOfficeFile(byte[] bytes) throws Exception {
        Map<String, byte[]> entries = new HashMap<>();
        int total = 0;
        try (ZipInputStream zip = new ZipInputStream(new ByteArrayInputStream(bytes))) {
            ZipEntry entry;
            byte[] buffer = new byte[8192];
            while ((entry = zip.getNextEntry()) != null) {
                if (entry.isDirectory()) continue;
                ByteArrayOutputStream output = new ByteArrayOutputStream();
                int count;
                while ((count = zip.read(buffer)) != -1) {
                    total += count;
                    if (total > 15 * 1024 * 1024) {
                        throw new IllegalStateException("Office फाइलचा उघडलेला आकार 15 MB पेक्षा मोठा आहे.");
                    }
                    output.write(buffer, 0, count);
                }
                entries.put(entry.getName(), output.toByteArray());
            }
        }
        return entries;
    }

    private Document parseOfficeXml(byte[] bytes) throws Exception {
        DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
        factory.setNamespaceAware(true);
        factory.setExpandEntityReferences(false);
        try { factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true); } catch (Exception ignored) {}
        try { factory.setFeature("http://xml.org/sax/features/external-general-entities", false); } catch (Exception ignored) {}
        try { factory.setFeature("http://xml.org/sax/features/external-parameter-entities", false); } catch (Exception ignored) {}
        return factory.newDocumentBuilder().parse(new ByteArrayInputStream(bytes));
    }

    private String extractDocxText(byte[] bytes) throws Exception {
        Map<String, byte[]> entries = unzipOfficeFile(bytes);
        byte[] documentXml = entries.get("word/document.xml");
        if (documentXml == null) throw new IllegalStateException("Word कागदपत्राचा मुख्य मजकूर सापडला नाही.");
        Document document = parseOfficeXml(documentXml);
        NodeList paragraphs = document.getElementsByTagNameNS("*", "p");
        StringBuilder result = new StringBuilder();
        for (int i = 0; i < paragraphs.getLength(); i++) {
            NodeList words = ((org.w3c.dom.Element) paragraphs.item(i)).getElementsByTagNameNS("*", "t");
            StringBuilder line = new StringBuilder();
            for (int j = 0; j < words.getLength(); j++) line.append(words.item(j).getTextContent());
            if (line.length() > 0) {
                if (result.length() > 0) result.append("\n");
                result.append(line);
            }
            if (result.length() > 50000) break;
        }
        return result.toString();
    }

    private String extractXlsxText(byte[] bytes) throws Exception {
        Map<String, byte[]> entries = unzipOfficeFile(bytes);
        List<String> sharedStrings = new ArrayList<>();
        byte[] sharedXml = entries.get("xl/sharedStrings.xml");
        if (sharedXml != null) {
            NodeList items = parseOfficeXml(sharedXml).getElementsByTagNameNS("*", "si");
            for (int i = 0; i < items.getLength(); i++) sharedStrings.add(items.item(i).getTextContent());
        }
        List<String> sheets = new ArrayList<>();
        for (String name : entries.keySet()) {
            if (name.matches("xl/worksheets/sheet[0-9]+\\.xml")) sheets.add(name);
        }
        Collections.sort(sheets);
        StringBuilder result = new StringBuilder();
        for (int sheetIndex = 0; sheetIndex < sheets.size(); sheetIndex++) {
            if (result.length() > 0) result.append("\n");
            result.append("Sheet ").append(sheetIndex + 1).append("\n");
            Document sheet = parseOfficeXml(entries.get(sheets.get(sheetIndex)));
            NodeList rows = sheet.getElementsByTagNameNS("*", "row");
            for (int rowIndex = 0; rowIndex < rows.getLength(); rowIndex++) {
                NodeList cells = ((org.w3c.dom.Element) rows.item(rowIndex)).getElementsByTagNameNS("*", "c");
                List<String> values = new ArrayList<>();
                for (int cellIndex = 0; cellIndex < cells.getLength(); cellIndex++) {
                    org.w3c.dom.Element cell = (org.w3c.dom.Element) cells.item(cellIndex);
                    String reference = cell.getAttribute("r");
                    String type = cell.getAttribute("t");
                    NodeList valueNodes = cell.getElementsByTagNameNS("*", "v");
                    String value = valueNodes.getLength() > 0 ? valueNodes.item(0).getTextContent() : "";
                    if ("s".equals(type) && !value.isEmpty()) {
                        try {
                            int sharedIndex = Integer.parseInt(value);
                            value = sharedIndex >= 0 && sharedIndex < sharedStrings.size() ? sharedStrings.get(sharedIndex) : "";
                        } catch (NumberFormatException ignored) { value = ""; }
                    } else if ("inlineStr".equals(type)) {
                        value = cell.getTextContent();
                    }
                    if (!value.isEmpty()) values.add((reference.isEmpty() ? "" : reference + ": ") + value);
                }
                if (!values.isEmpty()) {
                    result.append(android.text.TextUtils.join(" | ", values)).append("\n");
                }
                if (result.length() > 50000) return result.substring(0, 50000);
            }
        }
        return result.toString();
    }

    private String encodeSelectedImage(Uri uri) throws Exception {
        if (uri == null) return null;
        try (InputStream stream = getContext().getContentResolver().openInputStream(uri)) {
            if (stream == null) return null;
            Bitmap bitmap = BitmapFactory.decodeStream(stream);
            if (bitmap == null) return null;
            try {
                return encodePdfPageImage(bitmap);
            } finally {
                bitmap.recycle();
            }
        }
    }

    private void closeImageLabeler() {
        if (imageLabeler != null) { imageLabeler.close(); imageLabeler = null; }
    }

    private void closeImageRecognizers() {
        if (imageDevanagariRecognizer != null) { imageDevanagariRecognizer.close(); imageDevanagariRecognizer = null; }
        if (imageLatinRecognizer != null) { imageLatinRecognizer.close(); imageLatinRecognizer = null; }
    }

    private void finishWithError(String message) {
        closeImageRecognizers();
        closeImageLabeler();
        closePdfResources();
        pdfPageImages.clear();
        pdfImageBytes = 0;
        capturePdfPageImages = false;
        captureSelectedDrawingImage = false;
        if (timeout != null) handler.removeCallbacks(timeout);
        try {
            getContext().stopService(new Intent(getContext(), ShivamScreenCaptureService.class));
        } catch (Exception ignored) {}
        unregisterResultReceiver();
        PluginCall call = pendingCall;
        pendingCall = null;
        if (call != null) call.reject(message);
    }

    private void unregisterResultReceiver() {
        if (resultReceiver != null) {
            try { getContext().unregisterReceiver(resultReceiver); } catch (Exception ignored) {}
            resultReceiver = null;
        }
    }

    @Override
    protected void handleOnDestroy() {
        if (timeout != null) handler.removeCallbacks(timeout);
        unregisterResultReceiver();
        closeImageRecognizers();
        closeImageLabeler();
        closePdfResources();
        if (pendingCall != null) {
            pendingCall.reject("SHIVAM बंद झाले.");
            pendingCall = null;
        }
        super.handleOnDestroy();
    }
}
