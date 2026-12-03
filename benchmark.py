import csv
from statistics import mean


# ============================================================
# ADAPTIVEMIND RESEARCH BENCHMARK
# ============================================================

RESULT_FILE = "benchmark_results.csv"

TIME_QUANTUM = 4


# ============================================================
# WORKLOAD DEFINITIONS
# ============================================================

WORKLOADS = {

    "CPU": [

        (1, 18, 3),
        (2, 22, 1),
        (3, 15, 4),
        (4, 25, 2),
        (5, 20, 5),
        (6, 17, 2),
        (7, 30, 1),
        (8, 21, 3),
        (9, 16, 4),
        (10, 24, 2)

    ],

    "MEMORY": [

        (1, 8, 5),
        (2, 12, 2),
        (3, 6, 4),
        (4, 15, 1),
        (5, 10, 3),
        (6, 7, 5),
        (7, 13, 2),
        (8, 9, 4),
        (9, 11, 1),
        (10, 14, 3)

    ],

    "CACHE": [

        (1, 4, 2),
        (2, 3, 4),
        (3, 6, 1),
        (4, 2, 5),
        (5, 5, 3),
        (6, 3, 2),
        (7, 7, 4),
        (8, 2, 1),
        (9, 5, 5),
        (10, 4, 3)

    ],

    "MIXED": [

        (1, 12, 3),
        (2, 4, 1),
        (3, 18, 5),
        (4, 7, 2),
        (5, 15, 4),
        (6, 3, 1),
        (7, 10, 3),
        (8, 5, 5),
        (9, 20, 2),
        (10, 8, 4)

    ]
}


# ============================================================
# FCFS SCHEDULING
# ============================================================

def fcfs(processes):

    current_time = 0

    results = []

    for pid, burst, priority in processes:

        start_time = current_time

        completion_time = (
            start_time
            +
            burst
        )

        waiting_time = start_time

        turnaround_time = completion_time

        response_time = start_time

        results.append({

            "pid": pid,

            "burst": burst,

            "waiting": waiting_time,

            "turnaround": turnaround_time,

            "response": response_time,

            "completion": completion_time

        })

        current_time = completion_time

    return results


# ============================================================
# SJF SCHEDULING
# ============================================================

def sjf(processes):

    ordered_processes = sorted(
        processes,
        key=lambda process: process[1]
    )

    return fcfs(
        ordered_processes
    )


# ============================================================
# PRIORITY SCHEDULING
# ============================================================

def priority_scheduling(processes):

    ordered_processes = sorted(
        processes,
        key=lambda process: process[2]
    )

    return fcfs(
        ordered_processes
    )


# ============================================================
# ROUND ROBIN SCHEDULING
# ============================================================

def round_robin(
    processes,
    quantum=TIME_QUANTUM
):

    queue = []

    for process in processes:

        queue.append({

            "pid": process[0],

            "burst": process[1],

            "remaining": process[1],

            "priority": process[2],

            "first_start": None,

            "completion": None

        })

    current_time = 0

    while any(
        process["remaining"] > 0
        for process in queue
    ):

        for process in queue:

            if process["remaining"] <= 0:

                continue

            if process["first_start"] is None:

                process["first_start"] = current_time

            execution_time = min(
                quantum,
                process["remaining"]
            )

            current_time += execution_time

            process["remaining"] -= execution_time

            if process["remaining"] == 0:

                process["completion"] = current_time

    results = []

    for process in queue:

        turnaround_time = (
            process["completion"]
        )

        waiting_time = (
            turnaround_time
            -
            process["burst"]
        )

        response_time = (
            process["first_start"]
        )

        results.append({

            "pid": process["pid"],

            "burst": process["burst"],

            "waiting": waiting_time,

            "turnaround": turnaround_time,

            "response": response_time,

            "completion": process["completion"]

        })

    return results


# ============================================================
# WORKLOAD FEATURE EXTRACTION
# ============================================================

def extract_features(processes):

    burst_values = [

        process[1]

        for process in processes

    ]

    priority_values = [

        process[2]

        for process in processes

    ]

    average_burst = mean(
        burst_values
    )

    maximum_burst = max(
        burst_values
    )

    minimum_burst = min(
        burst_values
    )

    burst_range = (
        maximum_burst
        -
        minimum_burst
    )

    average_priority = mean(
        priority_values
    )

    high_priority_count = sum(

        1

        for priority in priority_values

        if priority <= 2

    )

    short_job_count = sum(

        1

        for burst in burst_values

        if burst <= average_burst

    )

    long_job_count = sum(

        1

        for burst in burst_values

        if burst > average_burst

    )

    return {

        "average_burst": average_burst,

        "maximum_burst": maximum_burst,

        "minimum_burst": minimum_burst,

        "burst_range": burst_range,

        "average_priority": average_priority,

        "high_priority_count": high_priority_count,

        "short_job_count": short_job_count,

        "long_job_count": long_job_count

    }


