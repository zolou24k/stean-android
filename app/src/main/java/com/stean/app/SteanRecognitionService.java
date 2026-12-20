package com.stean.app;

import android.content.ComponentName;
import android.content.Intent;
import android.os.Bundle;
import android.os.RemoteException;
import android.speech.RecognitionListener;
import android.speech.RecognitionService;
import android.speech.SpeechRecognizer;

public class SteanRecognitionService extends RecognitionService {
    private SpeechRecognizer inner;

    @Override
    protected void onStartListening(Intent intent, final Callback cb) {
        onCancel(cb);
        ComponentName cn = SpeechUtil.pick(this);
        if (cn == null) {
            try {
                cb.error(SpeechRecognizer.ERROR_CLIENT);
            } catch (RemoteException e) {
            }
            return;
        }
        inner = SpeechRecognizer.createSpeechRecognizer(this, cn);
        inner.setRecognitionListener(new RecognitionListener() {
            public void onReadyForSpeech(Bundle b) {
                try { cb.readyForSpeech(b); } catch (RemoteException e) {}
            }
            public void onBeginningOfSpeech() {
                try { cb.beginningOfSpeech(); } catch (RemoteException e) {}
            }
            public void onRmsChanged(float f) {
                try { cb.rmsChanged(f); } catch (RemoteException e) {}
            }
            public void onBufferReceived(byte[] b) {
                try { cb.bufferReceived(b); } catch (RemoteException e) {}
            }
            public void onEndOfSpeech() {
                try { cb.endOfSpeech(); } catch (RemoteException e) {}
            }
            public void onError(int c) {
                try { cb.error(c); } catch (RemoteException e) {}
            }
            public void onResults(Bundle b) {
                try { cb.results(b); } catch (RemoteException e) {}
            }
            public void onPartialResults(Bundle b) {
                try { cb.partialResults(b); } catch (RemoteException e) {}
            }
            public void onEvent(int t, Bundle b) {}
        });
        inner.startListening(intent);
    }

    @Override
    protected void onStopListening(Callback cb) {
        if (inner != null) inner.stopListening();
    }

    @Override
    protected void onCancel(Callback cb) {
        if (inner != null) {
            inner.cancel();
            inner.destroy();
            inner = null;
        }
    }
}
