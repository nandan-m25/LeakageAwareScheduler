import csv
import random
import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

import matplotlib.pyplot as plt


# ============================================================
# AdaptiveMind - Research Experiment
# ============================================================

POLICIES = [
    "FCFS",
    "SJF",
    "ROUND ROBIN",
    "PRIORITY"
]

QUANTUM = 4

DATASET_SIZE = 2000


# ============================================================
# Scheduling Algorithms
# ============================================================

def fcfs(processes):

    time = 0
    results = []

    for pid, arrival, burst, priority in sorted(
        processes,
        key=lambda x: (x[1], x[0])
    ):

        if time < arrival:
            time = arrival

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

    jobs.sort(key=lambda x: (x["arrival"], x["pid"]))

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

            if index < len(jobs):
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
            "waiting":
                job["completion"]
                - job["arrival"]
                - job["burst"],

            "turnaround":
                job["completion"]
                - job["arrival"],

            "response":
                job["first_start"]
                - job["arrival"],

            "completion":
                job["completion"]
        })

    return results


# ============================================================
# Metrics
# ============================================================

def calculate_metrics(results):

    waiting = np.mean([
        r["waiting"]
        for r in results
    ])

    turnaround = np.mean([
        r["turnaround"]
        for r in results
    ])

    response = np.mean([
        r["response"]
        for r in results
    ])

    completion = max([
        r["completion"]
        for r in results
    ])

    throughput = len(results) / completion

    # Jain fairness index based on turnaround equality
    values = np.array([
        r["turnaround"]
        for r in results
    ])

    fairness = (
        np.sum(values) ** 2
        /
        (
            len(values)
            * np.sum(values ** 2)
        )
    )

    return {
        "waiting": waiting,
        "turnaround": turnaround,
        "response": response,
        "throughput": throughput,
        "fairness": fairness
    }


# ============================================================
# Generate Diverse Workloads
# ============================================================

def generate_workload():

    count = random.randint(5, 15)

    mode = random.choice([
        "SHORT",
        "LONG",
        "INTERACTIVE",
        "PRIORITY",
        "MIXED"
    ])

    processes = []

    for pid in range(1, count + 1):

        arrival = random.randint(0, 20)

        if mode == "SHORT":
            burst = random.randint(1, 8)

        elif mode == "LONG":
            burst = random.randint(15, 40)

        elif mode == "INTERACTIVE":
            burst = random.randint(1, 15)

        elif mode == "PRIORITY":
            burst = random.randint(5, 30)

        else:
            burst = random.randint(1, 40)

        priority = random.randint(1, 10)

        processes.append(
            (
                pid,
                arrival,
                burst,
                priority
            )
        )

    return processes


# ============================================================
# Workload Features
# ============================================================

def extract_features(processes):

    arrivals = np.array([
        p[1] for p in processes
    ])

    bursts = np.array([
        p[2] for p in processes
    ])

    priorities = np.array([
        p[3] for p in processes
    ])

    return [
        len(processes),

        np.mean(arrivals),
        np.std(arrivals),

        np.mean(bursts),
        np.std(bursts),

        np.max(bursts),
        np.min(bursts),

        np.mean(priorities),
        np.std(priorities),

        np.mean(bursts) / (
            np.mean(arrivals) + 1
        ),

        np.mean(bursts > 20),

        np.mean(bursts <= 8)
    ]


# ============================================================
# Evaluate Every Policy
# ============================================================

def evaluate_policies(processes):

    algorithms = {
        "FCFS": fcfs,
        "SJF": sjf,
        "ROUND ROBIN": round_robin,
        "PRIORITY": priority_scheduling
    }

    results = {}

    for policy, algorithm in algorithms.items():

        scheduling_result = algorithm(
            processes
        )

        results[policy] = calculate_metrics(
            scheduling_result
        )

    return results


# ============================================================
# Multi-objective Score
# ============================================================

def performance_score(metrics):

    return (
        metrics["waiting"] * 0.30
        + metrics["turnaround"] * 0.20
        + metrics["response"] * 0.25
        - metrics["throughput"] * 20 * 0.15
        - metrics["fairness"] * 10 * 0.10
    )


# ============================================================
# Find Experimentally Best Policy
# ============================================================

def find_best_policy(processes):

    results = evaluate_policies(
        processes
    )

    scores = {
        policy: performance_score(metric)
        for policy, metric
        in results.items()
    }

    best = min(
        scores,
        key=scores.get
    )

    return best, results


# ============================================================
# Build Dataset
# ============================================================

def build_dataset():

    X = []
    y = []

    workloads = []

    print(
        f"Generating {DATASET_SIZE} workloads..."
    )

    for _ in range(DATASET_SIZE):

        workload = generate_workload()

        best_policy, _ = find_best_policy(
            workload
        )

        X.append(
            extract_features(workload)
        )

        y.append(best_policy)

        workloads.append(workload)

    return (
        np.array(X),
        np.array(y),
        workloads
    )


# ============================================================
# Train AdaptiveMind
# ============================================================

