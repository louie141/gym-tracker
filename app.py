import streamlit as st
import pandas as pd
import os
import time
from datetime import datetime

FILE_NAME = "progressive_overload_data.csv"
GOALS_FILE = "gym_goals_data.csv"
CUSTOM_EX_FILE = "custom_exercises.csv"

# Global Master Base Exercise Set
BASE_FALLBACK_LIST = ["Bench Press", "Squat", "Deadlift", "Overhead Press", "Bicep Curl", "Tricep Pushdown", "Lat Pulldown", "Leg Press"]

DEFAULT_SPLITS = {
    "Push Day": ["Bench Press", "Overhead Press", "Tricep Pushdown"],
    "Pull Day": ["Deadlift", "Bicep Curl", "Lat Pulldown"],
    "Leg Day": ["Squat", "Leg Press"],
    "All Lifts": []
}

st.set_page_config(page_title="Workout Tracker Engine Pro", page_icon="🌿", layout="centered")

# --- STRIPPED BACK SUPER CLEAR STYLING ---
st.markdown(
    """
    <style>
    html, body, [data-testid="stAppViewContainer"] {
        background-color: #ffffff !important;
    }
    h1, h2, h3, p, label, .stText, span, li {
        color: #1a1a1a !important;
        font-family: Arial, sans-serif !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --- INITIALISE DATABASES ---
if not os.path.exists(FILE_NAME):
    pd.DataFrame(columns=["Date", "Exercise", "Weight", "Reps"]).to_csv(FILE_NAME, index=False)

if not os.path.exists(GOALS_FILE):
    pd.DataFrame(columns=["Exercise", "TargetWeight"]).to_csv(GOALS_FILE, index=False)

if not os.path.exists(CUSTOM_EX_FILE):
    initial_rows = []
    for split, exercises in DEFAULT_SPLITS.items():
        if split != "All Lifts":
            for ex in exercises:
                initial_rows.append([ex, split])
    pd.DataFrame(initial_rows, columns=["Exercise", "Split"]).to_csv(CUSTOM_EX_FILE, index=False)

# --- CORE LOADER ENGINE FUNCTIONS ---
def get_exercise_list(selected_split):
    if not os.path.exists(CUSTOM_EX_FILE):
        return sorted(BASE_FALLBACK_LIST)
    df_ex = pd.read_csv(CUSTOM_EX_FILE)
    if df_ex.empty:
        return sorted(BASE_FALLBACK_LIST)
    if selected_split == "All Lifts":
        return sorted(list(set(df_ex["Exercise"].unique().tolist() + BASE_FALLBACK_LIST)))
    filtered_df = df_ex[df_ex["Split"] == selected_split]
    if filtered_df.empty:
        return []
    return sorted(filtered_df["Exercise"].unique().tolist())

def get_overload_target(exercise_name):
    df = pd.read_csv(FILE_NAME)
    df_ex = df[df["Exercise"].str.lower() == exercise_name.lower()]
    
    if df_ex.empty:
        return "No History Found", "Log your first set below to calculate progressive overload!", 0.0, 0.0
    
    last_session = df_ex.iloc[-1]
    last_weight = float(last_session["Weight"])
    last_reps = int(last_session["Reps"])
    
    estimated_1rm = last_weight * (1 + (last_reps / 30.0)) if last_reps > 1 else last_weight
    
    if last_reps >= 10:
        target_weight = last_weight + 2.5
        target_reps = 6
        target_msg = f"📈 **STEP UP:** Increase your weight to **{target_weight}kg** and target **{target_reps} reps** next time."
    else:
        target_weight = last_weight
        target_reps = last_reps + 1
        target_msg = f"⚡ **PUSH REPS:** Keep the weight at **{target_weight}kg** but try to hit **{target_reps} reps**."
        
    history_msg = f"{last_weight}kg x {last_reps} reps"
    return history_msg, target_msg, last_weight, estimated_1rm

def get_streak():
    if not os.path.exists(FILE_NAME): return 0
    df = pd.read_csv(FILE_NAME)
    if df.empty: return 0
    return pd.to_datetime(df["Date"], format="%d/%m/%Y").dt.date.nunique()

# --- APPLICATION LAYOUT ---
st.title("🌿 Workout Tracker Engine Pro")
st.caption("Log sets, calculate warmups, and manage your progressive overload routines.")

tab1, tab2, tab3 = st.tabs(["🏋️ Dashboard & Tracking", "📊 Workout History", "⚙️ Customise App"])

with tab1:
    st.subheader("1. Choose Your Exercise")
    chosen_split = st.radio("Filter Split:", ["All Lifts", "Push Day", "Pull Day", "Leg Day"], horizontal=True)
    active_exercises = get_exercise_list(chosen_split)
    
    if not active_exercises:
        st.warning("No exercises added here yet. Use the 'Customise App' tab at the top to add some!")
    else:
        exercise = st.selectbox("Select Lift:", active_exercises)
        history_lbl, target_lbl, current_best, est_1rm = get_overload_target(exercise)
        
        st.write("---")
        st.markdown(f"### **🎯 Overload Target Guidance:**\n{target_lbl}")
        st.write("---")
        
        # FIXED: HIGH-CONTRAST BULLET LIST INSTEAD OF COMPONENT METRICS TO PREVENT ARROW OVERLAPPING
        st.markdown("### **📊 Current Lift Insights:**")
        st.markdown(f"• **Previous Best Effort:** {history_lbl}")
        if est_1rm > 0:
            st.markdown(f"• **Estimated 1-Rep Max 🧮:** {est_1rm:.1f} kg")
        else:
            st.markdown(f"• **Estimated 1-Rep Max 🧮:** Baseline Pending")
        st.write("---")
            
        if current_best > 0:
            with st.expander("View Warm-up Set Calculator Guide 🌡️"):
                st.write(f"Run through these warm-ups before hitting your heavy sets:")
                st.write(f"• Set 1: {round(current_best * 0.5 / 2.5) * 2.5} kg x 10 reps")
                st.write(f"• Set 2: {round(current_best * 0.7 / 2.5) * 2.5} kg x 5 reps")
                st.write(f"• Set 3: {round(current_best * 0.9 / 2.5) * 2.5} kg x 2 reps")

        st.subheader("2. Log Your Set Data")
        col_w, col_r = st.columns(2)
        with col_w:
            weight = st.number_input("Weight Lifted (kg):", min_value=0.0, step=2.5)
        with col_r:
            reps = st.number_input("Reps Finished:", min_value=0, step=1)
            
        col_log, col_del = st.columns(2)
        with col_log:
            if st.button("Log Set Data", type="primary", use_container_width=True):
                today = datetime.today().strftime("%d/%m/%Y")
                new_row = pd.DataFrame([[today, exercise, weight, reps]], columns=["Date", "Exercise", "Weight", "Reps"])
                new_row.to_csv(FILE_NAME, mode='a', header=False, index=False)
                st.success(f"Logged: {exercise} - {weight}kg x {reps} reps!")
                st.rerun()
                
        with col_del:
            if st.button("🗑️ Delete Last Entry", use_container_width=True):
                df_del = pd.read_csv(FILE_NAME)
                if not df_del.empty:
                    removed_row = df_del.iloc[-1]
                    df_del.drop(df_del.index[-1]).to_csv(FILE_NAME, index=False)
                    st.warning(f"Deleted entry: {removed_row['Exercise']}")
                    st.rerun()
                else:
                    st.error("No entries found to delete.")

        st.write("---")
        st.subheader("3. Rest Timer ⏱️")
        timer_seconds = st.selectbox("Select Rest Duration:", [60, 90, 120, 180], index=1, format_func=lambda x: f"{x//60}m {x%60}s")
        if st.button("Start Timer"):
            timer_box = st.empty()
            for remaining in range(timer_seconds, -1, -1):
                mins, secs = divmod(remaining, 60)
                timer_box.markdown(f"#### ⏳ Time Remaining: **{mins:02d}:{secs:02d}**")
                time.sleep(1)
            st.balloons()
            st.success("Rest over! Get to work. 🏋️")

with tab2:
    st.subheader("Full Workout History Log")
    if os.path.exists(FILE_NAME):
        df_logs = pd.read_csv(FILE_NAME)
        if not df_logs.empty:
            st.dataframe(df_logs.iloc[::-1], use_container_width=True)
        else:
            st.text("No history recorded yet. Log some sets on Tab 1!")
            
    st.write("---")
    st.subheader("Consistency Dashboard")
    st.markdown(f"📈 Total Unique Active Workout Days: **{get_streak()} Days**")
    
    st.write("---")
    st.subheader("Goal Milestones Status")
    df_goals = pd.read_csv(GOALS_FILE)
    if not df_goals.empty:
        for idx, row in df_goals.iterrows():
            g_ex = row["Exercise"]
            g_target = float(row["TargetWeight"])
            _, _, b_weight, _ = get_overload_target(g_ex)
            
            rem = g_target - b_weight
            if rem <= 0:
                st.success(f"🏆 Goal Smashed: You hit your goal of {g_target}kg for {g_ex}!")
            else:
                st.info(f"🎯 {g_ex}: You have {rem:.1f}kg left to go to hit your {g_target}kg goal.")
    else:
        st.text("No custom lift goals set yet. Go to the 'Customise App' tab to create one!")

with tab3:
    st.subheader("🛠️ Step A: Add Custom Exercises")
    new_ex_name = st.text_input("Enter New Exercise Name:")
    assign_split = st.selectbox("Assign to Split Group:", ["Push Day", "Pull Day", "Leg Day"])
    
    if st.button("Add Custom Exercise"):
        cleaned_name = new_ex_name.strip().title()
        if cleaned_name:
            df_custom = pd.read_csv(CUSTOM_EX_FILE)
            existing_list = [e.lower() for e in get_exercise_list("All Lifts")]
            if cleaned_name.lower() in existing_list:
                st.error("This exercise already exists!")
            else:
                added_row = pd.DataFrame([[cleaned_name, assign_split]], columns=["Exercise", "Split"])
                pd.concat([df_custom, added_row]).to_csv(CUSTOM_EX_FILE, index=False)
                st.success(f"Successfully added '{cleaned_name}' to {assign_split}!")
                st.rerun()
        else:
            st.error("Please enter a valid exercise name.")
            
    st.write("---")
    
    st.subheader("🏆 Step B: Configure New Lifting Target Goals")
    st.markdown("Select an exercise from your master list below and type in your weight goal to track it.")
    goal_ex = st.selectbox("Select Exercise for Goal:", get_exercise_list("All Lifts"), key="goal_setup_select")
    goal_target = st.number_input("Target Weight Goal (kg):", min_value=0.0, step=2.5)
    
    if st.button("Save New Target Goal"):
        df_g = pd.read_csv(GOALS_FILE)
        df_g = df_g[df_g["Exercise"].str.lower() != goal_ex.lower()] 

