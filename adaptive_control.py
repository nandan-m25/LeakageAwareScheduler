import csv
import os
import time
import psutil

# ============================================================
# AdaptiveMind - Adaptive Scheduling Control Engine
# ============================================================

DATA_FILE = "data.csv"
REFRESH_SECONDS = 3

CPU_WEIGHT = 0.35
MEMORY_WEIGHT = 0.45
CONTEXT_WEIGHT = 0.20
CONTEXT_LIMIT = 10_000_000

# ============================================================
# COLORS
# ============================================================

RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
WHITE = "\033[97m"
GRAY = "\033[90m"

# ============================================================
# PROTECTED WINDOWS PROCESSES
# ============================================================

PROTECTED_PROCESSES = {
    "System Idle Process",
    "System",
    "Registry",
    "Memory Compression",
    "Secure System",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "winlogon.exe",
}


# ============================================================
# DISPLAY
# ============================================================

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def print_header():
    print(CYAN + "=" * 70 + RESET)
    print(CYAN + "                 ADAPTIVEMIND" + RESET)
    print(WHITE + "           ADAPTIVE SCHEDULING CONTROL" + RESET)
    print(CYAN + "=" * 70 + RESET)


# ============================================================
# READ LATEST MONITORING DATA
# ============================================================

def read_latest_data():

    if not os.path.exists(DATA_FILE):
        return None

    try:
        with open(
            DATA_FILE,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(file)

            for row in reversed(list(reader)):

                try:
                    clean = {
                        key.strip().lower(): value.strip()
                        for key, value in row.items()
                        if key and value is not None
                    }

                    return {
                        "timestamp": clean["timestamp"],
                        "cpu": float(clean["cpu"]),
                        "memory": float(clean["memory"]),
                        "process": clean.get("process", "Unknown"),
                        "workload": clean.get("workload", "NORMAL"),
                        "context_switches": int(
                            float(clean["context_switches"])
                        )
                    }

                except (ValueError, KeyError, AttributeError):
                    continue

    except (PermissionError, OSError):
        return None

    return None


# ============================================================
# ADAPTIVE RISK CALCULATION
# ============================================================

def calculate_risk(cpu, memory, context_switches):

    cpu = max(0, min(100, float(cpu)))
    memory = max(0, min(100, float(memory)))

    context_score = max(
        0,
        min(
            100,
            (float(context_switches) / CONTEXT_LIMIT) * 100
        )
    )

    risk = (
        cpu * CPU_WEIGHT
        + memory * MEMORY_WEIGHT
        + context_score * CONTEXT_WEIGHT
    )

    return round(min(100, risk), 2)


# ============================================================
# RISK LEVEL
# ============================================================

def get_risk_level(risk):

    if risk >= 65:
        return "HIGH"

    elif risk >= 35:
        return "MEDIUM"

    return "LOW"


# ============================================================
# SCHEDULING DECISION
# ============================================================

def get_scheduler_decision(risk):

    if risk >= 65:
        return "DEFER"

    return "ALLOW"


def get_priority(risk):

    if risk >= 65:
        return "LOW PRIORITY"

    elif risk >= 35:
        return "NORMAL PRIORITY"

    return "HIGH PRIORITY"


def get_action(risk):

    if risk >= 65:
        return "DEFER / PROTECT"

    elif risk >= 35:
        return "NORMAL PRIORITY"

    return "ALLOW / HIGH PRIORITY"


# ============================================================
# FIND ACTIVE PROCESS
# ============================================================

def find_active_process():

    candidates = []

    for proc in psutil.process_iter(
        ["pid", "name", "cpu_percent", "memory_percent"]
    ):

        try:
            name = proc.info["name"]

            if not name:
                continue

            if name.lower() in {
                item.lower() for item in PROTECTED_PROCESSES
            }:
                continue

            cpu = proc.info["cpu_percent"] or 0
            memory = proc.info["memory_percent"] or 0

            if cpu < 0.5 and memory < 0.1:
                continue

            candidates.append({
                "pid": proc.info["pid"],
                "name": name,
                "cpu": cpu,
                "memory": memory
            })

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            continue

    if not candidates:
        return None

    candidates.sort(
        key=lambda item: item["cpu"],
        reverse=True
    )

    return candidates[0]


# ============================================================
# SAFE PROCESS PRIORITY APPLICATION
# ============================================================

def apply_priority(process_info, priority):

    if process_info is None:
        return False

    process_name = process_info["name"]
    process_pid = process_info["pid"]

    if process_name.lower() in {
        item.lower() for item in PROTECTED_PROCESSES
    }:
        print(YELLOW + "Protected process skipped." + RESET)
        return False

    # This priority mapping is for Windows.
    if os.name != "nt":
        print(
            YELLOW +
            "Windows priority control is unavailable on this OS."
            + RESET
        )
        return False

    priority_map = {
        "HIGH PRIORITY": psutil.HIGH_PRIORITY_CLASS,
        "NORMAL PRIORITY": psutil.NORMAL_PRIORITY_CLASS,
        "LOW PRIORITY": psutil.BELOW_NORMAL_PRIORITY_CLASS
    }

    selected_priority = priority_map.get(
        priority,
        psutil.NORMAL_PRIORITY_CLASS
    )

    try:
        target = psutil.Process(process_pid)

        # Verify that the PID still belongs to the same process.
        if target.name().lower() != process_name.lower():
            return False

        target.nice(selected_priority)

        print(
            GREEN +
            f"Priority applied: {process_name} "
            f"(PID {process_pid}) -> {priority}"
            + RESET
        )

        return True

    except psutil.AccessDenied:
        print(
            YELLOW +
            f"Permission denied while changing {process_name}."
            + RESET
        )

    except psutil.NoSuchProcess:
        print(
            YELLOW +
            f"Process ended before priority could be changed: "
            f"{process_name}"
            + RESET
        )

    except (psutil.Error, OSError) as error:
        print(
            YELLOW +
            f"Priority change skipped: {error}"
            + RESET
        )

    return False


# ============================================================
# TREND ANALYSIS
# ============================================================

def get_trend(previous_risk, current_risk):

    if previous_risk is None:
        return "STABLE"

    difference = current_risk - previous_risk

    if difference > 2:
        return "INCREASING"

    elif difference < -2:
        return "DECREASING"

    return "STABLE"


# ============================================================
# DISPLAY CONTROL STATUS
# ============================================================

def display_status(
    data,
    risk,
    level,
    decision,
    priority,
    action,
    trend,
    active_process
):

    clear_screen()
    print_header()

    print(f"{WHITE}Timestamp          : {data['timestamp']}{RESET}")
    print(f"{WHITE}CPU Utilization    : {data['cpu']:.2f}%{RESET}")
    print(f"{WHITE}Memory Usage       : {data['memory']:.2f}%{RESET}")
    print(f"{WHITE}Context Switches   : {data['context_switches']}{RESET}")
    print(f"{WHITE}Workload           : {data['workload']}{RESET}")

    print(CYAN + "-" * 70 + RESET)

    risk_color = GREEN

    if risk >= 65:
        risk_color = RED
    elif risk >= 35:
        risk_color = YELLOW

    print(f"{WHITE}Adaptive Risk      : {risk_color}{risk:.2f}/100{RESET}")
    print(f"{WHITE}Risk Level         : {risk_color}{level}{RESET}")
    print(f"{WHITE}Scheduling Decision: {decision}{RESET}")
    print(f"{WHITE}Priority           : {priority}{RESET}")
    print(f"{WHITE}Recommended Action : {action}{RESET}")
    print(f"{WHITE}Risk Trend         : {trend}{RESET}")

    print(CYAN + "-" * 70 + RESET)

    if active_process:

        print(
            f"{WHITE}Active Process     : "
            f"{GREEN}{active_process['name']}{RESET}"
        )

        print(f"{GRAY}PID                : {active_process['pid']}{RESET}")
        print(f"{GRAY}Process CPU        : {active_process['cpu']:.2f}%{RESET}")
        print(f"{GRAY}Process Memory     : {active_process['memory']:.2f}%{RESET}")

    else:
        print(YELLOW + "No suitable active process found." + RESET)

    print(CYAN + "-" * 70 + RESET)

    if level == "HIGH":
        print(RED + "HIGH RESOURCE PRESSURE DETECTED" + RESET)
        print("New non-critical workloads should be deferred.")

    elif level == "MEDIUM":
        print(YELLOW + "MODERATE RESOURCE PRESSURE" + RESET)
        print("Continue normal scheduling and monitor resources.")

    else:
        print(GREEN + "LOW RESOURCE PRESSURE" + RESET)
        print("System resources are currently within the low-risk range.")

    if trend == "INCREASING":
        print(YELLOW + "Risk trend is increasing." + RESET)

    elif trend == "DECREASING":
        print(GREEN + "Risk trend is decreasing." + RESET)

    else:
        print(CYAN + "Risk trend is stable." + RESET)

    print("\nPress CTRL+C to stop.")


# ============================================================
# MAIN CONTROL ENGINE
# ============================================================

def main():

    previous_risk = None

    print_header()
    print(GREEN + "AdaptiveMind Control Engine Started" + RESET)
    print(f"Reading data from: {DATA_FILE}")
    print(f"Refresh interval: {REFRESH_SECONDS} seconds")

    time.sleep(2)

    while True:

        try:
            data = read_latest_data()

            if data is None:

                clear_screen()
                print_header()

                print(
                    YELLOW +
                    "Waiting for valid monitoring data..."
                    + RESET
                )

                print("Make sure monitor.py is running.")

                time.sleep(REFRESH_SECONDS)
                continue

            risk = calculate_risk(
                data["cpu"],
                data["memory"],
                data["context_switches"]
            )

            level = get_risk_level(risk)
            decision = get_scheduler_decision(risk)
            priority = get_priority(risk)
            action = get_action(risk)

            trend = get_trend(
                previous_risk,
                risk
            )

            active_process = find_active_process()

            # Apply priority only to the selected active process.
            # This changes the actual Windows process priority.
            if active_process:
                apply_priority(
                    active_process,
                    priority
                )

            display_status(
                data=data,
                risk=risk,
                level=level,
                decision=decision,
                priority=priority,
                action=action,
                trend=trend,
                active_process=active_process
            )

            previous_risk = risk

            time.sleep(REFRESH_SECONDS)

        except KeyboardInterrupt:
            print("\n" + CYAN + "=" * 70 + RESET)
            print(GREEN + "AdaptiveMind Control Engine Stopped" + RESET)
            print(CYAN + "=" * 70 + RESET)
            break

        except (psutil.Error, OSError, ValueError) as error:
            print(RED + f"Controller error: {error}" + RESET)
            time.sleep(REFRESH_SECONDS)


if __name__ == "__main__":
    main()