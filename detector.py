import csv
import os
import statistics


# ==========================================
# AdaptiveMind - Adaptive Risk Detector
# ==========================================

DATA_FILE = "data.csv"


print("=== AdaptiveMind Adaptive Detection ===")


# ------------------------------------------
# Check data file
# ------------------------------------------

if not os.path.exists(DATA_FILE):
    print("ERROR: data.csv not found.")
    exit()


# ------------------------------------------
# Read data
# ------------------------------------------

rows = []

with open(DATA_FILE, "r", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:

        try:
            cpu = float(row["cpu"])
            memory = float(row["memory"])

            rows.append({
                "timestamp": row["timestamp"],
                "cpu": cpu,
                "memory": memory,
                "process": row["process"],
                "workload": row["workload"],
                "context_switches": int(
                    float(row["context_switches"])
                )
            })

        except (ValueError, KeyError):
            continue


# ------------------------------------------
# Check if enough data exists
# ------------------------------------------

if len(rows) == 0:

    print("No valid data found in data.csv.")
    exit()


# ------------------------------------------
# Calculate adaptive risk
# ------------------------------------------

def calculate_risk(cpu, memory):

    # CPU contribution
    cpu_risk = min(cpu, 100)

    # Memory contribution
    memory_risk = min(memory, 100)

    # Weighted adaptive risk
    risk = (
        cpu_risk * 0.45
        + memory_risk * 0.55
    )

    return round(risk, 2)


# ------------------------------------------
# Determine risk level
# ------------------------------------------

def risk_level(risk):

    if risk >= 65:
        return "HIGH"

    elif risk >= 35:
        return "MEDIUM"

    else:
        return "LOW"


# ------------------------------------------
# Analyze recent samples
# ------------------------------------------

recent_rows = rows[-10:]


risk_values = []


print("\n=== Recent Analysis ===")


for row in recent_rows:

    risk = calculate_risk(
        row["cpu"],
        row["memory"]
    )

    level = risk_level(risk)

    risk_values.append(risk)

    print(
        f"Workload: {row['workload']} | "
        f"CPU: {row['cpu']:.2f}% | "
        f"Memory: {row['memory']:.2f}% | "
        f"Adaptive Risk Score: {risk:.2f}/100 | "
        f"Risk Level: {level}"
    )


# ------------------------------------------
# Overall adaptive risk
# ------------------------------------------

average_risk = statistics.mean(risk_values)

overall_level = risk_level(average_risk)


# ------------------------------------------
# Calculate deviation
# ------------------------------------------

if len(risk_values) > 1:
    deviation = statistics.stdev(risk_values)
else:
    deviation = 0


# ------------------------------------------
# Adaptive recommendation
# ------------------------------------------

if overall_level == "HIGH":

    recommendation = "DEFER / LOW PRIORITY"

elif overall_level == "MEDIUM":

    recommendation = "NORMAL PRIORITY"

else:

    recommendation = "ALLOW / HIGH PRIORITY"


# ------------------------------------------
# Final result
# ------------------------------------------

print("\n=== Adaptive Detection Complete ===")

print(
    f"Average Adaptive Risk: "
    f"{average_risk:.2f}/100"
)

print(
    f"Risk Deviation: "
    f"{deviation:.2f}"
)

print(
    f"Overall Risk Level: "
    f"{overall_level}"
)

print(
    f"Recommended Action: "
    f"{recommendation}"
)

print("\n=== Detection Finished ===")