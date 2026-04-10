import os
from sqlalchemy import create_engine
from dotenv import load_dotenv

# 1. LOAD CREDENTIALS FROM .ENV
load_dotenv()

class DatabaseConnector:
    def __init__(self):
        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        host = os.getenv("DB_HOST")
        port = os.getenv("DB_PORT")
        db_name = os.getenv("DB_NAME")
        
        # PostgreSQL Connection String
        self.connection_string = f"postgresql://{user}:{password}@{host}:{port}/{db_name}"
        
        # 2. CREATE SQLALCHEMY ENGINE
        self.engine = create_engine(self.connection_string)

    def get_engine(self):
        return self.engine

if __name__ == "__main__":
    # Test connection
    try:
        db = DatabaseConnector()
        with db.get_engine().connect() as conn:
            print("--- DATABASE CONNECTION SUCCESSFUL ---")
            print(f"Connected to: {os.getenv('DB_NAME')}")
    except Exception as e:
        print(f"--- CONNECTION FAILED: {str(e)} ---")
