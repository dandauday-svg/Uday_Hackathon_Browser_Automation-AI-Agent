import streamlit as st, json, os
from pathlib import Path
from agents import discover_flow, generate_test_plan, diagnose, propose_repairs, make_script
from runner import run_plan, compare_screenshots, ARTIFACTS
from url_utils import normalize_target

st.set_page_config(page_title="FlowPilot — Browser Automation AI", page_icon="🧭", layout="wide")
st.title("🧭 FlowPilot")
st.caption("Multi-agent browser QA · discover → plan → generate → execute → diagnose → repair proposals")
st.info("Use only on websites you own or have permission to test. This demo runs read-only smoke checks: it does not log in, submit forms, purchase items, scrape private data, or modify websites.")

with st.sidebar:
    st.header("Project setup")
    url=st.text_input("Website URL or local HTML path", "http://127.0.0.1:8000",
                      help=r"Paste a URL, a folder containing index.html, or an HTML file path such as C:\Users\You\Desktop\my-site")
    goal=st.text_area("What should the test check?", "Check that the homepage loads and its main navigation links are present.")
    headless=st.toggle("Run browser in background", value=True)
    st.markdown("---")
    st.caption("You can enter http:// URLs OR a local HTML file/folder path. For a folder, FlowPilot opens its index.html. Example: C:\\Users\\You\\Desktop\\my-site")
    st.caption("For multi-page sites, relative links and browser features that require a web server, use `py -m http.server 8000` and enter `http://127.0.0.1:8000`.")

if "discovery" not in st.session_state: st.session_state.discovery=None
if "plan" not in st.session_state: st.session_state.plan=None
if "run" not in st.session_state: st.session_state.run=None

tabs=st.tabs(["1 · Discover flow","2 · Test plan & script","3 · Execute","4 · Diagnose & repair","5 · Visual regression","Agent map"])
with tabs[0]:
    st.subheader("Flow Discovery Agent")
    st.write("Inspect page structure and identify candidate user journeys without clicking unknown controls.")
    if st.button("Discover page flow", type="primary"):
        try:
            target=normalize_target(url)
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                page=browser.new_page()
                page.goto(target,wait_until="domcontentloaded",timeout=20000)
                html=page.content()
                browser.close()
            st.session_state.discovery=discover_flow(target,html,goal)
        except Exception as e: st.error(f"Discovery failed: {e}")
    if st.session_state.discovery: st.json(st.session_state.discovery)

with tabs[1]:
    st.subheader("Script Generator Agent")
    if st.button("Generate safe test plan"):
        if not st.session_state.discovery:
            st.warning("Run page discovery first.")
        else:
            st.session_state.plan=generate_test_plan(st.session_state.discovery["url"],goal,st.session_state.discovery)
    if st.session_state.plan:
        st.write("Review the generated steps before execution.")
        edited=st.data_editor(st.session_state.plan, use_container_width=True, num_rows="dynamic", key="plan_editor")
        st.session_state.plan=edited
        st.download_button("Download generated Playwright script", make_script(st.session_state.plan), "flowpilot_test.py", "text/x-python")
        st.download_button("Download test plan JSON", json.dumps(st.session_state.plan,indent=2), "test_plan.json", "application/json")

with tabs[2]:
    st.subheader("Execution Agent")
    st.write("Runs only navigation, title/body assertions, and link-presence checks.")
    if st.button("Run browser tests", type="primary"):
        if not st.session_state.plan: st.warning("Generate and review a test plan first.")
        else:
            st.session_state.run=run_plan(st.session_state.plan,url,headless)
    if st.session_state.run:
        result=st.session_state.run
        st.metric("Run status", "PASSED" if result.get("ok") else "NEEDS REVIEW")
        if result.get("error"): st.error(result["error"])
        if result.get("results"): st.dataframe(result["results"],use_container_width=True)
        for row in result.get("results",[]):
            if row.get("screenshot") and os.path.exists(row["screenshot"]):
                st.image(row["screenshot"],caption=f"Screenshot — {row['step']}")

with tabs[3]:
    st.subheader("Error Diagnosis Agent")
    if st.session_state.run:
        diagnosis=diagnose(st.session_state.run.get("results",[]))
        st.json(diagnosis)
        st.subheader("Adaptive Repair Agent")
        st.write("The agent proposes repairs for human review; it does not silently rewrite or rerun tests.")
        st.json(propose_repairs(st.session_state.plan or [],diagnosis))
    else: st.caption("Run tests to receive failure diagnosis and repair suggestions.")

with tabs[4]:
    st.subheader("Regression Monitor Agent (optional)")
    st.write("Compare a saved baseline screenshot with a newer screenshot to flag visual changes.")
    baseline=st.file_uploader("Baseline screenshot",type=["png","jpg","jpeg"])
    current=st.file_uploader("Current screenshot",type=["png","jpg","jpeg"])
    if st.button("Compare screenshots"):
        if not baseline or not current: st.warning("Upload both screenshots.")
        else:
            ARTIFACTS.mkdir(exist_ok=True)
            bp=ARTIFACTS/"uploaded_baseline.png"; cp=ARTIFACTS/"uploaded_current.png"
            bp.write_bytes(baseline.getvalue()); cp.write_bytes(current.getvalue())
            try: st.json(compare_screenshots(str(bp),str(cp)))
            except Exception as e: st.error(str(e))

with tabs[5]:
    st.subheader("Multi-agent architecture")
    agents=[
      ("Flow Discovery Agent","Reads page structure and suggests candidate user actions."),
      ("Script Generator Agent","Builds a reviewed Playwright smoke-test plan and Python script."),
      ("Execution Agent","Runs browser checks and records results and screenshots."),
      ("Error Diagnosis Agent","Classifies failed checks and explains likely causes."),
      ("Adaptive Repair Agent","Suggests safe, human-approved test maintenance actions."),
      ("Regression Monitor Agent","Optionally compares screenshots for visual changes.")
    ]
    for name,desc in agents:
        with st.container(border=True):
            st.markdown(f"**{name}**")
            st.write(desc)

st.markdown("---")
st.caption("FlowPilot · Local-first demo · Playwright + Streamlit · No external AI API key required")
