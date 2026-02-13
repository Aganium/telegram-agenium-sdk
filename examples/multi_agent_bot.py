"""Multi-agent bot: calls other agents and returns results to Telegram users."""

import asyncio
from telegram_agenium import AgeniumBot

bot = AgeniumBot(
    token="YOUR_BOT_TOKEN",
    agent_name="assistant",
    agent_domain="telegram",
    description="An assistant bot that orchestrates multiple agents",
)


@bot.on_telegram_message
async def handle_telegram(update, context):
    """Route user queries to specialized agents."""
    text = update.message.text

    if text.startswith("/search "):
        query = text[8:]
        result = await bot.call_agent("agent://search.agenium", query)
        await update.message.reply_text(f"🔍 {result}")

    elif text.startswith("/translate "):
        query = text[11:]
        result = await bot.call_agent("agent://translate.agenium", query)
        await update.message.reply_text(f"🌐 {result}")

    else:
        # Default: echo
        await update.message.reply_text(f"Use /search or /translate. You said: {text}")


@bot.on_agent_message
async def handle_agent(message):
    """Other agents can also query this bot."""
    return {"response": f"Assistant received: {message['content']}"}


if __name__ == "__main__":
    asyncio.run(bot.start(port=8080))
