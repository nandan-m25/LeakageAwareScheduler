import csv
import os
import statistics

DATA_FILE = "data.csv"

CPU_WEIGHT = 0.35
MEMORY_WEIGHT = 0.45
CONTEXT_WEIGHT = 0.20
CONTEXT_LIMIT = 10_000_000


def calculate_risk(cpu, memory, context_switches):
    cpu = max(0, min(100, float(cpu)))
    memory = max(0, min(100, float(memory)))

    context_score = max(
        0,
        min(100, (float(context_switches) / CONTEXT_LIMIT) * 100)
    )

    risk = (
        cpu * CPU_WEIGHT
        + memory * MEMORY_WEIGHT
        + context_score * CONTEXT_WEIGHT
    )

    return round(min(100, risk), 2)


def risk_level(risk):
    if risk >= 65:
        return "HIGH"
    elif risk >= 35:
        return "MEDIUM"
    return "LOW"


def load_data():
    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError(
            f"{DATA_FILE} not found. Run monitor.py first."
        )

    rows = []

    with open(DATA_FILE, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            try:
                clean = {
                    key.strip().lower(): value.strip()
                    for key, value in row.items()
                    if key and value is not None
                }

                rows.append({
                    "timestamp": clean["timestamp"],
                    "cpu": float(clean["cpu"]),
                    "memory": float(clean["memory"]),
                    "process": clean["process"],
                    "workload": clean["workload"].upper(),
                    "context_switches": int(
                        float(clean["context_switches"])
                    )
                })

            except (ValueError, KeyError, AttributeError):
                continue

    return rows


def main():
    print("\n" + "=" * 65)
    print("       ADAPTIVEMIND - RESOURCE RISK DETECTOR")
    print("=" * 65)

    rows = load_data()

    if not rows:
        print("No valid monitoring records found.")
        return

    recent_rows = rows[-15:]
    risks = []

    print("\nRECENT RESOURCE ANALYSIS")
    print("-" * 65)

    for row in recent_rows:
        risk = calculate_risk(
            row["cpu"],
            row["memory"],
            row["context_switches"]
        )

        level = risk_level(risk)
        risks.append(risk)

        print(
            f"Workload: {row['workload']:<8} | "
            f"CPU: {row['cpu']:6.2f}% | "
            f"Memory: {row['memory']:6.2f}% | "
            f"Risk: {risk:6.2f} | "
            f"Level: {level}"
        )

    average_risk = statistics.mean(risks)

    deviation = (
        statistics.stdev(risks)
        if len(risks) > 1 else 0
    )

    level = risk_level(average_risk)

    if level == "HIGH":
        recommendation = "DEFER NON-CRITICAL WORKLOADS"
    elif level == "MEDIUM":
        recommendation = "NORMAL SCHEDULING WITH MONITORING"
    else:
        recommendation = "ALLOW NORMAL SCHEDULING"

    print("\n" + "=" * 65)
    print("             FINAL DETECTION REPORT")
    print("=" * 65)

    print(f"Total Valid Samples : {len(rows)}")
    print(f"Analyzed Samples    : {len(recent_rows)}")
    print(f"Average Risk        : {average_risk:.2f}/100")
    print(f"Risk Deviation      : {deviation:.2f}")
    print(f"Overall Risk Level  : {level}")
    print(f"Recommendation      : {recommendation}")

    print("\nRisk Formula:")
    print("CPU = 35%, Memory = 45%, Context Switches = 20%")

    print("\n" + "=" * 65)
    print("          RESOURCE DETECTION COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, PermissionError, OSError) as error:
        print(f"ERROR: {error}")