# ============================================================
# ADAPTIVEMIND POLICY SELECTION
# ============================================================

def adaptive_policy(
    processes,
    workload
):

    features = extract_features(
        processes
    )

    average_burst = features[
        "average_burst"
    ]

    burst_range = features[
        "burst_range"
    ]

    high_priority_count = features[
        "high_priority_count"
    ]

    short_job_count = features[
        "short_job_count"
    ]

    long_job_count = features[
        "long_job_count"
    ]


    # ========================================================
    # POLICY SCORES
    # ========================================================

    fcfs_score = 0

    sjf_score = 0

    round_robin_score = 0

    priority_score = 0


    # ========================================================
    # SHORT-JOB DOMINANCE
    # ========================================================

    if short_job_count >= 6:

        sjf_score += 3


    # ========================================================
    # LARGE BURST VARIATION
    # ========================================================

    if burst_range >= 10:

        round_robin_score += 3


    # ========================================================
    # MANY LONG PROCESSES
    # ========================================================

    if long_job_count >= 4:

        round_robin_score += 2


    # ========================================================
    # HIGH PRIORITY PRESSURE
    # ========================================================

    if high_priority_count >= 4:

        priority_score += 3


    # ========================================================
    # LOW BURST WORKLOAD
    # ========================================================

    if average_burst <= 6:

        sjf_score += 2


    # ========================================================
    # LARGE BURST WORKLOAD
    # ========================================================

    if average_burst >= 15:

        round_robin_score += 2


    # ========================================================
    # WORKLOAD-SPECIFIC RESOURCE KNOWLEDGE
    # ========================================================

    if workload == "MEMORY":

        priority_score += 2


    elif workload == "CACHE":

        sjf_score += 2


    elif workload == "CPU":

        round_robin_score += 2


    elif workload == "MIXED":

        round_robin_score += 1


    # ========================================================
    # FCFS BASELINE SCORE
    # ========================================================

    fcfs_score += 1


    # ========================================================
    # CREATE POLICY SCORE TABLE
    # ========================================================

    policy_scores = {

        "FCFS": fcfs_score,

        "SJF": sjf_score,

        "ROUND ROBIN": round_robin_score,

        "PRIORITY": priority_score

    }


    # ========================================================
    # SELECT HIGHEST-SCORING POLICY
    # ========================================================

    selected_policy = max(

        policy_scores,

        key=policy_scores.get

    )


    return (
        selected_policy,
        policy_scores,
        features
    )


# ============================================================
# ADAPTIVEMIND SCHEDULER
# ============================================================

def adaptive_scheduler(
    processes,
    workload
):

    (
        policy,
        policy_scores,
        features
    ) = adaptive_policy(
        processes,
        workload
    )


    if policy == "FCFS":

        results = fcfs(
            processes
        )


    elif policy == "SJF":

        results = sjf(
            processes
        )


    elif policy == "ROUND ROBIN":

        results = round_robin(
            processes
        )


    elif policy == "PRIORITY":

        results = priority_scheduling(
            processes
        )


    else:

        results = fcfs(
            processes
        )


    return (
        results,
        policy,
        policy_scores,
        features
    )


# ============================================================
# PERFORMANCE METRICS
# ============================================================

def calculate_metrics(
    results
):

    waiting = mean(

        result["waiting"]

        for result in results

    )

    turnaround = mean(

        result["turnaround"]

        for result in results

    )

    response = mean(

        result["response"]

        for result in results

    )

    total_time = max(

        result["completion"]

        for result in results

    )

    process_count = len(
        results
    )

    throughput = (
        process_count
        /
        total_time
    )


    # ========================================================
    # FAIRNESS
    # ========================================================

    fairness_values = [

        1
        /
        (
            1
            +
            result["waiting"]
        )

        for result in results

    ]

    fairness = mean(
        fairness_values
    )


    return {

        "waiting": waiting,

        "turnaround": turnaround,

        "response": response,

        "throughput": throughput,

        "fairness": fairness

    }


# ============================================================
# FIND BEST TRADITIONAL POLICY
# ============================================================

