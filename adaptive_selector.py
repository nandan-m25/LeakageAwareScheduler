import csv
import os
from statistics import mean


DATA_FILE = "data.csv"


# ============================================================
# AdaptiveMind - Advanced Scheduling Policy Selector
# ============================================================

print("\n==========================================")
print("   ADAPTIVEMIND ADVANCED POLICY ENGINE")
print("==========================================\n")


# ============================================================
# Load monitoring data
# ============================================================

def load_data():

    if not os.path.exists(
        DATA_FILE
    ):

        print(
            "ERROR: data.csv not found."
        )

        return []


    rows = []


    with open(
        DATA_FILE,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(
            file
        )


        for row in reader:

            try:

                clean = {
                    key.strip().lower(): value.strip()
                    for key, value in row.items()
                    if key is not None
                }


                rows.append({

                    "cpu": float(
                        clean["cpu"]
                    ),

                    "memory": float(
                        clean["memory"]
                    ),

                    "workload": clean[
                        "workload"
                    ].upper(),

                    "context_switches": int(
                        float(
                            clean[
                                "context_switches"
                            ]
                        )
                    )

                })


            except (
                ValueError,
                KeyError
            ):

                continue


    return rows


# ============================================================
# Workload analysis
# ============================================================

def analyze_workload(
    rows
):

    if not rows:

        return None


    recent = rows[-15:]


    avg_cpu = mean(
        row["cpu"]
        for row in recent
    )


    avg_memory = mean(
        row["memory"]
        for row in recent
    )


    avg_context_switches = mean(
        row["context_switches"]
        for row in recent
    )


    workloads = [

        row["workload"]

        for row in recent

        if row["workload"]

    ]


    if workloads:

        workload = max(
            set(workloads),
            key=workloads.count
        )

    else:

        workload = "UNKNOWN"


    return {

        "cpu": avg_cpu,

        "memory": avg_memory,

        "context_switches":
            avg_context_switches,

        "workload": workload

    }


# ============================================================
# Adaptive policy scoring
# ============================================================

def calculate_policy_scores(
    cpu,
    memory,
    workload,
    context_switches
):

    workload = workload.upper()


    scores = {

        "FCFS": 0.0,

        "SJF": 0.0,

        "ROUND ROBIN": 0.0,

        "PRIORITY": 0.0

    }


    # ========================================================
    # CPU PRESSURE
    # ========================================================

    if cpu >= 80:

        scores[
            "ROUND ROBIN"
        ] += 4

        scores[
            "PRIORITY"
        ] += 2


    elif cpu >= 60:

        scores[
            "ROUND ROBIN"
        ] += 3

        scores[
            "PRIORITY"
        ] += 1


    elif cpu < 30:

        scores[
            "SJF"
        ] += 3

        scores[
            "FCFS"
        ] += 1


    # ========================================================
    # MEMORY PRESSURE
    # ========================================================

    if memory >= 90:

        scores[
            "PRIORITY"
        ] += 5


    elif memory >= 80:

        scores[
            "PRIORITY"
        ] += 4


    elif memory < 60:

        scores[
            "SJF"
        ] += 2


    # ========================================================
    # WORKLOAD CHARACTERISTICS
    # ========================================================

    if workload == "CPU":

        scores[
            "ROUND ROBIN"
        ] += 4


    elif workload == "MEMORY":

        scores[
            "PRIORITY"
        ] += 4


    elif workload == "CACHE":

        scores[
            "SJF"
        ] += 4


    elif workload == "MIXED":

        scores[
            "ROUND ROBIN"
        ] += 3


    # ========================================================
    # CONTEXT SWITCH PRESSURE
    # ========================================================

    if context_switches >= 10000:

        scores[
            "FCFS"
        ] += 2

        scores[
            "SJF"
        ] += 1


    elif context_switches >= 5000:

        scores[
            "SJF"
        ] += 1


    # ========================================================
    # NORMAL LOW-PRESSURE CASE
    # ========================================================

    if (
        cpu < 30
        and memory < 70
        and workload == "UNKNOWN"
    ):

        scores[
            "SJF"
        ] += 2


    return scores


# ============================================================
# Select best policy
# ============================================================

def select_policy(
    cpu,
    memory,
    workload,
    context_switches=0
):

    scores = calculate_policy_scores(

        cpu,

        memory,

        workload,

        context_switches

    )


    policy = max(
        scores,
        key=scores.get
    )


    total_score = sum(
        scores.values()
    )


    if total_score > 0:

        confidence = (
            scores[policy]
            /
            total_score
        ) * 100

    else:

        confidence = 0.0


    # ========================================================
    # Decision explanation
    # ========================================================

    if policy == "ROUND ROBIN":

        explanation = (
            "High CPU pressure or "
            "time-sharing workload detected."
        )


    elif policy == "PRIORITY":

        explanation = (
            "High memory pressure or "
            "priority-sensitive workload detected."
        )


    elif policy == "SJF":

        explanation = (
            "Low resource pressure or "
            "short-burst workload detected."
        )


    else:

        explanation = (
            "Low scheduling pressure; "
            "simple queue-based scheduling selected."
        )


    return (
        policy,
        confidence,
        explanation,
        scores
    )


# ============================================================
# Main
# ============================================================

rows = load_data()


if not rows:

    print(
        "No valid monitoring data available."
    )


else:

    analysis = analyze_workload(
        rows
    )


    policy, confidence, explanation, scores = select_policy(

        analysis["cpu"],

        analysis["memory"],

        analysis["workload"],

        analysis["context_switches"]

    )


    print(
        "------------------------------------------"
    )

    print(
        "CURRENT WORKLOAD ANALYSIS"
    )

    print(
        "------------------------------------------"
    )


    print(
        f"Average CPU Usage    : "
        f"{analysis['cpu']:.2f}%"
    )


    print(
        f"Average Memory Usage : "
        f"{analysis['memory']:.2f}%"
    )


    print(
        f"Context Switches     : "
        f"{analysis['context_switches']:.0f}"
    )


    print(
        f"Detected Workload    : "
        f"{analysis['workload']}"
    )


    print()

    print(
        "------------------------------------------"
    )

    print(
        "ADAPTIVEMIND DECISION"
    )

    print(
        "------------------------------------------"
    )


    print(
        f"Selected Policy      : "
        f"{policy}"
    )


    print(
        f"Confidence           : "
        f"{confidence:.2f}%"
    )


    print(
        f"Reason               : "
        f"{explanation}"
    )


    print()

    print(
        "POLICY SCORES"
    )


    for name, score in scores.items():

        print(
            f"{name:15} : "
            f"{score:.2f}"
        )


    print()

    print(
        "=========================================="
    )

    print(
        " Adaptive Policy Selection Complete"
    )

    print(
        "=========================================="
    )