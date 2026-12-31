package com.stean.app;

import android.content.Context;
import android.webkit.WebView;
import org.json.JSONObject;
import org.vosk.Model;
import org.vosk.Recognizer;
import org.vosk.android.RecognitionListener;
import org.vosk.android.SpeechService;
import org.vosk.android.StorageService;

/**
 * Silent, on-device "BMO" listener (Vosk, Apache 2.0). Unlike Android's
 * SpeechRecognizer it keeps one quiet recording open, so there are no
 * start/stop sounds. Audio is not saved or sent anywhere. Main thread only.
 */
final class WakeWord implements RecognitionListener {
    // The small model has no word "BMO", so match how it sounds.
    private static final String GRAMMAR = "[\"bee mo\", \"be mo\", \"hey bee mo\", \"hey be mo\", \"[unk]\"]";

    private final Context context;
    private final WebView web;
    private Model model;
    private SpeechService service;
    private boolean wanted;
    private boolean loading;

    WakeWord(Context context, WebView web) {
        this.context = context;
        this.web = web;
    }

    void start() {
        wanted = true;
        if (service != null) return;
        if (model != null) {
            listen();
        } else if (!loading) {
            loading = true;
            StorageService.unpack(context, "model-en-us", "model",
                    loaded -> {
                        loading = false;
                        model = loaded;
                        if (wanted) listen();
                    },
                    error -> {
                        loading = false;
                        fail(error.getMessage());
                    });
        }
    }

    private void listen() {
        try {
            service = new SpeechService(new Recognizer(model, 16000f, GRAMMAR), 16000f);
            service.startListening(this);
        } catch (Exception e) {
            stop();
            fail(e.getMessage());
        }
    }

    void stop() {
        wanted = false;
        if (service != null) {
            service.stop();
            service.shutdown();
            service = null;
        }
    }

    private void fail(String why) {
        web.evaluateJavascript("if(typeof bmoWakeFailed==='function')bmoWakeFailed("
                + JSONObject.quote(String.valueOf(why)) + ");", null);
    }

    private void check(String json) {
        if (service == null) return;
        try {
            if (new JSONObject(json).optString("text").contains("mo")) {
                stop();
                web.evaluateJavascript("if(typeof bmoWake==='function')bmoWake();", null);
            }
        } catch (Exception ignored) {
        }
    }

    // Only finished phrases count; partial guesses cause too many false wake-ups.
    @Override public void onResult(String hypothesis) { check(hypothesis); }
    @Override public void onPartialResult(String hypothesis) {}
    @Override public void onFinalResult(String hypothesis) {}
    @Override public void onTimeout() {}

    @Override
    public void onError(Exception e) {
        stop();
        fail(e.getMessage());
    }
}
