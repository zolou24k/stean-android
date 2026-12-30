#!/usr/bin/env python3
"""Build an evidence-based BMO capability inventory from repository paths.

This is a repository inventory, not a runtime health check. It distinguishes
implemented code from roadmap-only features and avoids inferring integrations
from configuration fields or documentation alone.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

ITEMS = [
    ("provider_vault", "Encrypted provider credential vault and authenticated connection routes", "agency-backend/app/provider_vault.py", "implemented_with_limits", "Provider profile/key configuration is not proof a provider is connected; real provider calls require valid user-supplied credentials."),
    ("model_router", "OpenAI-compatible text model routing and invocation", "agency-backend/app/model_router.py", "implemented_with_limits", "No native image/video/audio, embeddings, tool calling, or guaranteed browsing/file API support."),
    ("agent_runtime", "Persistent bounded task queue, agent registry, orchestration and worker routes", "agency-backend/app/runtime.py", "implemented_with_limits", "Background workers run only while backend service is alive; execution remains bounded and unsupported actions are not magically available."),
    ("readiness_preflight", "Authenticated configuration readiness preflight", "agency-backend/app/system_readiness.py", "implemented_with_limits", "Reports configuration only; does not test provider connectivity, Android device state, or deployment."),\n    ("readiness_dashboard", "Android dashboard action to request and display authenticated system readiness preflight", "app/src/main/assets/offline.html", "implemented_with_limits", "Requires backend URL and session token; displays configuration status only and does not verify live provider, device, or production behavior."),
    ("creator_media_render", "Local slideshow video rendering and owner-reviewed SRT draft workflow", "agency-backend/app/media_render.py", "implemented_with_limits", "Requires FFmpeg and suitable persistent storage in production; no AI video generation or automatic speech transcription."),
    ("creator_research_ui", "Source recording, bounded page retrieval and AI research digest UI", "app/src/main/assets/offline.html", "implemented_with_limits", "Sources and generated research remain evidence-reviewed; no automatic publishing."),
    ("android_shell_builder", "Local responsive HTML starter shell and project specification export", "app/src/main/assets/offline.html", "implemented_with_limits", "Does not generate a native Android project, compile/sign an APK, or install an app."),
    ("self_code_approval", "Explicit owner approval gate for proposed self-code changes", "app/src/main/java/com/stean/app/MainActivity.java", "implemented_with_limits", "Approval UI is a gate; it does not itself modify source code or bypass review/testing."),
    ("voice_wake_word", "Always-on BMO wake word and full hands-free assistant", "docs/BMO_WINDOWS_CYBER_BLUETOOTH_VOICE_ROADMAP.md", "planned", "Roadmap only; Android background microphone, battery and privacy constraints apply."),
    ("bluetooth_smart_lights", "Bluetooth/BLE smart-light discovery and device-specific control", "docs/BMO_WINDOWS_CYBER_BLUETOOTH_VOICE_ROADMAP.md", "planned", "Roadmap only; requires supported hardware/protocol, Android permissions and real-device verification."),
    ("windows_client", "Windows client and desktop execution environment", "docs/BMO_WINDOWS_CYBER_BLUETOOTH_VOICE_ROADMAP.md", "planned", "Roadmap only; not a Windows OS replacement or a built Windows app."),
    ("real_payment_integrations", "Live payment verification or collection", "agency-backend/app/business_trust.py", "not_implemented", "Current payment matching is simulation-only; no live payment-provider access."),
    ("youtube_publishing", "Automatic YouTube OAuth upload and publishing", "docs/BMO_PROVIDER_HUB_SETUP.md", "not_implemented", "Requires a separate authorized OAuth integration and explicit publish approval."),
]

def main():
    records = []
    missing = []
    for key, title, path, status, limit in ITEMS:
        exists = (ROOT / path).is_file()
        if not exists:
            missing.append(path)
        records.append({
            "id": key,
            "name": title,
            "status": status if exists else "source_missing",
            "evidence_path": path,
            "evidence_exists": exists,
            "limitations": limit,
        })
    inventory = {
        "schema_version": 1,
        "inventory_kind": "repository_static_evidence",
        "generated_by": "scripts/bmo_capability_inventory.py",
        "warning": "This is not runtime telemetry, provider connectivity verification, device testing, or a guarantee of operational readiness.",
        "capabilities": records,
        "missing_evidence_paths": missing,
    }
    print(json.dumps(inventory, indent=2))
    return 1 if missing else 0

if __name__ == "__main__":
    raise SystemExit(main())
