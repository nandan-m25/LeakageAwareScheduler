import csv
import os
import time
import psutil
from datetime import datetime

# ============================================================
# AdaptiveMind - Adaptive Scheduling Control Engine
# ============================================================

DATA_FILE = "data.csv"
REFRESH_SECONDS = 3

# ============================================================
# COLORS
# ============================================================

RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
WHITE = "\033[97m"
BLUE = "\033[94m"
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
# HEADER
# ============================================================

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def print_header():
    print(CYAN + "=" * 70 + RESET)
    print(CYAN + "              ADAPTIVEMIND" + RESET)
    print(WHITE + "          ADAPTIVE SCHEDULING CONTROL" + RESET)
    print(CYAN + "=" * 70 + RESET)
    print()


# ============================================================
# READ DATA FROM CSV
# ============================================================

def read_latest_data():

    if not os.path.exists(DATA_FILE):
        return None

    try:
        with open(DATA_FILE, "r", newline="", encoding="utf-8") as file:

            reader = csv.DictReader(file)
            rows = list(reader)

            if not rows:
                return None

            for row in reversed(rows):

                try:
                    cpu = float(row.get("cpu", 0))
                    memory = float(row.get("memory", 0))

                    process = row.get("process", "Unknown")
                    workload = row.get("workload", "UNKNOWN")

                    return {
                        "cpu": cpu,
                        "memory": memory,
                        "process": process,
                        "workload": workload,
                        "timestamp": row.get(
                            "timestamp",
                            datetime.now().strftime(
                                "%Y-%m-%d %H:%M:%S"
                            )
                        )
                    }

                except (ValueError, TypeError):
                    continue

    except (PermissionError, OSError):
        return None

    return None


# ============================================================
# RISK CALCULATION
# ============================================================

def calculate_risk(cpu, memory):

    # CPU contributes 45%
    # Memory contributes 55%

    risk = (cpu * 0.45) + (memory * 0.55)

    risk = max(0, min(100, risk))

    return round(risk, 2)


# ============================================================
# RISK LEVEL
# ============================================================

def get_risk_level(risk):

    if risk >= 65:
        return "HIGH"

    elif risk >= 35:
        return "MEDIUM"

    else:
        return "LOW"


# ============================================================
# SCHEDULING DECISION
# ============================================================

def get_scheduler_decision(risk):

    if risk >= 65:
        return "DEFER"

    elif risk >= 35:
        return "ALLOW"

    else:
        return "ALLOW"


# ============================================================
# PRIORITY
# ============================================================

def get_priority(risk):

    if risk >= 65:
        return "LOW PRIORITY"

    elif risk >= 35:
        return "NORMAL PRIORITY"

    else:
        return "HIGH PRIORITY"


# ============================================================
# RECOMMENDED ACTION
# ============================================================

def get_action(risk):

    if risk >= 65:
        return "DEFER / PROTECT"

    elif risk >= 35:
        return "NORMAL PRIORITY"

    else:
        return "ALLOW / HIGH PRIORITY"


# ============================================================
# FIND REAL ACTIVE PROCESS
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

            if name in PROTECTED_PROCESSES:
                continue

            cpu = proc.info["cpu_percent"] or 0
            memory = proc.info["memory_percent"] or 0

            # Ignore processes with almost no activity
            if cpu < 0.5 and memory < 0.1:
                continue

            candidates.append(
                {
                    "pid": proc.info["pid"],
                    "name": name,
                    "cpu": cpu,
                    "memory": memory
                }
            )

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            continue

    if not candidates:
        return None

    # Highest CPU activity first
    candidates.sort(
        key=lambda x: x["cpu"],
        reverse=True
    )

    return candidates[0]


# ============================================================
# SAFE PRIORITY APPLICATION
# ============================================================

