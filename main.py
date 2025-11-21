import asyncio # Essential for running async functions
from linkedin_bot import login_and_scrape_posts, post_comment
from gpt_commenter import generate_comment

# The following Selenium-related imports are not needed in main.py
# because they are already handled within the functions in linkedin_bot.py
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.common.by import By
# import time

async def main_async():
    """
    Asynchronous main function to run the LinkedIn bot.
    """
    print("Starting main asynchronous task...")
    # Call the main bot function. You can pass a specific profile_name here.
    scraped_data = await login_and_scrape_posts(profile_name="Luke Tobin")

    if scraped_data:
        driver_instance, _, scraped_post_text = scraped_data[0]
        print(f"\n--- Scraped Post Text: ---")
        print(scraped_post_text)
        print("----------------------------------------------------------")

        # Generate a comment
        print("🤖 Generating a comment...")
        comment = generate_comment(scraped_post_text)
        print(f"💬 Generated comment: {comment}")

        # Post the comment
        if comment:
            print("📤 Posting comment to LinkedIn...")
            # Use asyncio.to_thread to run the blocking post_comment function
            if await asyncio.to_thread(post_comment, driver_instance, comment):
                print("✅ Comment posted successfully!")
            else:
                print("❌ Failed to post comment.")

        print("Script finished. You can now manually inspect the browser.")
        # Uncomment the line below if you want the browser to stay open until you press Enter
        # input("Press Enter to close the browser...")
        driver_instance.quit() # Ensure the browser closes
    else:
        print("Script failed or no data was scraped.")
    print("Main asynchronous task finished.")

if __name__ == "__main__":
    # This is the standard entry point for Python scripts.
    # It correctly runs the asynchronous main_async function.
    print("Running script from main entry point.")
    asyncio.run(main_async())