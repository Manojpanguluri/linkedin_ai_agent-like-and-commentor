
import streamlit as st

from datetime import datetime
import time
import asyncio
st.set_page_config(page_title="LinkedIn Auto Commenter", page_icon="🤖", layout="wide")
# Try importing functions; mark as unavailable if missing
try:
    from linkedin_bot import login_and_scrape_posts, generate_comment_with_ai, like_post, post_comment
except ImportError as e:
    st.error(f"Failed to import functions from linkedin_bot.py: {e}. Please ensure linkedin_bot.py is in the same directory.")
    login_and_scrape_posts = None
    generate_comment_with_ai = None
    like_post = None
    post_comment = None
    
# Streamlit config


# Session state setup
if 'running' not in st.session_state:
    st.session_state.running = False
if 'logs' not in st.session_state:
    st.session_state.logs = []

def log(msg, type="info"):
    st.session_state.logs.append((f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", type))

def show_logs():
    with st.expander("📜 Logs", expanded=True):
        # Display logs in reverse order to show most recent first
        for log_msg, level in reversed(st.session_state.logs[-10:]):
            if level == "error": st.error(log_msg)
            elif level == "warning": st.warning(log_msg)
            elif level == "success": st.success(log_msg )
            else: st.info(log_msg)

# Sidebar
with st.sidebar:
    st.header("Configuration")
    selected_profiles = st.multiselect("Select LinkedIn profiles", ["Luke Tobin", "Cedric Ho", "Sophie Dillon"], default=["Luke Tobin"])
    delay = st.slider("Delay between actions (s)", 1, 10, 3)
    
    # Removed individual checkboxes for like/comment as the bot now handles them in sequence
    st.info("The bot will attempt to like and comment on the first post found for each selected profile.")

st.title("🤖 LinkedIn Auto Commenter")
st.markdown("""
This application automates liking and commenting on the *first* post of selected LinkedIn profiles.
It uses an AI model to generate comments based on the post content.
""")

if not selected_profiles:
    st.warning("Please select at least one profile to start the engagement.")
elif st.button("🚀 Start Engagement", disabled=st.session_state.running):
    st.session_state.running = True
    st.session_state.logs = [] # Clear logs on new run
    log("Starting LinkedIn engagement process...", "info")

    if not login_and_scrape_posts:
        log("Required functions from linkedin_bot.py are not loaded. Please check the file and its dependencies.", "error")
        st.session_state.running = False
        show_logs()
    else:
        for i, profile in enumerate(selected_profiles):
            st.subheader(f"--- Processing {profile}'s Posts ---")
            log(f"Attempting to process posts for {profile}...", "info")

            try:
                # login_and_scrape_posts now performs the liking and commenting internally
                # The function is designed to work with asyncio, but Streamlit's environment
                # might not fully support direct asyncio.run() calls without blocking.
                # For simplicity, if the function is made synchronous in the bot, this works directly.
                # If it must be async, a more complex integration would be needed.
                # For this rewrite, we assume login_and_scrape_posts has been adapted to be called synchronously
                # or that the async call will be handled appropriately (e.g., by not being truly async in this context)
                
                # Let's run it using asyncio.run() for a cleaner approach,
                # though this might cause issues in some Streamlit deployment environments.
                # For local development, it's usually fine.
                
                posts_data = asyncio.run(login_and_scrape_posts(profile))
                
                if posts_data:
                    for idx, (driver, post_element, content) in enumerate(posts_data):
                        st.markdown(f"**Post {idx+1} (from {profile})**")
                        st.text_area("Post Content Snippet:", value=content[:500] + ("..." if len(content) > 500 else ""), height=150, disabled=True)

                        log(f"Successfully processed post {idx+1} for {profile}.", "success")
                        st.success(f"Successfully processed post {idx+1} for {profile}.")
                        
                        # The like and comment actions are handled inside login_and_scrape_posts
                        # so we don't need explicit buttons here for each post.
                        # The log messages from linkedin_bot.py will indicate success/failure.
                        
                        # Add a delay between profiles, if multiple are selected
                        if i < len(selected_profiles) - 1:
                            log(f"Waiting for {delay} seconds before processing the next profile...", "info")
                            time.sleep(delay)
                            
                else:
                    log(f"No posts were processed for {profile}. See bot logs for details.", "warning")
                    st.warning(f"No posts were processed for {profile}. See bot logs for details.")

            except Exception as e:
                log(f"An error occurred while processing {profile}: {e}", "error")
                st.error(f"An error occurred while processing {profile}. Check the logs for details.")
            
            # The driver is quit inside login_and_scrape_posts now, no need to quit here.

    st.session_state.running = False
    st.success("✅ Engagement process completed for all selected profiles.")
    st.balloons()
    show_logs() # Display final logs

else:
    show_logs() # Show logs even if not running, to persist previous session's logs
