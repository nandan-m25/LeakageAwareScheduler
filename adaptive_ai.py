import csv
import os
import numpy as np

from sklearn.ensemble import RandomForestClassifier


DATA_FILE = "data.csv"

POLICIES = [
    "FCFS",
    "SJF",
    "ROUND ROBIN",
    "PRIORITY"
]


# ============================================================
# READ REAL SYSTEM DATA
# ============================================================

def read_system_data():

    if not os.path.exists(DATA_FILE):
        print("ERROR: data.csv not found.")
        return None

    rows = []

    with open(
        DATA_FILE,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            try:

                clean = {
                    k.strip().lower(): v.strip()
                    for k, v in row.items()
                    if k
                }

                rows.append({
                    "cpu": float(clean["cpu"]),
                    "memory": float(clean["memory"]),
                    "context": float(
                        clean["context_switches"]
                    ),
                    "workload": clean["workload"].upper()
                })

            except (ValueError, KeyError):
                continue

    if not rows:
        return None

    return rows


# ============================================================
# ADAPTIVE RISK
# ============================================================

def calculate_risk(cpu, memory, context):

    cpu_score = min(cpu, 100)

    memory_score = min(memory, 100)

    context_score = min(
        context / 10_000_000 * 100,
        100
    )

    risk = (
        cpu_score * 0.30
        + memory_score * 0.50
        + context_score * 0.20
    )

    return round(risk, 2)


# ============================================================
# WORKLOAD FEATURES
# ============================================================

def workload_code(workload):

    mapping = {
        "CPU": 0,
        "MEMORY": 1,
        "CACHE": 2,
        "MIXED": 3
    }

    return mapping.get(workload, 3)


# ============================================================
# GENERATE TRAINING DATA
# ============================================================

def create_training_data():

    X = []
    y = []

    rng = np.random.default_rng(42)

    for _ in range(4000):

        workload = rng.integers(0, 4)

        cpu = rng.uniform(5, 100)

        memory = rng.uniform(20, 98)

        context = rng.uniform(
            100_000,
            10_000_000
        )

        risk = calculate_risk(
            cpu,
            memory,
            context
        )

        # Adaptive training policy.
        #
        # These are starting policies.
        # Later we will replace this with
        # experimentally measured labels.

        if risk >= 80:

            if memory >= cpu:
                policy = "PRIORITY"
            else:
                policy = "ROUND ROBIN"

        elif risk >= 60:

            if workload == 1:
                policy = "PRIORITY"

            elif workload == 0:
                policy = "ROUND ROBIN"

            elif workload == 2:
                policy = "SJF"

            else:
                policy = "ROUND ROBIN"

        else:

            if workload == 0:
                policy = "ROUND ROBIN"

            elif workload == 1:
                policy = "PRIORITY"

            elif workload == 2:
                policy = "SJF"

            else:
                policy = "FCFS"

        X.append([
            cpu,
            memory,
            context / 10_000_000,
            workload,
            risk
        ])

        y.append(policy)

    return np.array(X), np.array(y)


# ============================================================
# TRAIN MODEL
# ============================================================

def train_model():

    X, y = create_training_data()

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(X, y)

    return model


# ============================================================
# MAIN ADAPTIVE AI
# ============================================================

def main():

    print("\n")
    print("=" * 70)
    print("          ADAPTIVEMIND AI CONTROLLER")
    print("=" * 70)

    rows = read_system_data()

    if not rows:
        print("No monitoring data available.")
        return

    # Latest real laptop measurement
    current = rows[-1]

    cpu = current["cpu"]
    memory = current["memory"]
    context = current["context"]
    workload = current["workload"]

    risk = calculate_risk(
        cpu,
        memory,
        context
    )

    print("\nREAL SYSTEM STATE")
    print("-" * 70)

    print(f"CPU Usage          : {cpu:.2f}%")
    print(f"Memory Usage       : {memory:.2f}%")
    print(f"Context Switches   : {context:.0f}")
    print(f"Detected Workload  : {workload}")
    print(f"Adaptive Risk      : {risk:.2f}/100")

    # --------------------------------------------------------
    # Train adaptive model
    # --------------------------------------------------------

    print("\nTraining AdaptiveMind model...")

    model = train_model()

    feature_vector = [[
        cpu,
        memory,
        context / 10_000_000,
        workload_code(workload),
        risk
    ]]

    prediction = model.predict(
        feature_vector
    )[0]

    probabilities = model.predict_proba(
        feature_vector
    )[0]

    # --------------------------------------------------------
    # Result
    # --------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("             ADAPTIVEMIND DECISION")
    print("=" * 70)

    print(
        f"\nRecommended Policy : "
        f"{prediction}"
    )

    print(
        f"Current Risk      : "
        f"{risk:.2f}/100"
    )

    if risk >= 80:
        level = "HIGH"
    elif risk >= 60:
        level = "MEDIUM-HIGH"
    elif risk >= 35:
        level = "MEDIUM"
    else:
        level = "LOW"

    print(
        f"Risk Level        : "
        f"{level}"
    )

    print("\nPolicy Confidence")

    for policy, probability in zip(
        model.classes_,
        probabilities
    ):

        print(
            f"{policy:<15} "
            f"{probability * 100:>6.2f}%"
        )

    print("\n")
    print("=" * 70)
    print("        REAL-TIME ADAPTIVE DECISION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()