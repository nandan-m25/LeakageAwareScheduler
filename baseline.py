# ============================================================
# ADAPTIVEMIND
# BASELINE RESOURCE MONITOR
# ============================================================

import time
import psutil


# ============================================================
# CONFIGURATION
# ============================================================

SAMPLE_INTERVAL = 3
BASELINE_DURATION = 30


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

    print()
    print(
        "============================================================"
    )

    print(
        "        ADAPTIVEMIND BASELINE COLLECTION"
    )

    print(
        "============================================================"
    )

    print()

    print(
        "Collecting normal system baseline..."
    )

    print(
        f"Duration : {BASELINE_DURATION} seconds"
    )

    print()

    cpu_values = []
    memory_values = []
    risk_values = []

    start_time = time.time()

    while (
        time.time()
        -
        start_time
        <
        BASELINE_DURATION
    ):

        cpu = psutil.cpu_percent(
            interval=1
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
            f"CPU: {cpu:6.2f}%   "
            f"Memory: {memory:6.2f}%   "
            f"Risk: {risk:6.2f}"
        )

        time.sleep(
            SAMPLE_INTERVAL
        )


    # ========================================================
    # CALCULATE BASELINE AVERAGES
    # ========================================================

    baseline_cpu = (
        sum(cpu_values)
        /
        len(cpu_values)
    )

    baseline_memory = (
        sum(memory_values)
        /
        len(memory_values)
    )

    baseline_risk = (
        sum(risk_values)
        /
        len(risk_values)
    )


    # ========================================================
    # DISPLAY RESULT
    # ========================================================

    print()

    print(
        "============================================================"
    )

    print(
        "              BASELINE RESULT"
    )

    print(
        "============================================================"
    )

    print()

    print(
        f"Baseline CPU    : "
        f"{baseline_cpu:.2f}%"
    )

    print(
        f"Baseline Memory : "
        f"{baseline_memory:.2f}%"
    )

    print(
        f"Baseline Risk   : "
        f"{baseline_risk:.2f}/100"
    )

    print()

    print(
        "Baseline collection completed."
    )

    print(
        "============================================================"
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    collect_baseline()