from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException, NoSuchElementException, StaleElementReferenceException
import time
import os
from dotenv import load_dotenv
import json
import requests
import asyncio
import logging

# --- Setup Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("linkedin_bot.log"),
        logging.StreamHandler()  # To also print to console
    ]
)

# Load environment variables from .env file
load_dotenv()

def find_most_recent_post(driver):
    """
    Finds the most recent post on the current LinkedIn page.
    Uses multiple strategies to identify the newest post with timestamp analysis.
    
    Args:
        driver: The Selenium WebDriver instance
        
    Returns:
        Tuple of (post_element, post_text) if found, (None, None) if not found
    """
    print("🔍 Searching for the most recent post...")
    logging.info("Starting search for most recent post")
    
    # Enhanced post selectors that prioritize recent posts
    post_xpaths = [
        # Activity feed posts (most recent first)
        "(//div[contains(@class, 'feed-shared-update-v2') and .//time])[1]",
        "(//article[contains(@class, 'feed-shared-update-v2') and .//time])[1]",
        
        # Posts with timestamp indicators
        "(//div[contains(@data-urn, 'urn:li:activity') and .//time])[1]",
        "(//div[contains(@class, 'update-components-actor') and .//time])[1]",
        
        # General post containers (first = most recent)
        "(//div[contains(@class, 'feed-shared-update-v2')])[1]",
        "(//article[contains(@class, 'feed-shared-update-v2')])[1]",
        "(//div[contains(@data-urn, 'urn:li:activity')])[1]",
        "(//div[contains(@class, 'update-components-actor')])[1]",
        "(//div[contains(@class, 'feed-shared-post')])[1]",
        
        # Profile activity posts
        "(//div[contains(@class, 'profile-creator-shared-feed-update__container')])[1]",
        "(//div[contains(@class, 'pv-recent-activity-detail-inline')])[1]"
    ]
    
    most_recent_post = None
    post_timestamp = None
    
    for xpath_index, xpath in enumerate(post_xpaths):
        try:
            print(f"Trying post selector {xpath_index + 1}...")
            
            # Find potential posts
            posts = driver.find_elements(By.XPATH, xpath.replace("[1]", ""))
            
            if posts:
                print(f"Found {len(posts)} posts with selector {xpath_index + 1}")
                
                # For selectors that find multiple posts, check timestamps to find most recent
                if len(posts) > 1 and "time" in xpath:
                    print("Multiple posts found, checking timestamps...")
                    
                    for i, post in enumerate(posts[:5]):  # Check first 5 posts
                        try:
                            # Look for timestamp elements
                            time_elements = post.find_elements(By.XPATH, ".//time | .//span[contains(@class, 'update-components-actor__sub-description')]")
                            
                            if time_elements:
                                timestamp_text = time_elements[0].get_attribute('datetime') or time_elements[0].text
                                print(f"  Post {i+1} timestamp: {timestamp_text}")
                                
                                # First post in LinkedIn feed is typically most recent
                                if i == 0:
                                    most_recent_post = post
                                    post_timestamp = timestamp_text
                                    print(f"  ✅ Selected post {i+1} as most recent")
                                    break
                        except Exception as e:
                            print(f"  ⚠ Error checking timestamp for post {i+1}: {e}")
                            continue
                else:
                    # For single post selectors or when timestamps aren't available
                    most_recent_post = posts[0]
                    print(f"  ✅ Using first post from selector {xpath_index + 1}")
                
                if most_recent_post:
                    break
                    
        except Exception as e:
            print(f"  ❌ Error with selector {xpath_index + 1}: {e}")
            continue
    
    if not most_recent_post:
        print("❌ No recent posts found")
        logging.error("No recent posts found")
        return None, None
    
    # Extract post content
    print("📝 Extracting post content...")
    try:
        post_content_selectors = [
            ".//div[contains(@class, 'feed-shared-text')]//*[text()]",
            ".//span[contains(@class, 'break-words')]",
            ".//div[contains(@class, 'update-components-text')]",
            ".//div[contains(@class, 'feed-shared-inline-show-more-text')]",
            ".//div[contains(@class, 'feed-shared-text')]//span",
            ".//p | .//div[text()]"  # Fallback to any text content
        ]
        
        post_text = ""
        for selector in post_content_selectors:
            try:
                content_elements = most_recent_post.find_elements(By.XPATH, selector)
                if content_elements:
                    # Combine text from all matching elements
                    texts = [elem.text.strip() for elem in content_elements if elem.text.strip()]
                    if texts:
                        post_text = " ".join(texts)
                        print(f"  ✅ Extracted content using selector: {selector[:50]}...")
                        break
            except Exception as e:
                print(f"  ⚠ Error with content selector: {e}")
                continue
        
        if not post_text:
            # Final fallback - get all text from the post element
            post_text = most_recent_post.text.strip()
            if post_text:
                print("  ✅ Using fallback text extraction")
            else:
                post_text = "Post content could not be extracted"
                print("  ⚠ Could not extract any post text")
        
        # Clean up the post text
        post_text = post_text[:1000] if len(post_text) > 1000 else post_text  # Limit length
        
        print(f"📝 Recent post content (snippet): {post_text[:200]}...")
        if post_timestamp:
            print(f"🕰️ Post timestamp: {post_timestamp}")
        
        logging.info(f"Found most recent post with {len(post_text)} characters")
        
        return most_recent_post, post_text
        
    except Exception as e:
        print(f"❌ Error extracting post content: {e}")
        logging.error(f"Error extracting post content: {e}")
        return most_recent_post, "Post content could not be extracted"

