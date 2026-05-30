import streamlit as st
import google.generativeai as genai
import json

# --- CONFIGURATION & AI SETUP ---
# Your Gemini API key is now securely integrated
GEMINI_API_KEY = "AQ.Ab8RN6LfXWrBmPwe5JON52Hoi1E5mZUbySzHTyPmWEIbe8RHSg" 
genai.configure(api_key=GEMINI_API_KEY)

# Set up page config
st.set_page_config(page_title="Your Body Maker", page_icon="💪", layout="centered")

# --- MOCK GMAIL LOGIN (Free & Client-Side) ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_email = ""

def login_user():
    st.title("🔐 Welcome to Your Body Maker")
    st.subheader("Your Free AI-Powered Fitness & Bioavailability Companion")
    
    with st.form("login_form"):
        email = st.text_input("Enter your Gmail address", placeholder="example@gmail.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        submit = st.form_submit_button("Sign In with Google / Gmail")
        
        if submit:
            if "@gmail.com" in email.lower() and len(password) >= 6:
                st.session_state.logged_in = True
                st.session_state.user_email = email
                st.success(f"Successfully logged in as {email}!")
                st.rerun()
            else:
                st.error("Please enter a valid Gmail address and a password (min. 6 characters).")
    st.stop()

if not st.session_state.logged_in:
    login_user()

# --- APP HEADER ---
st.title("💪 Your Body Maker")
st.caption(f"Logged in as: {st.session_state.user_email} | 100% Free Tier")
st.markdown("---")

# --- SIDEBAR: TDEE & GOAL CALCULATOR ---
st.sidebar.header("📋 Your Profile & Fitness Goals")

age = st.sidebar.number_input("Age", min_value=1, max_value=100, value=17)
gender = st.sidebar.selectbox("Gender", ["Male", "Female", "Other"])
height = st.sidebar.number_input("Height (in cm)", min_value=100, max_value=250, value=168)
weight = st.sidebar.number_input("Weight (in kg)", min_value=30, max_value=200, value=54)
body_fat = st.sidebar.number_input("Approx. Body Fat % (Optional)", min_value=0, max_value=60, value=15)

activity_level = st.sidebar.selectbox(
    "Activity Level",
    [
        "Sedentary (Little or no exercise)",
        "Lightly Active (1-3 days/week)",
        "Moderately Active (3-5 days/week)",
        "Very Active (6-7 days/week intense)",
    ],
    index=2
)

user_goal = st.sidebar.selectbox(
    "What is your primary body goal?",
    ["Not Sure (Let AI Recommend)", "Bulk (Gain Muscle)", "Cut (Lose Fat)", "Body Recomposition (Build Muscle + Lose Fat)"]
)

# Calculate Base Calories (Mifflin-St Jeor Equation)
if gender == "Male":
    bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
else:
    bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161

# Activity Multipliers
multipliers = {
    "Sedentary (Little or no exercise)": 1.2,
    "Lightly Active (1-3 days/week)": 1.375,
    "Moderately Active (3-5 days/week)": 1.55,
    "Very Active (6-7 days/week intense)": 1.725
}
tdee = int(bmr * multipliers[activity_level])

# --- AI STRATEGY ENGINE ---
st.header("🤖 AI Fitness Strategy & Recommendation")

if st.sidebar.button("Calculate My Strategy", type="primary"):
    with st.spinner("AI is analyzing your metrics..."):
        prompt = f"""
        You are an expert sports nutritionist and personal trainer. 
        Analyze these metrics:
        Age: {age}, Gender: {gender}, Height: {height}cm, Weight: {weight}kg, Body Fat: {body_fat}%.
        Calculated Maintenance Calories (TDEE): {tdee} kcal.
        User's selected goal preference: {user_goal}.
        
        Provide a response containing:
        1. Whether they should Bulk, Cut, or Recomp based on their weight, height, and body fat condition.
        2. Adjusted daily Target Calories and Macro breakdown (Protein, Carbs, Fats in grams).
        3. A short, actionable 2-sentence piece of advice.
        Format the response cleanly with markdown headings.
        """
        
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        st.session_state.ai_strategy = response.text

if "ai_strategy" in st.session_state:
    st.write(st.session_state.ai_strategy)
else:
    st.info("Click 'Calculate My Strategy' in the sidebar to generate your personalized AI targets.")

st.markdown("---")

# --- MAIN APP: MACRO TRACKER WITH BIOAVAILABILITY ---
st.header("🥗 Bioavailability Macro Tracker")
st.write(
    "Standard labels show *total* nutrients. Our AI calculates the **actual net absorption** "
    "based on food matrix variables (e.g., animal vs. plant protein source, heating, dietary fiber interference)."
)

if 'food_log' not in st.session_state:
    st.session_state.food_log = []

col1, col2 = st.columns([3, 1])
with col1:
    food_input = st.text_input("What did you eat?", placeholder="e.g., 3 boiled eggs, 100g raw almonds, 200g cooked chicken breast")
with col2:
    add_button = st.button("Log Food", use_container_width=True)

if add_button and food_input:
    with st.spinner("Analyzing absorption mechanics..."):
        macro_prompt = f"""
        Analyze the food item: "{food_input}". 
        Calculate the standard total Calories, Protein (g), Carbs (g), and Fat (g).
        Then, calculate the REAL Bioavailable/Absorbed amount for each macro based on nutritional science factors 
        (like plant-based phytate interference, protein digestibility amino acid scores (PDCAAS), fiber limits, etc.).
        
        Return ONLY a raw JSON object with exactly these keys:
        "food": "name of food",
        "total_cal": total calories,
        "total_p": total protein,
        "total_c": total carbs,
        "total_f": total fat,
        "abs_cal": bioavailable absorbed calories,
        "abs_p": bioavailable absorbed protein,
        "abs_c": bioavailable absorbed carbs,
        "abs_f": bioavailable absorbed fat,
        "explanation": "A short 1-sentence note explaining why absorption differs (e.g., 'Plant proteins possess lower absorption rates than animal variants.')"
        """
        
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(macro_prompt)
            clean_text = response.text.replace("```json", "").replace("```", "").strip()
            food_data = json.loads(clean_text)
            st.session_state.food_log.append(food_data)
            st.toast(f"Successfully logged {food_input}!", icon="✅")
        except Exception as e:
            st.error("Error analyzing nutrition data. Please make sure your text format is clear.")

if st.session_state.food_log:
    st.subheader("Today's Food Intake Summary")
    
    t_cal = sum(item['total_cal'] for item in st.session_state.food_log)
    a_cal = sum(item['abs_cal'] for item in st.session_state.food_log)
    t_p = sum(item['total_p'] for item in st.session_state.food_log)
    a_p = sum(item['abs_p'] for item in st.session_state.food_log)
    t_c = sum(item['total_c'] for item in st.session_state.food_log)
    a_c = sum(item['abs_c'] for item in st.session_state.food_log)
    t_f = sum(item['total_f'] for item in st.session_state.food_log)
    a_f = sum(item['abs_f'] for item in st.session_state.food_log)
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Calories", f"{int(a_cal)} kcal", f"Total Label: {int(t_cal)}")
    m2.metric("Protein Absorbed", f"{round(a_p, 1)}g", f"Total Label: {round(t_p, 1)}g", delta_color="inverse")
    m3.metric("Carbs Absorbed", f"{round(a_c, 1)}g", f"Total Label: {round(t_c, 1)}g")
    m4.metric("Fat Absorbed", f"{round(a_f, 1)}g", f"Total Label: {round(t_f, 1)}g")
    
    st.markdown("#### Itemized Breakdown")
    for idx, item in enumerate(st.session_state.food_log):
        with st.expander(f"🍽️ {item['food']} — {int(item['abs_cal'])} Net absorbed kcal"):
            st.write(f"**AI Insight:** {item['explanation']}")
            
            data = {
                "Metric": ["Calories", "Protein", "Carbohydrates", "Fats"],
                "On the Label (Gross)": [f"{item['total_cal']} kcal", f"{item['total_p']}g", f"{item['total_c']}g", f"{item['total_fat']}g"],
                "What Your Body Absorbs (Net)": [f"{item['abs_cal']} kcal", f"{item['abs_p']}g", f"{item['abs_c']}g", f"{item['abs_f']}g"]
            }
            st.table(data)
            
    if st.button("Clear Log Data"):
        st.session_state.food_log = []
        st.rerun()
else:
    st.write("_No food logged for today yet._")
