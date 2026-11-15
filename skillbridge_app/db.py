
import os
import psycopg

def get_connection():
    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname="skillbridge_db",
        user="postgres",
        password=os.environ["SKILLBRIDGE_DB_PASSWORD"]
    )