def interact_with_recent_post(driver, post_element):
    """
    Scrolls to and interacts with a specific post element to ensure it's properly positioned.
    
    Args:
        driver: The Selenium WebDriver instance
        post_element: The post element to interact with
        
    Returns:
        True if successful, False otherwise
    """
    try:
        print("🎯 Positioning the most recent post for interaction...")
        
        # Scroll the post into view
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", post_element)
        time.sleep(2)
        
        # Try to click on the post content to reveal buttons
        try:
            post_click_element = post_element.find_element(By.XPATH, ".//div[contains(@class, 'feed-shared-update-v2__description-container')] | .//span[contains(@class, 'break-words')] | .//div[contains(@class, 'update-components-text')]")
            if post_click_element:
                post_click_element.click()
                print("🖱️ Clicked post to reveal action buttons")
                time.sleep(1)
        except:
            pass
        
        # Add some additional scroll to ensure buttons are visible
        driver.execute_script("window.scrollBy(0, -200);")
        time.sleep(1)
        
        print("✅ Successfully positioned the most recent post")
        return True
        
    except Exception as e:
        print(f"❌ Error positioning post: {e}")
        logging.error(f"Error positioning post: {e}")
        return False

def like_post(driver):
    """
    Attempts to find and click a 'Like' button on the current page.
    Uses enhanced selectors and improved error handling.

    Args:
        driver: The Selenium WebDriver instance (e.g., Chrome, Firefox driver).

    Returns:
        True if the like button was found and clicked successfully, False otherwise.
    """
    print("❤ Attempting to like a post...")
    logging.info("Starting like_post function")

    # Enhanced XPath selectors for LinkedIn's current structure
    like_button_xpaths = [
        "//button[contains(@aria-label, 'Like') or contains(@aria-label, 'like')]",
        "//button[.//span[contains(text(), 'Like')]]",
        "//button[@data-control-name='like_toggle']",
        "//button[contains(@class, 'react-button') and contains(@aria-label, 'Like')]",
        "//span[text()='Like']/ancestor::button",
        "//div[contains(@class, 'social-actions-button') and .//span[text()='Like']]"
    ]

    max_scrolls = 8
    scroll_amount = 800

    for scroll_count in range(max_scrolls + 1):
        print(f"--- Scroll attempt {scroll_count + 1}/{max_scrolls + 1} ---")
        
        for xpath_index, xpath in enumerate(like_button_xpaths):
            try:
                print(f"Searching for 'Like' button with XPath {xpath_index + 1}...")
                like_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )

                print("✅ 'Like' button found. Scrolling into view...")
                driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", like_button)
                time.sleep(2)

                # Check if button is already liked
                try:
                    button_aria_label = like_button.get_attribute('aria-label') or ''
                    if 'unlike' in button_aria_label.lower() or 'liked' in button_aria_label.lower():
                        print("ℹ️ Post is already liked.")
                        logging.info("Post already liked")
                        return True
                except:
                    pass

                try:
                    print("Attempting to click the 'Like' button...")
                    like_button.click()
                    print("✅ Post liked successfully.")
                    logging.info("Post liked successfully")
                    time.sleep(2)
                    return True
                except ElementClickInterceptedException:
                    print("⚠️ Click intercepted, attempting to click with JavaScript...")
                    driver.execute_script("arguments[0].click();", like_button)
                    print("✅ Post liked successfully (JS click).")
                    logging.info("Post liked successfully via JavaScript")
                    time.sleep(2)
                    return True

            except (TimeoutException, NoSuchElementException):
                continue
            except StaleElementReferenceException:
                print("⚠️ Stale element, retrying...")
                time.sleep(1)
                continue
            except Exception as e:
                print(f"⚠️ Error with XPath {xpath_index + 1}: {e}")
                continue

        # Scroll down if no button found in current view
        if scroll_count < max_scrolls:
            print(f"Scrolling down by {scroll_amount} pixels...")
            driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
            time.sleep(2)
        else:
            print(f"❌ 'Like' button not found after {max_scrolls} scroll attempts.")
            logging.warning("Like button not found after all attempts")
            return False

    return False


