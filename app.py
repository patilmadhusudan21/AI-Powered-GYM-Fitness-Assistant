from flask import Flask, render_template, request, redirect, session, Response, jsonify
import sqlite3
import cv2
import numpy as np
import plotly.graph_objs as go
import plotly.io as pio
conversation_memory = {}

app = Flask(__name__)
app.secret_key = "super_secret_key"

# ================= DATABASE =================
def init_db():
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS weight_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        weight REAL
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS goals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        target_weight REAL,
        target_reps INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS height_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        height REAL
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        age INTEGER,
        weight REAL,
        height REAL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workouts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        reps INTEGER
    )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS workout_log(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        date TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()
def update_user_table():
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    try:
        cursor.execute("ALTER TABLE users ADD COLUMN age INTEGER")
    except:
        pass

    try:
        cursor.execute("ALTER TABLE users ADD COLUMN weight REAL")
    except:
        pass

    try:
        cursor.execute("ALTER TABLE users ADD COLUMN height REAL")
    except:
        pass
    
    conn.commit()
    conn.close()

update_user_table()
# ================= AI INSIGHTS =================
def engagement_score(username):
    from datetime import datetime, timedelta

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    cursor.execute("SELECT date FROM workout_log WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    today = datetime.today()
    last_7_days = today - timedelta(days=7)

    recent_sessions = 0
    for row in data:
        d = datetime.strptime(row[0], "%Y-%m-%d")
        if d >= last_7_days:
            recent_sessions += 1

    score = (recent_sessions / 7) * 100
    return round(score, 1)

def discipline_level(streak):
    if streak < 3:
        return "Beginner Discipline"
    elif streak < 7:
        return "Consistent Performer"
    elif streak < 15:
        return "Highly Disciplined"
    else:
        return "Elite Discipline"
    
def performance_analysis(username):
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    cursor.execute("SELECT reps FROM workouts WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    reps = [r[0] for r in data]

    if len(reps) < 3:
        return "Keep training consistently."

    if reps[-1] < reps[-2]:
        return "Performance slightly decreased. Consider recovery or sleep improvement."

    if reps[-1] > reps[-2]:
        return "Performance improving. Increase intensity gradually."

    return "Maintain current training load."

def weekly_summary(username):
    intelligence = fitness_intelligence(username)
    streak = calculate_streak(username)
    engagement = engagement_score(username)

    return f"""
    Weekly AI Report:

    Average Reps: {intelligence['avg_reps']}
    Performance Score: {intelligence['performance_score']}
    Workout Streak: {streak} days
    Engagement Level: {engagement}%

    Stay consistent and focus on gradual overload.
    """
def auto_progression(username):
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    cursor.execute("SELECT reps FROM workouts WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    reps = [r[0] for r in data]
    avg = sum(reps)/len(reps) if reps else 10

    new_target = avg * 1.05
    return round(new_target,1)


#================== AI FITNESS INTELLIGENCE =================
def fitness_intelligence(username):
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    # Workout data
    cursor.execute("SELECT reps FROM workouts WHERE username=?", (username,))
    reps_data = cursor.fetchall()
    reps_list = [r[0] for r in reps_data]
    from datetime import date
    today = str(date.today())
    cursor.execute("INSERT INTO workout_log(username,date) VALUES(?,?)",
               (username,today))

    # Profile data
    cursor.execute("SELECT weight, height FROM users WHERE username=?", (username,))
    profile = cursor.fetchone()

    conn.close()

    avg_reps = sum(reps_list)/len(reps_list) if reps_list else 0
    best_reps = max(reps_list) if reps_list else 0

    weight = profile[0] if profile else 0
    height = profile[1] if profile else 0

    # Performance score
    performance_score = (avg_reps * 2) + (best_reps * 1.5)

    # Health score
    if weight and height:
        bmi = weight / ((height/100)**2)
        health_score = 100 - abs(bmi - 22)*2
    else:
        bmi = 0
        health_score = 0

    return {
        "avg_reps": round(avg_reps,1),
        "best_reps": best_reps,
        "bmi": round(bmi,1),
        "performance_score": round(performance_score,1),
        "health_score": round(health_score,1)
    }

# ================= AI ENGINE =================
import random
import re

def ai_response(message, username):
    global conversation_memory

    message_lower = message.lower()

    # Initialize memory for user
    if username not in conversation_memory:
        conversation_memory[username] = {
            "goal": None,
            "timeline": None
        }

    memory = conversation_memory[username]

    # Fetch workout stats
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    cursor.execute("SELECT reps FROM workouts WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    reps_list = [row[0] for row in data]
    avg = sum(reps_list)/len(reps_list) if reps_list else 0
    best = max(reps_list) if reps_list else 0

    # ----------------------------
    # Extract timeline (e.g., 3 months)
    # ----------------------------
    timeline_match = re.search(r"(\d+)\s*(month|months)", message_lower)
    if timeline_match:
        memory["timeline"] = timeline_match.group(1) + " months"

    # ----------------------------
    # Detect goal
    # ----------------------------
    if any(w in message_lower for w in ["fat", "lose weight"]):
        memory["goal"] = "fat loss"

    if any(w in message_lower for w in ["muscle", "bulk", "gain"]):
        memory["goal"] = "muscle gain"

    if any(w in message_lower for w in ["fit", "fitness"]):
        memory["goal"] = "general fitness"

    # ----------------------------
    # Greeting
    # ----------------------------
    if any(w in message_lower for w in ["hi", "hello", "hey"]):
        return random.choice([
            "Hey there 👋 I'm your AI fitness coach.\nWhat’s your goal right now?",
            "Hello! Tell me what you're aiming for — fat loss, muscle gain, or overall fitness?"
        ])

    # ----------------------------
    # If timeline + goal known
    # ----------------------------
    if memory["timeline"] and memory["goal"]:
        return (
            f"Alright. You want {memory['goal']} in {memory['timeline']}.\n\n"
            "Here’s a realistic structured approach:\n"
            "• Train 4–5 days per week\n"
            "• Progressive overload weekly\n"
            "• Track protein intake\n"
            "• Sleep 7–8 hours daily\n\n"
            f"Your current average reps: {avg:.1f}\n"
            f"Your best session: {best}\n\n"
            "If we stay consistent, visible results are absolutely achievable."
        )

    # ----------------------------
    # Improvement logic
    # ----------------------------
    if any(w in message_lower for w in ["improve", "progress", "increase"]):
        if reps_list:
            return (
                f"Your average is currently {avg:.1f} reps.\n\n"
                "To improve:\n"
                "• Increase reps by 5% weekly\n"
                "• Add resistance once you exceed 20 reps\n"
                "• Focus on clean form\n\n"
                "Small improvements compound massively."
            )
        else:
            return "Let’s first build consistency. Once baseline is built, we optimize."

    # ----------------------------
    # Diet advice
    # ----------------------------
    if any(w in message_lower for w in ["diet", "nutrition", "food"]):
        return random.choice([
            "Nutrition drives results.\n\n• 1.6–2.2g protein/kg\n• Whole foods\n• Hydration 3L+\n• Avoid liquid calories.",
            "Focus on protein, fiber, hydration, and calorie control.\nTraining + nutrition = transformation."
        ])

    # ----------------------------
    # Motivation
    # ----------------------------
    if any(w in message_lower for w in ["motivation", "lazy", "discipline"]):
        return (
            "Motivation fades. Systems stay.\n\n"
            "Build habits:\n"
            "• Fixed workout time\n"
            "• Track progress weekly\n"
            "• Reduce distractions\n\n"
            "Consistency beats intensity."
        )

    # ----------------------------
    # If only goal mentioned
    # ----------------------------
    if memory["goal"] and not memory["timeline"]:
        return (
            f"Great. Your goal is {memory['goal']}.\n\n"
            "How much time are you giving yourself?\n"
            "3 months? 6 months?\n\n"
            "Timeline determines strategy."
        )

    # ----------------------------
    # Smart fallback
    # ----------------------------
    return (
        "Tell me:\n"
        "• Your goal\n"
        "• Timeline\n"
        "• Current fitness level\n"
        "• Diet habits\n\n"
        "The more detail you give, the smarter I can guide you."
    )

# ================= STREAK AND DISCIPLINE =================
def calculate_streak(username):
    from datetime import datetime, timedelta

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    cursor.execute("SELECT date FROM workout_log WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    dates = sorted([datetime.strptime(d[0], "%Y-%m-%d") for d in data])

    streak = 0
    today = datetime.today()

    for i in range(len(dates)-1, -1, -1):
        if (today - dates[i]).days == streak:
            streak += 1
        else:
            break

    return streak

# ================= AI DIETCIAN =================
def diet_engine(weight, height):
    if not weight or not height:
        return None

    bmi = weight / ((height/100)**2)

    calories = weight * 30
    protein = weight * 1.8

    if bmi > 25:
        recommendation = "Calorie deficit recommended."
    elif bmi < 18.5:
        recommendation = "Calorie surplus recommended."
    else:
        recommendation = "Maintain balanced intake."

    return {
        "bmi": round(bmi,1),
        "calories": int(calories),
        "protein": int(protein),
        "recommendation": recommendation
    }

# ================= GOAL PROGRESS TRACKER =================
def goal_progress(username):
    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    cursor.execute("SELECT target_reps FROM goals WHERE username=?", (username,))
    goal = cursor.fetchone()

    cursor.execute("SELECT reps FROM workouts WHERE username=?", (username,))
    data = cursor.fetchall()

    conn.close()

    if not goal or not data:
        return 0

    target = goal[0]
    best = max([r[0] for r in data])

    progress = (best/target)*100
    return min(round(progress,1),100)

# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("ai_gym.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=? AND password=?",
                       (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/dashboard")

    return render_template("login.html")

@app.route("/register", methods=["POST"])
def register():
    username = request.form["username"]
    password = request.form["password"]

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users(username,password) VALUES(?,?)",
                       (username, password))
        conn.commit()
    except:
        pass
    conn.close()

    return redirect("/")

#================== AI InSIGHTS =================
@app.route("/ai_insights")
def ai_insights():
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    intelligence = fitness_intelligence(username)
    streak = calculate_streak(username)

    diet_data = diet_engine(
        intelligence["avg_reps"] if intelligence["avg_reps"] else 70,
        170  # fallback if needed
    )

    progress = goal_progress(username)

    return render_template(
        "ai_insights.html",
        intelligence=intelligence,
        streak=streak,
        diet=diet_data,
        progress=progress
    )


#================== PROFILE UPDATE =================
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    if request.method == "POST":
        age = request.form["age"]
        weight = request.form["weight"]
        height = request.form["height"]

        cursor.execute("""
            UPDATE users
            SET age=?, weight=?, height=?
            WHERE username=?
        """, (age, weight, height, username))

        # Store history
        if weight:
            cursor.execute("INSERT INTO weight_history(username, weight) VALUES(?,?)",
                           (username, weight))

        if height:
            cursor.execute("INSERT INTO height_history(username, height) VALUES(?,?)",
                           (username, height))

        conn.commit()

    cursor.execute("SELECT age, weight, height FROM users WHERE username=?", (username,))
    user_data = cursor.fetchone()
    conn.close()

    return render_template("profile.html", user_data=user_data)

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()

    # Workout data
    cursor.execute("SELECT reps FROM workouts WHERE username=?", (username,))
    data = cursor.fetchall()
    reps_list = [row[0] for row in data]

    total = len(reps_list)
    avg = sum(reps_list)/len(reps_list) if reps_list else 0
    best = max(reps_list) if reps_list else 0
    score = (avg/best)*100 if best else 0

    # Profile data
    cursor.execute("SELECT age, weight, height FROM users WHERE username=?", (username,))
    profile = cursor.fetchone()

    age = profile[0] if profile else None
    weight = profile[1] if profile else None
    height = profile[2] if profile else None

    # Now close connection
    conn.close()

    # Graph
    fig = go.Figure()
    fig.add_trace(go.Scatter(y=reps_list, mode="lines+markers"))
    fig.update_layout(template="plotly_dark", height=300)

    graph = pio.to_html(fig, full_html=False)

    return render_template("dashboard.html",
                           username=username,
                           total=total,
                           avg=round(avg,1),
                           best=best,
                           score=round(score,1),
                           graph=graph,
                           age=age,
                           weight=weight,
                           height=height)

# ================= WORKOUT STREAM =================
counter = 0
stage = "UP"

def generate_frames():
    global counter, stage
    cap = cv2.VideoCapture(0)
    motion_history = []

    while True:
        success, frame = cap.read()
        if not success:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (21,21), 0)

        if len(motion_history) == 0:
            motion_history.append(blur)
            continue

        delta = cv2.absdiff(motion_history[-1], blur)
        thresh = cv2.threshold(delta, 25, 255, cv2.THRESH_BINARY)[1]
        motion = thresh.sum()

        motion_history.append(blur)
        if len(motion_history) > 2:
            motion_history.pop(0)

        if motion > 5000000:
            if stage == "UP":
                stage = "DOWN"
            elif stage == "DOWN":
                counter += 1
                stage = "UP"

        cv2.putText(frame, f"Reps: {counter}",
                    (50,50),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.5,(0,255,0),3)

        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/workout")
def workout():
    if "user" not in session:
        return redirect("/")
    return render_template("workout.html")

@app.route("/save_workout")
def save_workout():
    global counter
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO workouts(username,reps) VALUES(?,?)",
                   (username, counter))
    conn.commit()
    conn.close()

    counter = 0
    return redirect("/dashboard")
#================== WEIGHT ==================
@app.route("/weight")
def weight_page():
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    cursor.execute("SELECT weight FROM weight_history WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    weights = [row[0] for row in data]

    fig = go.Figure()
    fig.add_trace(go.Scatter(y=weights, mode="lines+markers"))
    fig.update_layout(template="plotly_dark", title="Weight Progress")

    graph = pio.to_html(fig, full_html=False)

    return render_template("weight.html", graph=graph)

#================== HEIGHT ==================
@app.route("/height")
def height_page():
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    conn = sqlite3.connect("ai_gym.db")
    cursor = conn.cursor()
    cursor.execute("SELECT height FROM height_history WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    heights = [row[0] for row in data]

    fig = go.Figure()
    fig.add_trace(go.Scatter(y=heights, mode="lines+markers"))
    fig.update_layout(template="plotly_dark", title="Height Progress")

    graph = pio.to_html(fig, full_html=False)

    return render_template("height.html", graph=graph)

# ================= CHAT PAGE (GET ONLY) =================
@app.route("/chat", methods=["GET"])
def chat():
    if "user" not in session:
        return redirect("/")
    return render_template("chat.html")

# ================= AJAX AI ENDPOINT (POST ONLY) =================
@app.route("/ask_ai", methods=["POST"])
def ask_ai():
    if "user" not in session:
        return jsonify({"reply": "Session expired. Please login again."})

    data = request.get_json()
    message = data.get("message", "")
    reply = ai_response(message, session["user"])

    return jsonify({"reply": reply})

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)