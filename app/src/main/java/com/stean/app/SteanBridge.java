package com.stean.app;

import android.Manifest;
import android.content.ComponentName;
import android.content.ContentValues;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import android.widget.Toast;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import org.json.JSONObject;
import org.json.JSONArray;

public class SteanBridge {
    private final MainActivity act;
    private final WebView web;
    private final Handler h = new Handler(Looper.getMainLooper());
    private SpeechRecognizer sr;
    private final WakeWord wake;
    private android.speech.tts.TextToSpeech tts;
    private boolean ttsReady;

    SteanBridge(MainActivity a, WebView w) {
        act = a;
        web = w;
        wake = new WakeWord(a.getApplicationContext(), w);
        tts = new android.speech.tts.TextToSpeech(a.getApplicationContext(),
                status -> {
                    ttsReady = status == android.speech.tts.TextToSpeech.SUCCESS;
                    if (ttsReady) {
                        // A brighter, bouncier phone voice for BMO.
                        tts.setPitch(1.35f);
                        tts.setSpeechRate(1.05f);
                    }
                });
    }

    @JavascriptInterface
    public void speak(String text) {
        if (ttsReady && text != null && !text.isEmpty()) {
            tts.speak(text.substring(0, Math.min(text.length(), 3000)),
                    android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "bmo");
        }
    }

    @JavascriptInterface
    public void wakeStart() {
        h.post(() -> {
            if (act.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) wake.start();
        });
    }

    @JavascriptInterface
    public void wakeStop() {
        h.post(wake::stop);
    }

    void release() {
        wake.stop();
        killSpeech();
        if (tts != null) tts.shutdown();
    }

    @JavascriptInterface
    public void keepScreenOn(boolean on) {
        h.post(() -> {
            int flag = android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON;
            if (on) act.getWindow().addFlags(flag); else act.getWindow().clearFlags(flag);
        });
    }

    /** Hands a command to the phone's own apps. Calls open the dialer for the owner to confirm. */
    @JavascriptInterface
    public boolean phone(String kind, String arg, int n) {
        Intent i;
        if ("timer".equals(kind) && n > 0 && n <= 86400) {
            i = new Intent(android.provider.AlarmClock.ACTION_SET_TIMER)
                    .putExtra(android.provider.AlarmClock.EXTRA_LENGTH, n)
                    .putExtra(android.provider.AlarmClock.EXTRA_SKIP_UI, true);
        } else if ("alarm".equals(kind) && n >= 0 && n < 1440) {
            i = new Intent(android.provider.AlarmClock.ACTION_SET_ALARM)
                    .putExtra(android.provider.AlarmClock.EXTRA_HOUR, n / 60)
                    .putExtra(android.provider.AlarmClock.EXTRA_MINUTES, n % 60)
                    .putExtra(android.provider.AlarmClock.EXTRA_SKIP_UI, true);
        } else if ("dial".equals(kind)) {
            i = new Intent(Intent.ACTION_DIAL, android.net.Uri.fromParts("tel", arg, null));
        } else if ("maps".equals(kind)) {
            i = new Intent(Intent.ACTION_VIEW, android.net.Uri.parse("geo:0,0?q=" + android.net.Uri.encode(arg)));
        } else if ("search".equals(kind)) {
            i = new Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://www.google.com/search?q=" + android.net.Uri.encode(arg)));
        } else {
            return false;
        }
        if (i.resolveActivity(act.getPackageManager()) == null) return false;
        h.post(() -> act.startActivity(i));
        return true;
    }

    @JavascriptInterface
    public boolean isSpeaking() {
        return ttsReady && tts.isSpeaking();
    }

    @JavascriptInterface
    public void stopSpeaking() {
        if (ttsReady) tts.stop();
    }

    /** Opens an installed app whose launcher name matches what the owner said. */
    @JavascriptInterface
    public boolean openApp(String name) {
        String want = name == null ? "" : name.toLowerCase().replaceAll("[^a-z0-9]", "");
        if (want.length() < 3) return false;
        android.content.pm.PackageManager pm = act.getPackageManager();
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        String found = null;
        for (android.content.pm.ResolveInfo r : pm.queryIntentActivities(launcher, 0)) {
            String label = r.loadLabel(pm).toString().toLowerCase().replaceAll("[^a-z0-9]", "");
            if (label.equals(want)) { found = r.activityInfo.packageName; break; }
            if (found == null && label.contains(want)) found = r.activityInfo.packageName;
        }
        Intent open = found == null ? null : pm.getLaunchIntentForPackage(found);
        if (open == null) return false;
        h.post(() -> act.startActivity(open));
        return true;
    }

