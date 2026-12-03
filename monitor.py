import psutil
import time
import csv
import os
from datetime import datetime


# ==============================
# AdaptiveMind Data Collector
# ==============================

print("=== AdaptiveShield Data Collector ===")


CSV_FILE = "data.csv"


# --------------------------------
# Create CSV with header only once
# --------------------------------

if not os.path.exists(CSV_FILE) or os.path.getsize(CSV_FILE) == 0:

    with open(CSV_FILE, "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "timestamp",
            "cpu",
            "memory",
            "process",
            "workload",
            "context_switches"
        ])


# --------------------------------
# Detect workload
# --------------------------------

def detect_workload(cpu, memory):

    if cpu >= 75:
        return "CPU"

    elif memory >= 75:
        return "MEMORY"

    else:
        return "NORMAL"


# --------------------------------
# Get total context switches
# --------------------------------

def get_context_switches():

    total = 0

    for process in psutil.process_iter(["pid"]):

        try:
            ctx = process.num_ctx_switches()

            total += ctx.voluntary
            total += ctx.involuntary

        except (psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess):

            continue

    return total


# --------------------------------
# Start monitoring
# --------------------------------

try:

    while True:

        # Overall CPU usage
        cpu_usage = psutil.cpu_percent(interval=1)

        # Overall memory usage
        memory_usage = psutil.virtual_memory().percent


        # --------------------------------
        # Find process using most CPU
        # --------------------------------

        highest_cpu = 0
        highest_process = "Unknown"

        for process in psutil.process_iter(
            ["pid", "name", "cpu_percent"]
        ):

            try:

                process_cpu = process.info["cpu_percent"]

                if process_cpu is not None and process_cpu > highest_cpu:

                    highest_cpu = process_cpu
                    highest_process = process.info["name"]

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess
            ):

                continue


        # --------------------------------
        # Determine workload
        # --------------------------------

        workload = detect_workload(
            cpu_usage,
            memory_usage
        )


        # --------------------------------
        # Context switches
        # --------------------------------

        context_switches = get_context_switches()


        # --------------------------------
        # Timestamp
        # --------------------------------

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )


        # --------------------------------
        # Save data
        # --------------------------------

        with open(CSV_FILE, "a", newline="") as file:

            writer = csv.writer(file)

            writer.writerow([
                timestamp,
                round(cpu_usage, 2),
                round(memory_usage, 2),
                highest_process,
                workload,
                context_switches
            ])


        # --------------------------------
        # Display information
        # --------------------------------

        print(
            f"Time: {timestamp} | "
            f"CPU: {cpu_usage:.2f}% | "
            f"Memory: {memory_usage:.2f}% | "
            f"Process: {highest_process} | "
            f"Workload: {workload} | "
            f"Context Switches: {context_switches}"
        )


        time.sleep(2)


# --------------------------------
# Stop safely with Ctrl + C
# --------------------------------

except KeyboardInterrupt:

    print("\n=== AdaptiveShield Data Collector Stopped ===")