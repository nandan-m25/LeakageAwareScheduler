from flask import Flask, jsonify, render_template_string
import csv
import os
from datetime import datetime

# ============================================================
# AdaptiveMind - Three-Factor Predictive Dashboard
# Risk = 35% CPU + 45% Memory + 20% Context-switch score
# Context score = min(100, context_switches / 10,000,000 * 100)
# ============================================================

app = Flask(__name__)

DATA_FILE = "data.csv"
PREDICTION_FILE = "adaptive_prediction.csv"
AI_DECISION_FILE = "ai_decision.csv"

CONTEXT_LIMIT = 10_000_000
CPU_WEIGHT = 0.35
MEMORY_WEIGHT = 0.45
CONTEXT_WEIGHT = 0.20


# ---------------------------- Helpers ----------------------------

def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, float(value)))


def to_float(value, default=0.0):
    try:
        if value in ("", None, "N/A", "None"):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def context_score(context_switches):
    return clamp((max(0.0, to_float(context_switches)) / CONTEXT_LIMIT) * 100.0)


def calculate_risk(cpu, memory, switches):
    cpu = clamp(cpu)
    memory = clamp(memory)
    ctx = context_score(switches)
    return round(
        CPU_WEIGHT * cpu +
        MEMORY_WEIGHT * memory +
        CONTEXT_WEIGHT * ctx,
        2
    )


def risk_level(risk):
    if risk >= 65:
        return "HIGH"
    if risk >= 35:
        return "MEDIUM"
    return "LOW"


def read_rows(filename):
    if not os.path.exists(filename):
        return []
    try:
        with open(filename, "r", newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))
    except (OSError, csv.Error):
        return []


def first_value(row, *keys, default=None):
    for key in keys:
        value = row.get(key)
        if value not in ("", None, "N/A", "None"):
            return value
    return default


# ----------------------- Current monitor sample -----------------------

def read_latest_monitor_sample():
    rows = read_rows(DATA_FILE)
    if not rows:
        return {
            "available": False,
            "cpu": 0.0,
            "memory": 0.0,
            "context_switches": 0.0,
            "context_score": 0.0,
            "risk": 0.0,
            "workload": "WAITING",
            "process": "WAITING",
            "timestamp": ""
        }

    row = rows[-1]
    cpu = clamp(to_float(row.get("cpu")))
    memory = clamp(to_float(row.get("memory")))
    switches = max(0.0, to_float(row.get("context_switches")))
    ctx = round(context_score(switches), 2)

    return {
        "available": True,
        "cpu": round(cpu, 2),
        "memory": round(memory, 2),
        "context_switches": switches,
        "context_score": ctx,
        "risk": calculate_risk(cpu, memory, switches),
        "workload": row.get("workload", "UNKNOWN") or "UNKNOWN",
        "process": row.get("process", "UNKNOWN") or "UNKNOWN",
        "timestamp": row.get("timestamp", "")
    }


# ----------------------- Historical chart data -----------------------

def read_history():
    history = []
    for row in read_rows(DATA_FILE)[-30:]:
        try:
            cpu = clamp(to_float(row.get("cpu")))
            memory = clamp(to_float(row.get("memory")))
            switches = max(0.0, to_float(row.get("context_switches")))
            history.append({
                "time": (row.get("timestamp", "") or "")[-8:],
                "cpu": round(cpu, 2),
                "memory": round(memory, 2),
                "context_score": round(context_score(switches), 2),
                "risk": calculate_risk(cpu, memory, switches)
            })
        except (TypeError, ValueError):
            continue
    return history


def current_trend(history):
    if len(history) < 4:
        return "STABLE"
    change = history[-1]["risk"] - history[-4]["risk"]
    if change > 3:
        return "INCREASING"
    if change < -3:
        return "DECREASING"
    return "STABLE"


# ----------------------- Prediction CSV reader -----------------------

