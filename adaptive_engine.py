import csv
import os
from statistics import mean


# ============================================================
# AdaptiveMind - Multi-Objective Adaptive Engine
# ============================================================

RESULT_FILE = "benchmark_results.csv"


# ============================================================
# Load benchmark results
# ============================================================

def load_results():

    if not os.path.exists(RESULT_FILE):
        print("ERROR: benchmark_results.csv not found.")
        return []

    results = []

    with open(
        RESULT_FILE,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            try:
                results.append({
                    "workload": row["workload"].upper(),
                    "algorithm": row["algorithm"].upper(),
                    "waiting": float(row["waiting"]),
                    "turnaround": float(row["turnaround"]),
                    "response": float(row["response"]),
                    "throughput": float(row["throughput"]),
                    "fairness": float(row["fairness"])
                })

            except (ValueError, KeyError):
                continue

    return results


# ============================================================
# Normalize values
# ============================================================

def normalize_lower(values, value):
    """
    Lower is better.
    """

    minimum = min(values)
    maximum = max(values)

    if maximum == minimum:
        return 1.0

    return 1 - (
        (value - minimum)
        / (maximum - minimum)
    )


def normalize_higher(values, value):
    """
    Higher is better.
    """

    minimum = min(values)
    maximum = max(values)

    if maximum == minimum:
        return 1.0

    return (
        (value - minimum)
        / (maximum - minimum)
    )


# ============================================================
# Multi-objective score
# ============================================================

def calculate_score(candidates):

    waiting_values = [
        r["waiting"]
        for r in candidates
    ]

    turnaround_values = [
        r["turnaround"]
        for r in candidates
    ]

    response_values = [
        r["response"]
        for r in candidates
    ]

    throughput_values = [
        r["throughput"]
        for r in candidates
    ]

    fairness_values = [
        r["fairness"]
        for r in candidates
    ]

    scored = []

    for result in candidates:

        waiting_score = normalize_lower(
            waiting_values,
            result["waiting"]
        )

        turnaround_score = normalize_lower(
            turnaround_values,
            result["turnaround"]
        )

        response_score = normalize_lower(
            response_values,
            result["response"]
        )

        throughput_score = normalize_higher(
            throughput_values,
            result["throughput"]
        )

        fairness_score = normalize_higher(
            fairness_values,
            result["fairness"]
        )

        # Multi-objective weights
        score = (
            waiting_score * 0.25
            + turnaround_score * 0.20
            + response_score * 0.25
            + throughput_score * 0.15
            + fairness_score * 0.15
        )

        result_copy = result.copy()

        result_copy["score"] = score

        scored.append(result_copy)

    return scored


# ============================================================
# Adaptive decision
# ============================================================

def choose_policy(results, workload):

    candidates = [
        r for r in results
        if r["workload"] == workload
    ]

    if not candidates:
        return None, []

    scored = calculate_score(candidates)

    best = max(
        scored,
        key=lambda r: r["score"]
    )

    return best, scored


# ============================================================
# Main
# ============================================================

def main():

    results = load_results()

    if not results:
        return

    workloads = sorted(
        set(
            r["workload"]
            for r in results
        )
    )

    print("\n")
    print("=" * 75)
    print("        ADAPTIVEMIND MULTI-OBJECTIVE ENGINE")
    print("=" * 75)

    print("\nDecision factors:")
    print("  Waiting Time   : 25%")
    print("  Turnaround     : 20%")
    print("  Response Time  : 25%")
    print("  Throughput     : 15%")
    print("  Fairness       : 15%")

    for workload in workloads:

        best, scored = choose_policy(
            results,
            workload
        )

        print("\n")
        print("-" * 75)
        print(f"WORKLOAD: {workload}")
        print("-" * 75)

        print(
            f"{'Algorithm':<18}"
            f"{'Score':>12}"
        )

        print("-" * 35)

        for result in sorted(
            scored,
            key=lambda x: x["score"],
            reverse=True
        ):

            print(
                f"{result['algorithm']:<18}"
                f"{result['score']:>12.4f}"
            )

        print("\nADAPTIVEMIND DECISION")
        print(
            f"Selected Policy : "
            f"{best['algorithm']}"
        )

        print(
            f"Multi-Objective Score : "
            f"{best['score']:.4f}"
        )

        print(
            "Decision based on "
            "multiple performance objectives."
        )

    print("\n")
    print("=" * 75)
    print("       ADAPTIVE ENGINE EXECUTION COMPLETE")
    print("=" * 75)


if __name__ == "__main__":
    main()