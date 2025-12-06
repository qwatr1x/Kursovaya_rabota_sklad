import psycopg2
from psycopg2 import sql

def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="warehouse_db",  
        user="postgres",          
        password="Alxndr_05"  
    )