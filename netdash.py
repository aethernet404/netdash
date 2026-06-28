#!/usr/bin/env python3
import argparse, json, subprocess, time, socket
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.0.0"
CFG = Path.home() / ".config" / "netdash" / "config.json"
ST = Path.home() / ".config" / "netdash" / "state.json"

DEFAULT = {"interval": 60, "targets": [
    {"name":"Google","host":"8.8.8.8"},
    {"name":"Cloudflare","host":"1.1.1.1"},
    {"name":"Local Gateway","host":"192.168.1.1"},
    {"name":"GitHub","host":"github.com"},
    {"name":"Your Server","host":"localhost"}
]}

def ping(host, count=3):
    try:
        r = subprocess.run(["ping","-c",str(count),"-W","3",host],capture_output=True,text=True,timeout=15)
        out = r.stdout
        if "1 packets transmitted" in out and "100% packet loss" in out: return False, 999, "100% loss"
        for line in out.split("\n"):
            if "min/avg/max" in line or "rtt" in line.lower():
                parts = line.split("/")
                avg = float(parts[-3]) if "=" in out else float(parts[4].split("=")[1])
                return True, round(avg, 1), f"{avg}ms avg"
        return r.returncode == 0, 999, "no rtt"
    except: return False, 999, "timeout"

def html(results, cfg):
    rows = ""
    for r in results:
        c = "#3fb950" if r["ok"] else "#f85149"
        s = "● Operational" if r["ok"] else "○ Down"
        rows += f"<tr><td><span style=\"color:{c}\">{s}</span></td><td>{r['name']}</td><td>{r['host']}</td><td style=\"color:{c}\">{r['latency']}ms</td><td>{r['msg']}</td></tr>"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>NetDash</title><style>
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    body {{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:#0d1117; color:#c9d1d9; padding:20px; }}
    h1 {{ color:#58a6ff; font-size:1.5rem; }}
    .stats {{ display:flex; gap:10px; margin:20px 0; }}
    .stat {{ background:#161b22; border:1px solid #30363d; border-radius:8px; padding:12px 16px; flex:1; text-align:center; }}
    .stat .num {{ font-size:1.5rem; font-weight:600; }}
    table {{ width:100%; border-collapse:collapse; }}
    th {{ text-align:left; padding:8px; border-bottom:2px solid #30363d; color:#8b949e; text-transform:uppercase; font-size:0.75rem; }}
    td {{ padding:8px; border-bottom:1px solid #21262d; }}
    .footer {{ margin-top:20px; color:#484f58; font-size:0.75rem; text-align:center; }}
  </style></head><body>
  <h1>🌐 NetDash</h1>
  <div class="stats"><div class="stat"><div class="num" style="color:#3fb950;">{sum(1 for r in results if r['ok'])}</div><div>Online</div></div><div class="stat"><div class="num" style="color:#f85149;">{sum(1 for r in results if not r['ok'])}</div><div>Offline</div></div><div class="stat"><div class="num">{len(results)}</div><div>Targets</div></div></div>
  <table><tr><th>Status</th><th>Name</th><th>Host</th><th>Latency</th><th>Details</th></tr>{rows}</table>
  <div class="footer">NetDash v{VERSION} · {datetime.now().isoformat()[:19]}</div></body></html>"""

def run(cfg):
    results = []
    for t in cfg.get("targets", []):
        ok, lat, msg = ping(t["host"])
        results.append({"name":t["name"],"host":t["host"],"ok":ok,"latency":lat,"msg":msg})
        print(f"  {'✓' if ok else '✗'} {t['name']}: {msg}")
    p = Path.home() / ".config" / "netdash" / "dashboard.html"
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(html(results, cfg))
    print(f"  → Dashboard: {p}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--daemon", action="store_true")
    p.add_argument("--version", action="store_true")
    a = p.parse_args()
    if a.version: print(f"NetDash v{VERSION}"); return
    Path.home().mkdir(parents=True,exist_ok=True)
    c = json.loads(CFG.read_text()) if CFG.exists() else DEFAULT
    if not CFG.exists(): CFG.parent.mkdir(parents=True,exist_ok=True); CFG.write_text(json.dumps(DEFAULT,indent=2))
    if a.daemon:
        while True: print(f"\n[{datetime.now().isoformat()}]"); run(c); time.sleep(c.get("interval",60))
    else: run(c)

if __name__ == "__main__": main()
