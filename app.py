"""
LinkedIn Post Generator — Slack Bot
Uses Slack Bolt (Socket Mode) for real-time interaction.

Commands:
  /linkedin andrew [optional brief]   — generate posts for Andrew Liu
  /linkedin sai [optional brief]      — generate posts for Sai Alluri

Iteration:
  After posts are delivered in a thread, reply with feedback
  (e.g. "2 — make it shorter and punchier") and the bot refines.
"""

import os
import logging
import threading
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from generator import generate_posts, refine_post

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = App(token=os.environ["SLACK_BOT_TOKEN"])

# In-memory store: thread_ts -> {"person": str, "history": list[dict]}
# For production, swap this for Redis or a simple SQLite DB.
thread_sessions: dict[str, dict] = {}


# ─── Slash command: /linkedin ────────────────────────────────────────────────

@app.command("/linkedin")
def handle_linkedin_command(ack, body, say, logger):
    ack()  # Acknowledge immediately (Slack requires < 3s)

    text = body.get("text", "").strip()
    channel_id = body["channel_id"]
    user_id = body["user_id"]

    # Parse: /linkedin [andrew|sai] [optional brief]
    parts = text.split(maxsplit=1)
    if not parts:
        say("Usage: `/linkedin andrew` or `/linkedin sai [optional brief]`")
        return

    person = parts[0].lower()
    brief = parts[1] if len(parts) > 1 else ""

    if person not in ("andrew", "sai"):
        say(f"Unknown person `{person}`. Use `andrew` or `sai`.\nExample: `/linkedin andrew had a great operator call this week`")
        return

    # Post a loading message immediately so the user has feedback
    loading_msg = say(
        text=f":hourglass_flowing_sand: Generating LinkedIn post options for *{person.capitalize()}*... (this takes ~20 seconds)",
        channel=channel_id,
    )
    thread_ts = loading_msg["ts"]

    # Run generation in a background thread so we don't block the Socket Mode connection
    def run_generation():
        try:
            posts = generate_posts(person=person, brief=brief)
        except Exception as e:
            logger.error(f"Error generating posts: {e}")
            app.client.chat_update(
                channel=channel_id,
                ts=thread_ts,
                text=f":x: Something went wrong generating posts. Error: {str(e)[:200]}",
            )
            return

        # Store session keyed by thread_ts for later refinement
        thread_sessions[thread_ts] = {
            "person": person,
            "history": [
                {"role": "assistant", "content": posts},
            ],
        }

        # Replace loading message with the generated posts
        app.client.chat_update(
            channel=channel_id,
            ts=thread_ts,
            text=f"*LinkedIn post options for {person.capitalize()}* (generated for <@{user_id}>)\n\n{posts}",
        )

        logger.info(f"Generated posts for {person}, thread_ts={thread_ts}")

    threading.Thread(target=run_generation, daemon=True).start()


# ─── Thread reply handler ─────────────────────────────────────────────────────

@app.event("message")
def handle_message_reply(event, say, logger):
    """
    Listen for replies in threads where we've generated posts.
    Ignores bot messages and messages outside known threads.
    """
    # Skip bot messages
    if event.get("bot_id") or event.get("subtype"):
        return

    thread_ts = event.get("thread_ts")
    if not thread_ts:
        return  # Not a thread reply

    session = thread_sessions.get(thread_ts)
    if not session:
        return  # Not one of our threads

    user_message = event.get("text", "").strip()
    if not user_message:
        return

    channel_id = event["channel"]
    person = session["person"]

    # Append user's feedback to history
    session["history"].append({"role": "user", "content": user_message})

    # Post a loading indicator in the thread immediately
    loading = app.client.chat_postMessage(
        channel=channel_id,
        thread_ts=thread_ts,
        text=":pencil2: Refining...",
    )
    loading_ts = loading["ts"]

    def run_refinement():
        try:
            refined = refine_post(person=person, thread_history=session["history"])
        except Exception as e:
            logger.error(f"Error refining post: {e}")
            app.client.chat_update(
                channel=channel_id,
                ts=loading_ts,
                text=f":x: Something went wrong. Error: {str(e)[:200]}",
            )
            return

        # Append assistant response to history for next round of feedback
        session["history"].append({"role": "assistant", "content": refined})

        # Replace loading message with refined post
        app.client.chat_update(
            channel=channel_id,
            ts=loading_ts,
            text=refined,
        )

        logger.info(f"Refined post for {person}, thread_ts={thread_ts}")

    threading.Thread(target=run_refinement, daemon=True).start()


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    logger.info("LinkedIn bot is running in Socket Mode...")
    handler.start()
