import pandas as pd
import numpy as np
import json
import os
from geopy.distance import geodesic

class SupplyAllocator:
    def __init__(self, demand_json_path, supply_csv_path):
        with open(demand_json_path, 'r') as f:
            self.demand_data = json.load(f)
        self.supply_df = pd.read_csv(supply_csv_path)
        
        # Load metadata mappings
        self.zone_mapping = self.demand_data['metadata']['zone_mapping']
        self.baseline_demand = self.demand_data['baseline_demand']['avg_rides_per_hour']
        
        # New capacity-aware constants
        self.TAXI_CAPACITY = 6
        self.AVG_PASSENGERS_PER_RIDE = 2.5 # Estimated average group size

    def calculate_predicted_demand(self, day_of_week, hour):
        """Estimate demand and required taxis based on historical coefficients"""
        day_coeff = self.demand_data['day_of_week_coefficients'].get(day_of_week, 1.0)
        hour_coeff = self.demand_data['hourly_coefficients'].get(day_of_week, {}).get(str(hour), 1.0)
        
        predictions = {}
        for zone_id, zone_name in self.zone_mapping.items():
            zone_coeff = self.demand_data['zone_coefficients'].get(zone_name, 1.0)
            
            # 1. Total Passengers Predicted
            predicted_passengers = self.baseline_demand * day_coeff * hour_coeff * zone_coeff
            
            # 2. Taxis Required (Total Passengers / Average Group Size)
            taxis_required = np.ceil(predicted_passengers / self.AVG_PASSENGERS_PER_RIDE)
            
            predictions[int(zone_id.split('_')[1])] = {
                "name": zone_name,
                "passengers": round(predicted_passengers, 2),
                "taxis_required": int(taxis_required)
            }
        return predictions

    def get_current_supply(self):
        """Count idle drivers per zone from the dummy dataset"""
        # We only care about drivers who are IDLE (speedKmh == 0 in our dummy data)
        idle_drivers = self.supply_df[self.supply_df['speedKmh'] == 0]
        supply_counts = idle_drivers.groupby('zone_id').size().to_dict()
        return supply_counts

    def find_repositioning_targets(self, day_of_week, hour):
        """Identify gaps between taxis required and current supply"""
        demand = self.calculate_predicted_demand(day_of_week, hour)
        supply = self.get_current_supply()
        
        gaps = []
        for zone_id, data in demand.items():
            current_s = supply.get(zone_id, 0)
            
            # Gap is now based on Taxis, not People
            gap = data['taxis_required'] - current_s
            
            gaps.append({
                "zone_id": zone_id,
                "name": data['name'],
                "passengers": data['passengers'],
                "taxis_required": data['taxis_required'],
                "supply": current_s,
                "gap": int(gap),
                "status": "SHORTAGE" if gap > 2 else "STABLE" if gap > -2 else "SURPLUS"
            })
            
        return sorted(gaps, key=lambda x: x['gap'], reverse=True)

if __name__ == "__main__":
    # Test local run
    DATA_DIR = os.path.join(os.path.dirname(__file__), "../data")
    allocator = SupplyAllocator(
        os.path.join(DATA_DIR, "demand_patterns.json"),
        os.path.join(DATA_DIR, "simulated_supply.csv")
    )
    
    # Test for "Currently" (e.g., Monday 17:00)
    results = allocator.find_repositioning_targets("Monday", 17)
    print("--- ZONE ALLOCATION REPORT (Capacity-Aware) ---")
    for res in results:
        print(f"[{res['status']}] {res['name']} (Zone {res['zone_id']}): "
              f"Passengers={res['passengers']}, Taxis Required={res['taxis_required']}, "
              f"Live Supply={res['supply']}, Gap={res['gap']} Taxis")
