# ============================================================
# ADAPTIVEMIND
# AUTOMATIC BASELINE RESOURCE MONITOR
# ============================================================

import time
import json
import psutil


# ============================================================
# CONFIGURATION
# ============================================================

DURATION = 30
INTERVAL = 1

BASELINE_FILE = "baseline.json"


# ============================================================
# RISK CALCULATION
# ============================================================

def calculate_risk(
    cpu,
    memory
):

    risk = (
        cpu * 0.45
        +
        memory * 0.55
    )

    return round(
        max(
            0,
            min(
                100,
                risk
            )
        ),
        2
    )


# ============================================================
# COLLECT BASELINE
# ============================================================

def collect_baseline():

    cpu_values = []
    memory_values = []
    risk_values = []

    print()

    print(
        "=" * 65
    )

    print(
        "       ADAPTIVEMIND AUTOMATIC BASELINE COLLECTION"
    )

    print(
        "=" * 65
    )

    print()

    print(
        f"Duration : {DURATION} seconds"
    )

    print()

    for second in range(
        DURATION
    ):

        cpu = psutil.cpu_percent(
            interval=INTERVAL
        )

        memory = psutil.virtual_memory().percent

        risk = calculate_risk(
            cpu,
            memory
        )

        cpu_values.append(
            cpu
        )

        memory_values.append(
            memory
        )

        risk_values.append(
            risk
        )

        print(
            f"Sample {second + 1:02d} | "
            f"CPU: {cpu:6.2f}% | "
            f"Memory: {memory:6.2f}% | "
            f"Risk: {risk:6.2f}"
        )


    # ========================================================
    # CALCULATE AVERAGES
    # ========================================================

    average_cpu = (
        sum(cpu_values)
        /
        len(cpu_values)
    )

    average_memory = (
        sum(memory_values)
        /
        len(memory_values)
    )

    average_risk = (
        sum(risk_values)
        /
        len(risk_values)
    )


    minimum_risk = min(
        risk_values
    )

    maximum_risk = max(
        risk_values
    )


    # ========================================================
    # CREATE BASELINE DATA
    # ========================================================

    baseline_data = {

        "cpu": round(
            average_cpu,
            2
        ),

        "memory": round(
            average_memory,
            2
        ),

        "risk": round(
            average_risk,
            2
        ),

        "minimum_risk": round(
            minimum_risk,
            2
        ),

        "maximum_risk": round(
            maximum_risk,
            2
        ),

        "timestamp": time.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }


    # ========================================================
    # SAVE BASELINE
    # ========================================================

    with open(
        BASELINE_FILE,
        "w"
    ) as file:

        json.dump(
            baseline_data,
            file,
            indent=4
        )


    # ========================================================
    # DISPLAY RESULT
    # ========================================================

    print()

    print(
        "=" * 65
    )

    print(
        "              BASELINE RESULT"
    )

    print(
        "=" * 65
    )

    print()

    print(
        f"Baseline CPU    : "
        f"{average_cpu:.2f}%"
    )

    print(
        f"Baseline Memory : "
        f"{average_memory:.2f}%"
    )

    print(
        f"Baseline Risk   : "
        f"{average_risk:.2f}/100"
    )

    print()

    print(
        f"Minimum Risk    : "
        f"{minimum_risk:.2f}"
    )

    print(
        f"Maximum Risk    : "
        f"{maximum_risk:.2f}"
    )

    print()

    print(
        f"Baseline saved to: "
        f"{BASELINE_FILE}"
    )

    print()

    print(
        "=" * 65
    )

    print(
        "       AUTOMATIC BASELINE COLLECTION COMPLETE"
    )

    print(
        "=" * 65
    )


# ============================================================
# MAIN
# ============================================================

def main():

    collect_baseline()


# ============================================================
# PROGRAM START
# ============================================================

if __name__ == "__main__":

    main()