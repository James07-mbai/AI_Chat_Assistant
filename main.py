# Queue passes replies safely from the background thread to the Tkinter window.
import json
import math
import queue
import threading
import tkinter as tk
import uuid
from pathlib import Path
from tkinter import messagebox, ttk

from seni.offline import get_offline_response, is_connectivity_question
from seni.online import reply


# Shared colors keep the sidebar, chat, and message bubbles visually consistent.
BG = "#f7f8fc"
SIDEBAR = "#f0f2f8"
TEXT = "#151821"
MUTED = "#4f5663"
ACCENT = "#5268d8"
USER_BUBBLE = "#e5eaff"
WHITE = "#ffffff"


def rounded_rectangle_points(x1, y1, x2, y2, radius):
    """Build sampled corner points for a rounded Tkinter canvas shape."""
    points = []
    corners = (
        (x2 - radius, y1 + radius, 270),
        (x2 - radius, y2 - radius, 0),
        (x1 + radius, y2 - radius, 90),
        (x1 + radius, y1 + radius, 180),
    )
    for center_x, center_y, start_angle in corners:
        for step in range(7):
            angle = math.radians(start_angle + step * 15)
            points.extend((
                center_x + radius * math.cos(angle),
                center_y + radius * math.sin(angle),
            ))
    return points


