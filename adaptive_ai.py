import csv
import os
import numpy as np

from sklearn.ensemble import RandomForestClassifier

DATA_FILE = "data.csv"

CPU_WEIGHT = 0.35
MEMORY_WEIGHT = 0.45
CONTEXT_WEIGHT = 0.20
CONTEXT_LIMIT = 10_000_000

POLICIES = [
    "FCFS",
    "SJF",
    "ROUND ROBIN",
    "PRIORITY"
]

WORKLOADS = {
    "CPU": 0,
    "MEMORY": 1,
    "CACHE": 2,
    "MIXED": 3
}


# ------------------------------------------------------------
# COMMON RISK CALCULATION
# ------------------------------------------------------------

def calculate_risk(cpu, memory, context):

    cpu = max(0, min(100, float(cpu)))
    memory = max(0, min(100, float(memory)))

    context_score = max(
        0,
        min(100, float(context) / CONTEXT_LIMIT * 100)
    )

    risk = (
        cpu * CPU_WEIGHT
        + memory * MEMORY_WEIGHT
        + context_score * CONTEXT_WEIGHT
    )

    return round(min(100, risk), 2)


def get_risk_level(risk):

    if risk >= 65:
        return "HIGH"
    elif risk >= 35:
        return "MEDIUM"
    return "LOW"


# ------------------------------------------------------------
# READ SYSTEM DATA
# ------------------------------------------------------------

def read_system_data():

    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError(
            "data.csv not found. Run monitor.py first."
        )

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
                    if k and v is not None
                }

                rows.append({
                    "cpu": float(clean["cpu"]),
                    "memory": float(clean["memory"]),
                    "context": float(
                        clean["context_switches"]
                    ),
                    "workload": clean["workload"].upper()
                })

            except (ValueError, KeyError, AttributeError):
                continue

    return rows


# ------------------------------------------------------------
# WORKLOAD FEATURES
# ------------------------------------------------------------

def workload_code(workload):
    return WORKLOADS.get(workload.upper(), 3)


# ------------------------------------------------------------
# GENERATE SYNTHETIC TRAINING DATA
# ------------------------------------------------------------

def create_training_data():

    X = []
    y = []

    rng = np.random.default_rng(42)

    for _ in range(4000):

        workload = int(rng.integers(0, 4))

        cpu = rng.uniform(5, 100)
        memory = rng.uniform(5, 100)

        context = rng.uniform(
            100_000,
            CONTEXT_LIMIT
        )

        risk = calculate_risk(
            cpu,
            memory,
            context
        )

        # These are heuristic-generated training labels.
        # They are not experimentally proven optimal policies.

        if risk >= 80:

            policy = (
                "PRIORITY"
                if memory >= cpu
                else "ROUND ROBIN"
            )

        elif risk >= 60:

            if workload == 1:
                policy = "PRIORITY"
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
            context / CONTEXT_LIMIT,
            workload,
            risk
        ])

        y.append(policy)

    return np.asarray(X), np.asarray(y)


# ------------------------------------------------------------
# TRAIN RANDOM FOREST
# ------------------------------------------------------------

def train_model():

    X, y = create_training_data()

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1
    )

    model.fit(X, y)

    return model


# ------------------------------------------------------------
# ADAPTIVE AI CONTROLLER
# ------------------------------------------------------------

def main():

    print("\n" + "=" * 70)
    print("             ADAPTIVEMIND AI CONTROLLER")
    print("=" * 70)

    rows = read_system_data()

    if not rows:
        print("No valid monitoring data available.")
        return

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

    print("\nREAL SYSTEM MEASUREMENTS")
    print("-" * 70)

    print(f"CPU Usage         : {cpu:.2f}%")
    print(f"Memory Usage      : {memory:.2f}%")
    print(f"Context Switches  : {context:.0f}")
    print(f"Workload          : {workload}")
    print(f"Adaptive Risk     : {risk:.2f}/100")
    print(f"Risk Level        : {get_risk_level(risk)}")

    print("\nTraining Random Forest model...")

    model = train_model()

    features = [[
        cpu,
        memory,
        context / CONTEXT_LIMIT,
        workload_code(workload),
        risk
    ]]

    prediction = model.predict(features)[0]
    probabilities = model.predict_proba(features)[0]

    print("\n" + "=" * 70)
    print("                ADAPTIVE AI DECISION")
    print("=" * 70)

    print(f"\nRecommended Policy : {prediction}")

    print("\nPolicy Confidence:")

    for policy, probability in zip(
        model.classes_,
        probabilities
    ):

        print(
            f"{policy:<18}: {probability * 100:.2f}%"
        )

    print("\nModel Information:")
    print("Algorithm : Random Forest Classifier")
    print("Training  : Synthetic heuristic-generated labels")
    print("Purpose   : Demonstration of adaptive policy selection")
    print("Note      : Confidence is not real-world accuracy.")

    print("\n" + "=" * 70)
    print("             AI DECISION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":

    try:
        main()

    except (FileNotFoundError, PermissionError, OSError) as error:
        print(f"ERROR: {error}")