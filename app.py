from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
app.secret_key = "deepfake_secret_key"

# DATABASE CONFIG
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# UPLOAD FOLDER
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db = SQLAlchemy(app)

# USER TABLE
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    email = db.Column(db.String(100))
    password = db.Column(db.String(100))

# CREATE DATABASE
with app.app_context():
    db.create_all()

@app.route("/index")
def home():
    return render_template("index.html")
 
# LOGIN PAGE
@app.route("/login")
def login():
    return render_template("login.html")


# SIGNUP PAGE
@app.route("/signup")
def signup():
    return render_template("signup.html")


# REGISTER USER
from flask import flash
@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirmpassword = request.form.get("confirmpassword")

        if password != confirmpassword:
            flash("Password not matching")
            return redirect("/signup")

        new_user = User(
            username=username,
            email=email,
            password=password
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Signup Successful")

        return redirect("/login")   # ✅ change here

    return render_template("signup.html")

# LOGIN CHECK
@app.route("/login", methods=["POST"])
def login_user():

    username = request.form["username"]
    password = request.form["password"]

    user = User.query.filter_by(username=username, password=password).first()

    if user:
        return redirect("/dashboard")
    else:
        return "Invalid login"


# DASHBOARD
@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# DETECTION PAGE
@app.route("/detect")
def detect():
    return render_template("detect.html")

import tensorflow as tf
from tensorflow.keras.models import load_model
import numpy as np
import cv2
import librosa
# LOAD MODELS

image_model = load_model("models/image_model.keras")
audio_model = load_model("models/audio_model.keras")
video_model = load_model("models/video_model.keras")
fusion_model = load_model("models/fusion_model.keras")

import os
def detect_image(filepath):

    img = cv2.imread(filepath)
    img = cv2.resize(img,(224,224))
    img = img/255.0
    img = np.reshape(img,(1,224,224,3))

    pred = image_model.predict(img)

    if pred[0][0] > 0.5:
        return "Fake Image"
    else:
        return "Real Image"

def detect_audio(path):

    import librosa
    import numpy as np

    try:

        audio, sr = librosa.load(path, sr=22050)

        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40)

        # make size 40x40
        if mfcc.shape[1] < 40:
            pad = 40 - mfcc.shape[1]
            mfcc = np.pad(mfcc, ((0,0),(0,pad)))
        else:
            mfcc = mfcc[:, :40]

        # now shape = (40,40)

        mfcc = mfcc.reshape(40,40,1)

        mfcc = np.expand_dims(mfcc, axis=0)

        print("Audio shape:", mfcc.shape)

        pred = audio_model.predict(mfcc)[0][0]

        print("Audio pred:", pred)

        if pred > 0.5:
            return "Fake Audio"
        else:
            return "Real Audio"

    except Exception as e:
        print(e)
        return "Audio Error"

import cv2
import numpy as np

def detect_video(path):

    SEQUENCE_LENGTH = 15
    IMG_SIZE = 110

    cap = cv2.VideoCapture(path)

    frames = []
    diffs = []

    prev_frame = None

    count = 0

    while count < SEQUENCE_LENGTH:

        ret, frame = cap.read()

        if not ret:
            break

        frame = cv2.resize(frame, (IMG_SIZE, IMG_SIZE))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        frame = frame / 255.0
        frames.append(frame)

        # ✅ motion difference
        if prev_frame is not None:
            diff = cv2.absdiff(prev_frame, gray)
            diffs.append(np.mean(diff))

        prev_frame = gray
        count += 1

    cap.release()

    while len(frames) < SEQUENCE_LENGTH:
        frames.append(frames[-1])

    frames = np.array(frames)
    frames = np.expand_dims(frames, axis=0)

    # 🔥 Model prediction
    pred = video_model.predict(frames)[0][0]

    # 🔥 Motion score
    motion_score = np.mean(diffs) if len(diffs) > 0 else 0

    print("Model:", pred)
    print("Motion:", motion_score)

    # ✅ FINAL DECISION (HYBRID)
    if pred > 0.5 or motion_score > 5:
        return f"Fake Video (AI Score: {pred:.2f})"
    else:
        return f"Real Video (AI Score: {pred:.2f})"
    
def fusion_detect(img_path, aud_path, vid_path):

    f1 = detect_image(img_path)
    f2 = detect_audio(aud_path)
    f3 = detect_video(vid_path)

    fake_count = 0

    if "Fake" in f1:
        fake_count += 1

    if "Fake" in f2:
        fake_count += 1

    if "Fake" in f3:
        fake_count += 1

    if fake_count >= 2:
        return "Fake Content (Fusion)"
    else:
        return "Real Content (Fusion)"

       
@app.route("/upload", methods=["POST"])
def upload():

    file = request.files["file"]

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)

    filename = file.filename.lower()

    if filename.endswith((".jpg",".jpeg",".png")):
        result = detect_image(filepath)

    elif filename.endswith((".wav",".mp3")):
        result = detect_audio(filepath)

    elif filename.endswith((".mp4",".avi",".mov")):
        result = detect_video(filepath)

    else:
        result = "Unsupported File"

    return render_template(
        "detect.html",
        prediction=result
    )

if __name__ == "__main__":
    app.run(debug=True)