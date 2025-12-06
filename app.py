import streamlit as st
from pathlib import Path
from langchain.agents import create_sql_agent
from langchain.sql_database import SQLDatabase
from langchain.agents.agent_types import AgentType
from langchain.callbacks import StreamlitCallbackHandler
from langchain.agents.agent_toolkits import SQLDatabaseToolkit
from sqlalchemy import create_engine
import sqlite3
from langchain_google_genai import ChatGoogleGenerativeAI # Changed to Google
import os
from dotenv import load_dotenv

# 1. ENTERPRISE BRANDING
st.set_page_config(page_title="Teradata Smart Analytics", page_icon="🏢", layout="wide")
st.title("🏢 Teradata Enterprise SQL Agent")
st.markdown("_Interactive Analytics for Telecom Data Warehouses using Agentic AI_")

load_dotenv() ## loading all the environment variable

# 2. DATABASE SELECTION LOGIC
LOCALDB = "USE_LOCALDB"
MYSQL = "USE_MYSQL"

radio_opt = ["Use Enterprise Data Warehouse (SQLite Simulation)", "Connect to MySQL Database"]
selected_opt = st.sidebar.radio(label="Choose Data Source", options=radio_opt)

if radio_opt.index(selected_opt) == 1:
    db_uri = MYSQL
    mysql_host = st.sidebar.text_input("Provide MySQL Host")
    mysql_user = st.sidebar.text_input("MYSQL User")
    mysql_password = st.sidebar.text_input("MYSQL password", type="password")
    mysql_db = st.sidebar.text_input("MySQL database")
else:
    db_uri = LOCALDB

# 3. API KEY HANDLING (GOOGLE GEMINI)
google_api_key = os.getenv("GOOGLE_API_KEY")
api_key = st.sidebar.text_input(label="Gemini API Key", type="password")

# Use sidebar key if provided, otherwise fallback to .env
if not api_key:
    api_key = google_api_key

if not db_uri:
    st.info("Please enter the database information and uri")

if not api_key:
    st.info("Please add the Google Gemini API key")
    st.stop()

## 4. LLM MODEL CONFIGURATION (SWITCHED TO GEMINI)
llm = ChatGoogleGenerativeAI(google_api_key=api_key, model="gemini-pro", temperature=0)

# 5. CONFIGURE DATABASE CONNECTION
@st.cache_resource(ttl="2h")
def configure_db(db_uri, mysql_host=None, mysql_user=None, mysql_password=None, mysql_db=None):
    if db_uri == LOCALDB:
        # CHANGED: Points to your new Enterprise Database created by create_db.py
        dbfilepath = (Path(__file__).parent / "telecom_enterprise.db").absolute()
        print(f"Connecting to: {dbfilepath}")
        
        # CHANGED: Removed 'mode=ro' to allow full access
        creator = lambda: sqlite3.connect(f"file:{dbfilepath}", uri=True)
        return SQLDatabase(create_engine("sqlite:///", creator=creator))
        
    elif db_uri == MYSQL:
        if not (mysql_host and mysql_user and mysql_password and mysql_db):
            st.error("Please provide all MySQL connection details.")
            st.stop()
        return SQLDatabase(create_engine(f"mysql+mysqlconnector://{mysql_user}:{mysql_password}@{mysql_host}/{mysql_db}"))

if db_uri == MYSQL:
    db = configure_db(db_uri, mysql_host, mysql_user, mysql_password, mysql_db)
else:
    db = configure_db(db_uri)

# TOOLKIT SETUP
toolkit = SQLDatabaseToolkit(db=db, llm=llm)

# 6. TERADATA BUSINESS LOGIC INJECTION (The RAG Fake)
TERADATA_PREFIX = """
You are an expert Teradata SQL Analyst designed to assist non-technical managers.
You are interacting with a simulated Teradata Warehouse containing two tables:
1. 'subscriber_usage' (Fact Table): Usage metrics like data_consumed_gb, bill_amount.
2. 'churn_analytics' (Analytics Table): Risk scores and contract dates.

IMPORTANT BUSINESS RULES:
1. 'High Value Customer' is defined as bill_amount > 100.
2. 'Critical Churn Risk' is defined as risk_score > 80.
3. Privacy Protocol: Never display 'customer_id' unless explicitly requested; use COUNT(*) for aggregations.
4. Revenue Calculation: If asked for 'Total Revenue', use SUM(bill_amount).
5. Join Logic: Always join tables on 'customer_id' when relating usage to risk.

Given an input question, create a syntactically correct SQL query to run, then look at the results of the query and return the answer.
"""

# AGENT CREATION
agent = create_sql_agent(
    llm=llm,
    toolkit=toolkit,
    verbose=True,
    agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    prefix=TERADATA_PREFIX  # <--- INJECTED BUSINESS LOGIC HERE
)

# CHAT INTERFACE
if "messages" not in st.session_state or st.sidebar.button("Clear message history"):
    st.session_state["messages"] = [{"role": "assistant", "content": "Hello! I am connected to the Teradata Enterprise Warehouse. Ask me about Churn Risk, Revenue, or Usage."}]

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

user_query = st.chat_input(placeholder="Ex: How many customers are at critical churn risk?")

if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    st.chat_message("user").write(user_query)

    with st.chat_message("assistant"):
        streamlit_callback = StreamlitCallbackHandler(st.container())
        try:
            response = agent.run(user_query, callbacks=[streamlit_callback])
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.write(response)
        except Exception as e:
            st.error(f"An error occurred: {e}")