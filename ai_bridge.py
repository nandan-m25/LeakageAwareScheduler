import csv
import os
import time
from datetime import datetime

from predictor import read_history, load_recent_performance, make_prediction


DATA_FILE = "data.csv"
AI_DECISION_FILE = "ai_decision.csv"
INTERVAL = 5


def read_latest_data():
    if not os.path.exists(DATA_FILE):
        return {
            "cpu": 0.0,
            "memory": 0.0,
            "risk": 0.0,
            "workload": "BALANCED",
            "process": "Unknown"
        }

    try:
        with open(DATA_FILE, "r", newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))

        if not rows:
            return {
                "cpu": 0.0,
                "memory": 0.0,
                "risk": 0.0,
                "workload": "BALANCED",
                "process": "Unknown"
            }

        row = rows[-1]

        cpu = float(row.get("cpu", 0))
        memory = float(row.get("memory", 0))
        risk = (cpu * 0.45) + (memory * 0.55)

        workload = row.get("workload", "").strip().upper()

        if not workload:
            if memory >= 85 and cpu < 45:
                workload = "MEMORY"
            elif cpu >= 60:
                workload = "CPU"
            elif cpu >= 40 and memory >= 75:
                workload = "MIXED"
            else:
                workload = "BALANCED"

        process = row.get("process", "Unknown")

        return {
            "cpu": cpu,
            "memory": memory,
            "risk": risk,
            "workload": workload,
            "process": process
        }

    except Exception:
        return {
            "cpu": 0.0,
            "memory": 0.0,
            "risk": 0.0,
            "workload": "BALANCED",
            "process": "Unknown"
        }


def choose_scheduler(data, prediction):

    cpu = data["cpu"]
    memory = data["memory"]
    risk = data["risk"]
    workload = data["workload"]

    predicted_risk = prediction.get("predicted_risk", risk)
    prediction_status = prediction.get("status", "STABLE")
    risk_change = prediction.get("risk_change", 0)

    scores = {
        "FCFS": 0.0,
        "SJF": 0.0,
        "ROUND ROBIN": 0.0,
        "PRIORITY": 0.0
    }

    # CURRENT RISK
    if risk >= 65:
        scores["PRIORITY"] += 45
        scores["ROUND ROBIN"] += 30
        scores["FCFS"] += 12
        scores["SJF"] += 8

    elif risk >= 45:
        scores["FCFS"] += 35
        scores["SJF"] += 32
        scores["PRIORITY"] += 25
        scores["ROUND ROBIN"] += 22

    else:
        scores["SJF"] += 48
        scores["FCFS"] += 42
        scores["ROUND ROBIN"] += 20
        scores["PRIORITY"] += 15

    # CPU
    if cpu >= 70:
        scores["ROUND ROBIN"] += 45
    elif cpu >= 50:
        scores["ROUND ROBIN"] += 30
    elif cpu >= 30:
        scores["ROUND ROBIN"] += 12
    else:
        scores["SJF"] += 10
        scores["FCFS"] += 8

    # MEMORY
    if memory >= 92:
        scores["PRIORITY"] += 25
    elif memory >= 85:
        scores["PRIORITY"] += 15

    # WORKLOAD
    if workload == "CPU":
        scores["ROUND ROBIN"] += 30
        scores["SJF"] += 8

    elif workload == "MEMORY":
        scores["PRIORITY"] += 18
        scores["FCFS"] += 8

    elif workload == "MIXED":
        scores["ROUND ROBIN"] += 25
        scores["PRIORITY"] += 12

    elif workload == "BALANCED":
        scores["SJF"] += 12
        scores["FCFS"] += 12

    # FUTURE RISK PREDICTION
    if predicted_risk >= 70:
        scores["PRIORITY"] += 30
        scores["ROUND ROBIN"] += 25

    elif predicted_risk >= 60:
        scores["PRIORITY"] += 18
        scores["ROUND ROBIN"] += 15

    elif predicted_risk <= 40:
        scores["SJF"] += 18
        scores["FCFS"] += 15

    # FUTURE TREND
    if prediction_status == "SWITCH SOON":
        scores["PRIORITY"] += 20
        scores["ROUND ROBIN"] += 20

    elif prediction_status == "DEGRADING":
        scores["ROUND ROBIN"] += 15
        scores["PRIORITY"] += 12

    elif prediction_status == "IMPROVING":
        scores["SJF"] += 10
        scores["FCFS"] += 10

    # STRONG RISK INCREASE
    if risk_change >= 10:
        scores["ROUND ROBIN"] += 18
        scores["PRIORITY"] += 15

    # SELECT BEST POLICY
    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best_policy = ranked[0][0]
    best_score = ranked[0][1]
    second_score = ranked[1][1]

    # CONFIDENCE
    margin = max(0.0, best_score - second_score)

    total = abs(best_score) + abs(second_score) + 1.0

    relative_margin = margin / total

    confidence = 65.0 + (relative_margin * 100.0)

    if predicted_risk >= 65 and best_policy in [
        "PRIORITY",
        "ROUND ROBIN"
    ]:
        confidence += 5

    if predicted_risk <= 40 and best_policy in [
        "SJF",
        "FCFS"
    ]:
        confidence += 4

    confidence = max(65.0, min(96.0, confidence))

    # EXPLANATION
    reason = (
        f"Current risk={risk:.1f}, "
        f"predicted risk={predicted_risk:.1f}, "
        f"CPU={cpu:.1f}%, "
        f"memory={memory:.1f}%, "
        f"workload={workload}. "
    )

    if prediction_status == "SWITCH SOON":
        reason += (
            "Future high-risk condition predicted, "
            "so the scheduler is adapting early."
        )

    elif prediction_status == "DEGRADING":
        reason += (
            "Resource pressure is increasing, "
            "so the scheduler is preparing for degradation."
        )

    elif prediction_status == "IMPROVING":
        reason += (
            "Resource pressure is decreasing, "
            "so an efficient scheduler is preferred."
        )

    else:
        reason += (
            "System condition is stable, "
            "so the best current policy is retained."
        )

    return best_policy, round(confidence, 1), reason


