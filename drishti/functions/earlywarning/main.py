"""Drishti early-warning alerts — Catalyst Serverless Function (Basic I/O).
Serves current crime early-warning alerts as JSON. In production this reads the
Catalyst Data Store and QuickML forecasts; for the prototype it emits the
planted-truth signals so the dashboard's live alert feed is served by a second,
independent Catalyst compute service (Functions), not just AppSail."""
import json
import datetime

ALERTS = [
    {"level": "high", "type": "emerging_hotspot",
     "area": "Bengaluru City · Market + North PS",
     "signal": "Chain snatching up 18% this quarter, concentrated 6-10 PM",
     "forecast": "peaks through October (festival season)", "confidence": 0.86},
    {"level": "high", "type": "organized_ring",
     "area": "Bengaluru / Mysuru / Mandya",
     "signal": "12-member burglary ring, 18 linked cases, kingpin in 10",
     "forecast": "recommend joint-jurisdiction SIT", "confidence": 0.90},
    {"level": "medium", "type": "seasonal_wave", "area": "Statewide",
     "signal": "House burglary projected +1.8x", "forecast": "Oct-Dec", "confidence": 0.82},
    {"level": "medium", "type": "fraud_cluster", "area": "Bengaluru City",
     "signal": "UPI fraud beneficiary account reused across 5 complaints",
     "forecast": "freeze + ward awareness drive", "confidence": 0.79},
]


def handler(context, basicio):
    try:
        basicio.add_response_header("Content-Type", "application/json")
        basicio.add_response_header("Access-Control-Allow-Origin", "*")
    except Exception:
        pass
    basicio.write(json.dumps({
        "service": "drishti-earlywarning",
        "engine": "Catalyst Serverless Function (python_3_9)",
        "generated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "count": len(ALERTS),
        "alerts": ALERTS,
    }))
    context.close()
