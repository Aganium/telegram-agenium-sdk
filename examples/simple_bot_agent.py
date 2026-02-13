"""Simple example: Telegram bot that also serves as an agent:// endpoint."""

import asyncio
from telegram_agenium import AgeniumBot

bot = AgeniumBot(
    token="YOUR_BOT_TOKEN",
    agent_name="mybot",
    agent_domain="telegram",
    description="A simple bot that echoes messages",
)


@bot.on_telegram_message
async def handle_telegram(update, context):
    """Handle messages from Telegram users."""
    await update.message.reply_text(f"You said: {update.message.text}")


@bot.on_agent_message
async def handle_agent(message):
    """Handle messages from other agents via agent:// protocol."""
    return {"response": f"Bot received: {message['content']}"}


if __name__ == "__main__":
    asyncio.run(bot.start(port=8080))
