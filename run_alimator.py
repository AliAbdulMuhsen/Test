"""
Launcher for Alimator (used by PyInstaller .exe and for local runs).
"""
import os
import sys
import threading
import time
import webbrowser

from paths import get_app_dir, get_bundle_dir


def main():
    app_dir = get_app_dir()
    bundle_dir = get_bundle_dir()
    os.chdir(app_dir)
    if str(app_dir) not in sys.path:
        sys.path.insert(0, str(app_dir))
    if str(bundle_dir) not in sys.path:
        sys.path.insert(0, str(bundle_dir))

    app_script = bundle_dir / "app.py"
    if not app_script.exists():
        app_script = app_dir / "app.py"
    if not app_script.exists():
        print(f"Error: app.py not found in {app_dir}")
        input("Press Enter to exit...")
        sys.exit(1)

    port = os.environ.get("ALIMATOR_PORT", "8501")
    url = f"http://localhost:{port}"

    os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    os.environ.setdefault("STREAMLIT_SERVER_HEADLESS", "true")

    def open_browser():
        time.sleep(2.5)
        webbrowser.open(url)

    threading.Thread(target=open_browser, daemon=True).start()

    print("=" * 50)
    print("  Alimator - Cost Management")
    print("=" * 50)
    print(f"  Opening: {url}")
    print("  Close this window to stop the app.")
    print("  Login: admin / password")
    print("=" * 50)
    print()

    from streamlit.web import cli as stcli

    sys.argv = [
        "streamlit",
        "run",
        str(app_script),
        f"--server.port={port}",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
        "--global.developmentMode=false",
    ]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
