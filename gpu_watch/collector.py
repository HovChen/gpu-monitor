from __future__ import annotations

import csv
import io
import subprocess
import time
from typing import Any


GPU_QUERY_FIELDS = [
    "index",
    "uuid",
    "name",
    "utilization.gpu",
    "memory.used",
    "memory.total",
    "temperature.gpu",
]

PROCESS_QUERY_FIELDS = ["gpu_uuid", "pid", "process_name", "used_memory"]


def parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    value = value.strip()
    if value in {"", "[Not Supported]", "N/A", "No running processes found"}:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def parse_gpu_csv(output: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    reader = csv.reader(io.StringIO(output))
    for raw_row in reader:
        row = [value.strip() for value in raw_row]
        if not row or len(row) < 7:
            continue
        rows.append(
            {
                "index": parse_int(row[0]),
                "uuid": row[1],
                "name": row[2],
                "utilization_gpu_percent": parse_int(row[3]),
                "memory_used_mb": parse_int(row[4]),
                "memory_total_mb": parse_int(row[5]),
                "temperature_c": parse_int(row[6]),
            }
        )
    return rows


def parse_process_csv(output: str) -> list[dict[str, Any]]:
    processes: list[dict[str, Any]] = []
    reader = csv.reader(io.StringIO(output))
    for raw_row in reader:
        row = [value.strip() for value in raw_row]
        if len(row) < 4:
            continue
        pid = parse_int(row[1])
        if pid is None:
            continue
        processes.append(
            {
                "gpu_uuid": row[0],
                "pid": pid,
                "process_name": row[2],
                "used_memory_mb": parse_int(row[3]),
            }
        )
    return processes


def run_command(args: list[str], timeout: int = 5) -> str:
    completed = subprocess.run(
        args,
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return completed.stdout


def collect_gpu_rows(fake: bool = False) -> list[dict[str, Any]]:
    if fake:
        return fake_gpu_rows()

    args = [
        "nvidia-smi",
        f"--query-gpu={','.join(GPU_QUERY_FIELDS)}",
        "--format=csv,noheader,nounits",
    ]
    return parse_gpu_csv(run_command(args))


def collect_process_rows(fake: bool = False) -> list[dict[str, Any]]:
    if fake:
        return []

    args = [
        "nvidia-smi",
        f"--query-compute-apps={','.join(PROCESS_QUERY_FIELDS)}",
        "--format=csv,noheader,nounits",
    ]
    try:
        return parse_process_csv(run_command(args))
    except subprocess.CalledProcessError:
        return []


def attach_processes(gpus: list[dict[str, Any]], processes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    processes_by_gpu: dict[str, list[dict[str, Any]]] = {}
    for process in processes:
        processes_by_gpu.setdefault(process["gpu_uuid"], []).append(process)

    user_by_pid = lookup_process_users([process["pid"] for process in processes])
    for gpu in gpus:
        gpu_processes = processes_by_gpu.get(gpu["uuid"], [])
        for process in gpu_processes:
            process["user"] = user_by_pid.get(process["pid"], "")
        gpu["processes"] = gpu_processes
        gpu["process_count"] = len(gpu_processes)
    return gpus


def lookup_process_users(pids: list[int]) -> dict[int, str]:
    if not pids:
        return {}

    try:
        output = run_command(["ps", "-o", "pid=,user=", "-p", ",".join(str(pid) for pid in pids)])
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}

    result: dict[int, str] = {}
    for line in output.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            result[int(parts[0])] = parts[1].strip()
    return result


def collect_snapshot(fake: bool = False) -> dict[str, Any]:
    timestamp = int(time.time())
    gpus = collect_gpu_rows(fake=fake)
    processes = collect_process_rows(fake=fake)
    attach_processes(gpus, processes)
    return {"ok": True, "timestamp": timestamp, "gpus": gpus, "error": ""}


def fake_gpu_rows() -> list[dict[str, Any]]:
    return [
        {
            "index": 0,
            "uuid": "GPU-fake-0",
            "name": "NVIDIA GeForce RTX 3090",
            "utilization_gpu_percent": 0,
            "memory_used_mb": 1,
            "memory_total_mb": 24576,
            "temperature_c": 42,
            "processes": [],
            "process_count": 0,
        },
        {
            "index": 1,
            "uuid": "GPU-fake-1",
            "name": "NVIDIA GeForce RTX 3090",
            "utilization_gpu_percent": 92,
            "memory_used_mb": 17024,
            "memory_total_mb": 24576,
            "temperature_c": 72,
            "processes": [],
            "process_count": 0,
        },
    ]
