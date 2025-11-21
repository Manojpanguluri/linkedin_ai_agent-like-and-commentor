import requests

def generate_comment_options(post_text):
    prompt = f"Generate 5 unique and professional comments for the following LinkedIn post:\n\n{post_text}\n\nNumber them."

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "tinyllama",
            "prompt": prompt,
            "stream": False
        }
    )

    if response.status_code == 200:
        content = response.json()["response"]
        comments = [line.strip()[3:].strip() for line in content.strip().split('\n') if line.strip().startswith(tuple("12345"))]
        return comments
    else:
        return ["Error: Could not generate comments."]

def is_post_appropriate(post_text):
    prompt = f"""Is the following LinkedIn post appropriate for professional engagement? Answer 'Yes' or 'No' only.\n\nPost:\n{post_text}"""
    
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "tinyllama",
            "prompt": prompt,
            "stream": False
        }
    )

    if response.status_code == 200:
        answer = response.json()["response"].lower()
        return "yes" in answer
    else:
        return False

def summarize_comments(comments_list):
    combined = "\n".join(comments_list)
    prompt = f"""Summarize the following LinkedIn comments into a short paragraph:\n\n{combined}"""
    
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "tinyllama",
            "prompt": prompt,
            "stream": False
        }
    )

    if response.status_code == 200:
        return response.json()["response"].strip()
    else:
        return "Summary not available."
        