def train_adaptive_model(X_train, y_train):

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=14,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(
        X_train,
        y_train
    )

    return model


# ============================================================
# Save Research Results
# ============================================================

def save_results(rows):

    filename = "research_results.csv"

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "workload_id",
                "adaptive_policy",
                "best_policy",
                "adaptive_waiting",
                "best_waiting",
                "adaptive_turnaround",
                "best_turnaround",
                "adaptive_response",
                "best_response",
                "adaptive_throughput",
                "best_throughput",
                "adaptive_fairness",
                "best_fairness"
            ]
        )

        writer.writeheader()

        writer.writerows(rows)

    return filename


# ============================================================
# Main Research Experiment
# ============================================================

def main():

    random.seed(42)

    print("\n")
    print("=" * 75)
    print("          ADAPTIVEMIND RESEARCH EXPERIMENT")
    print("=" * 75)

    # --------------------------------------------------------
    # Dataset
    # --------------------------------------------------------

    X, y, workloads = build_dataset()

    print("\nTraining policy distribution:")

    for policy in POLICIES:

        count = np.sum(
            y == policy
        )

        print(
            f"{policy:<15}: {count}"
        )

    # --------------------------------------------------------
    # Train / Test
    # --------------------------------------------------------

    (
        X_train,
        X_test,
        y_train,
        y_test,
        train_workloads,
        test_workloads
    ) = train_test_split(
        X,
        y,
        workloads,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print("\n")
    print(
        f"Training workloads : "
        f"{len(X_train)}"
    )

    print(
        f"Unseen test workloads : "
        f"{len(X_test)}"
    )

    # --------------------------------------------------------
    # Train
    # --------------------------------------------------------

    print("\nTraining AdaptiveMind...")

    model = train_adaptive_model(
        X_train,
        y_train
    )

    # --------------------------------------------------------
    # ML Accuracy
    # --------------------------------------------------------

    predictions = model.predict(
        X_test
    )

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    print("\n")
    print("=" * 75)
    print("             MACHINE LEARNING RESULTS")
    print("=" * 75)

    print(
        f"\nPrediction Accuracy : "
        f"{accuracy * 100:.2f}%"
    )

    # --------------------------------------------------------
    # Evaluate unseen workloads
    # --------------------------------------------------------

    research_rows = []

    adaptive_waiting = []
    best_waiting = []

    adaptive_turnaround = []
    best_turnaround = []

    adaptive_response = []
    best_response = []

    adaptive_throughput = []
    best_throughput = []

    adaptive_fairness = []
    best_fairness = []

    correct = 0

    print("\nEvaluating unseen workloads...")

    for i, workload in enumerate(
        test_workloads
    ):

        actual_best, all_results = find_best_policy(
            workload
        )

        predicted_policy = model.predict([
            extract_features(workload)
        ])[0]

        adaptive = all_results[
            predicted_policy
        ]

        best = all_results[
            actual_best
        ]

        if predicted_policy == actual_best:
            correct += 1

        adaptive_waiting.append(
            adaptive["waiting"]
        )

        best_waiting.append(
            best["waiting"]
        )

        adaptive_turnaround.append(
            adaptive["turnaround"]
        )

        best_turnaround.append(
            best["turnaround"]
        )

        adaptive_response.append(
            adaptive["response"]
        )

        best_response.append(
            best["response"]
        )

        adaptive_throughput.append(
            adaptive["throughput"]
        )

        best_throughput.append(
            best["throughput"]
        )

        adaptive_fairness.append(
            adaptive["fairness"]
        )

        best_fairness.append(
            best["fairness"]
        )

        research_rows.append({
            "workload_id": i + 1,
            "adaptive_policy": predicted_policy,
            "best_policy": actual_best,
            "adaptive_waiting":
                adaptive["waiting"],
            "best_waiting":
                best["waiting"],
            "adaptive_turnaround":
                adaptive["turnaround"],
            "best_turnaround":
                best["turnaround"],
            "adaptive_response":
                adaptive["response"],
            "best_response":
                best["response"],
            "adaptive_throughput":
                adaptive["throughput"],
            "best_throughput":
                best["throughput"],
            "adaptive_fairness":
                adaptive["fairness"],
            "best_fairness":
                best["fairness"]
        })

    # --------------------------------------------------------
    # Calculate final averages
    # --------------------------------------------------------

    avg_adaptive_waiting = np.mean(
        adaptive_waiting
    )

    avg_best_waiting = np.mean(
        best_waiting
    )

    avg_adaptive_turnaround = np.mean(
        adaptive_turnaround
    )

    avg_best_turnaround = np.mean(
        best_turnaround
    )

    avg_adaptive_response = np.mean(
        adaptive_response
    )

    avg_best_response = np.mean(
        best_response
    )

    avg_adaptive_throughput = np.mean(
        adaptive_throughput
    )

    avg_best_throughput = np.mean(
        best_throughput
    )

    avg_adaptive_fairness = np.mean(
        adaptive_fairness
    )

    avg_best_fairness = np.mean(
        best_fairness
    )

    selection_accuracy = (
        correct
        / len(test_workloads)
        * 100
    )

    # --------------------------------------------------------
    # Improvement
    # --------------------------------------------------------

    waiting_improvement = (
        (
            avg_best_waiting
            - avg_adaptive_waiting
        )
        / avg_best_waiting
        * 100
    )

    turnaround_improvement = (
        (
            avg_best_turnaround
            - avg_adaptive_turnaround
        )
        / avg_best_turnaround
        * 100
    )

    response_improvement = (
        (
            avg_best_response
            - avg_adaptive_response
        )
        / avg_best_response
        * 100
    )

    throughput_difference = (
        (
            avg_adaptive_throughput
            - avg_best_throughput
        )
        / avg_best_throughput
        * 100
    )

    # --------------------------------------------------------
    # Print final results
    # --------------------------------------------------------

    print("\n")
    print("=" * 75)
    print("             FINAL RESEARCH RESULTS")
    print("=" * 75)

    print(
        f"\nAdaptiveMind Selection Accuracy : "
        f"{selection_accuracy:.2f}%"
    )

    print("\nAverage Waiting Time")

    print(
        f"AdaptiveMind : "
        f"{avg_adaptive_waiting:.2f}"
    )

    print(
        f"Best Policy  : "
        f"{avg_best_waiting:.2f}"
    )

    print(
        f"Difference   : "
        f"{waiting_improvement:.2f}%"
    )

    print("\nAverage Turnaround Time")

    print(
        f"AdaptiveMind : "
        f"{avg_adaptive_turnaround:.2f}"
    )

    print(
        f"Best Policy  : "
        f"{avg_best_turnaround:.2f}"
    )

    print(
        f"Difference   : "
        f"{turnaround_improvement:.2f}%"
    )

    print("\nAverage Response Time")

    print(
        f"AdaptiveMind : "
        f"{avg_adaptive_response:.2f}"
    )

    print(
        f"Best Policy  : "
        f"{avg_best_response:.2f}"
    )

    print(
        f"Difference   : "
        f"{response_improvement:.2f}%"
    )

    print("\nAverage Throughput")

    print(
        f"AdaptiveMind : "
        f"{avg_adaptive_throughput:.4f}"
    )

    print(
        f"Best Policy  : "
        f"{avg_best_throughput:.4f}"
    )

    print(
        f"Difference   : "
        f"{throughput_difference:.2f}%"
    )

    print("\nAverage Fairness")

    print(
        f"AdaptiveMind : "
        f"{avg_adaptive_fairness:.4f}"
    )

    print(
        f"Best Policy  : "
        f"{avg_best_fairness:.4f}"
    )

    # --------------------------------------------------------
    # Save CSV
    # --------------------------------------------------------

    filename = save_results(
        research_rows
    )

    print("\n")
    print(
        f"Detailed results saved to: "
        f"{filename}"
    )

    # --------------------------------------------------------
    # Graph 1 - Average metrics
    # --------------------------------------------------------

    labels = [
        "Waiting",
        "Turnaround",
        "Response"
    ]

    adaptive_values = [
        avg_adaptive_waiting,
        avg_adaptive_turnaround,
        avg_adaptive_response
    ]

    best_values = [
        avg_best_waiting,
        avg_best_turnaround,
        avg_best_response
    ]

    x = np.arange(
        len(labels)
    )

    width = 0.35

    plt.figure(
        figsize=(10, 6)
    )

    plt.bar(
        x - width / 2,
        adaptive_values,
        width,
        label="AdaptiveMind"
    )

    plt.bar(
        x + width / 2,
        best_values,
        width,
        label="Best Policy"
    )

    plt.xticks(
        x,
        labels
    )

    plt.ylabel(
        "Average Value"
    )

    plt.title(
        "AdaptiveMind vs Best Scheduling Policy"
    )

    plt.legend()

    plt.tight_layout()

    plt.savefig(
        "research_comparison.png",
        dpi=300
    )

    plt.close()

    # --------------------------------------------------------
    # Graph 2 - Policy selection distribution
    # --------------------------------------------------------

    unique, counts = np.unique(
        predictions,
        return_counts=True
    )

    plt.figure(
        figsize=(9, 6)
    )

    plt.bar(
        unique,
        counts
    )

    plt.ylabel(
        "Number of Test Workloads"
    )

    plt.xlabel(
        "Selected Policy"
    )

    plt.title(
        "AdaptiveMind Policy Selection"
    )

    plt.xticks(
        rotation=20
    )

    plt.tight_layout()

    plt.savefig(
        "policy_selection.png",
        dpi=300
    )

    plt.close()

    print("\nGraphs created:")

    print(
        "1. research_comparison.png"
    )

    print(
        "2. policy_selection.png"
    )

    print("\n")
    print("=" * 75)
    print("       ADAPTIVEMIND RESEARCH EXPERIMENT COMPLETE")
    print("=" * 75)


if __name__ == "__main__":
    main()