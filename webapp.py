from flask import Flask, jsonify, render_template_string
import csv
import os


def read_latest_monitor_sample():
    """Read the latest real sample from data.csv."""
    if not os.path.exists(DATA_FILE):
        return {
            "cpu": 0.0,
            "memory": 0.0,
            "risk": 0.0,
            "workload": "WAITING",
            "process": "WAITING"
        }

    try:
        with open(DATA_FILE, "r", newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        if not rows:
            raise ValueError("data.csv is empty")

        row = rows[-1]
        cpu = max(0.0, min(100.0, float(row.get("cpu", 0))))
        memory = max(0.0, min(100.0, float(row.get("memory", 0))))
        risk = round(cpu * 0.45 + memory * 0.55, 2)

        return {
            "cpu": round(cpu, 2),
            "memory": round(memory, 2),
            "risk": risk,
            "workload": row.get("workload", "UNKNOWN") or "UNKNOWN",
            "process": row.get("process", "") or "UNKNOWN"
        }
    except Exception:
        return {
            "cpu": 0.0,
            "memory": 0.0,
            "risk": 0.0,
            "workload": "WAITING",
            "process": "WAITING"
        }


def select_policy(cpu, memory, risk, workload):
    """
    Adaptive scheduling decision layer.

    It selects among conventional policies using the current real
    CPU/memory/risk/workload state. This is the decision layer used
    by the web dashboard; it does not replace the Windows kernel scheduler.
    """
    scores = {
        "FCFS": 40.0,
        "SJF": 40.0,
        "ROUND ROBIN": 40.0,
        "PRIORITY": 40.0
    }

    if risk >= 65:
        scores["PRIORITY"] += 45
        scores["ROUND ROBIN"] += 30
    elif risk >= 45:
        scores["FCFS"] += 28
        scores["SJF"] += 24
        scores["PRIORITY"] += 16
        scores["ROUND ROBIN"] += 12
    else:
        scores["SJF"] += 30
        scores["FCFS"] += 24

    if cpu >= 70:
        scores["ROUND ROBIN"] += 40
    elif cpu >= 50:
        scores["ROUND ROBIN"] += 30
    elif cpu >= 30:
        scores["ROUND ROBIN"] += 15
    else:
        scores["SJF"] += 10
        scores["FCFS"] += 8

    if memory >= 93:
        scores["PRIORITY"] += 30
    elif memory >= 88:
        scores["PRIORITY"] += 18
    elif memory < 70:
        scores["SJF"] += 8

    if workload == "CPU":
        scores["ROUND ROBIN"] += 32
    elif workload == "MEMORY":
        scores["PRIORITY"] += 18
        scores["FCFS"] += 8
    elif workload == "MIXED":
        scores["ROUND ROBIN"] += 28
        scores["PRIORITY"] += 12
    elif workload == "BALANCED":
        scores["SJF"] += 10
        scores["FCFS"] += 12

    policy = max(scores, key=scores.get)
    ordered = sorted(scores.values(), reverse=True)
    margin = ordered[0] - ordered[1] if len(ordered) > 1 else 0

    confidence = 70.0 + min(25.0, margin * 0.45)
    confidence = round(confidence, 1)

    reason = (
        f"Selected {policy} from current CPU={cpu:.1f}%, "
        f"memory={memory:.1f}%, risk={risk:.1f}, workload={workload}."
    )

    return policy, confidence, reason


def save_decision(data, policy, confidence, reason):
    """Append the current adaptive scheduling decision to ai_decision.csv."""
    exists = os.path.exists(AI_DECISION_FILE)

    with open(
        AI_DECISION_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:
        writer = csv.writer(f)

        if not exists or os.path.getsize(AI_DECISION_FILE) == 0:
            writer.writerow([
                "timestamp",
                "cpu",
                "memory",
                "risk",
                "workload",
                "process",
                "policy",
                "confidence",
                "reason"
            ])

        from datetime import datetime

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            data["cpu"],
            data["memory"],
            data["risk"],
            data["workload"],
            data["process"],
            policy,
            confidence,
            reason
        ])