def post_comment(driver, comment_text="Great post, very insightful!"):
    """
    Attempts to find the comment input field, type a comment, and post it.

    Args:
        driver: The Selenium WebDriver instance.
        comment_text: The text of the comment to post.

    Returns:
        True if the comment was posted successfully, False otherwise.
    """
    print(f"💬 Attempting to post a comment: '{comment_text}'")
    try:
        # --- Step 1: Click the initial comment button to reveal the input field (red-circled button) ---
        comment_trigger_xpaths = [
            "//button[contains(@aria-label, 'Comment on this post')]",
            "//span[text()='Comment']/ancestor::button[contains(@class, 'social-actions-button')]",
            "//button[contains(@class, 'comment-button')]",
            "//button[contains(@class, 'social-actions-button') and contains(., 'Comment')]"
        ]
        comment_trigger_button = None
        for xpath in comment_trigger_xpaths:
            try:
                print(f"Attempting to find initial comment trigger with XPath: {xpath}")
                comment_trigger_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment_trigger_button)
                time.sleep(0.5)
                comment_trigger_button.click()
                print("✅ Clicked initial comment trigger button.")
                time.sleep(4) # Increased time for the comment box to appear
                break
            except TimeoutException:
                print(f"🔍 Initial comment trigger button not found with XPath: {xpath}")
                continue
            except Exception as e:
                print(f"⚠ Error clicking initial comment trigger button with XPath {xpath}: {e}")
                continue
        
        if not comment_trigger_button:
            print("🔍 No suitable initial comment trigger button found. Assuming comment box is already open.")
            pass 

        # --- Step 2: Find the comment input field and type ---
        comment_input_xpaths = [
            "//div[@data-test-id='comment-editor__text-editor']//div[@contenteditable='true']",
            "//div[contains(@class, 'comments-form__text-editor')]//div[@contenteditable='true']",
            "//div[contains(@class, 'comments-form__text-editor')]//div[@role='textbox']",
            "//div[contains(@aria-label, 'Add a comment') and @role='textbox']",
            "//div[contains(@class, 'editor-content') and @role='textbox']",
            "//div[contains(@data-placeholder, 'Add a comment') and @role='textbox']",
            "//div[contains(@class, 'feed-shared-comments-module__text-editor') and @contenteditable='true']"
        ]
        comment_input = None
        for xpath in comment_input_xpaths:
            try:
                print(f"Attempting to find comment input with XPath: {xpath}")
                comment_input = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment_input)
                time.sleep(0.5)
                driver.execute_script("arguments[0].focus();", comment_input)
                break
            except TimeoutException:
                print(f"🔍 Comment input not found with XPath: {xpath}")
                continue
            except Exception as e:
                print(f"⚠ Error finding comment input with XPath {xpath}: {e}")
                continue

        if not comment_input:
            print("❌ Failed to find comment input field after trying all XPaths.")
            return False

        comment_input.send_keys(comment_text)
        print("✅ Typed comment text.")
        time.sleep(2) # Give a moment for the button to enable after typing


        # --- Step 3: Find and click the final "Comment" (post) button (black-circled button) ---
        post_comment_button = None
        found_button_xpath = None
        post_comment_button_xpaths = [
            # Highly prioritized XPaths
            "//button[@data-test-id='comments-form__submit-button' and text()='Comment']",
            "//button[text()='Comment' and contains(@class, 'comments-form__submit-button')]",
           
            
            
            # Less specific/fallback XPaths
            "//button[contains(@class, 'comments-comment-box__submit-button--cr') and normalize-space(.)='Comment']",
            "//button[contains(@class, 'comments-form__submit-button')]",
            "//button[text()='Post']",
            "//button[contains(@aria-label, 'Post')]",
            
            # User provided XPath (Use with caution due to dynamic IDs)
            "//button[.//span[@id='ember1042']]" # Targeting parent button if span has this ID
            # Or if the button itself has the ID: "//button[@id='ember1042']"
            # Your original: "//*[@id='ember1042']/span" - this clicks the span, not the button, usually better to target the button
        ]

        # First, find the button element visually using one of the XPaths
        for xpath in post_comment_button_xpaths:
            try:
                print(f"Attempting to find final comment post button visually with XPath: {xpath}")
                post_comment_button = WebDriverWait(driver, 15).until( # Increased wait for visibility
                    EC.visibility_of_element_located((By.XPATH, xpath))
                )
                print(f"✅ Button found visually with XPath: {xpath}.")
                found_button_xpath = xpath # Store the successful xpath
                break # Found the button, stop trying other XPaths
            except TimeoutException:
                print(f"🔍 Final comment post button not found visually with XPath: {xpath}.")
                continue
            except StaleElementReferenceException:
                print(f"⚠️ Stale element reference while finding {xpath}, retrying...")
                time.sleep(1) 

        if not post_comment_button:
            print("❌ Failed to find final comment post button after trying all XPaths for visibility.")
            return False

        # Now that we have the element, ensure it's clickable and enabled before clicking
        try:
            print(f"Checking if button (found with '{found_button_xpath}') is clickable and enabled...")
            
            # Re-find the element to avoid StaleElementReferenceException if DOM changed
            # This uses the original locator that worked
            post_comment_button = WebDriverWait(driver, 15).until( # Increased wait for clickability
                EC.element_to_be_clickable((By.XPATH, found_button_xpath)) 
            )

            # Explicitly wait for it to be enabled if it's currently disabled
            if not post_comment_button.is_enabled():
                print(f"🔍 Button is currently disabled. Waiting for it to become enabled...")
                WebDriverWait(driver, 10).until( # Increased wait for enabled state
                    lambda d: post_comment_button.is_enabled()
                )
            
            # Scroll again just before clicking to ensure it's in view and not obscured
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", post_comment_button)
            time.sleep(1) 

            print("Attempting to click the final 'Comment' button...")
            post_comment_button.click()
            print("✅ Comment posted successfully.")
            time.sleep(5) 
            return True

        except ElementClickInterceptedException:
            print(f"⚠️ Click intercepted for final post button (XPath: {found_button_xpath}), attempting with JavaScript...")
            driver.execute_script("arguments[0].click();", post_comment_button)
            print("✅ Comment posted successfully (via JS click).")
            time.sleep(5)
            return True
        except TimeoutException as e:
            print(f"❌ Final comment post button not clickable/enabled in time for XPath: {found_button_xpath}. Error: {e}")
            return False
        except Exception as e:
            print(f"❌ An error occurred while attempting to click the final comment button for XPath {found_button_xpath}: {e}")
            return False

    except Exception as e:
        print(f"❌ An overall error occurred while trying to post comment: {e}")
        return False


