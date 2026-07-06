from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "Swear Jar Bot is online!"

def run():
    app.run(host="0.0.0.0", port=10000)