def find_best_policy(
    metrics_by_policy
):

    best_policy = None

    best_score = None


    for policy, metrics in metrics_by_policy.items():

        score = (

            metrics["waiting"]

            +

            metrics["turnaround"]

            +

            metrics["response"]

            -

            (
                metrics["throughput"]
                *
                100
            )

            -

            (
                metrics["fairness"]
                *
                10
            )

        )


        if (
            best_score is None
            or
            score < best_score
        ):

            best_score = score

            best_policy = policy


    return best_policy


# ============================================================
# RUN BENCHMARK
# ============================================================

def run_benchmark():

    algorithms = {

        "FCFS": fcfs,

        "SJF": sjf,

        "ROUND ROBIN": round_robin,

        "PRIORITY": priority_scheduling

    }


    all_results = []


    print()

    print(
        "=" * 75
    )

    print(
        "             ADAPTIVEMIND RESEARCH BENCHMARK"
    )

    print(
        "=" * 75
    )


    for workload, processes in WORKLOADS.items():

        print()

        print(
            "-" * 75
        )

        print(
            f"WORKLOAD: {workload}"
        )

        print(
            "-" * 75
        )


        metrics_by_policy = {}


        # ====================================================
        # TRADITIONAL SCHEDULERS
        # ====================================================

        for algorithm, function in algorithms.items():

            results = function(
                processes
            )

            metrics = calculate_metrics(
                results
            )

            metrics_by_policy[
                algorithm
            ] = metrics


            all_results.append({

                "workload": workload,

                "algorithm": algorithm,

                **metrics

            })


            print(

                f"{algorithm:<15}"

                f" Waiting: "
                f"{metrics['waiting']:>7.2f}"

                f" | Turnaround: "
                f"{metrics['turnaround']:>7.2f}"

                f" | Response: "
                f"{metrics['response']:>7.2f}"

                f" | Throughput: "
                f"{metrics['throughput']:>7.3f}"

            )


        # ====================================================
        # FIND BEST TRADITIONAL POLICY
        # ====================================================

        best_policy = find_best_policy(
            metrics_by_policy
        )


        # ====================================================
        # ADAPTIVEMIND
        # ====================================================

        (
            adaptive_results,
            selected_policy,
            policy_scores,
            features
        ) = adaptive_scheduler(

            processes,

            workload

        )


        adaptive_metrics = calculate_metrics(
            adaptive_results
        )


        all_results.append({

            "workload": workload,

            "algorithm": "ADAPTIVEMIND",

            **adaptive_metrics

        })


        print()

        print(
            "AdaptiveMind Decision"
        )

        print(
            f"  Selected Policy : "
            f"{selected_policy}"
        )

        print(
            f"  Best Policy     : "
            f"{best_policy}"
        )

        print(
            f"  Policy Scores   : "
            f"{policy_scores}"
        )

        print(
            f"  Avg Burst       : "
            f"{features['average_burst']:.2f}"
        )

        print(
            f"  Burst Range     : "
            f"{features['burst_range']:.2f}"
        )

        print(
            f"  High Priority   : "
            f"{features['high_priority_count']}"
        )


        print()

        print(

            f"{'ADAPTIVEMIND':<15}"

            f" Waiting: "
            f"{adaptive_metrics['waiting']:>7.2f}"

            f" | Turnaround: "
            f"{adaptive_metrics['turnaround']:>7.2f}"

            f" | Response: "
            f"{adaptive_metrics['response']:>7.2f}"

            f" | Throughput: "
            f"{adaptive_metrics['throughput']:>7.3f}"

        )


    return all_results


# ============================================================
# SAVE RESULTS
# ============================================================

def save_results(
    results
):

    fieldnames = [

        "workload",

        "algorithm",

        "waiting",

        "turnaround",

        "response",

        "throughput",

        "fairness"

    ]


    with open(

        RESULT_FILE,

        "w",

        newline="",

        encoding="utf-8"

    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=fieldnames

        )


        writer.writeheader()


        for row in results:

            writer.writerow(
                row
            )


    print()

    print(
        "=" * 75
    )

    print(
        f"Results saved to: "
        f"{RESULT_FILE}"
    )

    print(
        "=" * 75
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    results = run_benchmark()

    save_results(
        results
    )


    print()

    print(
        "Benchmark completed successfully."
    )

    print()

    print(
        "Algorithms compared:"
    )

    print(
        "  1. FCFS"
    )

    print(
        "  2. SJF"
    )

    print(
        "  3. Round Robin"
    )

    print(
        "  4. Priority Scheduling"
    )

    print(
        "  5. AdaptiveMind"
    )

    print()

    print(
        "AdaptiveMind now uses workload characteristics"
    )

    print(
        "for policy selection."
    )

    print()

    print(
        "Next step: analyze benchmark results."
    )