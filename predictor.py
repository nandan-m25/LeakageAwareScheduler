"""
AdaptiveMind - Three-Factor Next-Sample Predictor

Predicts the next:
    1. CPU utilization
    2. Memory utilization
    3. Context-switch count

Future risk is calculated from all three predictions.

Risk formula:
    35% CPU + 45% Memory + 20% Context-switch score
"""

import csv
import os
import time
from datetime import datetime

import numpy as np
from xgboost import XGBRegressor


DATA_FILE = "data.csv"
OUTPUT_FILE = "adaptive_prediction.csv"

LAGS = 12
MIN_ROWS = 40
POLL_SECONDS = 2
CONTEXT_LIMIT = 10_000_000

CPU_WEIGHT = 0.35
MEMORY_WEIGHT = 0.45
CONTEXT_WEIGHT = 0.20


def clamp(value):
    return max(0.0, min(100.0, float(value)))


def context_score(context_switches):
    return clamp(
        (float(context_switches) / CONTEXT_LIMIT) * 100
    )


def calculate_risk(cpu, memory, context):
    return round(
        CPU_WEIGHT * clamp(cpu)
        + MEMORY_WEIGHT * clamp(memory)
        + CONTEXT_WEIGHT * clamp(context),
        2
    )


def risk_level(risk):
    if risk >= 65:
        return "HIGH"
    if risk >= 35:
        return "MEDIUM"
    return "LOW"


def read_data():
    rows = []

    if not os.path.exists(DATA_FILE):
        return rows

    with open(
        DATA_FILE,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            try:
                cpu = clamp(row["cpu"])
                memory = clamp(row["memory"])
                switches = max(
                    0,
                    float(row["context_switches"])
                )

                ctx = context_score(switches)

                rows.append({
                    "timestamp": row["timestamp"],
                    "cpu": cpu,
                    "memory": memory,
                    "context_switches": switches,
                    "context": ctx,
                    "workload": row.get(
                        "workload", "UNKNOWN"
                    ).upper()
                })

            except (KeyError, ValueError, TypeError):
                continue

    return rows


def make_features(history):
    if len(history) < LAGS:
        return None

    recent = history[-LAGS:]

    cpu = [r["cpu"] for r in recent]
    memory = [r["memory"] for r in recent]
    context = [r["context"] for r in recent]

    features = []

    # Recent values in chronological order.
    features.extend(cpu)
    features.extend(memory)
    features.extend(context)

    # Recent averages, minimums, maximums and trends.
    for values in (cpu, memory, context):
        features.extend([
            float(np.mean(values)),
            float(np.std(values)),
            float(np.min(values)),
            float(np.max(values)),
            float(values[-1] - values[0])
        ])

    # Recent short-window averages.
    for window in (3, 5, 8):
        for values in (cpu, memory, context):
            features.append(
                float(np.mean(values[-window:]))
            )

    return features


def build_training_data(rows):
    X = []
    y_cpu = []
    y_memory = []
    y_context = []

    for index in range(LAGS, len(rows)):
        feature_row = make_features(rows[:index])

        if feature_row is None:
            continue

        X.append(feature_row)
        y_cpu.append(rows[index]["cpu"])
        y_memory.append(rows[index]["memory"])
        y_context.append(rows[index]["context"])

    return (
        np.asarray(X, dtype=float),
        np.asarray(y_cpu, dtype=float),
        np.asarray(y_memory, dtype=float),
        np.asarray(y_context, dtype=float)
    )


def create_model():
    return XGBRegressor(
        n_estimators=180,
        max_depth=3,
        learning_rate=0.04,
        subsample=0.85,
        colsample_bytree=0.90,
        objective="reg:squarederror",
        eval_metric="mae",
        random_state=42,
        n_jobs=-1,
        verbosity=0
    )


def train_models(rows):
    X, y_cpu, y_memory, y_context = build_training_data(rows)

    if len(X) < 25:
        return None

    # Chronological holdout: later samples are not used for training.
    split = max(1, int(len(X) * 0.80))

    X_train = X[:split]
    X_test = X[split:]

    targets = (y_cpu, y_memory, y_context)
    validation_mae = {}

    # Evaluate on unseen later samples.
    for name, target in zip(
        ("cpu", "memory", "context"),
        targets
    ):
        if len(X_test) > 0:
            validation_model = create_model()
            validation_model.fit(
                X_train,
                target[:split]
            )

            predictions = validation_model.predict(X_test)

            validation_mae[name] = round(
                float(np.mean(
                    np.abs(predictions - target[split:])
                )),
                2
            )
        else:
            validation_mae[name] = None

    # Train final models using all available historical samples.
    models = []

    for target in targets:
        model = create_model()
        model.fit(X, target)
        models.append(model)

    return models, validation_mae


def predict_next(rows, models):
    feature_row = make_features(rows)

    if feature_row is None:
        return None

    cpu_model, memory_model, context_model = models

    features = np.asarray(
        [feature_row],
        dtype=float
    )

    predicted_cpu = clamp(
        cpu_model.predict(features)[0]
    )

    predicted_memory = clamp(
        memory_model.predict(features)[0]
    )

    predicted_context = clamp(
        context_model.predict(features)[0]
    )

    predicted_risk = calculate_risk(
        predicted_cpu,
        predicted_memory,
        predicted_context
    )

    return {
        "cpu": round(predicted_cpu, 2),
        "memory": round(predicted_memory, 2),
        "context": round(predicted_context, 2),
        "risk": predicted_risk
    }


def calculate_current(rows):
    latest = rows[-1]

    risk = calculate_risk(
        latest["cpu"],
        latest["memory"],
        latest["context"]
    )

    return {
        "cpu": latest["cpu"],
        "memory": latest["memory"],
        "context": latest["context"],
        "context_switches": latest["context_switches"],
        "risk": risk,
        "workload": latest["workload"]
    }


def write_prediction(current, prediction, validation):
    file_exists = os.path.exists(OUTPUT_FILE)

    header = [
        "timestamp",
        "selected_model",
        "current_cpu",
        "current_memory",
        "current_risk",
        "predicted_cpu",
        "predicted_memory",
        "predicted_risk",
        "future_level",
        "workload",
        "status",
        "risk_change",
        "prediction_horizon",
        "trend_predicted_cpu",
        "trend_predicted_memory",
        "trend_predicted_risk",
        "rf_predicted_cpu",
        "rf_predicted_memory",
        "rf_predicted_risk",
        "trend_recent_risk_mae",
        "rf_recent_risk_mae",
        "actual_cpu",
        "actual_memory",
        "actual_risk",
        "selected_cpu_error",
        "selected_memory_error",
        "selected_risk_error",
        "prediction_accuracy",
        "current_context_score",
        "predicted_context_score",
        "current_context_switches",
        "predicted_context_switches",
        "cpu_mae",
        "memory_mae",
        "context_mae"
    ]

    # Back up an old file if its column structure differs.
    if file_exists:
        try:
            with open(
                OUTPUT_FILE,
                "r",
                newline="",
                encoding="utf-8-sig"
            ) as file:
                old_header = next(csv.reader(file), [])

            if old_header != header:
                backup = "adaptive_prediction_backup.csv"

                if os.path.exists(backup):
                    os.remove(backup)

                os.replace(OUTPUT_FILE, backup)
                file_exists = False

        except (OSError, csv.Error):
            print("Could not inspect old prediction CSV.")
            return

    risk_change = round(
        prediction["risk"] - current["risk"],
        2
    )

    if risk_change >= 5:
        status = "DEGRADING"
    elif risk_change <= -5:
        status = "IMPROVING"
    else:
        status = "STABLE"

    cpu_mae = validation.get("cpu")
    memory_mae = validation.get("memory")
    context_mae = validation.get("context")

    risk_mae = (
        CPU_WEIGHT * cpu_mae
        + MEMORY_WEIGHT * memory_mae
        + CONTEXT_WEIGHT * context_mae
        if all(
            value is not None
            for value in (cpu_mae, memory_mae, context_mae)
        )
        else None
    )

    accuracy = (
        round(max(0, 100 - risk_mae), 2)
        if risk_mae is not None
        else "N/A"
    )

    with open(
        OUTPUT_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if not file_exists:
            writer.writerow(header)

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "XGBOOST",
            current["cpu"],
            current["memory"],
            current["risk"],
            prediction["cpu"],
            prediction["memory"],
            prediction["risk"],
            risk_level(prediction["risk"]),
            current["workload"],
            status,
            risk_change,
            "NEXT SAMPLE",
            prediction["cpu"],
            prediction["memory"],
            prediction["risk"],
            "N/A",
            "N/A",
            "N/A",
            "N/A",
            risk_mae if risk_mae is not None else "N/A",
            "",
            "",
            "",
            "",
            "",
            "",
            accuracy,
            current["context"],
            prediction["context"],
            current["context_switches"],
            round(
                prediction["context"] / 100 * CONTEXT_LIMIT,
                2
            ),
            cpu_mae if cpu_mae is not None else "N/A",
            memory_mae if memory_mae is not None else "N/A",
            context_mae if context_mae is not None else "N/A"
        ])