def read_latest_adaptive_prediction():
    rows = read_rows(PREDICTION_FILE)
    if not rows:
        return None

    row = rows[-1]

    # Accept common column names used by the three-factor predictor.
    predicted_cpu_value = first_value(row, "predicted_cpu", "next_cpu")
    predicted_memory_value = first_value(row, "predicted_memory", "next_memory")
    predicted_switches_value = first_value(
        row,
        "predicted_context_switches",
        "next_context_switches",
        "predicted_switches",
        "predicted_context"
    )

    # A complete three-factor forecast requires all three predicted inputs.
    if (predicted_cpu_value is None or
            predicted_memory_value is None or
            predicted_switches_value is None):
        return None

    predicted_cpu = clamp(to_float(predicted_cpu_value))
    predicted_memory = clamp(to_float(predicted_memory_value))
    predicted_switches = max(0.0, to_float(predicted_switches_value))
    predicted_context_score = round(context_score(predicted_switches), 2)

    # Recalculate risk from the three predicted factors so the dashboard
    # cannot display a stale risk computed with a different formula.
    predicted_risk = calculate_risk(
        predicted_cpu,
        predicted_memory,
        predicted_switches
    )

    current_risk_in_file = to_float(
        first_value(row, "current_risk"), default=0.0
    )
    risk_change = round(predicted_risk - current_risk_in_file, 2)

    return {
        "timestamp": row.get("timestamp", ""),
        "selected_model": first_value(
            row, "selected_model", "model", default="XGBOOST"
        ),
        "predicted_cpu": predicted_cpu,
        "predicted_memory": predicted_memory,
        "predicted_context_switches": predicted_switches,
        "predicted_context_score": predicted_context_score,
        "predicted_risk": predicted_risk,
        "future_level": risk_level(predicted_risk),
        "status": first_value(row, "status", default="READY"),
        "risk_change": risk_change,
        "cpu_mae": first_value(row, "cpu_mae", "selected_cpu_error", default="N/A"),
        "memory_mae": first_value(row, "memory_mae", "context_mae", default="N/A"),
        "context_mae": first_value(row, "context_mae", default="N/A"),
        "risk_mae": first_value(
            row, "risk_mae", "selected_risk_error",
            "trend_recent_risk_mae", default="N/A"
        ),
        "prediction_accuracy": first_value(
            row, "prediction_accuracy", default="N/A"
        )
    }


# ----------------------- Scheduler decision layer -----------------------

def select_policy(cpu, memory, risk, workload, predicted_risk):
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

    if predicted_risk >= 65:
        scores["PRIORITY"] += 18
        scores["ROUND ROBIN"] += 15
    elif predicted_risk <= 35:
        scores["SJF"] += 10
        scores["FCFS"] += 8

    policy = max(scores, key=scores.get)
    ordered = sorted(scores.values(), reverse=True)
    margin = ordered[0] - ordered[1] if len(ordered) > 1 else 0.0
    confidence = round(70.0 + min(25.0, margin * 0.45), 1)

    reason = (
        f"Selected {policy} using current CPU={cpu:.1f}%, "
        f"memory={memory:.1f}%, risk={risk:.1f}, "
        f"predicted risk={predicted_risk:.1f}, "
        f"workload={workload}. "
        "This is an application-level policy recommendation, "
        "not a replacement for the Windows kernel scheduler."
    )
    return policy, confidence, reason, scores


def save_decision(data, policy, confidence, reason, predicted_risk):
    exists = os.path.exists(AI_DECISION_FILE)
    needs_header = (not exists) or os.path.getsize(AI_DECISION_FILE) == 0

    with open(AI_DECISION_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if needs_header:
            writer.writerow([
                "timestamp", "cpu", "memory", "context_switches",
                "context_score", "risk", "predicted_risk", "workload",
                "process", "policy", "confidence", "reason"
            ])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            data["cpu"], data["memory"], data["context_switches"],
            data["context_score"], data["risk"], predicted_risk,
            data["workload"], data["process"], policy, confidence, reason
        ])


def read_adaptation_events():
    events = []
    for row in read_rows(AI_DECISION_FILE)[-8:][::-1]:
        events.append({
            "time": (row.get("timestamp", "") or "")[-8:],
            "risk": round(to_float(row.get("risk")), 1),
            "predicted": round(to_float(row.get("predicted_risk")), 1),
            "policy": row.get("policy", "WAITING")
        })
    return events


