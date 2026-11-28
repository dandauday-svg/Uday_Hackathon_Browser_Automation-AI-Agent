# FlowPilot — Browser Automation AI Agent

A local-first multi-agent browser QA system implementing the Topic 6 architecture:
1. **Flow Discovery Agent** — inspects page markup and suggests candidate user actions.
2. **Script Generator Agent** — creates a reviewable test plan and generates Playwright Python.
3. **Execution Agent** — runs browser tests and saves screenshots.
4. **Error Diagnosis Agent** — categorizes failures and provides likely causes.
5. **Adaptive Repair Agent** — proposes human-reviewed test updates; does not silently modify code.
6. **Regression Monitor Agent (optional)** — compares baseline/current screenshots for visual differences.

## Run on Windows
Open Command Prompt in the extracted project folder and run:

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m playwright install chromium
py -m streamlit run app/main.py
```

If `py` is not recognized, use `python` instead.

The app opens at `http://localhost:8501`.

## Test against your own local site
In a second Command Prompt, navigate to your site folder and run:

```bat
py -m http.server 8000
```

Then set FlowPilot's Website URL to `http://127.0.0.1:8000`.

## Safety and scope
Only test websites you own or have permission to test. The built-in runner is deliberately read-only: it navigates, checks title/body text, and verifies link presence. It does not log in, submit forms, click unknown buttons, purchase, alter records, or scrape private data. Discovery suggestions are informational and should be reviewed.

## Notes
- No API key is required. The agents use deterministic page inspection and rules so the project works locally.
- `artifacts/` stores screenshots and visual comparison uploads.
- The screenshot comparator reports pixel difference, which is a signal for review rather than an automatic pass/fail judgment.


## Testing a local HTML file or folder (no HTTP URL needed)
In the Website URL field, you can now enter either:
- A folder containing `index.html`, e.g. `C:\Users\YourName\Desktop\my-site`
- A specific HTML file, e.g. `C:\Users\YourName\Desktop\my-site\index.html`
- A normal URL such as `http://127.0.0.1:8000`

For a folder, FlowPilot automatically opens its `index.html`. Local paths are converted to a browser `file://` address internally. This is ideal for basic static HTML checks. For multi-page apps, JavaScript modules, API calls, or routes that require a web server, continue to use the local HTTP server option.
