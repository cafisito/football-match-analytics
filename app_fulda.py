#source venv/bin/activate ;siempre poner cada vez que inicie el VSCode en la terminal
import streamlit as st
import pandas as pd
import sqlite3
import time
from datetime import datetime

# --- 1. DATABASE CONFIGURATION (SQLite) ---
conn = sqlite3.connect('ft_fulda_v2.db', check_same_thread=False)
c = conn.cursor()

c.execute('''
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_date TEXT,
        opponent TEXT,
        half TEXT,
        minute INTEGER,
        score_state TEXT,
        player TEXT,
        event_type TEXT,
        pitch_zone TEXT
    )
''')
conn.commit()

# --- 2. SESSION STATE (Live Timer & Score) ---
if 'half' not in st.session_state:
    st.session_state.half = "1st Half"
if 'start_time' not in st.session_state:
    st.session_state.start_time = None
if 'base_minute' not in st.session_state:
    st.session_state.base_minute = 0

def get_current_minute():
    if st.session_state.start_time is None:
        return st.session_state.base_minute + 1
    elapsed_seconds = time.time() - st.session_state.start_time
    elapsed_minutes = int(elapsed_seconds // 60) + 1
    return st.session_state.base_minute + elapsed_minutes

def get_current_score(opponent_name):
    df_score = pd.read_sql_query("SELECT event_type FROM events WHERE opponent = ?", conn, params=(opponent_name,))
    us = len(df_score[df_score['event_type'] == 'GOAL (Us)'])
    them = len(df_score[df_score['event_type'] == 'Opponent Goal'])
    return us, them

def log_event(match_date, opponent, half, minute, score_state, player, event_type, pitch_zone):
    c.execute('''INSERT INTO events 
                 (match_date, opponent, half, minute, score_state, player, event_type, pitch_zone) 
                 VALUES (?,?,?,?,?,?,?,?)''',
              (match_date, opponent, half, minute, score_state, player, event_type, pitch_zone))
    conn.commit()

# --- 3. WEB INTERFACE ---
st.set_page_config(page_title="FT Fulda II - Pro Tracker", layout="centered")
st.title("⚽ FT Fulda II - Match Tracker v2")

# Sidebar: Match Setup & Live Timer Controls
st.sidebar.header("Match Setup")
opponent = st.sidebar.text_input("Opponent", value="SG Maberzell II")
match_date = st.sidebar.date_input("Date", value=datetime.today())

st.sidebar.divider()
st.sidebar.header("⏱️ Live Match Clock")
col_t1, col_t2 = st.sidebar.columns(2)
if col_t1.button("▶️ 1st Half"):
    st.session_state.half = "1st Half"
    st.session_state.base_minute = 0
    st.session_state.start_time = time.time()
if col_t2.button("▶️ 2nd Half"):
    st.session_state.half = "2nd Half"
    st.session_state.base_minute = 45
    st.session_state.start_time = time.time()

if st.sidebar.button("⏹️ Stop / Reset Clock"):
    st.session_state.start_time = None

# Squad Roster (Edit with your actual teammates)
squad = [
    "#33 Steffen Rüby", "#3 Philipp von Pazatka", "#4 Mohsin Walizadah", "#8 Raphael Rüby", 
    "#9 Cihad Berber", "#10 Murat", "#16 Emre Korkmaz", "#19 Pavlo Chernobryvets", 
    "#20 Oskar Müller", "#34 Fuat Altun", "#36 Ozan Sezen", "#11 Selmin Erovic", 
    "#12 Kyrylo Hunchenko", "#17 Daniel Wiebe", "#37 Mustafa Omar", "Team / Other"
]

# Live Scoreboard Banner
goals_us, goals_them = get_current_score(opponent)
score_str = f"{goals_us} - {goals_them}"
st.markdown(f"### Scoreboard: FT Fulda II `{goals_us}` — `{goals_them}` {opponent}")

tab1, tab2 = st.tabs(["⏱️ Live Tracking", "📊 Post-Match Analytics"])

# --- TAB 1: 1-TAP LIVE TRACKING ---
with tab1:
    c1, c2, c3 = st.columns([1, 2, 2])
    with c1:
        auto_min = get_current_minute()
        minute = st.number_input("Min", min_value=1, max_value=130, value=auto_min, step=1)
    with c2:
        player = st.selectbox("Player", squad)
    with c3:
        pitch_zone = st.selectbox("Pitch Zone", ["Defensive Third", "Midfield", "Final Third"])

    st.write("**Tap Action (1-Click Log):**")
    
    # Row 1: Goals
    r1c1, r1c2 = st.columns(2)
    if r1c1.button("⚽ GOAL (Us)", use_container_width=True):
        new_score = f"{goals_us + 1}-{goals_them}"
        log_event(str(match_date), opponent, st.session_state.half, minute, new_score, player, "GOAL (Us)", pitch_zone)
        st.rerun()

    if r1c2.button("❌ Opponent Goal", use_container_width=True):
        new_score = f"{goals_us}-{goals_them + 1}"
        log_event(str(match_date), opponent, st.session_state.half, minute, new_score, "Opponent Player", "Opponent Goal", pitch_zone)
        st.rerun()

    # Row 2: Shots
    r2c1, r2c2 = st.columns(2)
    if r2c1.button("🎯 Shot on Target", use_container_width=True):
        log_event(str(match_date), opponent, st.session_state.half, minute, score_str, player, "Shot on Target", pitch_zone)
        st.success(f"Min {minute}': Shot on Target by {player}")

    if r2c2.button("💨 Shot Off Target", use_container_width=True):
        log_event(str(match_date), opponent, st.session_state.half, minute, score_str, player, "Shot Off Target", pitch_zone)
        st.info(f"Min {minute}': Shot Off Target by {player}")

    # Row 3: Possession & Defense
    r3c1, r3c2 = st.columns(2)
    if r3c1.button("🛡️ Ball Recovery", use_container_width=True):
        log_event(str(match_date), opponent, st.session_state.half, minute, score_str, player, "Ball Recovery", pitch_zone)
        st.success(f"Min {minute}': Ball Recovery by {player}")

    if r3c2.button("⚠️ Defensive Turnover", use_container_width=True):
        log_event(str(match_date), opponent, st.session_state.half, minute, score_str, player, "Defensive Turnover", pitch_zone)
        st.warning(f"Min {minute}': Defensive Turnover by {player}")

    # Row 4: GK & Set Pieces
    r4c1, r4c2 = st.columns(2)
    if r4c1.button("🧤 GK Save", use_container_width=True):
        log_event(str(match_date), opponent, st.session_state.half, minute, score_str, player, "GK Save", pitch_zone)
        st.info(f"Min {minute}': GK Save ({player})")

    if r4c2.button("🚩 Dangerous Set Piece", use_container_width=True):
        log_event(str(match_date), opponent, st.session_state.half, minute, score_str, player, "Dangerous Set Piece", pitch_zone)
        st.info(f"Min {minute}': Set Piece by {player}")

    # Undo Last Event
    st.divider()
    if st.button("↩️ Undo Last Event"):
        c.execute("DELETE FROM events WHERE id = (SELECT MAX(id) FROM events)")
        conn.commit()
        st.rerun()

# --- TAB 2: POST-MATCH ANALYTICS ---
with tab2:
    st.subheader(f"Match Report vs. {opponent} ({score_str})")
    
    df = pd.read_sql_query("SELECT * FROM events WHERE opponent = ?", conn, params=(opponent,))
    
    if not df.empty:
        # Calculate Shot Accuracy KPI
        goals = len(df[df['event_type'] == 'GOAL (Us)'])
        on_target = len(df[df['event_type'] == 'Shot on Target']) + goals
        off_target = len(df[df['event_type'] == 'Shot Off Target'])
        total_shots = on_target + off_target
        shot_acc = f"{(on_target / total_shots * 100):.0f}%" if total_shots > 0 else "0%"

        # KPI Row
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Shots", total_shots)
        k2.metric("Shot Accuracy", shot_acc)
        k3.metric("Def. Turnovers", len(df[df['event_type'] == 'Defensive Turnover']))
        k4.metric("GK Saves", len(df[df['event_type'] == 'GK Save']))

        # Charts
        st.write("### Events Breakdown")
        st.bar_chart(df['event_type'].value_counts())

        st.write("### Turnovers by Pitch Zone")
        turnovers_df = df[df['event_type'] == 'Defensive Turnover']
        if not turnovers_df.empty:
            st.bar_chart(turnovers_df['pitch_zone'].value_counts())
        else:
            st.caption("No defensive turnovers logged yet.")

        # Full Match Timeline Table
        st.write("### Chronological Match Log")
        st.dataframe(df[['half', 'minute', 'score_state', 'player', 'event_type', 'pitch_zone']], use_container_width=True)
        
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download Full Match CSV", csv, f"FT_Fulda_vs_{opponent}.csv", "text/csv")
    else:
        st.info("No events logged yet. Start the clock in the sidebar and tap events in 'Live Tracking'.")
