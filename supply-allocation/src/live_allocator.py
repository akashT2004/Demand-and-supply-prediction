import pandas as pd
import joblib
import os
from src.allocator import SupplyAllocator
from src.db_connector import DatabaseConnector
from datetime import datetime, timedelta

class LiveSupplyAllocator(SupplyAllocator):
    def __init__(self, demand_json_path, model_path):
        # 1. Initialize DB Connector
        self.db = DatabaseConnector()
        self.kmeans = joblib.load(model_path)
        
        # 2. Inherit base demand prediction logic
        super().__init__(demand_json_path, os.path.join(os.path.dirname(__file__), "../data/simulated_supply.csv"))

    def get_current_supply(self):
        """FETCH REAL-TIME DRIVERS FROM POSTGRES"""
        # 1. Establish Query
        # Only count drivers updated in the last 15 mins
        cutoff_time = (datetime.utcnow() - timedelta(minutes=15)).isoformat()
        
        query = f"SELECT * FROM driver_locations WHERE updatedAt >= '{cutoff_time}' AND speedKmh = 0"
        
        # 2. Read into DataFrame using SQLAlchemy
        try:
            live_drivers = pd.read_sql(query, self.db.get_engine())
            
            if live_drivers.empty:
                return {}

            # 3. Use Zone Model to cluster them in real-time
            live_drivers['zone_id'] = self.kmeans.predict(live_drivers[['lat', 'lng']])
            
            # 4. Group by Zone
            supply_counts = live_drivers.groupby('zone_id').size().to_dict()
            return supply_counts
            
        except Exception as e:
            print(f"--- DB FAILED: {str(e)} --- Falling back to Dummy CSV")
            return super().get_current_supply()
