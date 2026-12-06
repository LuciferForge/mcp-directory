# Protodex Telegram Bot (`@protodex_bot`) Setup Guide

Powered by Telegram's December 2026 AI Bot features (**Guest AI Bots** + **Bot-to-Bot Communication**) and Protodex's live `/v1/` edge APIs.

## 1. Create & Configure in `@BotFather`
1. Open `@BotFather` on Telegram and run `/newbot` (e.g. `Protodex Agent Bot`, username `protodex_ai_bot`).
2. Enable the new AI Bot settings in `@BotFather` -> `/mybots` -> **Bot Settings**:
   - **Allow Groups**: Enabled
   - **Guest Mode**: Enabled *(allows anyone to `@mention` your bot in any Telegram group without adding it)*
   - **Bot-to-Bot Communication**: Enabled *(allows other Telegram AI agents to query your bot)*
3. Set your token in `C:\Users\ManjunathG\Documents\Clawd\.env` (or shell env):
   ```env
   PROTODEX_TELEGRAM_TOKEN=your_botfather_token_here
   ```

## 2. Run the Bot
Zero `pip install` dependencies required — pure Python 3:
```bash
python bots/protodex_telegram_bot.py
```

## 3. Connect to Your Profile (Optional)
In Telegram mobile/desktop: **Settings > Chat Automation** -> connect your bot to reply to inbound non-contact inquiries automatically.