def save_decision(data, prediction, policy, confidence, reason):

    file_exists = os.path.exists(AI_DECISION_FILE)

    with open(
        AI_DECISION_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if not file_exists:
            writer.writerow([
                "timestamp",
                "cpu",
                "memory",
                "risk",
                "workload",
                "process",
                "policy",
                "confidence",
                "reason",
                "predicted_risk",
                "prediction_status"
            ])

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            round(data["cpu"], 2),
            round(data["memory"], 2),
            round(data["risk"], 2),
            data["workload"],
            data["process"],
            policy,
            confidence,
            reason,
            prediction.get("predicted_risk", data["risk"]),
            prediction.get("status", "STABLE")
        ])


def main():

    print("=" * 65)
    print("AdaptiveMind AI Decision Engine")
    print("=" * 65)
    print("AI Bridge is running...")
    print("Press Ctrl+C to stop.\n")

    last_timestamp = None

    while True:

        try:

            data = read_latest_data()

            # Read real history collected by monitor.py
            rows = read_history()

            if not rows:
                print("Waiting for monitor.py to collect data...")
                time.sleep(INTERVAL)
                continue

            latest_timestamp = rows[-1]["timestamp"]

            # Only make a new decision when new monitor data arrives
            if latest_timestamp != last_timestamp:

                # Load adaptive model performance
                performance = load_recent_performance()

                # Get prediction from the CURRENT predictor.py
                prediction = make_prediction(
                    rows,
                    performance
                )

                if prediction is None:
                    print("Waiting for enough data for prediction...")
                    time.sleep(INTERVAL)
                    continue

                policy, confidence, reason = choose_scheduler(
                    data,
                    prediction
                )

                save_decision(
                    data,
                    prediction,
                    policy,
                    confidence,
                    reason
                )

                print("=" * 65)
                print("AdaptiveMind AI Decision")
                print("=" * 65)

                print(
                    f"Current Risk      : "
                    f"{data['risk']:.2f}"
                )

                print(
                    f"Predicted Risk    : "
                    f"{prediction.get('predicted_risk', 0):.2f}"
                )

                print(
                    f"CPU               : "
                    f"{data['cpu']:.2f}%"
                )

                print(
                    f"Memory            : "
                    f"{data['memory']:.2f}%"
                )

                print(
                    f"Workload          : "
                    f"{data['workload']}"
                )

                print(
                    f"Prediction        : "
                    f"{prediction.get('status', 'STABLE')}"
                )

                print(
                    f"Risk Change       : "
                    f"{prediction.get('risk_change', 0):+.2f}"
                )

                print(
                    f"Selected Scheduler: "
                    f"{policy}"
                )

                print(
                    f"Confidence        : "
                    f"{confidence:.1f}%"
                )

                print(
                    f"Reason            : "
                    f"{reason}"
                )

                print("=" * 65)
                print()

                last_timestamp = latest_timestamp

            time.sleep(INTERVAL)

        except KeyboardInterrupt:
            print("\nAI Bridge stopped.")
            break

        except Exception as e:
            print(f"AI Bridge error: {e}")
            time.sleep(INTERVAL)


if __name__ == "__main__":
    main()