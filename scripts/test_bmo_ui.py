#!/usr/bin/env python3
"""Fast structural and JavaScript syntax checks for BMO's bundled WebView UI."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "app/src/main/assets/offline.html"

class UIParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.inline_scripts = []
        self.current_script = None
        self.script_src = None
        self.style_count = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "style":
            self.style_count += 1
        if tag == "script":
            self.current_script = []
            self.script_src = attrs.get("src")

    def handle_data(self, data):
        if self.current_script is not None and not self.script_src:
            self.current_script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.current_script is not None:
            source = "".join(self.current_script).strip()
            if source:
                self.inline_scripts.append(source)
            self.current_script = None
            self.script_src = None

def fail(message):
    raise SystemExit("BMO UI CHECK FAILED: " + message)

if not HTML.is_file():
    fail("offline.html missing")
source = HTML.read_text(encoding="utf-8")
parser = UIParser()
parser.feed(source)
parser.close()

duplicates = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
if duplicates:
    fail("duplicate element IDs: " + ", ".join(duplicates))
if parser.style_count != 1:
    fail(f"expected one unified stylesheet, found {parser.style_count}")

required_ids = {
    "liveStatus", "chatPreview", "chatInput", "skyWorld", "openWorld3D",
    "bmoMascot", "bmoCube", "bmo3dMount", "bmo3dCanvas", "mobilePortals",
    "eventCountdowns", "backend", "cmd", "out", "tasks", "knowledgeSearch",
    "factoryCompany", "factoryGoal", "factoryType", "factoryData",
    "factoryPermissions", "factoryStatus", "backupData", "backupStatus",
    "gcNiche", "gcFormat", "gcAudience", "gcSeed", "gcDraft", "gcDraftStatus",
    "bmoCreatorCharter", "gcReviewIdea", "gcCharterReview",
    "bmoVideoPipeline", "bmoStudioFormat", "bmoStudioStyle", "bmoStudioBrief", "bmoStudioStatus",
    "bmoCreatorConnection", "bmoCreatorApiBase", "bmoCreatorApiToken", "bmoCreatorConnectionStatus",
    "bmoCreatorJobStatus", "bmoCreatorJobs", "bmoSelfCodeGate", "bmoSelfCodeStatus",
    "businessTrustPanel", "businessSampleProspectId", "businessSampleReviewId",
    "bmoBusinessStatus", "paymentSimulationEventId", "paymentSimulationProvider",
    "paymentSimulationAmount", "bmoPaymentStatus",
    "creatorMediaPanel", "creatorMediaJobId", "creatorMediaCaptionScript", "creatorMediaCaptionDraft", "creatorMediaFile", "creatorMediaImageIds",
    "creatorMediaAudioId", "creatorMediaCaptionId", "creatorMediaRenderId", "creatorMediaStatus",
    "bmoResearchDigestPanel", "bmoResearchUrl", "bmoResearchTitle", "bmoResearchType", "bmoResearchStatus", "bmoResearchSources", "bmoResearchDigestOutput", "bmoResearchHistory",
    "bmoAndroidShellBuilder", "bmoShellAppName", "bmoShellPurpose", "bmoShellLayout", "bmoAndroidShellStatus", "bmoVoicePanel", "bmoVoiceName", "bmoVoiceRate", "bmoVoiceStatus", "bmoProgress80",
    "bmoSystemReadinessPanel", "bmoSystemReadinessStatus",
}
missing = sorted(required_ids - set(parser.ids))
if missing:
    fail("missing feature hooks/markup IDs: " + ", ".join(missing))

for feature in ("openMobileRoom", "closeMobileRoom", "sendChat", "submitCommand",
                "createFactoryBrief", "exportBmoBackup", "restoreBmoBackup",
                "gcReviewAgainstCharter", "gcClearCharterReview",
                "bmoBuildVideoBrief", "bmoQueueVideoBrief", "bmoCreatorConnect",
                "bmoCreatorGeneratePlan", "bmoCreatorDiscover", "bmoCreatorRefreshJobs",
                "bmoTestSelfCodeApproval", "bmoRequestSelfCodeApproval",
                "bmoBusinessApi", "bmoBusinessCreateSample", "bmoBusinessApproveSample",
                "bmoBusinessRefresh", "bmoPaymentCreateSimulation", "bmoPaymentRefresh",
                "bmoMediaRequest", "bmoMediaDraftCaptions", "bmoMediaSaveSrt", "bmoMediaUploadAsset", "bmoMediaCreateRender",
                "bmoMediaRunRender", "bmoMediaDownload", "bmoSystemReadinessCheck",
                "bmoResearchRecordSource", "bmoResearchRefreshSources", "bmoResearchFetchLatest", "bmoResearchCreateDigest", "bmoResearchLoadDigests", "bmoCreateAndroidShell", "bmoSpeak", "bmoSpeakTest", "bmoStartWakeLoop", "bmoStopWakeLoop", "bmoWakeListenOnce", "bmoWakeResult"):
    if feature not in source:
        fail("missing existing feature handler: " + feature)

if "aria-valuenow=\"74\"" not in source or "aria-valuemax=\"80\"" not in source or "7.5% of the target bar remains" not in source:
    fail("80% progress meter must show the provisional estimate and remaining gap")

if "prefers-reduced-motion:reduce" not in source.replace(" ", ""):
    fail("reduced-motion accessibility CSS missing")

if ".bmo-room-mode>section:not(.active-room)" not in source:
    fail("mobile room mode must hide non-active direct child panels")
if ".bmo-room-mode main>section:not(.active-room)" in source:
    fail("stale mobile room selector targets a nonexistent nested main")

MAIN_ACTIVITY = ROOT / "app/src/main/java/com/stean/app/MainActivity.java"
if not MAIN_ACTIVITY.is_file():
    fail("MainActivity.java missing")
main_activity = MAIN_ACTIVITY.read_text(encoding="utf-8")
if "WebSettings.MIXED_CONTENT_NEVER_ALLOW" not in main_activity:
    fail("WebView must block mixed content")
if "WebSettings.MIXED_CONTENT_ALWAYS_ALLOW" in main_activity:
    fail("WebView must not allow all mixed content")
if 'if (url != null && url.startsWith("http"))' in main_activity:
    fail("offline file page must also mark WebView as loaded")
if "if(typeof voice==='function')voice();" not in main_activity:
    fail("Android voice shortcut must call the actual voice handler")
if "document.getElementById('mic')" in main_activity:
    fail("Android voice shortcut references a missing mic element")

if "sessionStorage.setItem('bmoCreatorApiToken'" not in source:
    fail("creator API token must be held in session storage")
disconnect_start = source.index("function bmoNexusDisconnect(){")
disconnect_end = source.index("\n}", disconnect_start) + 2
disconnect_code = source[disconnect_start:disconnect_end]
if "sessionStorage.removeItem('bmoNexusApiToken')" not in disconnect_code or "sessionStorage.removeItem('bmoCreatorApiToken')" not in disconnect_code:
    fail("NEXUS disconnect must clear both backend session tokens")
if "document.getElementById('brainApiToken')" not in disconnect_code or "document.getElementById('bmoCreatorApiToken')" not in disconnect_code:
    fail("NEXUS disconnect must clear both visible token fields")
if "localStorage.setItem('bmoCreatorApiToken'" in source:
    fail("creator API token must never be persisted in local storage")
if "function bmoNexusOpenWorkspace(" not in source or "while(section&&section.parentElement!==main)" not in source:
    fail("nested workspace shortcuts must resolve to their visible top-level panel")

if "bmo-code-change-decision" not in source or "requestSelfCodeChangeApproval" not in source:
    fail("native self-code approval decision bridge is not connected")
if "No source files were changed" not in source:
    fail("approval dialog test must explicitly guarantee no source edits")
if 'web.addJavascriptInterface(this, "SteanApproval")' not in main_activity:
    fail("native approval interface must be registered with WebView")
if "SteanApproval.requestSelfCodeChangeApproval" not in source:
    fail("UI must call the registered native approval interface")
if "#65d9d1" not in source.lower() or "#123b57" not in source.lower():
    fail("BMO aqua/ocean palette missing")

node = subprocess.run(["node", "--version"], capture_output=True, text=True)
if node.returncode:
    fail("Node.js is required in CI to syntax-check embedded JavaScript")
for index, script in enumerate(parser.inline_scripts, start=1):
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tmp:
        tmp.write(script)
        path = tmp.name
    result = subprocess.run(["node", "--check", path], capture_output=True, text=True)
    Path(path).unlink(missing_ok=True)
    if result.returncode:
        fail(f"inline script #{index} syntax error:\\n{result.stderr}")

for relative in ("bmo-3d-companion.js", "bmo-knowledge.js"):
    path = HTML.parent / relative
    if not path.is_file():
        fail("referenced local asset missing: " + relative)
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
    if result.returncode:
        fail(relative + " syntax error:\\n" + result.stderr)

if "/api/v1/system/readiness" not in source or "configuration preflight" not in source.lower():
    fail("system readiness UI must call the authenticated configuration-only preflight")

if "window.speechSynthesis" not in source or "SpeechSynthesisUtterance" not in source:
    fail("BMO speech output must use Web Speech synthesis")
if 'value="Allen"' not in source:
    fail("BMO voice preference should default to Allen")
if "bmoWakeEnabled" not in source or "bmoStopWakeLoop" not in source:
    fail("BMO wake listening needs explicit start/stop controls")
if "while this app screen is open" not in source:
    fail("wake-word UI must disclose that this build is foreground-only")


if 'onclick="bmoResearchExportDigests()"' not in source or "function bmoResearchExportDigests" not in source:
    fail("saved research digest history must offer a JSON export action")
if "async window.bmoResearchDigestHistory" in source:
    fail("research digest history state must be a normal variable declaration, not async")
if "window.bmoResearchDigestHistory=items" not in source or "Load saved digest history before exporting." not in source:
    fail("research digest export must use loaded history and handle empty state")
if "window.bmoResearchDigestHistory=[];history.replaceChildren();history.textContent='Loading saved research digests…" not in source:
    fail("research digest reload must clear stale export state and rendered history")
if "history.replaceChildren();history.textContent='No saved digests for the latest Creator job yet.'" not in source:
    fail("empty research digest results must clear stale rendered cards")
if "evidence_note:" not in source or "Evidence remains unverified." not in source:
    fail("research digest export must preserve evidence-status caveat")

pages = "".join((HTML.parent / name).read_text(encoding="utf-8") for name in ("studio.html", "assistant.html"))
for index, script in enumerate(pages.split("<script>")[1:], start=1):
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tmp:
        tmp.write(script.split("</script>")[0])
    result = subprocess.run(["node", "--check", tmp.name], capture_output=True, text=True)
    Path(tmp.name).unlink(missing_ok=True)
    if result.returncode:
        fail("BMO page script syntax error:\n" + result.stderr)
if "onRenderProcessGone" not in main_activity:
    fail("WebView renderer loss must not close the app")
if source.count("</html>") != 2:
    fail("offline.html has stray document closing tags")

print(f"BMO UI checks passed: {len(parser.ids)} unique IDs, {parser.style_count} stylesheet, "
      f"{len(parser.inline_scripts)} inline scripts, required handlers/assets present.")
print("JavaScript syntax checks passed for inline scripts, 3D companion, and knowledge bundle.")
