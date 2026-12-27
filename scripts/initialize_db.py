# init_db creates our tables
from app.db import init_db

init_db("hireflow.db")
print("Database ready")