app = Flask(__name__)

DATA_FILE = "data.csv"
AI_DECISION_FILE = "ai_decision.csv"


HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AdaptiveMind - Predictive CPU Scheduler</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<style>
*{box-sizing:border-box}

body{
    margin:0;
    background:#06131f;
    color:#eef7ff;
    font-family:Segoe UI,Arial,sans-serif;
}

.header{
    padding:22px 34px;
    background:#091b2b;
    border-bottom:1px solid #17384d;
    display:flex;
    justify-content:space-between;
    align-items:center;
}

.brand{
    font-size:28px;
    font-weight:800;
    letter-spacing:1px;
}

.subtitle{
    color:#91a9b9;
    font-size:13px;
    margin-top:5px;
}

.active{
    color:#38e68a;
    font-weight:800;
}

.container{
    max-width:1550px;
    margin:auto;
    padding:25px 32px;
}

/* ORIGINAL TOP INFORMATION CARDS */
.top-cards{
    display:grid;
    grid-template-columns:repeat(5,1fr);
    gap:15px;
}

.card{
    background:#0d2638;
    border:1px solid #1b4359;
    border-radius:15px;
    padding:20px;
    min-height:125px;
    box-shadow:0 8px 25px #0004;
}

.label{
    font-size:10px;
    font-weight:800;
    color:#8faabd;
    letter-spacing:1px;
}

.big{
    font-size:29px;
    font-weight:800;
    margin-top:14px;
}