class SeniChatApp:
    def __init__(self, root):
        """Set up the app state and build the main window."""
        self.root = root
        self.root.title("Seni")
        self.root.geometry("1080x720")
        self.root.minsize(780, 560)
        self.root.configure(bg=BG)

        self.history = []
        self.conversations_file = Path(__file__).with_name("chat_history.json")
        self.conversations = self.load_conversations()
        self.active_conversation_id = None
        self.responses = queue.Queue()
        self.user_name = "friend"
        self.welcome = None

        self._build_sidebar()
        self._build_chat_area()
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel)
        self.root.bind_all("<Button-5>", self._on_mousewheel)
        self.show_welcome()
        self.root.after(100, self.check_for_response)

    def _build_sidebar(self):
        """Create the left panel with the app name and New chat button."""
        self.sidebar = tk.Frame(self.root, bg=SIDEBAR, width=245)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=SIDEBAR)
        brand.pack(fill=tk.X, padx=22, pady=(24, 28))

      
        tk.Label(
            brand,
            text="Seni",
            font=("Segoe UI", 20, "bold"),
            fg=TEXT,
            bg=SIDEBAR,
        ).pack(side=tk.LEFT)

        self.new_chat_button = tk.Button(
            self.sidebar,
            text="New chat",
            command=self.clear_chat,
            anchor="w",
            font=("Segoe UI", 10, "bold"),
            fg="#3949ab",
            bg="#e2e7fa",
            activebackground="#d5dcf6",
            relief=tk.FLAT,
            padx=15,
            pady=11,
            cursor="hand2",
        )
        self.new_chat_button.pack(fill=tk.X, padx=14)

        tk.Label(
            self.sidebar,
            text="YOUR SPACE",
            font=("Segoe UI", 8, "bold"),
            fg=MUTED,
            bg=SIDEBAR,
            anchor="w",
        ).pack(fill=tk.X, padx=22, pady=(30, 8))
        tk.Label(
            self.sidebar,
            text="A calm place to think,\nplan, and get inspired.",
            justify=tk.LEFT,
            font=("Segoe UI", 10),
            fg=MUTED,
            bg=SIDEBAR,
            anchor="nw",
        ).pack(fill=tk.X, padx=22)

        tk.Label(
            self.sidebar,
            text="RECENT CHATS",
            font=("Segoe UI", 8, "bold"),
            fg=MUTED,
            bg=SIDEBAR,
            anchor="w",
        ).pack(fill=tk.X, padx=22, pady=(24, 8))

        history_wrap = tk.Frame(self.sidebar, bg=SIDEBAR)
        history_wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.history_canvas = tk.Canvas(
            history_wrap, bg=SIDEBAR, highlightthickness=0, borderwidth=0
        )
        history_scrollbar = ttk.Scrollbar(
            history_wrap, orient="vertical", command=self.history_canvas.yview
        )
        self.history_canvas.configure(yscrollcommand=history_scrollbar.set)
        history_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.history_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.history_list = tk.Frame(self.history_canvas, bg=SIDEBAR)
        self.history_list_window = self.history_canvas.create_window(
            (0, 0), window=self.history_list, anchor="nw"
        )
        self.history_list.bind(
            "<Configure>",
            lambda _event: self.history_canvas.configure(
                scrollregion=self.history_canvas.bbox("all")
            ),
        )
        self.history_canvas.bind(
            "<Configure>",
            lambda event: self.history_canvas.itemconfigure(
                self.history_list_window, width=event.width
            ),
        )
        self.refresh_history_list()

        self.clear_all_button = tk.Button(
            self.sidebar,
            text="Clear all chats",
            command=self.clear_all_chats,
            anchor="w",
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=SIDEBAR,
            activebackground="#f5dede",
            relief=tk.FLAT,
            padx=10,
            pady=8,
            cursor="hand2",
        )
        self.clear_all_button.pack(fill=tk.X, padx=12, pady=(0, 8))

        footer = tk.Frame(self.sidebar, bg=SIDEBAR)
        footer.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=18)
        tk.Label(
            footer,
            text="S",
            font=("Segoe UI", 11, "bold"),
            fg=WHITE,
            bg=ACCENT,
            width=3,
            height=1,
        ).pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(
            footer,
            text="Groq AI\nLocal replies if offline",
            justify=tk.LEFT,
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=SIDEBAR,
        ).pack(side=tk.LEFT)

    def _build_chat_area(self):
        """Create the conversation view, status line, and message composer."""
        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        header = tk.Frame(self.main, bg=BG, height=68)
        header.pack(fill=tk.X, padx=34, pady=(9, 0))
        header.pack_propagate(False)
        tk.Label(
            header,
            text="Seni",
            font=("Segoe UI", 13, "bold"),
            fg=TEXT,
            bg=BG,
        ).pack(side=tk.LEFT, anchor="center")
        tk.Label(
            header,
            text="AI companion",
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=BG,
        ).pack(side=tk.LEFT, padx=(10, 0), anchor="center")

        conversation = tk.Frame(self.main, bg=BG)
        conversation.pack(fill=tk.BOTH, expand=True, padx=26)

        self.canvas = tk.Canvas(
            conversation,
            bg=BG,
            highlightthickness=0,
            borderwidth=0,
        )
        scrollbar = ttk.Scrollbar(
            conversation,
            orient="vertical",
            command=self.canvas.yview,
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # The canvas makes the conversation scroll when it grows taller than the window.
        self.messages_frame = tk.Frame(self.canvas, bg=BG)
        self.messages_window = self.canvas.create_window(
            (0, 0), window=self.messages_frame, anchor="nw"
        )
        self.messages_frame.bind("<Configure>", self._on_messages_configure)
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.messages_window, width=event.width
            ),
        )

        self.status = tk.Label(
            self.main,
            text="Ready",
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=BG,
            anchor="w",
        )
        self.status.pack(fill=tk.X, padx=42, pady=(2, 5))

        composer_wrap = tk.Frame(self.main, bg=BG)
        composer_wrap.pack(fill=tk.X, padx=34, pady=(0, 24))
        # Draw a rounded composer background and place the input controls on it.
        self.composer = tk.Canvas(
            composer_wrap,
            height=62,
            bg=BG,
            highlightthickness=0,
            borderwidth=0,
        )
        self.composer.pack(fill=tk.X)
        self.composer_shape = self.composer.create_polygon(
            *rounded_rectangle_points(2, 2, 700, 60, 26),
            fill=WHITE,
            outline="#dfe2eb",
            width=1,
        )

        self.message_entry = tk.Entry(
            self.composer,
            font=("Segoe UI", 11),
            fg=MUTED,
            bg=WHITE,
            relief=tk.FLAT,
            borderwidth=0,
            highlightthickness=0,
        )
        # The placeholder is cleared on focus so it is never sent as a message.
        self.placeholder = "Message Seni..."
        self.message_entry.insert(0, self.placeholder)
        self.entry_window = self.composer.create_window(
            22, 31, window=self.message_entry, anchor="w", width=500, height=38
        )
        self.message_entry.bind("<FocusIn>", self._clear_placeholder)
        self.message_entry.bind("<FocusOut>", self._show_placeholder)
        self.message_entry.bind("<Return>", self.send_message)

        # Draw the circular send control inside the rounded composer.
        self.send_enabled = True
        self.send_circle = self.composer.create_oval(
            0, 0, 40, 40, fill=ACCENT, outline="", tags="send"
        )
        self.send_arrow = self.composer.create_text(
            0, 0, text="\u2191", font=("Segoe UI", 17, "bold"),
            fill=WHITE, tags="send"
        )
        self.composer.tag_bind("send", "<Button-1>", self.send_message)
        self.composer.configure(cursor="hand2")
        self.composer.bind("<Configure>", self._resize_composer)
        tk.Label(
            composer_wrap,
            text="Seni can make mistakes. Check important information.",
            font=("Segoe UI", 8),
            fg="#626977",
            bg=BG,
        ).pack(pady=(8, 0))

    def show_welcome(self):
        """Show the greeting and clickable example prompts in an empty chat."""
        self.welcome = tk.Frame(self.messages_frame, bg=BG)
        self.welcome.pack(fill=tk.X, pady=(105, 20))

       
        tk.Label(
            self.welcome,
            text="Hi, I'm Seni",
            font=("Segoe UI", 27, "bold"),
            fg=TEXT,
            bg=BG,
        ).pack(pady=(5, 3))
        tk.Label(
            self.welcome,
            text="What would you like to talk about today?",
            font=("Segoe UI", 12),
            fg=MUTED,
            bg=BG,
        ).pack(pady=(0, 24))

        suggestions = tk.Frame(self.welcome, bg=BG)
        suggestions.pack()
        for label, prompt in (
            ("Help me get motivated", "Help me get motivated today."),
            ("Think of some ideas", "Help me brainstorm some ideas."),
            ("Explain something", "Can you explain something to me?"),
        ):
            tk.Button(
                suggestions,
                text=label,
                command=lambda value=prompt: self.use_suggestion(value),
                font=("Segoe UI", 9),
                fg="#4656a5",
                bg=WHITE,
                activebackground="#edf0ff",
                relief=tk.FLAT,
                padx=12,
                pady=10,
                cursor="hand2",
            ).pack(side=tk.LEFT, padx=5, pady=4)

    def _clear_placeholder(self, _event=None):
        """Remove the input hint as soon as the user focuses the input field."""
        if self.message_entry.get() == self.placeholder:
            self.message_entry.delete(0, tk.END)
            self.message_entry.configure(fg="#000000")

    def _resize_composer(self, event):
        """Resize the rounded outline and align the input and circular Send control."""
        self.composer.coords(
            self.composer_shape,
            *rounded_rectangle_points(2, 2, event.width - 2, event.height - 2, 26),
        )
        self.composer.coords(self.entry_window, 22, event.height / 2)
        self.composer.itemconfigure(
            self.entry_window,
            width=max(80, event.width - 100),
            height=38,
        )

        button_x = event.width - 33
        button_y = event.height / 2
        self.composer.coords(
            self.send_circle,
            button_x - 21,
            button_y - 21,
            button_x + 21,
            button_y + 21,
        )
        self.composer.coords(self.send_arrow, button_x, button_y - 2)

    def _show_placeholder(self, _event=None):
        """Restore the input hint only when the empty field loses focus."""
        if not self.message_entry.get().strip():
            self.message_entry.delete(0, tk.END)
            self.message_entry.insert(0, self.placeholder)
            self.message_entry.configure(fg=MUTED)

    def use_suggestion(self, prompt):
        """Put a suggested prompt in the input and send it like a normal message."""
        self._clear_placeholder()
        self.message_entry.delete(0, tk.END)
        self.message_entry.insert(0, prompt)
        self.send_message()

    def _remove_welcome(self):
        """Hide the welcome panel once the conversation begins."""
        if self.welcome is not None:
            self.welcome.destroy()
            self.welcome = None

    def _on_messages_configure(self, _event=None):
        """Update the scroll area when the conversation changes size."""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _scroll_to_bottom(self):
        """Show the newest message after Tkinter has finished laying it out."""
        self.canvas.yview_moveto(1.0)

    def _on_mousewheel(self, event):
        """Scroll whichever chat canvas is under the mouse pointer."""
        widget = event.widget
        target_canvas = None
        while widget is not None:
            if widget is self.canvas or widget is self.history_canvas:
                target_canvas = widget
                break
            widget = getattr(widget, "master", None)

        if target_canvas is None:
            return
        if getattr(event, "num", None) == 4:
            units = -3
        elif getattr(event, "num", None) == 5:
            units = 3
        else:
            delta = getattr(event, "delta", 0)
            units = -int(delta / 120) if delta else 0
            if delta and units == 0:
                units = -1 if delta > 0 else 1
        if units:
            target_canvas.yview_scroll(units, "units")
            return "break"

    def add_message(self, speaker, text, is_user=False):
        """Add one message bubble and scroll down to the newest message."""
        follow_new_message = self.canvas.yview()[1] >= 0.98
        self._remove_welcome()
        row = tk.Frame(self.messages_frame, bg=BG)
        row.pack(fill=tk.X, pady=9, padx=10)

        bubble_color = USER_BUBBLE if is_user else WHITE
        bubble = tk.Frame(row, bg=bubble_color, padx=15, pady=11)
        bubble.pack(side=tk.RIGHT if is_user else tk.LEFT, anchor="e" if is_user else "w")

        if not is_user:
            tk.Label(
                bubble,
                text="Seni",
                font=("Segoe UI", 9, "bold"),
                fg=ACCENT,
                bg=bubble_color,
                anchor="w",
            ).pack(fill=tk.X, pady=(0, 4))

        message_label = tk.Label(
            bubble,
            text=text,
            font=("Segoe UI", 10),
            fg=TEXT,
            bg=bubble_color,
            justify=tk.LEFT,
            anchor="w",
            wraplength=max(300, self.canvas.winfo_width() - 390),
        )
        message_label.pack(anchor="w")
        if follow_new_message:
            self.root.after(50, self._scroll_to_bottom)

    def send_message(self, event=None):
        """Display the user's message and request a reply without freezing the UI."""
        if not self.send_enabled:
            return "break"
        message = self.message_entry.get().strip()
        if not message or message == self.placeholder:
            return "break"

        self.message_entry.delete(0, tk.END)
        self.message_entry.configure(fg="#000000")
        self.ensure_active_conversation(message)
        self.add_message("You", message, is_user=True)
        self.history.append({"role": "user", "content": message})
        self.save_conversations()
        self.set_send_enabled(False)
        self.new_chat_button.configure(state=tk.DISABLED)
        self.clear_all_button.configure(state=tk.DISABLED)
        self.message_entry.configure(state=tk.DISABLED)
        self.status.configure(text="Seni is thinking...")

        threading.Thread(
            target=self.get_response,
            args=(message, list(self.history)),
            daemon=True,
        ).start()
        return "break"

    def get_response(self, message, history):
        """Try Groq in a worker thread; use Seni's local replies if it fails."""
        asks_about_connection = is_connectivity_question(message)
        try:
            answer = reply(history)
            if asks_about_connection:
                answer = "I'm online right now; this reply came through Groq."
            self.responses.put((answer, "Groq", None))
        except Exception as error:
            answer = get_offline_response(message, self.user_name)
            self.responses.put((answer, "Local", str(error)))

    def check_for_response(self):
        """Read finished worker replies and update the Tkinter widgets."""
        try:
            answer, mode, error = self.responses.get_nowait()
        except queue.Empty:
            pass
        else:
            self.history.append({"role": "assistant", "content": answer})
            self.save_conversations()
            self.add_message("Seni", answer)
            if error:
                self.status.configure(text="Groq unavailable; showing a local reply.")
            else:
                self.status.configure(text="Ready")
            self.set_send_enabled(True)
            self.new_chat_button.configure(state=tk.NORMAL)
            self.clear_all_button.configure(state=tk.NORMAL)
            self.message_entry.configure(state=tk.NORMAL)
            self.message_entry.focus_set()

        self.root.after(100, self.check_for_response)

    def set_send_enabled(self, enabled):
        """Dim the circular Send button while a reply is being generated."""
        self.send_enabled = enabled
        self.composer.itemconfigure(
            self.send_circle,
            fill=ACCENT if enabled else "#aeb8e8",
        )
        self.composer.configure(cursor="hand2" if enabled else "")

    def clear_chat(self):
        """Start a fresh conversation while keeping the app window open."""
        self.active_conversation_id = None
        self.history.clear()
        for child in self.messages_frame.winfo_children():
            child.destroy()
        self.welcome = None
        self.show_welcome()
        self.refresh_history_list()
        self.status.configure(text="Ready")
        self.message_entry.configure(state=tk.NORMAL)
        self.message_entry.focus_set()

    def clear_all_chats(self):
        """Delete all saved conversations after the user confirms."""
        if not self.send_enabled:
            return
        if not messagebox.askyesno(
            "Clear all chats",
            "Delete all saved chats? This cannot be undone.",
            parent=self.root,
        ):
            return

        self.conversations.clear()
        self.active_conversation_id = None
        self.history.clear()
        for child in self.messages_frame.winfo_children():
            child.destroy()
        self.welcome = None
        self.show_welcome()
        self.refresh_history_list()
        self.save_conversations()
        self.status.configure(text="All chats cleared")
        self.message_entry.configure(state=tk.NORMAL)
        self.message_entry.focus_set()

    def load_conversations(self):
        """Load saved chats from the local JSON history file."""
        try:
            with self.conversations_file.open("r", encoding="utf-8") as file:
                conversations = json.load(file)
        except (OSError, json.JSONDecodeError):
            return []
        if not isinstance(conversations, list):
            return []
        return [
            conversation
            for conversation in conversations
            if isinstance(conversation, dict)
            and isinstance(conversation.get("id"), str)
            and isinstance(conversation.get("messages"), list)
        ]

    def save_conversations(self):
        """Persist saved chats so they are available after Seni restarts."""
        try:
            if self.active_conversation_id is not None:
                active = next(
                    (
                        item for item in self.conversations
                        if item["id"] == self.active_conversation_id
                    ),
                    None,
                )
                if active is not None:
                    active["messages"] = [dict(message) for message in self.history]
            with self.conversations_file.open("w", encoding="utf-8") as file:
                json.dump(self.conversations, file, ensure_ascii=False, indent=2)
        except OSError as error:
            self.status.configure(text=f"Couldn't save chat history: {error}")

    def ensure_active_conversation(self, first_message):
        """Create and list a conversation when the user starts a fresh chat."""
        if self.active_conversation_id is not None:
            return
        conversation = {
            "id": str(uuid.uuid4()),
            "title": first_message[:36] + ("…" if len(first_message) > 36 else ""),
            "messages": [],
        }
        self.conversations.insert(0, conversation)
        self.active_conversation_id = conversation["id"]
        self.refresh_history_list()

    def refresh_history_list(self):
        """Redraw the recent-chat buttons in the sidebar."""
        for child in self.history_list.winfo_children():
            child.destroy()
        if not self.conversations:
            tk.Label(
                self.history_list,
                text="Your chats will appear here",
                font=("Segoe UI", 9),
                fg=MUTED,
                bg=SIDEBAR,
                anchor="w",
                wraplength=190,
            ).pack(fill=tk.X, padx=10, pady=6)
            return
        for conversation in self.conversations:
            is_active = conversation["id"] == self.active_conversation_id
            row = tk.Frame(self.history_list, bg=SIDEBAR)
            row.pack(fill=tk.X, padx=2, pady=2)
            button = tk.Button(
                row,
                text=conversation.get("title") or "Untitled chat",
                command=lambda selected=conversation["id"]: self.open_conversation(selected),
                anchor="w",
                justify=tk.LEFT,
                wraplength=145,
                font=("Segoe UI", 9),
                fg=TEXT,
                bg="#e2e7fa" if is_active else SIDEBAR,
                activebackground="#e2e7fa",
                relief=tk.FLAT,
                padx=10,
                pady=8,
                cursor="hand2",
            )
            button.pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Button(
                row,
                text="×",
                command=lambda selected=conversation["id"]: self.delete_conversation(selected),
                font=("Segoe UI", 12),
                fg=MUTED,
                bg=SIDEBAR,
                activebackground="#f5dede",
                relief=tk.FLAT,
                padx=8,
                pady=4,
                cursor="hand2",
            ).pack(side=tk.RIGHT, padx=(3, 0))

    def open_conversation(self, conversation_id):
        """Show a saved conversation and restore it as the active model context."""
        if not self.send_enabled:
            return
        conversation = next(
            (item for item in self.conversations if item["id"] == conversation_id),
            None,
        )
        if conversation is None:
            return
        self.active_conversation_id = conversation_id
        self.history = [dict(message) for message in conversation["messages"]]
        for child in self.messages_frame.winfo_children():
            child.destroy()
        self.welcome = None
        if self.history:
            for message in self.history:
                is_user = message.get("role") == "user"
                self.add_message("You" if is_user else "Seni", message.get("content", ""), is_user)
            self.root.after_idle(self._scroll_to_bottom)
        else:
            self.show_welcome()
        self.refresh_history_list()
        self.status.configure(text="Ready")

    def delete_conversation(self, conversation_id):
        """Delete one saved conversation after the user confirms."""
        if not self.send_enabled:
            return
        conversation = next(
            (item for item in self.conversations if item["id"] == conversation_id),
            None,
        )
        if conversation is None:
            return
        title = conversation.get("title") or "this chat"
        if not messagebox.askyesno(
            "Delete chat",
            f'Delete "{title}"? This cannot be undone.',
            parent=self.root,
        ):
            return

        self.conversations.remove(conversation)
        deleting_active = self.active_conversation_id == conversation_id
        if deleting_active:
            self.active_conversation_id = None
            self.history.clear()
            for child in self.messages_frame.winfo_children():
                child.destroy()
            self.welcome = None
            self.show_welcome()
        self.refresh_history_list()
        self.save_conversations()
        if deleting_active:
            self.status.configure(text="Chat deleted")


if __name__ == "__main__":
    window = tk.Tk()
    app = SeniChatApp(window)
    window.mainloop()

