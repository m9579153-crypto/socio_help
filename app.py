from flask import Flask, render_template, request
import json
import re

app = Flask(__name__)

# Load the JSON data (do NOT modify the JSON file)
with open("data.json", "r", encoding="utf-8") as f:
    DATA = json.load(f)

# INTERNAL keyword map (keeps your JSON unchanged).
# Add synonyms here for robust matching. Keys must match topic keys in data.json.
keyword_map = {
    "whatsapp": {
        "lastseen_online": ["last seen", "lastseen", "online", "hide last seen", "who can see last seen"],
        "profile_photo_privacy": ["profile photo", "profile pic", "dp", "profile picture", "photo privacy"],
        "status_privacy": ["status", "status privacy", "hide status", "who can see status"],
        "calls_silence": ["silence calls", "silence unknown", "unknown calls", "call privacy", "mute calls"],
        "default_msg_timer": ["default message timer", "disappearing messages", "message timer", "auto delete"],
        "groups_privacy": ["groups", "group privacy", "who can add me", "add me to groups"],
        "live_location": ["live location", "share location", "stop sharing location", "location sharing"],
        "account_privacy": ["account privacy", "privacy settings", "account settings"]
    },
    "x": {
        "audience_tagging": ["audience tagging", "tagging", "who can tag", "tag me"],
        "location": ["location", "location sharing", "share location", "find me"],
        "message_settings": ["message settings", "messages", "dm settings", "direct messages"],
        "privacy_and_safety": ["privacy", "privacy and safety", "safety", "privacy settings"],
        "security_twofactor": ["two factor", "2fa", "two-factor", "two step", "two-step", "authentication", "security"],
        "discoverability": ["discoverability", "discover", "find me", "contacts"],
        "home_screen": ["home screen", "home", "timeline view"]
    },
    "facebook": {
        "privacy_checkup": ["privacy checkup", "check privacy", "privacy guide"],
        "how_people_find": ["how people find me", "find me", "search me", "profile discoverability"],
        "blocking": ["block", "blocking", "block someone", "block list"],
        "device_permissions": ["device permissions", "app permissions", "facebook app permissions"],
        "password": ["password", "change password", "update password"],
        "post": ["post settings", "post privacy", "who can see my posts"],
        "notifications": ["notifications", "notification settings", "alert settings"],
        "ad_preferences": ["ads", "ad preferences", "advertisements", "ad settings"],
        "profile_locking": ["profile lock", "lock profile", "profile privacy"]
    }
}

# helper: normalize text
def normalize(text: str) -> str:
    return re.sub(r'\s+', ' ', text.lower().strip())

# find best matching topic for app_name and question
def find_topic(app_name: str, question: str):
    q = normalize(question)
    app_key = app_name.lower()
    if app_key not in DATA:
        return None, None

    app_data = DATA[app_key]
    best_topic = None
    best_score = 0

    # For each topic in JSON compute a score from multiple sources:
    for topic_name, topic_data in app_data.items():
        score = 0

        # 1) JSON keywords (if any)
        json_keywords = topic_data.get("keywords", [])
        for kw in json_keywords:
            if not kw:
                continue
            if normalize(kw) in q:
                score += 3
            else:
                for token in normalize(kw).split():
                    if token and token in q:
                        score += 1

        # 2) internal keyword map for this app
        internal_keywords = keyword_map.get(app_key, {}).get(topic_name, [])
        for kw in internal_keywords:
            if normalize(kw) in q:
                score += 3
            else:
                for token in normalize(kw).split():
                    if token and token in q:
                        score += 1

        # 3) topic name parts
        for part in topic_name.split("_"):
            part = normalize(part)
            if not part:
                continue
            if part in q:
                score += 2

        # 4) exact phrase match
        if topic_name.replace("_", " ") in q:
            score += 4

        if score > best_score:
            best_score = score
            best_topic = topic_name

    if best_score >= 2:
        return best_topic, app_data[best_topic]
    return None, None

@app.route("/")
def index():
    apps = list(DATA.keys())
    return render_template("index.html", apps=apps)

@app.route("/get_flow", methods=["POST"])
def get_flow():
    app_name = request.form.get("app_name", "").strip().lower()
    question = request.form.get("question", "").strip()

    if not app_name or not question:
        return render_template("result.html", error="Please select an app and type a question.")

    topic, details = find_topic(app_name, question)

    if not topic:
        return render_template("result.html", not_found=True, question=question, app_name=app_name.capitalize())

    steps = details.get("steps", [])
    return render_template("result.html",
                           steps=steps,
                           app_name=app_name.capitalize(),
                           question=question,
                           topic=topic.replace("_", " ").capitalize())

if __name__ == "__main__":
    app.run(debug=True)
