#source venv/bin/activate ;siempre poner cada vez que inicie el VSCode en la terminal

import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# --- 1. DATABASE CONFIGURATION (SQLite) ---
conn = sqlite3.connect('ft_fulda_stats.db', check_same_thread=False)
c = conn.cursor()

# Create table if it does not exist
c.execute('''
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_date TEXT,
        opponent TEXT,
        minute INTEGER,
        player TEXT,
        event_type TEXT,
        pitch_zone TEXT
    )
''')
conn.commit()

def log_event(match_date, opponent, minute, player, event_type, pitch_zone):
    c.execute('INSERT INTO events (match_date, opponent, minute, player, event_type, pitch_zone) VALUES (?,?,?,?,?,?)',
              (match_date, opponent, minute, player, event_type, pitch_zone))
    conn.commit()

# --- 2. WEB INTERFACE (Streamlit) ---
st.set_page_config(page_title="FT Fulda II Analytics", layout="centered")
st.title("⚽ FT Fulda II - Match Tracker")

# Match details in the sidebar
st.sidebar.header("Match Details")
opponent = st.sidebar.text_input("Opponent", value="SG Maberzell II")
match_date = st.sidebar.date_input("Date", value=datetime.today())

# Squad roster (Replace with your actual FT Fulda II teammates)
squad = [
    "#33 Steffen Rüby", "#3 Philipp von Pazatka", "#4 Mohsin Walizadah", "#8 Raphael Rüby", 
    "#9 Cihad Berber", "#10 Murat", "#16 Emre Korkmaz", "#19 Pavlo Chernobryvets", 
    "#20 Oskar Müller", "#34 Fuat Altun", "#36 Ozan Sezen", "#11 Selmin Erovic", 
    "#12 Kyrylo Hunchenko", "#17 Daniel Wiebe", "#37 Mustafa Omar", "Team / Other"
]

# Tabs to separate live tracking from post-match analysis
tab1, tab2 = st.tabs(["⏱️ Live Tracking", "📊 Post-Match Analysis"])

# --- TAB 1: LIVE DATA ENTRY ---
with tab1:
    st.subheader("Log Critical Event")
    
    col1, col2 = st.columns(2)
    with col1:
        minute = st.number_input("Minute", min_value=1, max_value=120, value=15, step=1)
        player = st.selectbox("Player", squad)
    with col2:
        pitch_zone = st.radio("Pitch Zone", ["Defensive Third", "Midfield", "Final Third"])

    st.write("**Select Action:**")
    b1, b2 = st.columns(2)
    b3, b4 = st.columns(2)

    if b1.button("🎯 Shot", use_container_width=True):
        log_event(str(match_date), opponent, minute, player, "Shot", pitch_zone)
        st.success(f"Logged: Shot by {player} (Min {minute})")

    if b2.button("⚠️ Defensive Turnover", use_container_width=True):
        log_event(str(match_date), opponent, minute, player, "Defensive Turnover", pitch_zone)
        st.warning(f"Logged: Turnover by {player} (Min {minute})")

    if b3.button("🛡️ Ball Recovery", use_container_width=True):
        log_event(str(match_date), opponent, minute, player, "Ball Recovery", pitch_zone)
        st.info(f"Logged: Recovery by {player} (Min {minute})")

    if b4.button("🚩 Set Piece / Goal", use_container_width=True):
        log_event(str(match_date), opponent, minute, player, "Set Piece / Goal", pitch_zone)
        st.success(f"Logged: Key Action by {player} (Min {minute})")

    # Undo button in case of a misclick on the sideline
    st.divider()
    if st.button("↩️ Undo Last Event"):
        c.execute("DELETE FROM events WHERE id = (SELECT MAX(id) FROM events)")
        conn.commit()
        st.error("Last logged event deleted.")

# --- TAB 2: POST-MATCH ANALYSIS & CHARTS ---
with tab2:
    st.subheader(f"Match Summary vs. {opponent}")
    
    # Query data from SQLite into a Pandas DataFrame
    df = pd.read_sql_query("SELECT * FROM events WHERE opponent = ?", conn, params=(opponent,))
    
    if not df.empty:
        # Quick KPI metrics at the top
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Events", len(df))
        m2.metric("Shots", len(df[df['event_type'] == 'Shot']))
        m3.metric("Defensive Turnovers", len(df[df['event_type'] == 'Defensive Turnover']))

        # Chart 1: Events by Type
        st.write("### Event Distribution")
        st.bar_chart(df['event_type'].value_counts())

        # Chart 2: Involvement by Player
        st.write("### Actions by Player")
        st.bar_chart(df['player'].value_counts())

        # Full data table and CSV export button
        st.write("### Detailed Match Log")
        st.dataframe(df[['minute', 'player', 'event_type', 'pitch_zone']], use_container_width=True)
        
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download CSV for Excel/PowerBI", csv, f"stats_{opponent}.csv", "text/csv")
    else:
        st.info("No events logged for this match yet. Go to the 'Live Tracking' tab to start.")