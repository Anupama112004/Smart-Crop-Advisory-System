from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
import pickle
import requests

API_KEY ="f441650068a3c322beb0dc0b0664b336"
app = Flask(__name__)
app.secret_key = "secret123"

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Load Trained Model
model = pickle.load(open("model.pkl", "rb"))

# User Table
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))


class PredictionHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100))

    crop = db.Column(db.String(100))

    N = db.Column(db.Float)
    P = db.Column(db.Float)
    K = db.Column(db.Float)

    temperature = db.Column(db.Float)
    humidity = db.Column(db.Float)
    ph = db.Column(db.Float)
    rainfall = db.Column(db.Float)
# Create Database
with app.app_context():
    db.create_all()

# Login Page
@app.route("/")
def login():
    return render_template("login.html")

# Login Action
@app.route("/login", methods=["POST"])
def do_login():
    username = request.form["username"]
    password = request.form["password"]

    user = User.query.filter_by(
        username=username,
        password=password
    ).first()

    if user:
        session["user"] = username
        return redirect("/dashboard")

    return "Invalid Username or Password"

# Register Page
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        existing_user = User.query.filter_by(username=username).first()

        if existing_user:
            return "Username already exists!"

        new_user = User(
            username=username,
            password=password
        )

        db.session.add(new_user)
        db.session.commit()

        return redirect("/")

    return render_template("register.html")

# Dashboard
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/")

    return render_template(
        "dashboard.html",
        user=session["user"]
    )

# Crop Prediction
@app.route("/predict", methods=["POST"])
def predict():

    if "user" not in session:
        return redirect("/")

    try:
        N = float(request.form["N"])
        P = float(request.form["P"])
        K = float(request.form["K"])
        temperature = float(request.form["temperature"])
        humidity = float(request.form["humidity"])
        ph = float(request.form["ph"])
        rainfall = float(request.form["rainfall"])

        data = [[N, P, K, temperature, humidity, ph, rainfall]]

        prediction = model.predict(data)[0]

        history = PredictionHistory(
            username=session["user"],
            crop=prediction,
            N=N,
            P=P,
            K=K,
            temperature=temperature,
            humidity=humidity,
            ph=ph,
            rainfall=rainfall
        )

        db.session.add(history)
        db.session.commit()
        print("Prediction saved:", prediction)

        return render_template(
            "dashboard.html",
            prediction=prediction,
            user=session["user"]
        )

    except Exception as e:
        return f"Error: {e}"

# Logout
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

@app.route("/weather")
def weather():

    if "user" not in session:
        return redirect("/")

    return render_template("weather.html")

@app.route("/get_weather", methods=["POST"])
def get_weather():

    city = request.form["city"]

    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"

    response = requests.get(url)

    data = response.json()

    if data["cod"] == 200:
        city_name = data["name"]
        temperature = data["main"]["temp"]
        humidity = data["main"]["humidity"]
        description = data["weather"][0]["description"]

        return render_template(
            "weather.html",
            city=city_name,
            temperature=temperature,
            humidity=humidity,
            description=description
        )

    return render_template(
        "weather.html",
        error="City not found"
    )
@app.route("/fertilizer")
def fertilizer():

    if "user" not in session:
        return redirect("/")

    return render_template("fertilizer.html")
@app.route("/fertilizer_predict", methods=["POST"])
def fertilizer_predict():

    N = float(request.form["N"])
    P = float(request.form["P"])
    K = float(request.form["K"])

    if N < 50:
        fertilizer = "Urea"

    elif P < 50:
        fertilizer = "DAP"

    elif K < 50:
        fertilizer = "MOP"

    else:
        fertilizer = "NPK Fertilizer"

    return render_template(
        "fertilizer.html",
        fertilizer=fertilizer
    )
@app.route("/history")
def history():

    if "user" not in session:
        return redirect("/")

    records = PredictionHistory.query.filter_by(
        username=session["user"]
    ).all()

    total_predictions = len(records)

    if records:
        crops = [r.crop for r in records]
        most_crop = max(set(crops), key=crops.count)
    else:
        most_crop = "No Data"

    return render_template(
        "history.html",
        history=records,
        total_predictions=total_predictions,
        most_crop=most_crop
    )

    
if __name__ == "__main__":
    app.run(debug=True)