def apply_priority(process_name, priority):

    if not process_name:
        print(
            YELLOW +
            "⚠ No active process available."
            + RESET
        )
        return False

    # NEVER modify protected processes
    if process_name in PROTECTED_PROCESSES:

        print(
            YELLOW +
            f"⚠ Protected process skipped: {process_name}"
            + RESET
        )

        return False

    target = None

    try:

        for proc in psutil.process_iter(
            ["pid", "name"]
        ):

            try:

                name = proc.info["name"]

                if (
                    name
                    and name.lower()
                    == process_name.lower()
                ):

                    target = proc
                    break

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess
            ):
                continue

        if target is None:

            print(
                YELLOW +
                f"⚠ Process not found: {process_name}"
                + RESET
            )

            return False

        priority_map = {

            "HIGH PRIORITY":
                psutil.HIGH_PRIORITY_CLASS,

            "NORMAL PRIORITY":
                psutil.NORMAL_PRIORITY_CLASS,

            "LOW PRIORITY":
                psutil.BELOW_NORMAL_PRIORITY_CLASS
        }

        selected_priority = priority_map.get(
            priority,
            psutil.NORMAL_PRIORITY_CLASS
        )

        target.nice(selected_priority)

        print(
            GREEN +
            f"✓ Priority applied: "
            f"{target.name()} → {priority}"
            + RESET
        )

        return True

    except psutil.AccessDenied:

        print(
            YELLOW +
            f"⚠ Permission denied: "
            f"{process_name}"
            + RESET
        )

        return False

    except psutil.NoSuchProcess:

        print(
            YELLOW +
            f"⚠ Process ended: "
            f"{process_name}"
            + RESET
        )

        return False

    except Exception as error:

        print(
            YELLOW +
            f"⚠ Priority change skipped: {error}"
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

    print(
        f"{WHITE}Timestamp       : "
        f"{data['timestamp']}{RESET}"
    )

    print(
        f"{WHITE}CPU Utilization : "
        f"{data['cpu']:.2f}%{RESET}"
    )

    print(
        f"{WHITE}Memory Usage    : "
        f"{data['memory']:.2f}%{RESET}"
    )

    print(
        f"{WHITE}Workload        : "
        f"{data['workload']}{RESET}"
    )

    print()

    print(CYAN + "-" * 70 + RESET)

    # Risk
    risk_color = GREEN

    if risk >= 65:
        risk_color = RED

    elif risk >= 35:
        risk_color = YELLOW

    print(
        f"{WHITE}Risk            : "
        f"{risk_color}{risk:.2f}/100{RESET}"
    )

    print(
        f"{WHITE}Risk Level      : "
        f"{risk_color}{level}{RESET}"
    )

    print(
        f"{WHITE}Decision        : "
        f"{decision}{RESET}"
    )

    print(
        f"{WHITE}Priority        : "
        f"{priority}{RESET}"
    )

    print(
        f"{WHITE}Action          : "
        f"{action}{RESET}"
    )

    print(
        f"{WHITE}Trend           : "
        f"{trend}{RESET}"
    )

    print(CYAN + "-" * 70 + RESET)

    if active_process:

        print(
            f"{WHITE}Active Process  : "
            f"{GREEN}"
            f"{active_process['name']}"
            f"{RESET}"
        )

        print(
            f"{GRAY}PID             : "
            f"{active_process['pid']}"
            f"{RESET}"
        )

        print(
            f"{GRAY}Process CPU     : "
            f"{active_process['cpu']:.2f}%"
            f"{RESET}"
        )

        print(
            f"{GRAY}Process Memory  : "
            f"{active_process['memory']:.2f}%"
            f"{RESET}"
        )

    else:

        print(
            f"{YELLOW}"
            "Active Process  : No suitable active process"
            f"{RESET}"
        )

    print(CYAN + "-" * 70 + RESET)

    # Resource pressure explanation
    if level == "HIGH":

        print(
            RED +
            "● HIGH RESOURCE PRESSURE" +
            RESET
        )

        print(
            "→ System is under heavy resource pressure."
        )

        print(
            "→ New workloads should be deferred."
        )

    elif level == "MEDIUM":

        print(
            YELLOW +
            "● MEDIUM RESOURCE PRESSURE" +
            RESET
        )

        print(
            "→ Scheduling policy: NORMAL"
        )

        print(
            "→ System is operating under moderate pressure."
        )

    else:

        print(
            GREEN +
            "● LOW RESOURCE PRESSURE" +
            RESET
        )

        print(
            "→ System can safely prioritize active workloads."
        )

    print()

    if trend == "INCREASING":

        print(
            YELLOW +
            "▲ Risk trend is increasing." +
            RESET
        )

        print(
            "→ Adaptive scheduler should prepare for higher pressure."
        )

    elif trend == "DECREASING":

        print(
            GREEN +
            "▼ Risk trend is decreasing." +
            RESET
        )

        print(
            "→ System conditions are improving."
        )

    else:

        print(
            CYAN +
            "● Risk trend is stable." +
            RESET
        )

    print()

    print(
        GRAY +
        "Press CTRL+C to stop."
        + RESET
    )


# ============================================================
# MAIN CONTROL ENGINE
# ============================================================

def main():

    previous_risk = None

    print_header()

    print(
        GREEN +
        "AdaptiveMind Control Engine Started"
        + RESET
    )

    print(
        f"{WHITE}Reading data from: "
        f"{DATA_FILE}{RESET}"
    )

    print(
        f"{WHITE}Refresh interval: "
        f"{REFRESH_SECONDS} seconds{RESET}"
    )

    print()

    time.sleep(2)

    while True:

        try:

            data = read_latest_data()

            # ------------------------------------------------
            # If CSV has no usable data
            # ------------------------------------------------

            if data is None:

                clear_screen()
                print_header()

                print(
                    YELLOW +
                    "⚠ Waiting for monitoring data..."
                    + RESET
                )

                print(
                    f"Make sure {DATA_FILE} "
                    f"is being generated by monitor.py."
                )

                time.sleep(REFRESH_SECONDS)

                continue

            # ------------------------------------------------
            # Calculate adaptive risk
            # ------------------------------------------------

            cpu = data["cpu"]
            memory = data["memory"]

            risk = calculate_risk(
                cpu,
                memory
            )

            level = get_risk_level(risk)

            decision = get_scheduler_decision(
                risk
            )

            priority = get_priority(
                risk
            )

            action = get_action(
                risk
            )

            trend = get_trend(
                previous_risk,
                risk
            )

            # ------------------------------------------------
            # Find actual active process
            # ------------------------------------------------

            active_process = find_active_process()

            # ------------------------------------------------
            # Apply scheduling policy safely
            # ------------------------------------------------

            if active_process:

                apply_priority(
                    active_process["name"],
                    priority
                )

            # ------------------------------------------------
            # Display everything
            # ------------------------------------------------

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

            print()

            print(
                CYAN +
                "=" * 70 +
                RESET
            )

            print(
                GREEN +
                "AdaptiveMind Control Engine Stopped"
                + RESET
            )

            print(
                CYAN +
                "=" * 70 +
                RESET
            )

            break

        except Exception as error:

            print()

            print(
                RED +
                f"⚠ Controller error: {error}"
                + RESET
            )

            time.sleep(REFRESH_SECONDS)


# ============================================================
# START PROGRAM
# ============================================================

if __name__ == "__main__":
    main()