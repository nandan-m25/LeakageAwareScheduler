import random
import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report


POLICIES = [
    "FCFS",
    "SJF",
    "ROUND ROBIN",
    "PRIORITY"
]

QUANTUM = 4


# ============================================================
# Scheduling simulations
# ============================================================

def fcfs(processes):

    time = 0
    results = []

    for pid, arrival, burst, priority in sorted(
        processes, key=lambda x: (x[1], x[0])
    ):

        if time < arrival:
            time = arrival

        start = time
        completion = start + burst
        time = completion

        results.append({
            "waiting": start - arrival,
            "turnaround": completion - arrival,
            "response": start - arrival,
            "completion": completion
        })

    return results


def sjf(processes):

    remaining = processes.copy()
    results = []
    time = 0

    while remaining:

        available = [
            p for p in remaining
            if p[1] <= time
        ]

        if not available:
            time = min(p[1] for p in remaining)
            continue

        process = min(
            available,
            key=lambda x: (x[2], x[1])
        )

        remaining.remove(process)

        pid, arrival, burst, priority = process

        start = time
        completion = start + burst

        results.append({
            "waiting": start - arrival,
            "turnaround": completion - arrival,
            "response": start - arrival,
            "completion": completion
        })

        time = completion

    return results


def priority_scheduling(processes):

    remaining = processes.copy()
    results = []
    time = 0

    while remaining:

        available = [
            p for p in remaining
            if p[1] <= time
        ]

        if not available:
            time = min(p[1] for p in remaining)
            continue

        process = min(
            available,
            key=lambda x: (x[3], x[1])
        )

        remaining.remove(process)

        pid, arrival, burst, priority = process

        start = time
        completion = start + burst

        results.append({
            "waiting": start - arrival,
            "turnaround": completion - arrival,
            "response": start - arrival,
            "completion": completion
        })

        time = completion

    return results


def round_robin(processes):

    jobs = []

    for p in processes:
        jobs.append({
            "pid": p[0],
            "arrival": p[1],
            "burst": p[2],
            "remaining": p[2],
            "first_start": None,
            "completion": None
        })

    jobs.sort(key=lambda x: x["arrival"])

    queue = []
    time = 0
    index = 0

    while index < len(jobs) or queue:

        while (
            index < len(jobs)
            and jobs[index]["arrival"] <= time
        ):
            queue.append(jobs[index])
            index += 1

        if not queue:
            time = jobs[index]["arrival"]
            continue

        job = queue.pop(0)

        if job["first_start"] is None:
            job["first_start"] = time

        execution = min(
            QUANTUM,
            job["remaining"]
        )

        time += execution
        job["remaining"] -= execution

        while (
            index < len(jobs)
            and jobs[index]["arrival"] <= time
        ):
            queue.append(jobs[index])
            index += 1

        if job["remaining"] > 0:
            queue.append(job)
        else:
            job["completion"] = time

    results = []

    for job in jobs:

        results.append({
            "waiting": (
                job["completion"]
                - job["arrival"]
                - job["burst"]
            ),
            "turnaround": (
                job["completion"]
                - job["arrival"]
            ),
            "response": (
                job["first_start"]
                - job["arrival"]
            ),
            "completion": job["completion"]
        })

    return results


# ============================================================
# Performance calculation
# ============================================================

def metrics(results):

    waiting = np.mean([
        r["waiting"] for r in results
    ])

    turnaround = np.mean([
        r["turnaround"] for r in results
    ])

    response = np.mean([
        r["response"] for r in results
    ])

    completion = max(
        r["completion"] for r in results
    )

    throughput = len(results) / completion

    return waiting, turnaround, response, throughput


# ============================================================
# Generate diverse workloads
# ============================================================

def generate_workload():

    count = random.randint(6, 15)

    processes = []

    mode = random.choice([
        "SHORT",
        "LONG",
        "INTERACTIVE",
        "PRIORITY",
        "MIXED"
    ])

    for pid in range(1, count + 1):

        arrival = random.randint(0, 15)

        if mode == "SHORT":
            burst = random.randint(1, 8)

        elif mode == "LONG":
            burst = random.randint(15, 40)

        elif mode == "INTERACTIVE":
            burst = random.randint(1, 12)

        elif mode == "PRIORITY":
            burst = random.randint(5, 30)

        else:
            burst = random.randint(1, 40)

        if mode == "PRIORITY":
            priority = random.randint(1, 3)
        else:
            priority = random.randint(1, 10)

        processes.append(
            (pid, arrival, burst, priority)
        )

    return processes


# ============================================================
# Find best policy
# ============================================================

def find_best_policy(processes):

    algorithms = {
        "FCFS": fcfs,
        "SJF": sjf,
        "ROUND ROBIN": round_robin,
        "PRIORITY": priority_scheduling
    }

    scores = {}

    for policy, algorithm in algorithms.items():

        result = algorithm(processes)

        waiting, turnaround, response, throughput = metrics(
            result
        )

        score = (
            waiting * 0.30
            + turnaround * 0.20
            + response * 0.30
            - throughput * 25 * 0.20
        )

        scores[policy] = score

    return min(
        scores,
        key=scores.get
    )


# ============================================================
# Feature extraction
# ============================================================

def features(processes):

    arrivals = [p[1] for p in processes]
    bursts = [p[2] for p in processes]
    priorities = [p[3] for p in processes]

    return [
        len(processes),
        np.mean(arrivals),
        np.std(arrivals),
        np.mean(bursts),
        np.std(bursts),
        max(bursts),
        min(bursts),
        np.mean(priorities),
        np.std(priorities),
        sum(b <= 8 for b in bursts) / len(bursts),
        sum(b >= 20 for b in bursts) / len(bursts)
    ]


# ============================================================
# Build dataset
# ============================================================

def build_dataset(samples=3000):

    X = []
    y = []

    for _ in range(samples):

        workload = generate_workload()

        X.append(
            features(workload)
        )

        y.append(
            find_best_policy(workload)
        )

    return np.array(X), np.array(y)


# ============================================================
# Main
# ============================================================

def main():

    print("\n" + "=" * 70)
    print("       ADAPTIVEMIND ML SCHEDULER")
    print("=" * 70)

    print("\nGenerating diverse workloads...")

    X, y = build_dataset(3000)

    print(f"Total samples : {len(X)}")

    print("\nTraining label distribution:")

    for policy in POLICIES:

        count = np.sum(y == policy)

        print(
            f"{policy:<15}: {count}"
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print("\nTraining Random Forest...")

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(
        X_train,
        y_train
    )

    predictions = model.predict(
        X_test
    )

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    print("\n" + "=" * 70)
    print("MODEL EVALUATION")
    print("=" * 70)

    print(
        f"\nAccuracy : {accuracy * 100:.2f}%"
    )

    print("\nClassification Report:\n")

    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    # --------------------------------------------------------
    # New unseen workload
    # --------------------------------------------------------

    new_workload = generate_workload()

    prediction = model.predict([
        features(new_workload)
    ])[0]

    probabilities = model.predict_proba([
        features(new_workload)
    ])[0]

    print("\n" + "=" * 70)
    print("UNSEEN WORKLOAD PREDICTION")
    print("=" * 70)

    print(
        f"\nProcesses : {len(new_workload)}"
    )

    print(
        f"Recommended Policy : {prediction}"
    )

    print("\nPolicy Confidence:")

    for policy, probability in zip(
        model.classes_,
        probabilities
    ):

        print(
            f"{policy:<15}: "
            f"{probability * 100:.2f}%"
        )

    print("\n" + "=" * 70)
    print("       ADAPTIVEMIND ML COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()