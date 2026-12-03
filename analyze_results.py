import csv
from statistics import mean


RESULT_FILE = "benchmark_results.csv"


def load_results():
    results = []

    with open(
        RESULT_FILE,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            results.append({
                "workload": row["workload"],
                "algorithm": row["algorithm"],
                "waiting": float(row["waiting"]),
                "turnaround": float(row["turnaround"]),
                "response": float(row["response"]),
                "throughput": float(row["throughput"]),
                "fairness": float(row["fairness"])
            })

    return results


def best_algorithm(results, workload, metric, lower=True):

    selected = [
        r for r in results
        if r["workload"] == workload
    ]

    return min(
        selected,
        key=lambda r: r[metric]
    ) if lower else max(
        selected,
        key=lambda r: r[metric]
    )


def main():

    results = load_results()

    workloads = sorted(
        set(r["workload"] for r in results)
    )

    print("\n")
    print("=" * 75)
    print("          ADAPTIVEMIND BENCHMARK ANALYSIS")
    print("=" * 75)

    for workload in workloads:

        print("\n" + "-" * 75)
        print(f"WORKLOAD: {workload}")
        print("-" * 75)

        workload_results = [
            r for r in results
            if r["workload"] == workload
        ]

        print(
            f"{'Algorithm':<16}"
            f"{'Waiting':>12}"
            f"{'Turnaround':>14}"
            f"{'Response':>12}"
            f"{'Throughput':>14}"
        )

        print("-" * 68)

        for r in workload_results:

            print(
                f"{r['algorithm']:<16}"
                f"{r['waiting']:>12.2f}"
                f"{r['turnaround']:>14.2f}"
                f"{r['response']:>12.2f}"
                f"{r['throughput']:>14.3f}"
            )

        best_waiting = best_algorithm(
            results,
            workload,
            "waiting",
            lower=True
        )

        best_response = best_algorithm(
            results,
            workload,
            "response",
            lower=True
        )

        best_turnaround = best_algorithm(
            results,
            workload,
            "turnaround",
            lower=True
        )

        best_throughput = best_algorithm(
            results,
            workload,
            "throughput",
            lower=False
        )

        print("\nBest results:")

        print(
            f"Lowest Waiting Time   : "
            f"{best_waiting['algorithm']}"
        )

        print(
            f"Lowest Turnaround     : "
            f"{best_turnaround['algorithm']}"
        )

        print(
            f"Lowest Response Time  : "
            f"{best_response['algorithm']}"
        )

        print(
            f"Highest Throughput    : "
            f"{best_throughput['algorithm']}"
        )


    # ========================================================
    # AdaptiveMind analysis
    # ========================================================

    adaptive = [
        r for r in results
        if r["algorithm"] == "ADAPTIVEMIND"
    ]

    print("\n")
    print("=" * 75)
    print("              ADAPTIVEMIND SUMMARY")
    print("=" * 75)

    avg_waiting = mean(
        r["waiting"]
        for r in adaptive
    )

    avg_turnaround = mean(
        r["turnaround"]
        for r in adaptive
    )

    avg_response = mean(
        r["response"]
        for r in adaptive
    )

    avg_throughput = mean(
        r["throughput"]
        for r in adaptive
    )

    print(
        f"Average Waiting Time : "
        f"{avg_waiting:.2f}"
    )

    print(
        f"Average Turnaround   : "
        f"{avg_turnaround:.2f}"
    )

    print(
        f"Average Response     : "
        f"{avg_response:.2f}"
    )

    print(
        f"Average Throughput   : "
        f"{avg_throughput:.3f}"
    )

    print("\nAnalysis completed.")


if __name__ == "__main__":
    main()