# LinkedIn Post Generator — Slack Bot

Generates 3–5 LinkedIn post options for Andrew Liu and Sai Alluri on demand. Supports real-time back-and-forth refinement in Slack threads.

---

## How it works

1. Andrew or Sai (or you) types `/linkedin andrew` or `/linkedin sai` in any Slack channel the bot is in
2. Bot generates 3–5 post options (mix of short and long form) in ~20 seconds
3. Reply in the thread with feedback — e.g. `"2 — make it shorter"` or `"I like 3 but change the opening"`
4. Bot refines and replies instantly
5. Repeat until the post is ready to copy-paste into LinkedIn

---

## Setup (one-time, ~20 minutes)

### Step 1: Create a Slack App

1. Go to [https://api.slack.com/apps](https://api.slack.com/apps) → **Create New App** → **From scratch**
2. Name it `LinkedIn Bot` (or whatever you want), select your Momos workspace

### Step 2: Enable Socket Mode

1. In the left sidebar → **Socket Mode** → toggle **Enable Socket Mode** ON
2. It will prompt you to create an App-Level Token
3. Give it the scope `connections:write`, name it anything (e.g. `socket-token`)
4. Copy the token — it starts with `xapp-` — save it as `SLACK_APP_TOKEN`

### Step 3: Add Bot Token Scopes

1. Left sidebar → **OAuth & Permissions** → scroll to **Bot Token Scopes**
2. Add these scopes:
   - `chat:write`
   - `channels:history`
   - `groups:history`
   - `im:history`
   - `mpim:history`
   - `commands`

### Step 4: Add the Slash Command

1. Left sidebar → **Slash Commands** → **Create New Command**
2. Fill in:
   - Command: `/linkedin`
   - Request URL: `https://placeholder.com` (Socket Mode doesn't use this, but Slack requires it — any URL works)
   - Short Description: `Generate LinkedIn post options`
   - Usage Hint: `[andrew|sai] [optional brief]`
3. Save

### Step 5: Subscribe to Events

1. Left sidebar → **Event Subscriptions** → toggle **Enable Events** ON
2. Under **Subscribe to bot events**, add:
   - `message.channels`
   - `message.groups`
   - `message.im`
3. Save

### Step 6: Install the App

1. Left sidebar → **Install App** → **Install to Workspace**
2. Copy the **Bot User OAuth Token** (starts with `xoxb-`) — save it as `SLACK_BOT_TOKEN`

### Step 7: Invite the bot to channels

In any Slack channel where Andrew/Sai want to use it, type `/invite @LinkedIn Bot`

---

## Running the bot

### Local (easiest to start)

```bash
# Clone / download the bot files
cd linkedin-slack-bot

# Copy env file and fill in your tokens
cp .env.example .env
# Edit .env with your SLACK_BOT_TOKEN, SLACK_APP_TOKEN, ANTHROPIC_API_KEY

# Install dependencies
pip install -r requirements.txt

# Run
python app.py
```

The bot runs as long as your terminal is open. For always-on hosting, see below.

### Always-on hosting (Railway — free tier)

1. Push the folder to a GitHub repo
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Set the three environment variables in Railway's dashboard
4. Set the start command to `python app.py`
5. Deploy — Railway keeps it running 24/7

---

## Usage examples

```
/linkedin andrew
/linkedin sai
/linkedin andrew had a great call with a 500-location brand about laggard lift
/linkedin sai new data this week on recovery rates — use that angle
```

**Thread refinement:**
```
Bot: [posts 5 options]
You: "3 — love the angle but make the opening line less long"
Bot: [refined version]
You: "perfect"
```

---

## Improving the bot over time

The voice and content quality lives in `personas.py`. To improve Andrew or Sai's output:

- Edit their persona prompts with more style guidance or bad examples to avoid
- Add new theme areas as their content strategy evolves
- Update `RSS_FEEDS` in `generator.py` to add/remove news sources

The goal is 85% post quality — good enough that Andrew and Sai can pick and post with minimal edits. Refine the personas iteratively based on what they reject and why.

---

## Files

```
linkedin-slack-bot/
  app.py           # Slack bot — slash command + thread reply handler
  generator.py     # Claude API calls — post generation + refinement
  personas.py      # Andrew and Sai voice definitions
  requirements.txt
  .env.example
  README.md
```
