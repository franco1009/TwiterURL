from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3
import requests
import os
import re

app = FastAPI()

# -------- CONFIG --------
HF_API_TOKEN = os.getenv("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")

if not HF_API_TOKEN:
    raise ValueError("HF_API_TOKEN is not set")

MODEL_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"

headers = {
    "Authorization": f"Bearer {HF_API_TOKEN}"
}

# -------- INPUT MODEL --------
class Question(BaseModel):
    question: str

# -------- CALL LLM --------
def call_llm(prompt):
    response = requests.post(
        MODEL_URL,
        headers=headers,
        json={"inputs": prompt},
        timeout=60
    )

    result = response.json()

    # Debug log
    print("LLM RAW RESPONSE:", result)

    if isinstance(result, list):
        return result[0]["generated_text"]
    else:
        return str(result)

# -------- GENERATE SQL --------
def generate_sql(question):
    prompt = f"""
You are a SQL expert.

Table: SALES(order_id, customer, country, amount, date)

Generate ONLY a valid SQLite SELECT query.

Rules:
- ONLY return SQL
- NO JSON
- NO markdown
- NO explanation
- Must start with SELECT

Question:
{question}
"""

    output = call_llm(prompt)

    print("RAW LLM OUTPUT:", output)

    # Remove markdown blocks
    cleaned = re.sub(r"```.*?```", "", output, flags=re.DOTALL)

    # Extract SELECT query
    match = re.search(r"(SELECT .*?;)", cleaned, re.IGNORECASE | re.DOTALL)

    if match:
        sql = match.group(1)
    else:
        match = re.search(r"(SELECT .*$)", cleaned, re.IGNORECASE | re.DOTALL)
        if match:
            sql = match.group(1)
        else:
            raise ValueError("No valid SQL found from LLM output")

    return sql.strip()

# -------- RUN QUERY --------
def run_query(sql):
    conn = sqlite3.connect("./sap_dummy.db")
    cursor = conn.cursor()

    cursor.execute(sql)
    rows = cursor.fetchall()

    conn.close()
    return rows

# -------- SUMMARIZE --------
def summarize(question, data):
    prompt = f"""
You are a business analyst.

Question: {question}
Data: {data}

Provide a short, clear business answer.
"""

    return call_llm(prompt)

# -------- SAFETY --------
def is_safe(sql):
    forbidden = ["DELETE", "UPDATE", "DROP", "INSERT", "ALTER"]
    return not any(word in sql.upper() for word in forbidden)

# -------- ROOT --------
@app.get("/")
def root():
    return {"message": "AI Agent API running"}

# -------- HEALTH --------
@app.get("/health")
def health():
    return {"status": "ok"}

# -------- MAIN ENDPOINT --------
@app.post("/ask")
def ask(q: Question):
    try:
        sql = generate_sql(q.question)
        print("FINAL SQL:", sql)

        if not is_safe(sql):
            return {"error": "Unsafe query detected"}

        result = run_query(sql)
        answer = summarize(q.question, result)

        return {
            "question": q.question,
            "sql": sql,
            "result": result,
            "answer": answer
        }

    except Exception as e:
        print("ERROR:", str(e))
        return {"error": str(e)}