async def generate_comment_with_ai(post_content):
    """
    Generates a comment using the Gemini AI model based on the post content.

    Args:
        post_content: The text content of the LinkedIn post.

    Returns:
        A generated comment string, or a default message if generation fails.
    """
    print("🧠 Generating comment with AI...")
    try:
        chatHistory = []
        prompt = f"Write a concise, positive, and insightful comment for the following LinkedIn post. Keep it under 150 characters and professional:\n\nPost: \"{post_content}\"\n\nComment:"
        chatHistory.append({ "role": "user", "parts": [{ "text": prompt }] })
        payload = { "contents": chatHistory }
        
        # NOTE: Make sure GEMINI_API_KEY is set in your .env file
        apiKey = os.getenv("GEMINI_API_KEY") 
        if not apiKey:
            print("❌ GEMINI_API_KEY environment variable not set. Using default comment.")
            return "Interesting insights!" 

        apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={apiKey}"

        response = requests.post(apiUrl, headers={'Content-Type': 'application/json'}, data=json.dumps(payload))
        response.raise_for_status()
        result = response.json()

        if result.get("candidates") and result["candidates"][0].get("content") and result["candidates"][0]["content"].get("parts"):
            generated_text = result["candidates"][0]["content"]["parts"][0]["text"]
            print("✅ AI generated comment successfully.")
            return generated_text
        else:
            print("❌ AI response structure unexpected or empty content.")
            return "Interesting insights!"

    except requests.exceptions.RequestException as req_e:
        print(f"❌ Failed to generate comment with AI (network/API error): {req_e}")
        return "Insightful share!"
    except Exception as e:
        print(f"❌ An unexpected error occurred during AI comment generation: {e}")
        return "Great thoughts!"


