import pandas as pd
import requests
import time

# 🔹 Change IP if needed (your VM IP)
URL = "http://192.168.56.101:8080/metadata"

# Load CSV
df = pd.read_csv(r"C:\Users\Dell\Desktop\Projects\Capstone\SDN simulation testing\archive (1)\ucsdpeds\ucsd_people_risk.csv")

print("🚀 AUTO AI ROUTING STARTED\n")

last_decision = None

for i, row in df.iterrows():

    risk_score = row["risk_score"]

    # 🎯 AI DECISION LOGIC
    if risk_score >= 0.6:
        decision = "alert"    # ⚡ FAST PATH
    else:
        decision = "normal"   # 🌱 GREEN PATH

    # 🔥 SEND ONLY IF DECISION CHANGES
    if decision != last_decision:
        data = {
             "object": decision,
             "risk_score": risk_score
                }

        try:
            res = requests.post(URL, json=data)
            print(f"Frame {i} | Risk: {risk_score} → {decision} | Sent ✅")
        except Exception as e:
            print("Error:", e)

        last_decision = decision

    else:
        print(f"Frame {i} | Risk: {risk_score} → {decision} (no change)")

    # 🐢 SLOW DOWN (IMPORTANT)
    time.sleep(3)   # you can try 2–5 depending on stability1