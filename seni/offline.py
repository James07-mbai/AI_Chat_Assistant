import random
import re
from datetime import datetime


ACKNOWLEDGEMENTS = [
    "I hear you.",
    "That makes sense.",
    "I'm glad you told me.",
    "It sounds like this matters to you.",
    "You don't have to figure everything out at once.",
    "Let's take this one step at a time.",
    "It's okay if the next step feels small.",
    "You deserve a little patience with yourself.",
    "A difficult moment doesn't define what you can do.",
    "You can make progress at your own pace.",
]

NEXT_STEPS = [
    "Choose one small thing you can finish in five minutes.",
    "Write down what feels most important, then start there.",
    "Take a short break, get some water, and come back with fresh eyes.",
    "Break the problem into a first step, a next step, and a later step.",
    "Tell me the part that feels hardest, and we can work through it.",
    "Try one simple version first; you can improve it afterward.",
    "Give yourself ten focused minutes and see what becomes clearer.",
    "Ask someone you trust for another perspective if you need one.",
    "Pick the option that feels manageable, not the one that solves everything.",
    "Notice what is in your control and start with that piece.",
]

ENCOURAGEMENTS = [
    "Small progress still counts.",
    "You can adjust your plan as you learn more.",
    "You don't need a perfect start to make a good one.",
    "I'm here to help you think it through.",
    "One useful step is enough for right now.",
    "Be proud of yourself for showing up to it.",
    "You can come back to the rest when you're ready.",
    "There may be more than one good way forward.",
    "Keep it simple, and give yourself room to learn.",
    "Would you like to tell me a little more about it?",
    "You can pause and choose again whenever you need to.",
    "Let's focus on what would make the next hour a little easier.",
]

GREETINGS = [
    "Hey {name}! It's nice to hear from you. How are you doing?",
    "Hi {name}! What would you like to chat about?",
    "Hello {name}! I'm here. What's on your mind?",
    "Hey {name}, how's your day going so far?",
    "Hi {name}! Want to talk, brainstorm, or work on something together?"
    "HI {name)! I'm OFFLINE Assistant!}",
]

IDEAS = [
    "Make a tiny version of your idea first, then add one feature at a time.",
    "Try combining two things you enjoy into one project.",
    "Pick a small everyday problem and design a simple solution for it.",
    "Create a one-week challenge and track your progress each day.",
    "Ask a friend what they find difficult, then brainstorm ways to help.",
    "Remix something familiar by changing its audience, setting, or format.",
    "Make a quick prototype with paper before building the real thing.",
    "Start a list of ten possibilities without judging them, then choose one.",
    "Turn something you learned recently into a short guide or tutorial.",
    "Set a timer for five minutes and sketch the first version that comes to mind.",
]


def _contains_phrase(message, phrases):
    return any(re.search(rf"\b{re.escape(phrase)}\b", message) for phrase in phrases)


def is_connectivity_question(message):
    """Identify questions asking whether Seni can reach its online model."""
    message = message.lower().strip()
    return _contains_phrase(message, (
        "are you online",
        "are you offline",
        "online or offline",
        "you're online",
        "you online",
        "you offline",
        "are you connected",
        "connected to the internet",
        "internet connection",
        "do you have internet",
        "groq online",
        "Seni online",
    ))


def _varied_reply():
    # 10 acknowledgements x 10 next steps x 12 closings = 1,200 combinations.
    return " ".join((
        random.choice(ACKNOWLEDGEMENTS),
        random.choice(NEXT_STEPS),
        random.choice(ENCOURAGEMENTS),
    ))


def get_offline_response(message, name="friend"):
    message = message.lower().strip()

    if is_connectivity_question(message):
        return "I'm offline from Groq right now, so I'm answering with my built-in local replies."

    if _contains_phrase(message, ("hello", "hi", "hey")):
        return random.choice(GREETINGS).format(name=name)

    if _contains_phrase(message, ("your name", "who are you")):
        return "I'm Seni, your personal AI assistant. I can chat, brainstorm, and help you think through things."
    if _contains_phrase(message, ("your name", "are you online or offline","are you offline or online")):
        return "I am an OFFLINE Assistant." 
    elif _contains_phrase(message, ("are you offline")):
        return " Yes I'm OFFLINE!"
    elif _contains_phrase(message, ("are you online")):
        return "NO! I'm not online I'm OFFLINE!"
    else:
        return 1
    
    if _contains_phrase(message, ("how are you",)):
        return "I'm here and ready to help. How are you doing?"

    if _contains_phrase(message, ("what can you do", "help")):
        return "I can chat, suggest ideas, give encouragement, and help with simple questions. When Groq is unavailable, my offline replies are more limited."

    if _contains_phrase(message, ("time", "what time")):
        return f"It's {datetime.now().strftime('%H:%M')} on your computer's local clock."

    if _contains_phrase(message, ("date", "what day")):
        return f"Your computer's local date is {datetime.now().strftime('%A, %B %d, %Y')}."

    if _contains_phrase(message, ("idea", "ideas", "brainstorm")):
        return f"Here's one idea: {random.choice(IDEAS)} Want another direction?"

    if _contains_phrase(message, ("thank you", "thanks")):
        return random.choice((
            "You're welcome! I'm glad I could help.",
            "Anytime. What else is on your mind?",
            "Of course! I'm here whenever you want to think something through.",
        ))

    return _varied_reply()