def main():
    print("=" * 70)
    print("ADAPTIVEMIND - THREE-FACTOR NEXT-SAMPLE PREDICTOR")
    print("Model: XGBoost Regression")
    print("Risk: 35% CPU + 45% Memory + 20% Context Switches")
    print("=" * 70)

    last_timestamp = None

    while True:
        try:
            rows = read_data()

            if len(rows) < MIN_ROWS:
                print(
                    f"\rCollecting data: {len(rows)}/{MIN_ROWS} samples",
                    end="",
                    flush=True
                )
                time.sleep(POLL_SECONDS)
                continue

            timestamp = rows[-1]["timestamp"]

            # Only create a new prediction when monitoring
            # has added a genuinely new sample.
            if timestamp == last_timestamp:
                time.sleep(POLL_SECONDS)
                continue

            last_timestamp = timestamp

            print("\nTraining predictor...")

            trained = train_models(rows)

            if trained is None:
                print("Not enough training samples yet.")
                time.sleep(POLL_SECONDS)
                continue

            models, validation = trained

            current = calculate_current(rows)
            prediction = predict_next(rows, models)

            if prediction is None:
                print("Could not generate a prediction.")
                time.sleep(POLL_SECONDS)
                continue

            write_prediction(
                current,
                prediction,
                validation
            )

            print("\nCURRENT SYSTEM")
            print(f"CPU: {current['cpu']:.2f}%")
            print(f"Memory: {current['memory']:.2f}%")
            print(f"Context score: {current['context']:.2f}")
            print(f"Current risk: {current['risk']:.2f}")

            print("\nPREDICTED NEXT SAMPLE")
            print(f"Future CPU: {prediction['cpu']:.2f}%")
            print(f"Future memory: {prediction['memory']:.2f}%")
            print(f"Future context score: {prediction['context']:.2f}")
            print(f"Next predicted risk: {prediction['risk']:.2f}")

            print("\nVALIDATION MAE")
            print(f"CPU MAE: {validation['cpu']}")
            print(f"Memory MAE: {validation['memory']}")
            print(f"Context MAE: {validation['context']}")

            print("\nPrediction saved to adaptive_prediction.csv")

        except KeyboardInterrupt:
            print("\nPredictor stopped.")
            break

        except Exception as error:
            print(f"\nPredictor error: {error}")
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()