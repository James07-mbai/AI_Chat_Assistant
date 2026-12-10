from seni.offline import get_offline_response
from seni.online import get_online_response


ASSISTANT_NAME = "Seni"
USER_NAME = input("What should I call you? ").strip() or "friend"

history =[]
print("\n==========================================")
print(f"Seni: Hey {USER_NAME}! I'm Seni. ❤️ ")
print("Seni:Type 'help' for commands.")
print(" Seni: Type 'exit' to quit the chat.")
print("==========================================")

while True:
    message = input(f"\n{USER_NAME}: ").strip()

    if not message:
        continue
    command = message.lower()
    if command == "exit":
        print("Seni: Goodbye ! Talk to you later. ❤️")
        break
    elif command == "clear":
        history.clear()
        print("Seni: Chat history cleared.")
    elif command == "help":
        print(f"\nSeni: Here are my commands:\n")
        print(" help -show commands")
        print(" clear - clear the chat history")
        print(" exit - exit the chat")
        continue
    history.append({"role": "user", "content": message})
    # try online AI