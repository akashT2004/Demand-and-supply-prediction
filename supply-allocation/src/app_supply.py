from fastapi import FastAPI, HTTPException
import os
from src.live_allocator import LiveSupplyAllocator
from datetime import datetime

app = FastAPI(title="Urban Black Supply Allocation Service — LIVE")

# 1. INITIALIZE LIVE ALLOCATOR (DB CONNECTED)
DATA_DIR = os.path.join(os.path.dirname(__file__), "../data")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "../models")
allocator = LiveSupplyAllocator(
    os.path.join(DATA_DIR, "demand_patterns.json"),
    os.path.join(MODEL_DIR, "zone_model.pkl")
)

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "supply-allocation-engine"}

@app.get("/demand-supply-gap")
def get_allocation_report(day: str = None, hour: int = None):
    # AUTOMATIC: If no input, use current system time
    now = datetime.now()
    if day is None:
        day = now.strftime('%A')
    if hour is None:
        hour = now.hour

    try:
        results = allocator.find_repositioning_targets(day, hour)
        return {
            "query_time": f"{day} {hour}:00 (Automatic)",
            "allocation_report": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/reposition-suggestions")
def get_nudges(day: str = None, hour: int = None):
    # AUTOMATIC: If no input, use current system time
    now = datetime.now()
    if day is None:
        day = now.strftime('%A')
    if hour is None:
        hour = now.hour
        
    results = allocator.find_repositioning_targets(day, hour)
    
    # Logic: Only suggest moving from SURPLUS to SHORTAGE
    shortages = [r for r in results if r['status'] == "SHORTAGE"]
    
    if not shortages:
        return {
            "query_time": f"{day} {hour}:00 (Automatic)",
            "nudge": "System Balanced. Stay in your current zone."
        }
    
    # Recommend the top shortage zone
    top_target = shortages[0]
    return {
        "query_time": f"{day} {hour}:00 (Automatic)",
        "primary_recommendation": f"High demand detected in {top_target['name']}!",
        "action": "Move to this zone to maximize earnings.",
        "zone_details": top_target
    }

if __name__ == "__main__":
    import uvicorn
    # Use 8002 for Supply to avoid conflict with Demand (8001)
    uvicorn.run("src.app_supply:app", host="0.0.0.0", port=8002, reload=True)
 
 
 #http://127.0.0.1:8002/docs