"""Safe Playwright execution and optional visual regression comparison."""
from pathlib import Path
from datetime import datetime
import hashlib, json, os

ARTIFACTS = Path("artifacts")
ARTIFACTS.mkdir(exist_ok=True)

def run_plan(plan: list[dict], url: str, headless: bool=True) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        return {"ok":False, "error":"Playwright is not installed. Run: python -m playwright install chromium", "results":[]}
    results=[]
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=headless)
            page=browser.new_page(viewport={"width":1365,"height":900})
            page.set_default_timeout(8000)
            for i, step in enumerate(plan, 1):
                action=step["action"]; target=step.get("target","")
                row={"step":action,"target":target,"passed":False,"error":""}
                try:
                    if action=="navigate":
                        page.goto(target, wait_until="domcontentloaded", timeout=20000)
                    elif action=="assert_title":
                        assert page.title().strip(), "title is empty"
                    elif action=="assert_body":
                        assert page.locator("body").inner_text().strip(), "body is empty"
                    elif action=="check_link":
                        assert page.locator(f'a[href="{target}"]').count()>0, f"link not found: {target}"
                    else:
                        raise ValueError(f"Unsupported safe action: {action}")
                    row["passed"]=True
                except Exception as exc:
                    row["error"]=str(exc)[:500]
                results.append(row)
                if action=="navigate" or not row["passed"]:
                    try:
                        page.screenshot(path=str(ARTIFACTS/f"{stamp}_step_{i}.png"), full_page=True)
                        row["screenshot"]=str(ARTIFACTS/f"{stamp}_step_{i}.png")
                    except Exception:
                        pass
            browser.close()
        return {"ok":all(x["passed"] for x in results), "results":results, "run_id":stamp}
    except Exception as exc:
        return {"ok":False,"error":str(exc)[:700],"results":results}

def save_baseline(path: str, name: str="baseline.png") -> str:
    from PIL import Image
    img=Image.open(path).convert("RGB")
    out=ARTIFACTS/name
    img.save(out)
    return str(out)

def compare_screenshots(baseline_path: str, current_path: str) -> dict:
    """Simple pixel-difference regression signal; requires Pillow."""
    from PIL import Image, ImageChops
    a=Image.open(baseline_path).convert("RGB")
    b=Image.open(current_path).convert("RGB")
    if a.size != b.size:
        return {"same_size":False,"baseline_size":a.size,"current_size":b.size,"difference_ratio":1.0}
    diff=ImageChops.difference(a,b)
    hist=diff.histogram()
    changed=sum(hist[256*i+j] for i in range(3) for j in range(1,256))
    total=a.size[0]*a.size[1]*3
    return {"same_size":True,"difference_ratio":round(changed/total,4),"note":"Pixel difference is a visual signal, not proof of a functional defect."}
