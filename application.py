import os

from flask import Flask,render_template,request
from pipeline.prediction_pipeline import hybrid_recommendation
from src.logger import get_logger
from utils.helpers import UserNotFoundError

logger = get_logger(__name__)

app = Flask(__name__)

@app.route('/' , methods=['GET','POST'])
def home():
    recommendations = None
    error = None
    status = 200

    if request.method == 'POST':
        try:
            user_id = int(request.form["userID"])
        except (KeyError, ValueError):
            error = "Please enter a valid numeric user ID."
            status = 400
        else:
            try:
                recommendations = hybrid_recommendation(user_id)
                if not recommendations:
                    error = f"No recommendations found for user {user_id}."
            except UserNotFoundError as e:
                error = str(e)
                status = 404
            except Exception:
                # Full details go to the log, not to the visitor
                logger.exception("Recommendation failed for user %s", user_id)
                error = "Something went wrong while getting recommendations. Please try again later."
                status = 500

    return render_template('index.html' , recommendations=recommendations , error=error), status

if __name__=="__main__":
    # Debug mode lets anyone who can reach the app run code, so it is opt-in and local only
    debug = os.getenv("FLASK_DEBUG","0").lower() in ("1","true")
    app.run(debug=debug,host='127.0.0.1' if debug else '0.0.0.0',port=5000)
