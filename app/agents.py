"""Multi-agent browser QA workflow. Agents are deliberately scoped to safe test pages."""
from dataclasses import dataclass, asdict
from typing import Any
import json, re, os

@dataclass
class TestStep:
    action: str
    target: str = ""
    value: str = ""
    expected: str = ""

def discover_flow(url: str, html: str, goal: str) -> dict:
    """Flow Discovery Agent: infer useful, non-destructive user journeys from page structure."""
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    links = re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.I | re.S)
    buttons = re.findall(r'<button\b[^>]*>(.*?)</button>', html, re.I | re.S)
    inputs = re.findall(r'<input\b[^>]*>', html, re.I | re.S)
    suggestions = []
    for href, label in links[:8]:
        label = re.sub(r"<.*?>", "", label).strip()
        if label and not href.lower().startswith(("javascript:", "mailto:", "tel:")):
            suggestions.append({"kind":"link", "label":label[:80], "target":href})
    for label in buttons[:8]:
        label = re.sub(r"<.*?>", "", label).strip()
        if label:
            suggestions.append({"kind":"button", "label":label[:80], "target":label[:80]})
    return {
        "url": url, "page_title": (title.group(1).strip() if title else "Untitled page"),
        "goal": goal, "detected_inputs": len(inputs),
        "candidate_actions": suggestions,
        "note": "Discovery is based on page markup. Review actions before running; destructive actions are not executed."
    }

def generate_test_plan(url: str, goal: str, discovery: dict) -> list[dict]:
    """Test Plan / Script Generator Agent: create a safe Playwright smoke-test plan."""
    plan = [
        asdict(TestStep("navigate", url, expected="Page loads")),
        asdict(TestStep("assert_title", expected="Page has a non-empty title")),
        asdict(TestStep("assert_body", expected="Page contains visible body content")),
    ]
    for item in discovery.get("candidate_actions", [])[:3]:
        # Observe only; do not submit forms or trigger unknown buttons.
        if item["kind"] == "link":
            plan.append(asdict(TestStep("check_link", item["target"], expected=f"Link is present: {item['label']}")))
    return plan

def diagnose(results: list[dict]) -> dict:
    """Error Diagnosis Agent: categorize failures and suggest likely next checks."""
    failures = [r for r in results if not r.get("passed")]
    advice = []
    for f in failures:
        msg = f.get("error", "").lower()
        if "timeout" in msg:
            advice.append("Timeout: check network availability, page load state, and whether the page is unusually slow.")
        elif "net::err" in msg or "name_not_resolved" in msg:
            advice.append("Navigation/network failure: verify the URL and that the local server is running.")
        elif "title" in msg:
            advice.append("Title assertion failed: inspect the page title and update the expected result.")
        else:
            advice.append("Inspect the saved screenshot and error details; the page structure may have changed.")
    return {"failure_count":len(failures), "diagnosis":list(dict.fromkeys(advice)), "failures":failures}

def propose_repairs(plan: list[dict], diagnosis: dict) -> dict:
    """Adaptive Repair Agent: propose human-reviewable changes; never silently edits or reruns."""
    proposals=[]
    for failure in diagnosis.get("failures", []):
        if failure.get("step") == "assert_title":
            proposals.append({"issue":"Title check failed","proposal":"Review the actual page title and adjust the assertion only if the new title is intended.","automatic":False})
        elif failure.get("step") == "check_link":
            proposals.append({"issue":"Link check failed","proposal":"Re-run discovery and confirm whether the link was renamed or removed.","automatic":False})
        else:
            proposals.append({"issue":failure.get("error","Test failed"),"proposal":"Review failure details and screenshot, then update the test plan if the page change is expected.","automatic":False})
    return {"repair_proposals":proposals, "policy":"No automatic code modification or unreviewed retries. Approve changes manually."}

def make_script(plan: list[dict]) -> str:
    """Generate a readable, standalone Playwright Python test from the reviewed plan."""
    lines = [
        "from playwright.sync_api import sync_playwright",
        "",
        "def test_smoke():",
        "    with sync_playwright() as p:",
        "        browser = p.chromium.launch(headless=True)",
        "        page = browser.new_page()",
    ]
    for step in plan:
        action, target = step["action"], step.get("target","")
        if action == "navigate":
            lines.append(f"        page.goto({target!r}, wait_until='domcontentloaded', timeout=20000)")
        elif action == "assert_title":
            lines += ["        assert page.title().strip(), 'Page title is empty'"]
        elif action == "assert_body":
            lines += ["        assert page.locator('body').inner_text().strip(), 'Page body is empty'"]
        elif action == "check_link":
            lines.append(f"        assert page.locator('a[href={target!r}]').count() > 0, 'Link not found: {target}'")
    lines += ["        browser.close()", ""]
    return "\n".join(lines)