    @JavascriptInterface
    public String loadTaskQueue() {
        return act.getSharedPreferences("bmo_local_data", 0).getString("task_queue_v1", "[]");
    }

    @JavascriptInterface
    public boolean saveTaskQueue(String json) {
        try {
            JSONArray parsed = new JSONArray(json);
            return act.getSharedPreferences("bmo_local_data", 0)
                    .edit().putString("task_queue_v1", parsed.toString()).commit();
        } catch (Exception e) {
            return false;
        }
    }

    @JavascriptInterface
    public boolean isApp() {
        return true;
    }

    @JavascriptInterface
    public void startServer() {
        h.post(() -> act.startTermuxServer());
    }

    @JavascriptInterface
    public void speechStart(String lang) {
        h.post(() -> startSpeech(lang));
    }

    @JavascriptInterface
    public void speechStop() {
        h.post(() -> {
            if (sr != null) sr.stopListening();
        });
    }

    @JavascriptInterface
    public void speechAbort() {
        h.post(this::killSpeech);
    }

    @JavascriptInterface
    public void saveFile(String name, String mime, String b64) {
        h.post(() -> {
            try {
                byte[] d = Base64.decode(b64, Base64.DEFAULT);
                if (Build.VERSION.SDK_INT >= 29) {
                    ContentValues v = new ContentValues();
                    v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                    v.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                    v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                    Uri u = act.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                    OutputStream o = act.getContentResolver().openOutputStream(u);
                    o.write(d);
                    o.close();
                } else {
                    File f = new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), name);
                    FileOutputStream o = new FileOutputStream(f);
                    o.write(d);
                    o.close();
                }
                toast("Saved to Downloads: " + name);
            } catch (Exception e) {
                toast("Save failed: " + e.getMessage());
            }
        });
    }

    private void toast(String s) {
        Toast.makeText(act, s, Toast.LENGTH_LONG).show();
    }

    private void js(String code) {
        web.post(() -> web.evaluateJavascript(code, null));
    }

    private void killSpeech() {
        if (sr != null) {
            try {
                sr.cancel();
                sr.destroy();
            } catch (Exception e) {
            }
            sr = null;
        }
    }

    private void startSpeech(String lang) {
        if (act.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            act.requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
            js("window.__steanSR&&window.__steanSR.e('not-allowed');window.__steanSR&&window.__steanSR.end();");
            return;
        }
        killSpeech();
        ComponentName cn = SpeechUtil.pick(act);
        try {
            sr = cn != null ? SpeechRecognizer.createSpeechRecognizer(act, cn) : SpeechRecognizer.createSpeechRecognizer(act);
        } catch (Exception e) {
            js("window.__steanSR.e('service-not-allowed');window.__steanSR.end();");
            return;
        }
        sr.setRecognitionListener(new RecognitionListener() {
            public void onReadyForSpeech(Bundle b) {}
            public void onBeginningOfSpeech() {}
            public void onRmsChanged(float f) {}
            public void onBufferReceived(byte[] b) {}
            public void onEndOfSpeech() {}
            public void onPartialResults(Bundle b) {}
            public void onEvent(int t, Bundle b) {}

            public void onResults(Bundle b) {
                ArrayList<String> l = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                float[] c = b.getFloatArray(SpeechRecognizer.CONFIDENCE_SCORES);
                if (l != null && !l.isEmpty()) {
                    float conf = (c != null && c.length > 0) ? c[0] : 0.9f;
                    js("window.__steanSR.r(" + JSONObject.quote(l.get(0)) + "," + conf + ");window.__steanSR.end();");
                } else {
                    js("window.__steanSR.e('no-speech');window.__steanSR.end();");
                }
            }

            public void onError(int code) {
                String n;
                switch (code) {
                    case SpeechRecognizer.ERROR_NO_MATCH:
                    case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                        n = "no-speech";
                        break;
                    case SpeechRecognizer.ERROR_NETWORK:
                    case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                    case SpeechRecognizer.ERROR_SERVER:
                        n = "network";
                        break;
                    case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                        n = "not-allowed";
                        break;
                    case SpeechRecognizer.ERROR_AUDIO:
                        n = "audio-capture";
                        break;
                    case SpeechRecognizer.ERROR_CLIENT:
                        n = "aborted";
                        break;
                    default:
                        n = "busy";
                }
                js("window.__steanSR.e('" + n + "');window.__steanSR.end();");
            }
        });
        Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang == null || lang.isEmpty() ? "en-US" : lang);
        i.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        i.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, act.getPackageName());
        sr.startListening(i);
    }
}