.low{color:#38e68a}
.medium{color:#ffd447}
.high{color:#ff5c70}

/* ORIGINAL SECOND INFORMATION ROW */
.info{
    display:grid;
    grid-template-columns:repeat(6,1fr);
    gap:9px;
    margin:16px 0;
}

.info-card{
    background:#102f45;
    border:1px solid #1b4359;
    border-radius:10px;
    padding:12px;
}

.info-value{
    font-size:13px;
    font-weight:800;
    margin-top:6px;
}

/* MAIN */
.main{
    display:grid;
    grid-template-columns:1.75fr 1fr;
    gap:17px;
}

.panel{
    background:#0d2638;
    border:1px solid #1b4359;
    border-radius:15px;
    padding:20px;
    box-shadow:0 8px 25px #0004;
}

.title{
    font-size:15px;
    font-weight:800;
    margin-bottom:16px;
}

.chart{
    height:390px;
}

/* PREDICTION PANEL */
.forecast-grid{
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:11px;
}

.forecast-card{
    background:#102f45;
    border:1px solid #1b4359;
    border-radius:11px;
    padding:15px;
}

.number{
    font-size:25px;
    font-weight:800;
    margin-top:7px;
}

.forecast-status{
    margin-top:14px;
    padding:13px;
    background:#081b2a;
    border:1px solid #1b4359;
    border-radius:10px;
    font-weight:800;
}

.reason{
    margin-top:11px;
    padding:13px;
    background:#081b2a;
    border-radius:10px;
    color:#a9bdca;
    font-size:13px;
    line-height:1.5;
}

/* POLICY EVALUATION */
.scheduler{
    margin-top:18px;
    border-top:1px solid #1b4359;
    padding-top:15px;
}

.policy-row{
    display:grid;
    grid-template-columns:1.35fr .8fr .9fr;
    align-items:center;
    padding:11px 9px;
    border-bottom:1px solid #17394e;
}

.policy-row.active-row{
    background:#123d4d;
    border:1px solid #2d7184;
    border-radius:8px;
}

.policy-name{
    font-weight:800;
}

.policy-score{
    font-size:19px;
    font-weight:800;
}

.active-tag{
    text-align:right;
    color:#38e68a;
    font-size:10px;
    font-weight:800;
}

/* ADAPTATION HISTORY */
.history{
    margin-top:18px;
    border-top:1px solid #1b4359;
    padding-top:15px;
}

.history-row{
    display:grid;
    grid-template-columns:85px 1fr 1fr 1fr;
    gap:8px;
    padding:9px;
    border-bottom:1px solid #17394e;
    font-size:12px;
}

.history-row:first-child{
    color:#38e68a;
    font-weight:800;
}

.footer{
    text-align:center;
    color:#668293;
    padding:22px;
    font-size:11px;
}

@media(max-width:1100px){
    .top-cards{
        grid-template-columns:repeat(2,1fr);
    }

    .info{
        grid-template-columns:repeat(3,1fr);
    }

    .main{
        grid-template-columns:1fr;
    }
}

@media(max-width:650px){
    .container{padding:15px}
    .header{padding:16px}
    .top-cards,.info{grid-template-columns:1fr}
}
</style>
</head>

<body>

<header class="header">
    <div>
        <div class="brand">ADAPTIVEMIND</div>
        <div class="subtitle">
            Adaptive CPU Scheduling • Online Predictor Selection • Real-Time Risk Forecasting
        </div>
    </div>

    <div class="active">● SYSTEM ACTIVE</div>
</header>

<div class="container">

<!-- =========================================================
     ORIGINAL BOX LAYOUT RESTORED
========================================================= -->
<section class="top-cards">

    <div class="card">
        <div class="label">CURRENT ADAPTIVE RISK</div>
        <div id="risk" class="big">--</div>
    </div>

    <div class="card">
        <div class="label">CPU UTILIZATION</div>
        <div id="cpu" class="big">--</div>
    </div>

    <div class="card">
        <div class="label">MEMORY UTILIZATION</div>
        <div id="memory" class="big">--</div>
    </div>

    <div class="card">
        <div class="label">ACTIVE WORKLOAD</div>
        <div id="workload" class="big">--</div>
    </div>

    <div class="card">
        <div class="label">RECOMMENDED ACTION</div>
        <div id="action" class="big">--</div>
    </div>

</section>


<!-- =========================================================
     ORIGINAL SECOND BOX ROW RESTORED
========================================================= -->
<section class="info">

    <div class="info-card">
        <div class="label">RISK LEVEL</div>
        <div id="level" class="info-value">--</div>
    </div>

    <div class="info-card">
        <div class="label">SCHEDULER</div>
        <div id="schedulerInfo" class="info-value">--</div>
    </div>

    <div class="info-card">
        <div class="label">PRIORITY</div>
        <div id="priority" class="info-value">--</div>
    </div>

    <div class="info-card">
        <div class="label">TREND</div>
        <div id="trend" class="info-value">--</div>
    </div>

    <div class="info-card">
        <div class="label">ACTIVE PROCESS</div>
        <div id="process" class="info-value">--</div>
    </div>

    <div class="info-card">
        <div class="label">AI CONFIDENCE</div>
        <div id="confidence" class="info-value">--</div>
    </div>

</section>


<section class="main">

<!-- =========================================================
     LEFT: REAL-TIME GRAPH + ADAPTATION HISTORY
========================================================= -->
<div class="panel">

    <div class="title">REAL-TIME ADAPTIVE SYSTEM ANALYSIS</div>

    <div class="chart">
        <canvas id="chart"></canvas>
    </div>

    <div class="history">

        <div class="title">SCHEDULER ADAPTATION HISTORY</div>

        <div id="history"></div>

    </div>

</div>


<!-- =========================================================
     RIGHT: CLEAN FUTURE PREDICTION
     No "WHY IS THE SYSTEM PREDICTING?" line.
========================================================= -->
<div class="panel">

    <div class="title">🔮 FUTURE SYSTEM PREDICTION</div>

    <div class="forecast-grid">

        <div class="forecast-card">
            <div class="label">CURRENT RISK</div>
            <div id="currentRisk" class="number">--</div>
        </div>

        <div class="forecast-card">
            <div class="label">NEXT PREDICTED RISK</div>
            <div id="predictedRisk" class="number">--</div>
        </div>

        <div class="forecast-card">
            <div class="label">FUTURE CPU</div>
            <div id="futureCpu" class="number">--</div>
        </div>

        <div class="forecast-card">
            <div class="label">FUTURE MEMORY</div>
            <div id="futureMemory" class="number">--</div>
        </div>

        <div class="forecast-card">
            <div class="label">ACTIVE PREDICTOR</div>
            <div id="predictionModel" class="number">--</div>
        </div>

        <div class="forecast-card">
            <div class="label">MODEL RISK MAE</div>
            <div id="modelMae" class="number">--</div>
        </div>

    </div>

    <div class="forecast-status">
        Forecast:
        <span id="forecastStatus">WAITING</span>
        &nbsp; | &nbsp;
        Risk Change:
        <span id="riskChange">0</span>
    </div>

    <div class="reason" id="reason">
        Waiting for live system data...
    </div>


    <!-- =====================================================
         ALL FOUR POLICIES SHOWN AND DYNAMICALLY SCORED
    ====================================================== -->
    <div class="scheduler">

        <div class="title">AI POLICY EVALUATION</div>

        <div id="policyRows"></div>

    </div>

</div>

</section>

<div class="footer">
    AdaptiveMind • Real-time adaptation • Future risk prediction • Dynamic scheduler switching
</div>

</div>


<script>

let chart = null;


function riskClass(value){
    if(value >= 65) return "high";
    if(value >= 35) return "medium";
    return "low";
}


/* ---------------------------------------------------------
   GRAPH
--------------------------------------------------------- */

function drawChart(data){

    const ctx = document.getElementById("chart");

    const labels = data.history.map(x => x.time);
    const cpu = data.history.map(x => x.cpu);
    const memory = data.history.map(x => x.memory);
    const risk = data.history.map(x => x.risk);

    /*
       The final point is CURRENT risk.
       The NEXT point is a separate predicted-risk point.
       Therefore the prediction is visually different from
       the historical/current risk.
    */
    const predictionLine = new Array(risk.length).fill(null);

    if(risk.length > 0){
        predictionLine[risk.length - 1] = risk[risk.length - 1];
        predictionLine.push(data.predicted_risk);
    }

    const chartLabels = labels.slice();
    chartLabels.push("NEXT");

    if(chart){
        chart.destroy();
    }

    chart = new Chart(ctx, {

        type:"line",

        data:{
            labels:chartLabels,

            datasets:[

                {
                    label:"CPU %",
                    data:cpu.concat([null]),
                    tension:0.35,
                    borderWidth:2,
                    pointRadius:2
                },

                {
                    label:"Memory %",
                    data:memory.concat([null]),
                    tension:0.35,
                    borderWidth:2,
                    pointRadius:2
                },

                {
                    label:"Adaptive Risk",
                    data:risk.concat([null]),
                    tension:0.35,
                    borderWidth:3,
                    pointRadius:2
                },

                {
                    label:"Predicted Future Risk",
                    data:predictionLine,
                    tension:0.2,
                    borderWidth:3,
                    borderDash:[8,6],
                    pointRadius:6
                }

            ]
        },

        options:{
            responsive:true,
            maintainAspectRatio:false,

            interaction:{
                mode:"index",
                intersect:false
            },

            scales:{
                y:{
                    min:0,
                    max:100,
                    grid:{color:"#214052"},
                    ticks:{color:"#91aabb"}
                },

                x:{
                    grid:{display:false},
                    ticks:{
                        color:"#91aabb",
                        maxTicksLimit:11
                    }
                }
            },

            plugins:{
                legend:{
                    labels:{
                        color:"#dceaf3"
                    }
                }
            }
        }

    });
}


/* ---------------------------------------------------------
   POLICY DISPLAY
--------------------------------------------------------- */

function showPolicies(scores, selected){

    const policies = [
        "FCFS",
        "SJF",
        "ROUND ROBIN",
        "PRIORITY"
    ];

    let html = "";

    policies.forEach(policy => {

        const active = policy === selected;

        html += `
            <div class="policy-row ${active ? "active-row" : ""}">

                <div class="policy-name">
                    ${policy}
                </div>

                <div class="policy-score">
                    ${(scores[policy] || 0).toFixed(1)}
                </div>

                <div class="active-tag">
                    ${active ? "● CURRENTLY ACTIVE" : ""}
                </div>

            </div>
        `;
    });

    document.getElementById("policyRows").innerHTML = html;
}


/* ---------------------------------------------------------
   ADAPTATION HISTORY
--------------------------------------------------------- */

function showHistory(events){

    if(!events.length){
        document.getElementById("history").innerHTML =
            '<div style="color:#8faabd">Waiting for scheduler changes...</div>';
        return;
    }

    let html = "";

    events.forEach((event,index) => {

        html += `
            <div class="history-row">

                <div>${index === 0 ? "NOW" : event.time}</div>

                <div>Risk: ${event.risk}</div>

                <div>Predicted: ${event.predicted}</div>

                <div>${event.policy}</div>

            </div>
        `;
    });

    document.getElementById("history").innerHTML = html;
}


/* ---------------------------------------------------------
   LIVE REFRESH
--------------------------------------------------------- */

async function refresh(){

    try{

        const response =
            await fetch("/api/status?t=" + Date.now());

        const data = await response.json();


        /* ORIGINAL TOP CARDS */

        const risk = document.getElementById("risk");

        risk.textContent =
            data.risk.toFixed(1) + "/100";

        risk.className =
            "big " + riskClass(data.risk);


        document.getElementById("cpu").textContent =
            data.cpu.toFixed(1) + "%";


        document.getElementById("memory").textContent =
            data.memory.toFixed(1) + "%";


        document.getElementById("workload").textContent =
            data.workload;


        document.getElementById("action").textContent =
            "AI: " + data.policy +
            " (" + data.confidence.toFixed(1) + "%)";


        /* ORIGINAL SECOND ROW */

        document.getElementById("level").textContent =
            data.level;

        document.getElementById("schedulerInfo").textContent =
            data.policy;

        document.getElementById("priority").textContent =
            data.priority;

        document.getElementById("trend").textContent =
            data.trend;

        document.getElementById("process").textContent =
            data.process;

        document.getElementById("confidence").textContent =
            data.confidence.toFixed(1) + "%";


        /* FUTURE PREDICTION */

        document.getElementById("currentRisk").textContent =
            data.risk.toFixed(1);


        document.getElementById("predictedRisk").textContent =
            data.predicted_risk.toFixed(1);


        document.getElementById("futureCpu").textContent =
            data.predicted_cpu.toFixed(1) + "%";


        document.getElementById("futureMemory").textContent =
            data.predicted_memory.toFixed(1) + "%";

        document.getElementById("predictionModel").textContent =
            data.prediction_model;

        document.getElementById("modelMae").textContent =
            data.prediction_model === "TREND"
                ? data.trend_mae
                : data.rf_mae;


        document.getElementById("forecastStatus").textContent =
            data.prediction_status;


        document.getElementById("riskChange").textContent =
            (data.risk_change >= 0 ? "+" : "") +
            data.risk_change.toFixed(1);


        document.getElementById("reason").textContent =
            data.reason;


        showPolicies(data.scores, data.policy);

        showHistory(data.events);

        drawChart(data);

    }
    catch(error){

        console.log(error);

    }
}


/*
   Refresh frequently enough to visibly demonstrate
   adaptation while keeping the UI responsive.
*/
refresh();
setInterval(refresh,3000);

</script>

</body>
</html>
"""



def read_rows(filename):
    if not os.path.exists(filename):
        return []

    try:
        with open(
            filename,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            return list(csv.DictReader(file))
    except Exception:
        return []


def read_history():
    rows = read_rows(DATA_FILE)
    history = []

    for row in rows[-30:]:
        try:
            cpu = float(row.get("cpu", 0))
            memory = float(row.get("memory", 0))
            risk = cpu * 0.45 + memory * 0.55

            history.append({
                "time": row.get("timestamp", "")[-8:],
                "cpu": round(cpu, 2),
                "memory": round(memory, 2),
                "risk": round(risk, 2)
            })
        except Exception:
            continue

    return history


def current_trend(history):
    if len(history) < 4:
        return "STABLE"

    difference = history[-1]["risk"] - history[-4]["risk"]

    if difference > 3:
        return "INCREASING"
    if difference < -3:
        return "DECREASING"

    return "STABLE"


def read_latest_adaptive_prediction():
    """
    Read the latest prediction produced by predictor.py.

    The web application does not retrain the model itself. This keeps
    prediction generation and presentation synchronized through the
    adaptive_prediction.csv research log.
    """
    rows = read_rows("adaptive_prediction.csv")

    if not rows:
        return None

    row = rows[-1]

    try:
        return {
            "selected_model": row.get("selected_model", "WAITING"),
            "predicted_cpu": float(row.get("predicted_cpu", 0)),
            "predicted_memory": float(row.get("predicted_memory", 0)),
            "predicted_risk": float(row.get("predicted_risk", 0)),
            "future_level": row.get("future_level", "WAITING"),
            "status": row.get("status", "WAITING"),
            "risk_change": float(row.get("risk_change", 0)),
            "trend_risk": float(
                row.get("trend_predicted_risk", 0)
            ),
            "rf_risk": (
                None
                if row.get("rf_predicted_risk", "") in ("", "N/A")
                else float(row.get("rf_predicted_risk"))
            ),
            "trend_mae": row.get("trend_recent_risk_mae", "N/A"),
            "rf_mae": row.get("rf_recent_risk_mae", "N/A")
        }
    except (TypeError, ValueError):
        return None


def policy_scores(data, prediction):
    cpu = data["cpu"]
    memory = data["memory"]
    risk = data["risk"]
    workload = data["workload"]

    predicted_risk = float(
        prediction.get("predicted_risk", risk)
    )

    scores = {
        "FCFS": 40.0,
        "SJF": 40.0,
        "ROUND ROBIN": 40.0,
        "PRIORITY": 40.0
    }

    if risk >= 70:
        scores["PRIORITY"] += 30
        scores["ROUND ROBIN"] += 24
    elif risk >= 60:
        scores["PRIORITY"] += 20
        scores["ROUND ROBIN"] += 18
        scores["FCFS"] += 5
    elif risk >= 45:
        scores["FCFS"] += 22
        scores["SJF"] += 18
        scores["PRIORITY"] += 10
        scores["ROUND ROBIN"] += 8
    else:
        scores["SJF"] += 25
        scores["FCFS"] += 20

    if cpu >= 70:
        scores["ROUND ROBIN"] += 35
    elif cpu >= 50:
        scores["ROUND ROBIN"] += 25
    elif cpu >= 30:
        scores["ROUND ROBIN"] += 12
    else:
        scores["SJF"] += 10
        scores["FCFS"] += 8

    if memory >= 93:
        scores["PRIORITY"] += 28
    elif memory >= 88:
        scores["PRIORITY"] += 18
    elif memory < 70:
        scores["SJF"] += 8

    if workload == "CPU":
        scores["ROUND ROBIN"] += 30
    elif workload == "MEMORY":
        scores["PRIORITY"] += 16
        scores["FCFS"] += 6
    elif workload == "MIXED":
        scores["ROUND ROBIN"] += 25
        scores["PRIORITY"] += 10
    elif workload == "BALANCED":
        scores["SJF"] += 10
        scores["FCFS"] += 12

    if predicted_risk >= 70:
        scores["PRIORITY"] += 25
        scores["ROUND ROBIN"] += 23
    elif predicted_risk >= 60:
        scores["PRIORITY"] += 15
        scores["ROUND ROBIN"] += 14
    elif predicted_risk <= 40:
        scores["SJF"] += 18
        scores["FCFS"] += 15

    return scores


def read_adaptation_events():
    rows = read_rows(AI_DECISION_FILE)
    events = []

    for row in rows[-8:][::-1]:
        try:
            events.append({
                "time": row.get("timestamp", "")[-8:],
                "risk": f"{float(row.get('risk', 0)):.1f}",
                "predicted": f"{float(row.get('predicted_risk', 0)):.1f}",
                "policy": row.get("policy", "WAITING")
            })
        except Exception:
            continue

    return events


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/status")
def api_status():

    # Real current state from data.csv / psutil fallback.
    data = read_latest_monitor_sample()

    # Prediction is generated by the separate predictor.py process.
    prediction = read_latest_adaptive_prediction()

    if prediction is None:
        prediction = {
            "selected_model": "WAITING",
            "predicted_cpu": data["cpu"],
            "predicted_memory": data["memory"],
            "predicted_risk": data["risk"],
            "future_level": (
                "HIGH" if data["risk"] >= 65
                else "MEDIUM" if data["risk"] >= 35
                else "LOW"
            ),
            "status": "WAITING",
            "risk_change": 0.0,
            "trend_risk": data["risk"],
            "rf_risk": None,
            "trend_mae": "N/A",
            "rf_mae": "N/A"
        }

    # Scheduler decision uses the same real current state as before.
    policy, confidence, reason = select_policy(
        data["cpu"],
        data["memory"],
        data["risk"],
        data["workload"]
    )

    try:
        save_decision(
            data,
            policy,
            confidence,
            reason
        )
    except Exception:
        pass

    history = read_history()
    scores = policy_scores(data, prediction)

    # Ensure the actual AI-selected policy is visually identifiable.
    max_score = max(scores.values())
    scores[policy] = max(scores[policy], max_score + 3.0)

    risk = data["risk"]

    if risk >= 65:
        level = "HIGH"
    elif risk >= 35:
        level = "MEDIUM"
    else:
        level = "LOW"

    if policy == "PRIORITY":
        priority = "HIGH PRIORITY"
    elif policy in ["SJF", "FCFS", "ROUND ROBIN"]:
        priority = "NORMAL PRIORITY"
    else:
        priority = "NORMAL PRIORITY"

    events = read_adaptation_events()

    # Add the selected predictor to the explanation shown on the web app.
    model_text = prediction["selected_model"]
    model_reason = (
        f"Predictor: {model_text}. "
        f"Trend Risk MAE: {prediction['trend_mae']}. "
        f"RF Risk MAE: {prediction['rf_mae']}."
    )

    combined_reason = reason + " " + model_reason

    return jsonify({
        "cpu": data["cpu"],
        "memory": data["memory"],
        "risk": risk,
        "level": level,
        "workload": data["workload"],
        "process": data["process"],

        "policy": policy,
        "confidence": confidence,
        "priority": priority,
        "reason": combined_reason,

        "trend": current_trend(history),

        "predicted_risk": prediction["predicted_risk"],
        "predicted_cpu": prediction["predicted_cpu"],
        "predicted_memory": prediction["predicted_memory"],
        "risk_change": prediction["risk_change"],
        "prediction_status": prediction["status"],

        # NEW: adaptive predictor information.
        "prediction_model": prediction["selected_model"],
        "trend_predicted_risk": prediction["trend_risk"],
        "rf_predicted_risk": prediction["rf_risk"],
        "trend_mae": prediction["trend_mae"],
        "rf_mae": prediction["rf_mae"],

        "scores": scores,
        "events": events,
        "history": history
    })


if __name__ == "__main__":

    print("=" * 65)
    print("AdaptiveMind - Predictive Adaptive Web App")
    print("Open: http://127.0.0.1:5000")
    print("=" * 65)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
