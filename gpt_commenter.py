# gpt_commenter.py
from llm_api import generate_comment_options

def generate_comment(post_text):
    """
    Generate a single comment for a LinkedIn post using the LLM API.
    """
    comments = generate_comment_options(post_text, num_comments=1)
    if comments:
        return comments[0]
    return "Interesting post!"