"""Chat in the terminal: python cli.py"""
from app import bot


def main():
    print(f"{bot.info['name']} assistant. Type 'quit' to exit.\n")
    context = {}
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() in {"quit", "exit"}:
            break
        reply = bot.reply(message, context)
        context = reply.context or context
        print(f"Bot: {reply.answer}\n")


if __name__ == "__main__":
    main()
