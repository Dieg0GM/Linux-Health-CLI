"""Read-only Linux health snapshot, CLI and local dashboard."""
import argparse
import json
import os
from pathlib import Path
import shutil
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def parse_meminfo(text: str) -> dict[str, int]:
    values = {}
    for line in text.splitlines():
        key, sep, raw = line.partition(":")
        parts = raw.split()
        if sep and parts and parts[0].isdigit():
            values[key] = int(parts[0]) * (1024 if len(parts) > 1 and parts[1] == "kB" else 1)
    return values


def snapshot(root: str = "/", proc: Path = Path("/proc")) -> dict:
    memory = parse_meminfo((proc / "meminfo").read_text())
    total, available = memory.get("MemTotal", 0), memory.get("MemAvailable", -1)
    if total <= 0 or not 0 <= available <= total:
        raise ValueError("Missing or invalid MemTotal/MemAvailable")
    disk = shutil.disk_usage(root)
    uptime = float((proc / "uptime").read_text().split()[0])
    used = total - available
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": os.uname().nodename,
        "cpu_count": os.cpu_count() or 1,
        "load_average": list(os.getloadavg()),
        "uptime_seconds": round(uptime, 1),
        "memory_total_bytes": total,
        "memory_used_bytes": used,
        "memory_used_percent": round(used / total * 100, 1),
        "disk_total_bytes": disk.total,
        "disk_used_bytes": disk.used,
        "disk_used_percent": round(disk.used / disk.total * 100, 1),
    }


def evaluate(data: dict, memory: float = 85, disk: float = 85, load: float = 1.0) -> list[str]:
    warnings = []
    if data["memory_used_percent"] >= memory:
        warnings.append("Memory usage above threshold")
    if data["disk_used_percent"] >= disk:
        warnings.append("Filesystem usage above threshold")
    if data["load_average"][0] / data["cpu_count"] >= load:
        warnings.append("One-minute load per logical CPU above threshold")
    return warnings


def serve(root, port, thresholds):
    page = Path(__file__).with_name("dashboard.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                body, mime, status = page, "text/html; charset=utf-8", 200
            elif self.path == "/api/health":
                try:
                    data = snapshot(root)
                    data["warnings"] = evaluate(data, *thresholds)
                    data["status"] = "warning" if data["warnings"] else "ok"
                    body, mime, status = json.dumps(data).encode(), "application/json", 200
                except (OSError, ValueError, IndexError):
                    body, mime, status = b'{"error":"Metrics unavailable"}', "application/json", 503
            else:
                body, mime, status = b'Not found', "text/plain", 404
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Dashboard: http://127.0.0.1:{port}")
        server.serve_forever()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", action="store_true")
    p.add_argument("--output", type=Path)
    p.add_argument("--root", default="/", help="Existing filesystem path")
    p.add_argument("--memory-warning", type=float, default=85)
    p.add_argument("--disk-warning", type=float, default=85)
    p.add_argument("--load-warning", type=float, default=1.0, help="1-minute load per logical CPU")
    p.add_argument("--serve", action="store_true", help="Local-only dashboard")
    p.add_argument("--port", type=int, default=8080)
    a = p.parse_args(argv)
    if not (0 < a.memory_warning <= 100 and 0 < a.disk_warning <= 100 and a.load_warning > 0 and 1 <= a.port <= 65535):
        p.error("Invalid threshold or port")
    thresholds = (a.memory_warning, a.disk_warning, a.load_warning)
    try:
        if a.serve:
            serve(a.root, a.port, thresholds)
            return 0
        result = snapshot(a.root)
        result["warnings"] = evaluate(result, *thresholds)
        result["status"] = "warning" if result["warnings"] else "ok"
        report = json.dumps(result, indent=2)
        if a.output:
            # Exclusive creation prevents overwriting an existing file.
            with a.output.open("x", encoding="utf-8") as f:
                f.write(report + "\n")
        print(report if a.json else "\n".join(f"{k}: {v}" for k, v in result.items()))
        return int(bool(result["warnings"]))
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, IndexError) as e:
        print(f"Health collection failed: {e}", file=__import__("sys").stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
