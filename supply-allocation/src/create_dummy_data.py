import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime

# 1. LOAD ZONE MODEL
MODEL_PATH = os.path.join(os.path.dirname(__file__), "../models/zone_model.pkl")
kmeans = joblib.load(MODEL_PATH)

now = datetime.utcnow()

# 2. GENERATE RANDOM DRIVER LOCATIONS (NYC Bounds)
np.random.seed(42)
num_drivers = 600

# NYC Bounds (~40.7, -74.0)
lats = np.random.uniform(40.5, 40.9, num_drivers)
lons = np.random.uniform(-74.2, -73.7, num_drivers)

# 3. MATCH URBAN BLACK SCHEMA
drivers_df = pd.DataFrame({
    'id': [f"GUID_{i:04d}" for i in range(num_drivers)],
    'driverId': [f"DRV_{i:04d}" for i in range(num_drivers)],
    'lat': lats,
    'lng': lons,
    'bearing': np.random.uniform(0, 360, num_drivers),
    'speedKmh': np.random.choice([0, 15, 30], num_drivers, p=[0.5, 0.3, 0.2]), # Mostly idle for testing
    'updatedAt': [now.isoformat() for _ in range(num_drivers)]
})

# 4. MAP TO ZONES
drivers_df['zone_id'] = kmeans.predict(drivers_df[['lat', 'lng']])

# 5. CREATE "REPOSITION" NEED: Make Manhattan (Zone 1) slightly empty
manhattan_mask = drivers_df['zone_id'] == 1
manhattan_indices = drivers_df[manhattan_mask].index
drop_indices = manhattan_indices[::2] # Remove 50% from high demand zone
drivers_df = drivers_df.drop(drop_indices)

# 6. SAVE TO CSV
DATA_DIR = os.path.join(os.path.dirname(__file__), "../data")
os.makedirs(DATA_DIR, exist_ok=True)
drivers_df.to_csv(os.path.join(DATA_DIR, "simulated_supply.csv"), index=False)

print(f"Generated {len(drivers_df)} smart drivers. Final count ready in data/simulated_supply.csv")
