
import psycopg
from getpass import getpass

password = getpass("Enter PostgreSQL password: ")

try:
    with psycopg.connect(
        host="localhost",
        port=5432,
        dbname="skillbridge_db",
        user="postgres",
        password=password
    ) as conn:
        print("Database connection successful!")

        with conn.cursor() as cursor:
            cursor.execute("SELECT current_database();")
            database = cursor.fetchone()[0]
            print("Connected to:", database)

except psycopg.Error as error:
    print("Database connection failed:")
    print(error)