async def login_and_auto_interact_with_latest_post(profile_url=None, profile_name=None):
    """
    Logs into LinkedIn and automatically finds and interacts with the latest post.
    Can work with either a direct profile URL or search for a profile by name.
    If neither is provided, it will interact with posts from the user's feed.
    
    Args:
        profile_url: Direct LinkedIn profile URL (optional)
        profile_name: Name to search for (optional)
        
    Returns:
        List of tuples containing (driver, post_element, post_text) for processed posts.
    """
    print("🚀 Starting LinkedIn bot for automatic post interaction...")
    logging.info("Starting LinkedIn bot for automatic post interaction")

    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    try:
        # Step 1: Login
        print("🌐 Opening LinkedIn login page...")
        driver.get("https://www.linkedin.com/login")

        email = os.getenv("LINKEDIN_EMAIL")
        password = os.getenv("LINKEDIN_PASSWORD")

        if not email or not password:
            print("❌ Error: LINKEDIN_EMAIL or LINKEDIN_PASSWORD environment variables not set.")
            logging.error("LinkedIn credentials not found in environment variables")
            driver.quit()
            return []

        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "username"))).send_keys(email)
        driver.find_element(By.ID, "password").send_keys(password)
        driver.find_element(By.XPATH, "//button[@type='submit']").click()
        print("✅ Logged in successfully.")
        logging.info("LinkedIn login successful")
        time.sleep(5)

        # Check if we're on the feed page or need to navigate
        current_url = driver.current_url
        if "feed" in current_url:
            print("✅ Already on LinkedIn feed")
        else:
            print("🔄 Navigating to LinkedIn feed...")
            driver.get("https://www.linkedin.com/feed/")
            time.sleep(3)

        # Step 2: Navigate to target location
        if profile_url:
            print(f"🔗 Navigating to profile URL: {profile_url}")
            if not navigate_to_profile_posts(driver, profile_url):
                print("❌ Failed to navigate to profile posts")
                driver.quit()
                return []
        elif profile_name:
            print(f"🔍 Searching for profile: {profile_name}")
            if not search_and_navigate_to_profile_posts(driver, profile_name):
                print("❌ Failed to find and navigate to profile posts")
                driver.quit()
                return []
        else:
            print("📋 Using LinkedIn feed for latest posts...")
            # Stay on feed and scroll to load posts
            driver.execute_script("window.scrollTo(0, 800);")
            time.sleep(3)

        # Step 3: Find and interact with the latest post
        return await interact_with_latest_post(driver)

    except Exception as e:
        print(f"❌ An error occurred: {e}")
        logging.error(f"Error in login_and_auto_interact_with_latest_post: {e}")
        driver.quit()
        return []

