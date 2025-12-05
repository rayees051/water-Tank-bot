import streamlit as st
import random
from datetime import datetime, timedelta
import pandas as pd

# -----------------------------
# 1. Tank Simulation Code
# -----------------------------
class WaterTankSimulator:
    def __init__(self, capacity_liters=1000):
        self.capacity = capacity_liters
        self.data = []

    def simulate_past_hours(self, hours=24, interval_minutes=10):
        """Simulate water level readings for the past `hours` hours."""
        now = datetime.now()
        total_points = int((hours * 60) / interval_minutes)

        current_level = random.randint(100, 400)  # starting level

        for i in range(total_points):
            t = now - timedelta(minutes=interval_minutes * (total_points - i))

            inflow = random.randint(0, 40)   # liters in
            outflow = random.randint(0, 35)  # liters out

            current_level += inflow - outflow

            # clamp between 0 and capacity + overflow margin
            if current_level < 0:
                current_level = 0
            if current_level > self.capacity + 200:
                current_level = self.capacity + 200

            self.data.append({"time": t, "level": current_level})

    def to_dataframe(self):
        return pd.DataFrame(self.data)

    def latest_reading(self):
        if not self.data:
            return None
        return self.data[-1]

    def max_level(self):
        if not self.data:
            return None
        return max(self.data, key=lambda x: x["level"])

    def min_level(self):
        if not self.data:
            return None
        return min(self.data, key=lambda x: x["level"])

    def overflow_events(self):
        if not self.data:
            return []
        return [d for d in self.data if d["level"] > self.capacity]


# -----------------------------
# 2. Chatbot Logic
# -----------------------------
class WaterTankChatbot:
    def __init__(self, simulator: WaterTankSimulator):
        self.sim = simulator

    def get_response(self, user_input: str) -> str:
        text = user_input.lower()

        if any(word in text for word in ["current", "now", "status"]):
            return self._current_status()

        elif any(word in text for word in ["max", "highest", "peak"]):
            return self._max_level()

        elif any(word in text for word in ["min", "lowest"]):
            return self._min_level()

        elif "overflow" in text:
            return self._overflow_info()

        elif any(word in text for word in ["help", "what can you do", "options"]):
            return self._help_text()

        else:
            return (
                "I couldn't fully understand that 😅.\n\n"
                "You can ask me things like:\n"
                "- **current status**\n"
                "- **max level today**\n"
                "- **min level today**\n"
                "- **any overflow events?**\n"
                "- **help**"
            )

    def _current_status(self) -> str:
        latest = self.sim.latest_reading()
        if not latest:
            return "I don't have any tank data yet."

        level = latest["level"]
        ts = latest["time"].strftime("%d-%m-%Y %H:%M")

        # human-readable status
        if level == 0:
            status = "Tank is empty 🥲"
        elif level < self.sim.capacity * 0.3:
            status = "Tank level is low, consider filling soon ⚠️"
        elif level < self.sim.capacity * 0.8:
            status = "Tank level is normal 👍"
        elif level <= self.sim.capacity:
            status = "Tank is almost full, be careful of overflow 🚨"
        else:
            status = "Overflow happening or just happened! 💧💧"

        return (
            f"**Current level:** ~**{level} L** (recorded at {ts})\n\n"
            f"**Status:** {status}"
        )

    def _max_level(self) -> str:
        max_reading = self.sim.max_level()
        if not max_reading:
            return "No data available to calculate max level."

        level = max_reading["level"]
        ts = max_reading["time"].strftime("%d-%m-%Y %H:%M")
        msg = f"**Highest level** in this period: **{level} L** at {ts}."

        if level > self.sim.capacity:
            msg += "\n\nThis means the tank **overflowed** at that time 💦."
        else:
            msg += "\n\nThe tank **did not overflow** at this highest point 🙂."
        return msg

    def _min_level(self) -> str:
        min_reading = self.sim.min_level()
        if not min_reading:
            return "No data available to calculate minimum level."

        level = min_reading["level"]
        ts = min_reading["time"].strftime("%d-%m-%Y %H:%M")
        return f"**Lowest level** in this period: **{level} L** at {ts}."

    def _overflow_info(self) -> str:
        events = self.sim.overflow_events()
        if not events:
            return "🎉 Good news! No overflow events occurred in this simulated period."

        last = events[-1]
        level = last["level"]
        ts = last["time"].strftime("%d-%m-%Y %H:%M")
        count = len(events)

        return (
            f"There were **{count} overflow readings** in this period.\n"
            f"Last overflow at **{ts}** with level ~**{level} L** 💧"
        )

    def _help_text(self) -> str:
        return (
            "💧 **I can help you with water tank status. Try asking:**\n"
            "- `current status`\n"
            "- `max level today`\n"
            "- `min level today`\n"
            "- `any overflow?`\n"
            "- `help`\n"
        )


# -----------------------------
# 3. Streamlit App
# -----------------------------
st.set_page_config(page_title="Smart Water Tank Assistant", page_icon="💧")

st.title("💧 Smart Water Tank Assistant")
st.write("A simulated water tank monitoring chatbot (no hardware needed).")

# Sidebar controls for simulation
st.sidebar.header("Simulation Settings")
capacity = st.sidebar.number_input("Tank capacity (liters)", min_value=500, max_value=5000, value=1000, step=100)
hours = st.sidebar.slider("Simulated past hours", min_value=6, max_value=72, value=24, step=6)
interval = st.sidebar.selectbox("Reading interval (minutes)", [5, 10, 15, 30], index=1)

# Initialize simulator in session_state to avoid regenerating on every message
if "simulator" not in st.session_state:
    sim = WaterTankSimulator(capacity_liters=capacity)
    sim.simulate_past_hours(hours=hours, interval_minutes=interval)
    st.session_state["simulator"] = sim
else:
    # If user changed settings: re-simulate
    sim = st.session_state["simulator"]
    if sim.capacity != capacity:
        sim = WaterTankSimulator(capacity_liters=capacity)
        sim.simulate_past_hours(hours=hours, interval_minutes=interval)
        st.session_state["simulator"] = sim

chatbot = WaterTankChatbot(st.session_state["simulator"])

# Show chart
st.subheader("📊 Tank Level Over Time (Simulated)")
df = st.session_state["simulator"].to_dataframe()
df = df.sort_values("time")
df_chart = df.set_index("time")["level"]
st.line_chart(df_chart)

# Chat section
st.subheader("💬 Chat with the Assistant")

if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {"role": "assistant", "text": "Hi! I'm your Smart Water Tank Assistant. Ask me about **current status**, **max level**, **min level**, or **overflow** 🙂"}
    ]

# Display past messages
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["text"])

# User input
user_input = st.chat_input("Type your question about the tank...")

if user_input:
    # store and display user message
    st.session_state["messages"].append({"role": "user", "text": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # get bot response
    bot_reply = chatbot.get_response(user_input)

    # store and display bot message
    st.session_state["messages"].append({"role": "assistant", "text": bot_reply})
    with st.chat_message("assistant"):
        st.markdown(bot_reply)
