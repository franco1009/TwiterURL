from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3
import requests
import os

app = FastAPI()

# -------- CONFIG --------
HF_API_TOKEN = os.getenv("HF_API_TOKEN")  # set in Render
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
        json={"inputs": prompt}
    )

    result = response.json()

    if isinstance(result, list):
        return result[0]["generated_text"]
    else:
        return str(result)

# -------- GENERATE SQL --------
def generate_sql(question):
    prompt = f"""
You are a SQL expert.

Table: SALES(order_id, customer, country, amount, date)

Generate ONLY a SQL query (no explanation):

{question}

Rules:
- Only SELECT queries
- Use SQLite syntax
"""

    output = call_llm(prompt)

    # Clean output
    sql = output.replace("```sql", "").replace("```", "").strip()

    # Try to extract SELECT
    if "SELECT" in sql.upper():
        sql = sql[sql.upper().find("SELECT"):]
    
    return sql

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
Question: {question}
Data: {data}

Give a short business answer.
"""

    return call_llm(prompt)

# -------- SAFETY --------
def is_safe(sql):
    forbidden = ["DELETE", "UPDATE", "DROP", "INSERT"]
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
        print("Generated SQL:", sql)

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
        return {"error": str(e)}