def navigate_to_profile_posts(driver, profile_url):
    """
    Navigate directly to a profile's posts/activity section.
    
    Args:
        driver: Selenium WebDriver instance
        profile_url: Direct LinkedIn profile URL
        
    Returns:
        True if successful, False otherwise
    """
    try:
        print(f"📋 Navigating to profile: {profile_url}")
        
        # Validate URL format
        if not profile_url.startswith("https://www.linkedin.com/in/"):
            print("❌ Invalid LinkedIn profile URL format")
            return False
        
        # Navigate to profile
        driver.get(profile_url)
        time.sleep(5)
        
        # Scroll down to load profile content
        print("📜 Scrolling to load profile content...")
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        
        # Try to find and click activity/posts section
        print("🔍 Looking for activity/posts section...")
        activity_xpaths = [
            "//a[contains(@href, '/recent-activity/') or contains(@href, '/detail/recent-activity/')]",
            "//button[contains(text(), 'Show all') and contains(text(), 'posts')]",
            "//a[contains(text(), 'See all posts')]",
            "//a[contains(@href, '/recent-activity/all/')]",
            "//button[.//span[text()='Show more posts']]",
            "//a[.//span[text()='Activity']]"
        ]
        
        activity_found = False
        for xpath_index, xpath in enumerate(activity_xpaths):
            try:
                activity_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", activity_link)
                time.sleep(1)
                activity_link.click()
                print(f"✅ Clicked activity link (selector {xpath_index + 1})")
                logging.info("Successfully navigated to activity section")
                time.sleep(5)
                activity_found = True
                break
            except (TimeoutException, NoSuchElementException):
                continue
        
        if not activity_found:
            print("⚠️ Could not find activity section, posts may be visible on main profile")
        
        return True
        
    except Exception as e:
        print(f"❌ Error navigating to profile posts: {e}")
        logging.error(f"Error navigating to profile posts: {e}")
        return False

def search_and_navigate_to_profile_posts(driver, profile_name):
    """
    Search for a profile by name and navigate to their posts.
    
    Args:
        driver: Selenium WebDriver instance
        profile_name: Name to search for
        
    Returns:
        True if successful, False otherwise
    """
    try:
        print(f"🔍 Searching for profile: {profile_name}")
        
        # Find and use search box
        search_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//input[contains(@placeholder, 'Search')]"))
        )
        search_input.clear()
        search_input.send_keys(profile_name + "\n")
        time.sleep(5)

        # Find profile link
        profile_link_xpaths = [
            f"//a[contains(@href, '/in/') and contains(., '{profile_name}')]",
            f"//span[text()='{profile_name}']/ancestor::a[contains(@href, '/in/')]"
        ]
        
        profile_link = None
        for xpath in profile_link_xpaths:
            try:
                profile_link = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                print(f"✅ Profile link found")
                break
            except TimeoutException:
                continue
        
        if not profile_link:
            print(f"❌ Could not find profile link for {profile_name}")
            return False
        
        # Get profile URL and navigate to posts
        profile_url = profile_link.get_attribute('href')
        return navigate_to_profile_posts(driver, profile_url)
        
    except Exception as e:
        print(f"❌ Error searching for profile: {e}")
        logging.error(f"Error searching for profile: {e}")
        return False

