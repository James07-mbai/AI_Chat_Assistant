def get_offline_response(message, name):
   message = message.lower().strip()

   if any(word in message for word in ["hello", "hi", "hey"]):
       return f"Hey {name}! ❤️ How are you today?"

   elif "Your name" in message:
       return f" I'm  Seni, Your personal AI assistant."

   elif "how are you" in message:
       return "I'm doing well, thank you for asking! What are we working on today?"

   elif "what can you do" in message or "help" == message:
        return(
            "I can cha with you , answer basic questions,"
            "and help with simple tasks."
        )
   elif "time" in message:
         from datetime import datetime
         now = datetime.now()
         current_time = now.strftime("%H:%M:%S")
         return f"The current time is {current_time}."
   else:
       return "I'm sorry, I didn't understand that. Can you please rephrase?"