# llm_api.py
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

def query_ollama(prompt, system_prompt="You are a helpful assistant.", model="deepseek-coder:base"):
    """
    Sends a prompt to the Ollama API and returns the response.
    """
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": model,
            "prompt": f"{system_prompt}\n{prompt}",
            "stream": False
        })
        response.raise_for_status()  # Raise an exception for bad status codes
        return response.json().get("response", "").strip()
    except requests.exceptions.RequestException as e:
        raise Exception(f"Ollama API error: {e}")

def generate_comment_options(post_text, num_comments=5, model="deepseek-coder:base"):
    """
    Generates a list of comment options for a given post text.
    """
    prompt = f"Generate {num_comments} intelligent, professional, and human-like comments for this LinkedIn post:\n\n\"{post_text}\""
    response = query_ollama(prompt, model=model)
    
    # Split response into list safely
    lines = [line.strip("-•12345. ").strip() for line in response.split("\n") if line.strip()]
    if not lines:
        return ["Great post!"] # Fallback comment
    
    return lines[:num_comments]

def is_post_appropriate(post_text, model="deepseek-coder:base"):
    """
    Checks if a post is appropriate for commenting.
    """
    prompt = f"Is the following post appropriate for a professional LinkedIn comment? Answer only 'yes' or 'no'.\n\n{post_text}"
    response = query_ollama(prompt, model=model).lower()
    return "yes" in response

def summarize_comments(comments_list, model="deepseek-coder:base"):
    """
    Summarizes a list of comments.
    """
    joined_comments = "\n".join(f"- {comment}" for comment in comments_list)
    prompt = f"Summarize the main opinions and themes from these comments:\n\n{joined_comments}"
    return query_ollama(prompt, model=model)
