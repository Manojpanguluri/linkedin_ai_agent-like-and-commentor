import pandas as pd
from datetime import datetime
import os

LOG_FILE = "logs/comments_log.csv"
os.makedirs("logs", exist_ok=True)

def log_comment(post_text, comment_text):
    df = pd.DataFrame([{
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "post": post_text[:200],
        "comment": comment_text
    }])
    df.to_csv(LOG_FILE, mode='a', index=False, header=not os.path.exists(LOG_FILE))
