import hashlib

def hash_post(text):
    return hashlib.sha256(text.encode()).hexdigest()

def has_already_commented(post_hash, filename="commented_posts.txt"):
    if not post_hash:
        return False

    try:
        with open(filename, "r") as f:
            return post_hash in f.read().splitlines()
    except FileNotFoundError:
        return False

def log_commented_post(post_hash, filename="commented_posts.txt"):
    with open(filename, "a") as f:
        f.write(post_hash + "\n")
