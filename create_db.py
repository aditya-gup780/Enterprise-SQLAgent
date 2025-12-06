import sqlite3

# 1. Connect to a new database file 
conn = sqlite3.connect("telecom_enterprise.db")
cursor = conn.cursor()


cursor.execute("""
CREATE TABLE subscriber_usage (
    customer_id INTEGER PRIMARY KEY,
    region VARCHAR(50),
    plan_type VARCHAR(20),
    data_consumed_gb DECIMAL(10,2),
    voice_minutes_used INT,
    bill_amount DECIMAL(10,2)
);
""")


cursor.execute("""
CREATE TABLE churn_analytics (
    customer_id INTEGER,
    risk_score INTEGER, -- Score from 0 (Safe) to 100 (Leaving soon)
    contract_end_date DATE,
    last_complaint_date DATE,
    FOREIGN KEY(customer_id) REFERENCES subscriber_usage(customer_id)
);
""")


# We add data that looks real: different regions, high/low usage, risks.
data_usage = [
    (101, 'North-East', 'Premium_Unlimited', 120.5, 500, 150.00),
    (102, 'South-West', 'Basic_Saver', 5.2, 100, 30.00),
    (103, 'East-Coast', 'Premium_Plus', 80.0, 300, 120.00),
    (104, 'North-West', 'Basic_Standard', 2.0, 50, 25.00),
    (105, 'West-Coast', 'Business_Pro', 500.0, 1000, 200.00),
    (106, 'North-East', 'Basic_Saver', 1.5, 20, 15.00),
    (107, 'South-West', 'Premium_Unlimited', 150.0, 600, 160.00)
]

churn_data = [
    (101, 10, '2025-12-31', None),           # Low risk
    (102, 85, '2024-06-01', '2024-01-15'),   # HIGH RISK (Score > 80)
    (103, 20, '2025-01-01', None),           # Low risk
    (104, 90, '2024-05-20', '2024-02-10'),   # HIGH RISK (Score > 80)
    (105, 5, '2026-01-01', None),            # Very safe
    (106, 95, '2024-04-01', '2024-03-01'),   # HIGH RISK
    (107, 12, '2025-11-15', None)            # Low risk
]

cursor.executemany("INSERT INTO subscriber_usage VALUES (?,?,?,?,?,?)", data_usage)
cursor.executemany("INSERT INTO churn_analytics VALUES (?,?,?,?)", churn_data)

conn.commit()
print(" success: telecom_enterprise.db has been created with Enterprise Data.")
conn.close()