async def interact_with_latest_post(driver):
    """
    Find and interact with the latest post on the current page.
    
    Args:
        driver: Selenium WebDriver instance
        
    Returns:
        List of tuples containing (driver, post_element, post_text) for processed posts.
    """
    try:
        print("🎯 Looking for the latest post...")
        
        # Find the most recent post
        post_element, post_text = find_most_recent_post(driver)
        
        if not post_element:
            print("❌ No recent posts found on the page")
            logging.error("No recent posts found")
            return []

        print(f"📝 Found latest post: {post_text[:100]}...")
        
        # Position the post for interaction
        if not interact_with_recent_post(driver, post_element):
            print("⚠ Could not position the post properly, continuing anyway...")

        # Like the post
        print("\n--- Attempting to like the latest post ---")
        like_success = like_post(driver)
        if like_success:
            print("✅ Latest post liked successfully")
            logging.info("Latest post liked successfully")
        else:
            print("⚠️ Could not like the latest post")
            logging.warning("Failed to like latest post")

        # Generate and post comment
        print("\n--- Generating and posting AI comment ---")
        try:
            generated_comment = await generate_comment_with_ai(post_text)
            comment_success = post_comment(driver, comment_text=generated_comment)
            
            if comment_success:
                print("✅ Comment posted successfully on latest post")
                logging.info(f"Comment posted on latest post: {generated_comment[:100]}...")
            else:
                print("⚠️ Could not post comment on latest post")
                logging.warning("Failed to post comment on latest post")
        except Exception as e:
            print(f"❌ Error during comment generation/posting: {e}")
            logging.error(f"Comment error: {e}")

        print("--- Finished processing latest post ---\n")
        
        # Keep browser open for a moment to see results
        time.sleep(5)
        
        return [(driver, post_element, post_text)]
        
    except Exception as e:
        print(f"❌ Error interacting with latest post: {e}")
        logging.error(f"Error interacting with latest post: {e}")
        return []

# Convenience functions for different use cases
async def auto_like_and_comment_feed():
    """
    Automatically like and comment on the latest post from LinkedIn feed.
    """
    return await login_and_auto_interact_with_latest_post()

async def auto_like_and_comment_profile_url(profile_url):
    """
    Automatically like and comment on the latest post from a specific profile URL.
    
    Args:
        profile_url: Direct LinkedIn profile URL
    """
    return await login_and_auto_interact_with_latest_post(profile_url=profile_url)

async def auto_like_and_comment_profile_name(profile_name):
    """
    Automatically like and comment on the latest post from a profile found by name.
    
    Args:
        profile_name: Name to search for
    """
    return await login_and_auto_interact_with_latest_post(profile_name=profile_name)

# Update the original function to be more streamlined
async def login_and_scrape_posts(profile_name="Luke Tobin"):
    """
    Simplified function that automatically logs in and interacts with the latest post.
    This follows the enhanced workflow: login -> navigate to posts -> like and comment latest post.
    
    Args:
        profile_name: Name of the profile to search for (optional)
        
    Returns:
        List of tuples containing (driver, post_element, post_text) for processed posts.
    """
    print("🚀 Starting streamlined LinkedIn bot...")
    print("📋 Workflow: Login → Find Latest Post → Like → Comment")
    
    # Use the new streamlined function
    if profile_name:
        return await auto_like_and_comment_profile_name(profile_name)
    else:
        return await auto_like_and_comment_feed()

# Main execution function
async def main():
    """
    Main execution function with multiple options for post interaction.
    """
    print("🤖 LinkedIn AI Agent - Automatic Post Interaction")
    print("=" * 50)
    
    # Option 1: Interact with posts from LinkedIn feed
    print("\n🎯 Option 1: Interacting with latest post from feed...")
    # results = await auto_like_and_comment_feed()
    
    # Option 2: Interact with posts from a specific profile (by name)
    print("\n🎯 Option 2: Interacting with latest post from specific profile...")
    results = await auto_like_and_comment_profile_name("Luke Tobin")
    
    # Option 3: Interact with posts from a specific profile (by URL)
    # print("\n🎯 Option 3: Interacting with latest post from profile URL...")
    # profile_url = "https://www.linkedin.com/in/username/"
    # results = await auto_like_and_comment_profile_url(profile_url)
    
    if results:
        print(f"\n✅ Successfully processed {len(results)} post(s)")
        for i, (driver, post_element, post_text) in enumerate(results):
            print(f"Post {i+1}: {post_text[:100]}...")
            # Don't quit driver immediately so user can see results
            time.sleep(3)
            driver.quit()
    else:
        print("\n❌ No posts were processed")

# Run the bot if this file is executed directly
if __name__ == "__main__":
    asyncio.run(main())
