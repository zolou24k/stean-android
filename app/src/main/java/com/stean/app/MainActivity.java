package com.stean.app;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.webkit.RenderProcessGoneDetail;
import android.view.ViewGroup;
import android.os.Bundle;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import org.json.JSONObject;
import java.util.ArrayList;

public class MainActivity extends Activity {
    static final String HOME = "http://localhost:8000/";
    static final String CLICK_MIC = "if(typeof voice==='function')voice();";
    WebView web;
    SteanBridge bridge;
    ValueCallback<Uri[]> fileCb;
    PermissionRequest pendingPerm;
    GeolocationPermissions.Callback pendingGeo;
    String pendingGeoOrigin;
    boolean loaded = false;
    boolean listenPending = false;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(0xFF05070D);
        getWindow().setNavigationBarColor(0xFF05070D);
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
        }
        web = new WebView(this);
        web.setBackgroundColor(0xFF05070D);
        web.setOverScrollMode(WebView.OVER_SCROLL_NEVER);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        bridge = new SteanBridge(this, web);
        web.addJavascriptInterface(bridge, "SteanNative");
        // Expose only the annotated, one-request owner approval callback on a separate bridge.
        web.addJavascriptInterface(this, "SteanApproval");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                String host = u.getHost();
                String sch = u.getScheme();
                if ("file".equals(sch) || "about".equals(sch) || "blob".equals(sch) || "data".equals(sch)) return false;
                if (host != null && (host.equals("localhost") || host.equals("127.0.0.1"))) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (Exception e) {
                    Toast.makeText(MainActivity.this, "No app can open that link", Toast.LENGTH_SHORT).show();
                }
                return true;
            }

            // Without this, Android closes the whole app when the WebView renderer
            // crashes or is killed for memory. Rebuild the screen instead.
            @Override
            public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail detail) {
                if (v.getParent() instanceof ViewGroup) ((ViewGroup) v.getParent()).removeView(v);
                v.destroy();
                web = null;
                bridge.release();
                bridge = null;
                recreate();
                return true;
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame() && !"file".equals(r.getUrl().getScheme())) {
                    loaded = false;
                    v.loadUrl("file:///android_asset/assistant.html");
                }
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                // The bundled offline.html is the normal app entry point. Mark it
                // ready too, otherwise widget/voice intents remain pending forever.
                loaded = true;
                if (listenPending) {
                    listenPending = false;
                    v.postDelayed(() -> v.evaluateJavascript(CLICK_MIC, null), 700);
                }
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest r) {
                runOnUiThread(() -> handlePerm(r));
            }

            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
                    cb.invoke(origin, true, false);
                } else {
                    pendingGeo = cb;
                    pendingGeoOrigin = origin;
                    requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION}, 3);
                }
            }

            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try {
                    startActivityForResult(p.createIntent(), 9);
                } catch (Exception e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }
        });
        // BMO the assistant is the home screen; Studio and Tools are one tap away.
        web.loadUrl("file:///android_asset/assistant.html");
        handleIntent(getIntent());
    }

    /**
     * Owner-controlled, one-request-at-a-time approval gate for BMO self-edits.
     * This only asks the human owner; it never edits files or grants blanket permission.
     * Any future self-edit workflow must wait for the matching decision event.
     */
    @JavascriptInterface
    public void requestSelfCodeChangeApproval(String requestId, String summary) {
        final String id = requestId == null ? "" : requestId.trim();
        final String details = summary == null ? "" : summary.trim();
        if (id.isEmpty() || id.length() > 120 || details.isEmpty() || details.length() > 1200) {
            return;
        }
        runOnUiThread(() -> {
            if (isFinishing() || isDestroyed()) return;
            new AlertDialog.Builder(MainActivity.this)
                .setTitle("BMO source-code change approval")
                .setMessage("BMO is requesting permission to modify its own source code.\n\n"
                    + "Requested change:\n" + details + "\n\n"
                    + "Approve only this specific change. Denying or closing the app does not approve it.")
                .setNegativeButton("Deny", (dialog, which) -> sendSelfCodeDecision(id, false))
                .setPositiveButton("Approve this change", (dialog, which) -> sendSelfCodeDecision(id, true))
                .setCancelable(false)
                .show();
        });
    }

    private void sendSelfCodeDecision(String requestId, boolean approved) {
        if (web == null) return;
        String script = "window.dispatchEvent(new CustomEvent('bmo-code-change-decision', {detail: {requestId: "
            + JSONObject.quote(requestId) + ", approved: " + approved + "}}));";
        web.post(() -> web.evaluateJavascript(script, null));
    }

    void handlePerm(PermissionRequest r) {
        ArrayList<String> need = new ArrayList<>();
        for (String res : r.getResources()) {
            String p = androidPerm(res);
            if (p != null && checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) need.add(p);
        }
        if (need.isEmpty()) {
            r.grant(r.getResources());
        } else {
            pendingPerm = r;
            requestPermissions(need.toArray(new String[0]), 4);
        }
    }

    static String androidPerm(String res) {
        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res)) return Manifest.permission.RECORD_AUDIO;
        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res)) return Manifest.permission.CAMERA;
        return null;
    }

    @Override
    public void onRequestPermissionsResult(int rc, String[] perms, int[] res) {
        if (pendingPerm != null) {
            PermissionRequest r = pendingPerm;
            pendingPerm = null;
            ArrayList<String> ok = new ArrayList<>();
            for (String x : r.getResources()) {
                String p = androidPerm(x);
                if (p == null || checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED) ok.add(x);
            }
            if (ok.isEmpty()) r.deny(); else r.grant(ok.toArray(new String[0]));
        }
        if (pendingGeo != null) {
            pendingGeo.invoke(pendingGeoOrigin, checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED, false);
            pendingGeo = null;
        }
    }

    @Override
    protected void onActivityResult(int req, int code, Intent data) {
        if (req == 9 && fileCb != null) {
            fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(code, data));
            fileCb = null;
        }
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        handleIntent(i);
    }

    void handleIntent(Intent i) {
        if (i != null && i.getBooleanExtra("listen", false)) {
            i.removeExtra("listen");
            if (loaded && String.valueOf(web.getUrl()).endsWith("assistant.html")) {
                web.evaluateJavascript(CLICK_MIC, null);
            } else {
                listenPending = true;
                web.loadUrl("file:///android_asset/assistant.html");
            }
        }
    }

    void startTermuxServer() {
        try {
            if (checkSelfPermission("com.termux.permission.RUN_COMMAND") != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{"com.termux.permission.RUN_COMMAND"}, 2);
                Toast.makeText(this, "Allow the Termux permission, then tap Start again", Toast.LENGTH_LONG).show();
                return;
            }
            Intent i = new Intent("com.termux.RUN_COMMAND");
            i.setClassName("com.termux", "com.termux.app.RunCommandService");
            i.putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/usr/bin/bash");
            i.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", new String[]{"/data/data/com.termux/files/home/jarvis/start.sh"});
            i.putExtra("com.termux.RUN_COMMAND_WORKDIR", "/data/data/com.termux/files/home/jarvis");
            i.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);
            startService(i);
            Toast.makeText(this, "Starting Stean server...", Toast.LENGTH_SHORT).show();
        } catch (Throwable e) {
            Toast.makeText(this, "Could not start Termux: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    // Never keep the microphone open while BMO is off screen.
    @Override
    protected void onPause() {
        if (web != null) web.evaluateJavascript("if(typeof pauseMic==='function')pauseMic();", null);
        if (bridge != null) bridge.wakeStop();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.evaluateJavascript("if(typeof resumeMic==='function')resumeMic();", null);
    }

    @Override
    protected void onDestroy() {
        if (bridge != null) bridge.release();
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }
}
