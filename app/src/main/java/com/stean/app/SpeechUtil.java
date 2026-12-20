package com.stean.app;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ResolveInfo;
import android.speech.RecognitionService;
import java.util.List;

final class SpeechUtil {
    private SpeechUtil() {}

    static ComponentName pick(Context c) {
        List<ResolveInfo> l = c.getPackageManager().queryIntentServices(new Intent(RecognitionService.SERVICE_INTERFACE), 0);
        ComponentName any = null;
        for (ResolveInfo r : l) {
            if (r.serviceInfo == null || c.getPackageName().equals(r.serviceInfo.packageName)) continue;
            ComponentName cn = new ComponentName(r.serviceInfo.packageName, r.serviceInfo.name);
            if (r.serviceInfo.packageName.contains("google")) return cn;
            if (any == null) any = cn;
        }
        return any;
    }
}
