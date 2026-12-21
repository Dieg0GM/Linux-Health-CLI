# Linux Health CLI · Host Diagnostics Console

![Host diagnostics overview](docs/assets/overview.svg)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white) ![Linux](https://img.shields.io/badge/Linux-procfs-FCC624?logo=linux&logoColor=black) ![Docker](https://img.shields.io/badge/Docker-container-2496ED?logo=docker&logoColor=white) ![Tests](https://img.shields.io/badge/Local%20tests-6%20passed-059669)

**Read-only operational visibility for Linux workstations, lab servers and edge computing systems.**

A lightweight diagnostic utility for troubleshooting resource pressure without installing a monitoring stack. The same collector powers a machine-readable CLI and a live browser-based console. No third-party Python dependencies and no sudo required.

| Capability | Operational value |
|---|---|
| Memory | Used percentage based on MemAvailable; reports bytes for automation |
| Filesystem | Capacity and configurable warning threshold for a specified path |
| Load | 1/5/15-minute load averages and logical CPU normalization |
| Uptime | Runtime in seconds; hours in the console |
| Threshold checks | Warning messages and automation-friendly exit status |
| JSON artifacts | Save a timestamped snapshot without overwriting existing files |
| Web dashboard | Local HTTP endpoint, automatic five-second refresh, raw JSON inspection |

## System architecture

```mermaid
flowchart LR
  A["Linux /proc + OS APIs"] --> B["Health collector"]
  B --> C["Threshold evaluator"]
  C --> D["CLI / JSON"]
  C --> E["Loopback HTTP API"]
  E --> F["Live browser dashboard"]
  D --> G["Automation / diagnostic records"]
  classDef core fill:#163c36,stroke:#5eead4,color:#fff;
  class B,C,E core;
```

## Quick start

```bash
git clone https://github.com/Dieg0GM/Linux-Health-CLI.git
cd Linux-Health-CLI
python3 health.py --json
python3 health.py --root / --memory-warning 85 --disk-warning 90 --output snapshot.json
python3 health.py --serve
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). The live JSON endpoint is `/api/health`. The console binds to loopback deliberately: do not expose host metrics to the Internet.

| Exit code | Meaning |
|---:|---|
| 0 | Snapshot succeeded; thresholds normal |
| 1 | Snapshot succeeded; at least one threshold exceeded |
| 2 | Invalid arguments or collection/export failure |

CPU load is **not utilization**. Load per logical CPU is a pressure indicator, not an SLA. Container metrics can reflect the kernel namespace/host rather than cgroup limits. Linux procfs is required.

## Docker and quality checks

```bash
python3 -m unittest discover -s tests -v
docker build -t linux-health-cli .
docker run --rm linux-health-cli
```

6 local tests passed on Python 3.12 (including malformed/missing procfs fixtures and threshold evaluation). CI and Docker build configuration are retained; a container build was not executed during this update.

## Engineering notes

- Standard library collector and HTTP server; no agent installation or privileged operations.
- Explicit diagnostic scope and safe output creation.
- Host data is displayed locally; no telemetry upload.
- Further production work: cgroup-aware CPU/memory metrics, time-series storage, authenticated monitoring and broader Linux distribution verification.

Reference: [Linux kernel proc filesystem documentation](https://docs.kernel.org/6.1/filesystems/proc.html).

Personal engineering portfolio — [Diego García](https://github.com/Dieg0GM). AI-assisted implementation; no proprietary work systems or logs included.
