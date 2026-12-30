#!/usr/bin/env python3
"""Structural and JavaScript checks for the new BMO Adventure OS entry shell."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "app/src/main/assets/shell.html"
MAIN = ROOT / "app/src/main/java/com/stean/app/MainActivity.java"

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.scripts = []
        self.current = None
        self.src = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "script":
            self.current = []
            self.src = a.get("src")
    def handle_data(self, data):
        if self.current is not None and not self.src:
            self.current.append(data)
    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            value = "".join(self.current).strip()
            if value:
                self.scripts.append(value)
            self.current = None
            self.src = None

def fail(message):
    raise SystemExit("BMO SHELL CHECK FAILED: " + message)

if not SHELL.is_file():
    fail("shell.html missing")
source = SHELL.read_text(encoding="utf-8")
parser = Parser()
parser.feed(source)
parser.close()
duplicates = sorted({x for x in parser.ids if parser.ids.count(x) > 1})
if duplicates:
    fail("duplicate IDs: " + ", ".join(duplicates))
required = {
    "homeView", "worldScene", "bmoCharacter", "workspace", "workspaceFrame",
    "workspaceTitle", "workspaceSubtitle", "chatbar", "chatInput", "chatNote",
    "worldMessage", "dateChip", "statusText"
}
missing = sorted(required - set(parser.ids))
if missing:
    fail("missing shell elements: " + ", ".join(missing))
for handler in ("openWorkspace", "goHome", "bmoAdventure", "sendChat", "voice"):
    if "window." + handler not in source:
        fail("missing interaction: " + handler)
for route in ("assistant", "projects", "system", "tools", "world", "settings"):
    if route not in source:
        fail("missing workspace route: " + route)
if "offline.html" not in source or "openMobileRoom" not in source:
    fail("existing workspaces are not wired into the new shell")
if "prefers-reduced-motion:reduce" not in source.replace(" ", ""):
    fail("reduced-motion support missing")
if "Publishing remains disabled" not in source:
    fail("publishing safeguard status missing")
if "sessionStorage" in source or "localStorage" in source:
    fail("new shell must not store tokens or duplicate legacy credential storage")
if not MAIN.is_file():
    fail("MainActivity.java missing")
main = MAIN.read_text(encoding="utf-8")
if 'file:///android_asset/shell.html' not in main:
    fail("Android WebView does not launch the new shell")
if "WebSettings.MIXED_CONTENT_NEVER_ALLOW" not in main:
    fail("mixed content must remain blocked")
node = subprocess.run(["node", "--version"], capture_output=True, text=True)
if node.returncode:
    fail("Node.js unavailable")
for i, script in enumerate(parser.scripts, 1):
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
        f.write(script)
        name = f.name
    result = subprocess.run(["node", "--check", name], capture_output=True, text=True)
    Path(name).unlink(missing_ok=True)
    if result.returncode:
        fail(f"inline script #{i} syntax error: {result.stderr}")
print(f"BMO shell checks passed: {len(parser.ids)} unique IDs, {len(parser.scripts)} inline script(s), routes and workspace bridge present.")
