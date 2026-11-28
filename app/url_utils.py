"""Accept either a website URL or a local HTML file/folder path."""
from pathlib import Path
from urllib.parse import urlparse
import os

def normalize_target(value: str) -> str:
    raw=(value or "").strip().strip('"').strip("'")
    if not raw:
        raise ValueError("Enter a website URL or a local HTML file/folder path.")
    # Already a file URI
    if raw.lower().startswith("file://"):
        parsed=urlparse(raw)
        local=Path(parsed.path)
        if not local.exists():
            raise FileNotFoundError(f"Local file does not exist: {local}")
        if local.is_dir():
            local=local/"index.html"
        if not local.is_file():
            raise FileNotFoundError(f"Folder must contain an index.html file: {local.parent}")
        return local.resolve().as_uri()
    # Treat explicit http(s) URLs as remote/local web server URLs
    if raw.lower().startswith(("http://","https://")):
        return raw
    # Otherwise interpret as a local filesystem path (supports Windows paths)
    path=Path(os.path.expandvars(os.path.expanduser(raw)))
    if not path.exists():
        raise FileNotFoundError(
            "That local path was not found. Use a full path such as "
            r"C:\Users\YourName\Desktop\my-site or select its index.html file."
        )
    if path.is_dir():
        path=path/"index.html"
    if not path.is_file() or path.suffix.lower() not in (".html",".htm"):
        raise ValueError("Choose an HTML file, or a folder containing index.html.")
    return path.resolve().as_uri()
