import psycopg2

conn = psycopg2.connect("dbname=report_db user=admin password=root123 host=localhost port=5432")
cur = conn.cursor()
with open('dist/store_status.csv', 'r') as f:
    cur.copy_expert("COPY store_status FROM STDIN WITH CSV HEADER", f)
conn.commit()
cur.close()
conn.close()
