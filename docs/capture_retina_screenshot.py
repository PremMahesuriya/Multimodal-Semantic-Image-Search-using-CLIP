import asyncio
import json
import subprocess
import time
import urllib.request
import base64
from pathlib import Path
import websockets

async def capture():
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    port = 9222
    url = "http://localhost:5173/?q=sunset%20over%20mountains"
    out_path = Path("docs/fig4_2_real_search.png")
    
    # 1. Kill any existing chrome remote debugging instances
    subprocess.run(["taskkill", "/F", "/IM", "chrome.exe"], capture_output=True)
    time.sleep(1)
    
    # 2. Launch headless Chrome with remote debugging
    cmd = [
        chrome_path,
        "--headless=new",
        f"--remote-debugging-port={port}",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--window-size=1600,1050",
        "about:blank"
    ]
    proc = subprocess.Popen(cmd)
    time.sleep(2)
    
    try:
        # 3. Get websocket debugger URL
        version_url = f"http://127.0.0.1:{port}/json/version"
        with urllib.request.urlopen(version_url, timeout=5) as resp:
            ver_info = json.loads(resp.read().decode())
        
        ws_url = f"http://127.0.0.1:{port}/json/new?{url}"
        req = urllib.request.Request(ws_url, method="PUT")
        with urllib.request.urlopen(req, timeout=5) as resp:
            page_info = json.loads(resp.read().decode())
        
        page_ws = page_info["webSocketDebuggerUrl"]
        print("Connecting to:", page_ws)
        
        async with websockets.connect(page_ws, max_size=20*1024*1024) as ws:
            # Enable Page and Runtime
            await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
            await ws.recv()
            await ws.send(json.dumps({"id": 2, "method": "Runtime.enable"}))
            await ws.recv()
            
            # Set device metrics for high-DPI retina sharpness
            await ws.send(json.dumps({
                "id": 3,
                "method": "Emulation.setDeviceMetricsOverride",
                "params": {
                    "width": 1600,
                    "height": 1050,
                    "deviceScaleFactor": 1.5,
                    "mobile": False
                }
            }))
            await ws.recv()
            
            # Wait for results and images to be fully loaded
            print("Waiting for images and DOM to settle...")
            for attempt in range(40):
                await asyncio.sleep(0.5)
                # Check if search results rendered and images loaded
                eval_script = """
                (() => {
                    const imgs = Array.from(document.querySelectorAll('img'));
                    const resultCards = document.querySelectorAll('[role="button"], .group');
                    if (resultCards.length === 0) return { ready: false, reason: 'no cards' };
                    if (imgs.length < 4) return { ready: false, reason: 'few images' };
                    const allLoaded = imgs.every(img => img.complete && img.naturalWidth > 0);
                    return { ready: allLoaded, count: imgs.length, cards: resultCards.length };
                })()
                """
                await ws.send(json.dumps({
                    "id": 10 + attempt,
                    "method": "Runtime.evaluate",
                    "params": {"expression": eval_script, "returnByValue": True}
                }))
                res = json.loads(await ws.recv())
                val = res.get("result", {}).get("result", {}).get("value", {})
                print(f"Check {attempt}:", val)
                if val.get("ready"):
                    print("All images fully loaded and decoded!")
                    break
            
            # Allow a brief moment for layout/animations to stabilize
            await asyncio.sleep(1.0)
            
            # Capture screenshot
            print("Capturing high-resolution screenshot...")
            await ws.send(json.dumps({
                "id": 100,
                "method": "Page.captureScreenshot",
                "params": {"format": "png", "quality": 100}
            }))
            
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == 100:
                    img_data = base64.b64decode(msg["result"]["data"])
                    with open(out_path, "wb") as f:
                        f.write(img_data)
                    print(f"Screenshot successfully saved to {out_path} ({len(img_data)} bytes)")
                    
                    # Also update fig4_2_ui_workspace.png
                    with open("docs/fig4_2_ui_workspace.png", "wb") as f:
                        f.write(img_data)
                    break
                    
    finally:
        proc.kill()

if __name__ == "__main__":
    asyncio.run(capture())
