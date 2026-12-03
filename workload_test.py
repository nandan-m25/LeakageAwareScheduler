# ============================================================
# ADAPTIVEMIND
# CONTROLLED WORKLOAD TEST
# ============================================================

import time
import json
import psutil
import multiprocessing


# ============================================================
# BASELINE VALUES
# ============================================================

# ============================================================
# AUTOMATIC BASELINE
# ============================================================

import json


BASELINE_FILE = "baseline.json"


with open(
    BASELINE_FILE,
    "r"
) as file:

    baseline_data = json.load(
        file
    )


BASELINE_CPU = baseline_data.get(
    "cpu",
    0
)

BASELINE_MEMORY = baseline_data.get(
    "memory",
    0
)

BASELINE_RISK = baseline_data.get(
    "risk",
    0
)

# ============================================================
# CONFIGURATION
# ============================================================

TEST_DURATION = 30
SAMPLE_INTERVAL = 2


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
# CPU WORKLOAD
# ============================================================

def cpu_worker():

    end_time = (
        time.time()
        +
        TEST_DURATION
    )

    while time.time() < end_time:

        value = 0

        for number in range(
            1,
            100000
        ):

            value += (
                number
                *
                number
            )


# ============================================================
# START CPU WORKLOAD
# ============================================================

def start_cpu_workload():

    process_count = max(
        1,
        multiprocessing.cpu_count() // 2
    )

    processes = []

    for _ in range(
        process_count
    ):

        process = multiprocessing.Process(
            target=cpu_worker
        )

        process.start()

        processes.append(
            process
        )

    return processes


# ============================================================
# MONITOR WORKLOAD
# ============================================================

def monitor_workload():

    print()

    print(
        "============================================================"
    )

    print(
        "        ADAPTIVEMIND CONTROLLED WORKLOAD TEST"
    )

    print(
        "============================================================"
    )

    print()

    print(
        f"Baseline CPU    : "
        f"{BASELINE_CPU:.2f}%"
    )

    print(
        f"Baseline Memory : "
        f"{BASELINE_MEMORY:.2f}%"
    )

    print(
        f"Baseline Risk   : "
        f"{BASELINE_RISK:.2f}/100"
    )

    print()

    print(
        "Starting CPU workload..."
    )

    print()

    processes = start_cpu_workload()

    cpu_values = []

    memory_values = []

    risk_values = []

    start_time = time.time()

    try:

        while (
            time.time()
            -
            start_time
            <
            TEST_DURATION
        ):

            cpu = psutil.cpu_percent(
                interval=1
            )

            memory = psutil.virtual_memory().percent

            risk = calculate_risk(
                cpu,
                memory
            )

            cpu_delta = (
                cpu
                -
                BASELINE_CPU
            )

            memory_delta = (
                memory
                -
                BASELINE_MEMORY
            )

            risk_delta = (
                risk
                -
                BASELINE_RISK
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
                f"Risk: {risk:6.2f}   "
                f"ΔCPU: {cpu_delta:+6.2f}   "
                f"ΔMemory: {memory_delta:+6.2f}   "
                f"ΔRisk: {risk_delta:+6.2f}"
            )

            time.sleep(
                SAMPLE_INTERVAL
            )

    finally:

        print()

        print(
            "Stopping workload..."
        )

        for process in processes:

            process.terminate()

        for process in processes:

            process.join()


    # ========================================================
    # CALCULATE RESULTS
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

    cpu_delta = (
        average_cpu
        -
        BASELINE_CPU
    )

    memory_delta = (
        average_memory
        -
        BASELINE_MEMORY
    )

    risk_delta = (
        average_risk
        -
        BASELINE_RISK
    )


    # ========================================================
    # FINAL RESULT
    # ========================================================

    print()

    print(
        "============================================================"
    )

    print(
        "              WORKLOAD TEST RESULT"
    )

    print(
        "============================================================"
    )

    print()

    print(
        f"Average CPU       : "
        f"{average_cpu:.2f}%"
    )

    print(
        f"Average Memory    : "
        f"{average_memory:.2f}%"
    )

    print(
        f"Average Risk      : "
        f"{average_risk:.2f}/100"
    )

    print()

    print(
        f"CPU Change        : "
        f"{cpu_delta:+.2f}%"
    )

    print(
        f"Memory Change     : "
        f"{memory_delta:+.2f}%"
    )

    print(
        f"Risk Change       : "
        f"{risk_delta:+.2f}"
    )

    print()

    print(
        "============================================================"
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    monitor_workload()