# ----------------------- Dashboard HTML -----------------------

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
body{margin:0;background:#06131f;color:#eef7ff;font-family:Segoe UI,Arial,sans-serif}
.header{padding:22px 34px;background:#091b2b;border-bottom:1px solid #17384d;display:flex;justify-content:space-between;align-items:center}
.brand{font-size:28px;font-weight:800;letter-spacing:1px}
.subtitle{color:#91a9b9;font-size:13px;margin-top:5px}
.active{color:#38e68a;font-weight:800}
.container{max-width:1550px;margin:auto;padding:25px 32px}
.top-cards{display:grid;grid-template-columns:repeat(5,1fr);gap:15px}
.card{background:#0d2638;border:1px solid #1b4359;border-radius:15px;padding:20px;min-height:125px;box-shadow:0 8px 25px #0004}
.label{font-size:10px;font-weight:800;color:#8faabd;letter-spacing:1px}
.big{font-size:29px;font-weight:800;margin-top:14px}
.low{color:#38e68a}.medium{color:#ffd447}.high{color:#ff5c70}
.info{display:grid;grid-template-columns:repeat(6,1fr);gap:9px;margin:16px 0}
.info-card{background:#102f45;border:1px solid #1b4359;border-radius:10px;padding:12px}
.info-value{font-size:13px;font-weight:800;margin-top:6px}
.main{display:grid;grid-template-columns:1.75fr 1fr;gap:17px}
.panel{background:#0d2638;border:1px solid #1b4359;border-radius:15px;padding:20px;box-shadow:0 8px 25px #0004}
.title{font-size:15px;font-weight:800;margin-bottom:16px}
.chart{height:390px}
.forecast-grid{display:grid;grid-template-columns:1fr 1fr;gap:11px}
.forecast-card{background:#102f45;border:1px solid #1b4359;border-radius:11px;padding:15px}
.number{font-size:25px;font-weight:800;margin-top:7px}
.forecast-status{margin-top:14px;padding:13px;background:#081b2a;border:1px solid #1b4359;border-radius:10px;font-weight:800}
.reason{margin-top:11px;padding:13px;background:#081b2a;border-radius:10px;color:#a9bdca;font-size:13px;line-height:1.5}
.scheduler,.history{margin-top:18px;border-top:1px solid #1b4359;padding-top:15px}
.policy-row{display:grid;grid-template-columns:1.35fr .8fr .9fr;align-items:center;padding:11px 9px;border-bottom:1px solid #17394e}
.policy-row.active-row{background:#123d4d;border:1px solid #2d7184;border-radius:8px}
.policy-name{font-weight:800}.policy-score{font-size:19px;font-weight:800}
.active-tag{text-align:right;color:#38e68a;font-size:10px;font-weight:800}
.history-row{display:grid;grid-template-columns:85px 1fr 1fr 1fr;gap:8px;padding:9px;border-bottom:1px solid #17394e;font-size:12px}
.history-row:first-child{color:#38e68a;font-weight:800}
.footer{text-align:center;color:#668293;padding:22px;font-size:11px}
@media(max-width:1100px){.top-cards{grid-template-columns:repeat(2,1fr)}.info{grid-template-columns:repeat(3,1fr)}.main{grid-template-columns:1fr}}
@media(max-width:650px){.container{padding:15px}.header{padding:16px}.top-cards,.info{grid-template-columns:1fr}.brand{font-size:22px}}
</style>
</head>
<body>
<header class="header">
  <div><div class="brand">ADAPTIVEMIND</div>
  <div class="subtitle">Adaptive CPU Scheduling • Online Prediction • Three-Factor Risk Forecasting</div></div>
  <div class="active">● SYSTEM ACTIVE</div>
</header>

<div class="container">
<section class="top-cards">
  <div class="card"><div class="label">CURRENT ADAPTIVE RISK</div><div id="risk" class="big">--</div></div>
  <div class="card"><div class="label">CPU UTILIZATION</div><div id="cpu" class="big">--</div></div>
  <div class="card"><div class="label">MEMORY UTILIZATION</div><div id="memory" class="big">--</div></div>
  <div class="card"><div class="label">ACTIVE WORKLOAD</div><div id="workload" class="big">--</div></div>
  <div class="card"><div class="label">RECOMMENDED ACTION</div><div id="action" class="big">--</div></div>
</section>

<section class="info">
  <div class="info-card"><div class="label">RISK LEVEL</div><div id="level" class="info-value">--</div></div>
  <div class="info-card"><div class="label">SCHEDULER</div><div id="schedulerInfo" class="info-value">--</div></div>
  <div class="info-card"><div class="label">PRIORITY</div><div id="priority" class="info-value">--</div></div>
  <div class="info-card"><div class="label">TREND</div><div id="trend" class="info-value">--</div></div>
  <div class="info-card"><div class="label">ACTIVE PROCESS</div><div id="process" class="info-value">--</div></div>
  <div class="info-card"><div class="label">AI CONFIDENCE</div><div id="confidence" class="info-value">--</div></div>
</section>

<section class="main">
  <div class="panel">
    <div class="title">REAL-TIME ADAPTIVE SYSTEM ANALYSIS</div>
    <div class="chart"><canvas id="chart"></canvas></div>
    <div class="history"><div class="title">SCHEDULER ADAPTATION HISTORY</div><div id="history"></div></div>
  </div>

  <div class="panel">
    <div class="title">🔮 FUTURE SYSTEM PREDICTION</div>
    <div class="forecast-grid">
      <div class="forecast-card"><div class="label">CURRENT RISK</div><div id="currentRisk" class="number">--</div></div>
      <div class="forecast-card"><div class="label">NEXT PREDICTED RISK</div><div id="predictedRisk" class="number">--</div></div>
      <div class="forecast-card"><div class="label">FUTURE CPU</div><div id="futureCpu" class="number">--</div></div>
      <div class="forecast-card"><div class="label">FUTURE MEMORY</div><div id="futureMemory" class="number">--</div></div>
      <div class="forecast-card"><div class="label">FUTURE CONTEXT SCORE</div><div id="futureContext" class="number">--</div></div>
      <div class="forecast-card"><div class="label">ACTIVE PREDICTOR</div><div id="predictionModel" class="number">--</div></div>
    </div>
    <div class="forecast-status">Forecast: <span id="forecastStatus">WAITING</span>
      &nbsp; | &nbsp; Risk Change: <span id="riskChange">0</span></div>
    <div class="reason" id="reason">Waiting for live system data...</div>
    <div class="scheduler"><div class="title">AI POLICY EVALUATION</div><div id="policyRows"></div></div>
  </div>
</section>
<div class="footer">AdaptiveMind • Three-factor risk • Next-sample prediction • Dynamic scheduler policy recommendation</div>
</div>

<script>
let chart = null;
function riskClass(v){if(v>=65)return "high";if(v>=35)return "medium";return "low";}

function drawChart(data){
  const ctx=document.getElementById("chart");
  const labels=data.history.map(x=>x.time);
  const cpu=data.history.map(x=>x.cpu);
  const memory=data.history.map(x=>x.memory);
  const risk=data.history.map(x=>x.risk);
  const ctxScore=data.history.map(x=>x.context_score);
  const predictionLine=new Array(risk.length).fill(null);
  if(risk.length){predictionLine[risk.length-1]=risk[risk.length-1];predictionLine.push(data.predicted_risk);}
  const chartLabels=labels.slice();chartLabels.push("NEXT");
  if(chart)chart.destroy();
  chart=new Chart(ctx,{type:"line",data:{labels:chartLabels,datasets:[
    {label:"CPU %",data:cpu.concat([null]),tension:.35,borderWidth:2,pointRadius:2},
    {label:"Memory %",data:memory.concat([null]),tension:.35,borderWidth:2,pointRadius:2},
    {label:"Context score %",data:ctxScore.concat([null]),tension:.35,borderWidth:2,pointRadius:2},
    {label:"Adaptive Risk",data:risk.concat([null]),tension:.35,borderWidth:3,pointRadius:2},
    {label:"Predicted Future Risk",data:predictionLine,tension:.2,borderWidth:3,borderDash:[8,6],pointRadius:6}
  ]},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:"index",intersect:false},
    scales:{y:{min:0,max:100,grid:{color:"#214052"},ticks:{color:"#91aabb"}},
      x:{grid:{display:false},ticks:{color:"#91aabb",maxTicksLimit:11}}},
    plugins:{legend:{labels:{color:"#dceaf3"}}}}});
}

function showPolicies(scores,selected){
  const policies=["FCFS","SJF","ROUND ROBIN","PRIORITY"];
  document.getElementById("policyRows").innerHTML=policies.map(p=>{
    const active=p===selected;
    return `<div class="policy-row ${active?"active-row":""}">
      <div class="policy-name">${p}</div><div class="policy-score">${Number(scores[p]||0).toFixed(1)}</div>
      <div class="active-tag">${active?"● CURRENTLY ACTIVE":""}</div></div>`;
  }).join("");
}

function showHistory(events){
  if(!events.length){document.getElementById("history").innerHTML='<div style="color:#8faabd">Waiting for scheduler changes...</div>';return;}
  document.getElementById("history").innerHTML=events.map((e,i)=>
    `<div class="history-row"><div>${i===0?"NOW":e.time}</div><div>Risk: ${e.risk}</div><div>Predicted: ${e.predicted}</div><div>${e.policy}</div></div>`
  ).join("");
}

async function refresh(){
  try{
    const response=await fetch("/api/status?t="+Date.now());
    if(!response.ok)throw new Error("Dashboard API returned "+response.status);
    const d=await response.json();
    const riskEl=document.getElementById("risk");
    riskEl.textContent=Number(d.risk).toFixed(1)+"/100";
    riskEl.className="big "+riskClass(d.risk);
    document.getElementById("cpu").textContent=Number(d.cpu).toFixed(1)+"%";
    document.getElementById("memory").textContent=Number(d.memory).toFixed(1)+"%";
    document.getElementById("workload").textContent=d.workload;
    document.getElementById("action").textContent="AI: "+d.policy+" ("+Number(d.confidence).toFixed(1)+"%)";
    document.getElementById("level").textContent=d.level;
    document.getElementById("schedulerInfo").textContent=d.policy;
    document.getElementById("priority").textContent=d.priority;
    document.getElementById("trend").textContent=d.trend;
    document.getElementById("process").textContent=d.process;
    document.getElementById("confidence").textContent=Number(d.confidence).toFixed(1)+"%";
    document.getElementById("currentRisk").textContent=Number(d.risk).toFixed(1);
    document.getElementById("predictedRisk").textContent=d.prediction_available?Number(d.predicted_risk).toFixed(1):"WAITING";
    document.getElementById("futureCpu").textContent=d.prediction_available?Number(d.predicted_cpu).toFixed(1)+"%":"--";
    document.getElementById("futureMemory").textContent=d.prediction_available?Number(d.predicted_memory).toFixed(1)+"%":"--";
    document.getElementById("futureContext").textContent=d.prediction_available?Number(d.predicted_context_score).toFixed(1)+"%":"--";
    document.getElementById("predictionModel").textContent=d.prediction_model;
    document.getElementById("forecastStatus").textContent=d.prediction_status;
    document.getElementById("riskChange").textContent=(d.risk_change>=0?"+":"")+Number(d.risk_change).toFixed(1);
    document.getElementById("reason").textContent=d.reason;
    showPolicies(d.scores,d.policy);showHistory(d.events);drawChart(d);
  }catch(err){console.log("Dashboard refresh error:",err);}
}
refresh();setInterval(refresh,3000);
</script>
</body>
</html>
"""


# ----------------------- Flask routes -----------------------

@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/status")
def api_status():
    data = read_latest_monitor_sample()
    prediction = read_latest_adaptive_prediction()
    prediction_available = prediction is not None

    if prediction is None:
        prediction = {
            "selected_model": "WAITING",
            "predicted_cpu": data["cpu"],
            "predicted_memory": data["memory"],
            "predicted_context_switches": data["context_switches"],
            "predicted_context_score": data["context_score"],
            "predicted_risk": data["risk"],
            "status": "WAITING FOR THREE-FACTOR PREDICTION",
            "risk_change": 0.0
        }

    # Compare the forecast against the live current risk using the
    # same three-factor formula, rather than trusting a stale CSV value.
    if prediction_available:
        prediction["risk_change"] = round(
            prediction["predicted_risk"] - data["risk"], 2
        )

    policy, confidence, reason, scores = select_policy(
        data["cpu"],
        data["memory"],
        data["risk"],
        data["workload"],
        prediction["predicted_risk"]
    )

    # Add the actual current context score to the decision explanation.
    reason += (
        f" Current context-switch count={data['context_switches']:.0f}; "
        f"context score={data['context_score']:.2f}/100. "
        "Risk formula: 35% CPU + 45% memory + 20% context score."
    )

    try:
        save_decision(
            data, policy, confidence, reason,
            prediction["predicted_risk"]
        )
    except (OSError, csv.Error) as error:
        print("Could not write adaptation event:", error)

    history = read_history()
    risk = data["risk"]
    level = risk_level(risk)
    priority = "HIGH PRIORITY" if policy == "PRIORITY" else "NORMAL PRIORITY"

    return jsonify({
        "data_available": data["available"],
        "cpu": data["cpu"],
        "memory": data["memory"],
        "context_switches": data["context_switches"],
        "context_score": data["context_score"],
        "risk": risk,
        "level": level,
        "workload": data["workload"],
        "process": data["process"],
        "policy": policy,
        "confidence": confidence,
        "priority": priority,
        "reason": reason,
        "trend": current_trend(history),
        "prediction_available": prediction_available,
        "predicted_cpu": prediction["predicted_cpu"],
        "predicted_memory": prediction["predicted_memory"],
        "predicted_context_switches": prediction["predicted_context_switches"],
        "predicted_context_score": prediction["predicted_context_score"],
        "predicted_risk": prediction["predicted_risk"],
        "risk_change": prediction["risk_change"],
        "prediction_status": prediction["status"],
        "prediction_model": prediction["selected_model"],
        "scores": scores,
        "events": read_adaptation_events(),
        "history": history
    })


if __name__ == "__main__":
    print("=" * 65)
    print("AdaptiveMind - Three-Factor Predictive Web App")
    print("Open: http://127.0.0.1:5000")
    print("Risk: 35% CPU + 45% Memory + 20% Context score")
    print("=" * 65)
    app.run(host="127.0.0.1", port=5000, debug=False)