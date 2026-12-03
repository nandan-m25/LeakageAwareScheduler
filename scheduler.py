import csv
import os
from statistics import mean, stdev

# ============================================================
# AdaptiveMind - Adaptive Resource Scheduler
# ============================================================

DATA_FILE = "data.csv"

print("\n==========================================")
print("      AdaptiveMind Adaptive Scheduler")
print("==========================================\n")


# ============================================================
# Check data file
# ============================================================

if not os.path.exists(DATA_FILE):
    print("ERROR: data.csv not found.")
    print("Make sure scheduler.py and data.csv are in the same folder.")
    exit()


# ============================================================
# Read monitoring data
# ============================================================

rows = []

with open(DATA_FILE, "r", newline="", encoding="utf-8-sig") as file:
    reader = csv.DictReader(file)

    for row in reader:
        try:
            # Handle possible spaces in column names
            clean_row = {
                key.strip().lower(): value.strip()
                for key, value in row.items()
                if key is not None
            }

            rows.append({
                "timestamp": clean_row["timestamp"],
                "cpu": float(clean_row["cpu"]),
                "memory": float(clean_row["memory"]),
                "process": clean_row["process"],
                "workload": clean_row["workload"],
                "context_switches": int(
                    float(clean_row["context_switches"])
                )
            })

        except (ValueError, KeyError):
            continue


if not rows:
    print("ERROR: No valid monitoring data found.")
    exit()


# ============================================================
# Adaptive Risk Calculation
# ============================================================

def calculate_risk(cpu, memory, context_switches=0):
    """
    Calculate adaptive resource risk.

    CPU        -> 35%
    Memory     -> 45%
    Context    -> 20%

    Context switches are normalized so extremely large
    operating-system values do not dominate the score.
    """

    cpu_score = min(cpu, 100)

    memory_score = min(memory, 100)

    # Normalize context switches.
    # 10 million switches approximately represents
    # a high scheduling-pressure condition.
    context_score = min((context_switches / 10_000_000) * 100, 100)

    risk = (
        cpu_score * 0.35
        + memory_score * 0.45
        + context_score * 0.20
    )

    return round(min(risk, 100), 2)


# ============================================================
# Risk Level
# ============================================================

def get_risk_level(risk):

    if risk >= 65:
        return "HIGH"

    elif risk >= 35:
        return "MEDIUM"

    else:
        return "LOW"


# ============================================================
# Adaptive Scheduling Decision
# ============================================================

def make_decision(risk):

    if risk >= 65:
        return "DEFER", "LOW PRIORITY"

    elif risk >= 35:
        return "ALLOW", "NORMAL PRIORITY"

    else:
        return "ALLOW", "HIGH PRIORITY"


# ============================================================
# Workload-specific adjustment
# ============================================================

def workload_adjustment(workload, risk):

    workload = workload.upper()

    if workload == "MEMORY" and risk >= 60:
        return "MEMORY PRESSURE"

    if workload == "CPU" and risk >= 60:
        return "CPU PRESSURE"

    if workload == "CACHE" and risk >= 60:
        return "CACHE PRESSURE"

    return "NORMAL"


# ============================================================
# Analyze recent samples
# ============================================================

recent_rows = rows[-15:]

risks = []

print("==========================================")
print("       ADAPTIVE SCHEDULING DECISIONS")
print("==========================================\n")


for row in recent_rows:

    risk = calculate_risk(
        row["cpu"],
        row["memory"],
        row["context_switches"]
    )

    level = get_risk_level(risk)

    decision, priority = make_decision(risk)

    condition = workload_adjustment(
        row["workload"],
        risk
    )

    risks.append(risk)

    print(
        f"Workload: {row['workload']:<7} | "
        f"CPU: {row['cpu']:>5.1f}% | "
        f"Memory: {row['memory']:>5.1f}% | "
        f"Risk: {risk:>5.2f}/100 | "
        f"Level: {level:<6} | "
        f"Decision: {decision:<6} | "
        f"Priority: {priority:<15} | "
        f"Condition: {condition}"
    )


# ============================================================
# Adaptive Trend Analysis
# ============================================================

average_risk = mean(risks)

if len(risks) > 1:
    risk_deviation = stdev(risks)
else:
    risk_deviation = 0


# Detect whether risk is increasing

if len(risks) >= 4:

    first_half = mean(risks[:len(risks)//2])
    second_half = mean(risks[len(risks)//2:])

    trend_difference = second_half - first_half

    if trend_difference > 5:
        trend = "INCREASING"

    elif trend_difference < -5:
        trend = "DECREASING"

    else:
        trend = "STABLE"

else:
    trend = "INSUFFICIENT DATA"


# ============================================================
# Final Adaptive Decision
# ============================================================

current_level = get_risk_level(average_risk)

decision, priority = make_decision(average_risk)


# ============================================================
# Adaptive Recommendation
# ============================================================

if current_level == "HIGH":

    recommended_action = "DEFER / LOW PRIORITY"

elif current_level == "MEDIUM":

    recommended_action = "NORMAL PRIORITY"

else:

    recommended_action = "ALLOW / HIGH PRIORITY"


# ============================================================
# Final Scheduler Summary
# ============================================================

print("\n==========================================")
print("           ADAPTIVE SCHEDULER")
print("==========================================")

print(
    f"Average Adaptive Risk : "
    f"{average_risk:.2f}/100"
)

print(
    f"Risk Deviation        : "
    f"{risk_deviation:.2f}"
)

print(
    f"Risk Trend            : "
    f"{trend}"
)

print(
    f"Current Risk Level    : "
    f"{current_level}"
)

print(
    f"Scheduling Decision   : "
    f"{decision}"
)

print(
    f"Priority              : "
    f"{priority}"
)

print(
    f"Recommended Action    : "
    f"{recommended_action}"
)


# ============================================================
# Adaptive Explanation
# ============================================================

print("\n==========================================")
print("        ADAPTIVE SYSTEM ANALYSIS")
print("==========================================")

if current_level == "HIGH":

    print("⚠ HIGH RESOURCE PRESSURE DETECTED")
    print("→ Scheduler recommends delaying non-critical work.")
    print("→ Resource-intensive tasks should receive lower priority.")

elif current_level == "MEDIUM":

    print("● MODERATE RESOURCE PRESSURE")
    print("→ Normal scheduling is recommended.")
    print("→ System should continue monitoring resource usage.")

else:

    print("✓ LOW RESOURCE PRESSURE")
    print("→ System can safely prioritize active workloads.")


if trend == "INCREASING":

    print("⚠ Risk trend is increasing.")
    print("→ Adaptive scheduler should prepare for higher pressure.")

elif trend == "DECREASING":

    print("✓ Risk trend is decreasing.")
    print("→ System conditions are improving.")

else:

    print("● Risk trend is stable.")


print("\n==========================================")
print("     Adaptive Scheduling Complete")
print("==========================================")