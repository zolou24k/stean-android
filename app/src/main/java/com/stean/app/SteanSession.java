package com.stean.app;

import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.service.voice.VoiceInteractionSession;

public class SteanSession extends VoiceInteractionSession {
    public SteanSession(Context c) {
        super(c);
    }

    @Override
    public void onShow(Bundle args, int flags) {
        super.onShow(args, flags);
        Intent i = new Intent(getContext(), MainActivity.class);
        i.putExtra("listen", true);
        startAssistantActivity(i);
        hide();
    }
}
