# streamlit_app.py (simple UI with permanent menu)
import streamlit as st
import requests
import os

# ----------------------------
# Backend URL handling
# ----------------------------
try:
    backend_from_secrets = st.secrets.get("backend_url", None)
except Exception:
    backend_from_secrets = None

BACKEND_URL = backend_from_secrets or os.getenv("BACKEND_URL", "http://127.0.0.1:5000")

# ----------------------------
# Page config & styling
# ----------------------------
st.set_page_config(page_title="QuickBite Simple Chat", layout="wide")
st.markdown("""
<style>
    .stApp { background: #0b0b0b; color: #ffffff; }
    .sidebar .stButton>button { background: #ff6600; color: #000; border-radius:6px; }
    .perma-menu { background:#111; padding:10px; border-radius:8px; border:1px solid rgba(255,102,0,0.3); }
    .perma-item { color:#ffb380; font-weight:600; }
    .reply-box { background:#111; padding:14px; border-radius:8px; color:#fff; border:1px solid rgba(255,102,0,0.12);}
    .input-box input { background:#121212; color:#fff; border-radius:6px; border:1px solid #222; padding:10px; }
</style>
""", unsafe_allow_html=True)

# ----------------------------
# Prepare session state
# ----------------------------
if "last_user" not in st.session_state:
    st.session_state.last_user = ""
if "last_bot" not in st.session_state:
    st.session_state.last_bot = ""
if "single_input" not in st.session_state:
    st.session_state.single_input = ""

# ----------------------------
# Fetch permanent menu once
# ----------------------------
def fetch_menu_once():
    try:
        r = requests.get(f"{BACKEND_URL}/menu", timeout=5)
        r.raise_for_status()
        menu = r.json().get("menu", [])
        return menu
    except:
        return []

MENU_CACHE = fetch_menu_once()


# ----------------------------
# Sidebar Commands
# ----------------------------
st.sidebar.title("Quick Commands")

def call_cart():
    try:
        r = requests.post(f"{BACKEND_URL}/chat", json={"message": "show cart"}, timeout=5)
        r.raise_for_status()
        rep = r.json().get("reply", {})
        # Format output
        if isinstance(rep, dict) and rep.get("type") == "cart":
            items = rep["payload"]["items"]
            total = rep["payload"]["total"]
            st.session_state.last_user = "Show Cart"
            st.session_state.last_bot = (
                "🛒 Cart:\n" + 
                "\n".join(f"- {it['name']} x{it['qty']} : ₹{it['line_total']}" for it in items) +
                f"\n\nTotal: ₹{total}"
            )
        else:
            st.session_state.last_bot = str(rep)
            st.session_state.last_user = "Show Cart"
    except Exception as e:
        st.session_state.last_user = "Show Cart"
        st.session_state.last_bot = f"Error: {e}"

def call_place_order():
    try:
        r = requests.post(f"{BACKEND_URL}/chat", json={"message": "place order"}, timeout=5)
        r.raise_for_status()
        rep = r.json().get("reply", {})
        st.session_state.last_user = "Place Order"
        if isinstance(rep, dict) and rep.get("type") == "text":
            st.session_state.last_bot = rep["payload"]
        else:
            st.session_state.last_bot = str(rep)
    except Exception as e:
        st.session_state.last_user = "Place Order"
        st.session_state.last_bot = f"Error: {e}"

def call_clear():
    st.session_state.last_user = ""
    st.session_state.last_bot = ""

if st.sidebar.button("Show Cart"):
    call_cart()

if st.sidebar.button("Place Order"):
    call_place_order()

if st.sidebar.button("Clear Reply"):
    call_clear()

# ----------------------------
# Permanent menu display (ALWAYS visible)
# ----------------------------
st.sidebar.markdown("### 📋 Permanent Menu")
with st.sidebar:
    st.markdown('<div class="perma-menu">', unsafe_allow_html=True)
    if MENU_CACHE:
        for item in MENU_CACHE:
            st.markdown(
                f'<div class="perma-item">{item["name"]} — ₹{item["price"]}</div>',
                unsafe_allow_html=True
            )
    else:
        st.markdown('<div class="perma-item">Could not load menu</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ----------------------------
# Main area (No history — just latest message)
# ----------------------------
col1, col2 = st.columns([3,1])

with col1:
    st.markdown("### 💬 Chat (latest reply only)")

    if st.session_state.last_user:
        st.markdown(f"**You:** {st.session_state.last_user}")

    st.markdown(
        f'<div class="reply-box">{st.session_state.last_bot or "Bot replies will appear here."}</div>',
        unsafe_allow_html=True
    )

    st.text_input("Type your message", key="single_input")

    # Callback for sending user message
    def send_message():
        msg = st.session_state.single_input.strip()
        if not msg:
            return
        st.session_state.last_user = msg
        try:
            r = requests.post(f"{BACKEND_URL}/chat", json={"message": msg}, timeout=6)
            r.raise_for_status()
            rep = r.json().get("reply", {})
            if isinstance(rep, dict) and rep.get("type") == "text":
                st.session_state.last_bot = rep["payload"]
            elif isinstance(rep, dict) and rep.get("type") == "menu":
                st.session_state.last_bot = "\n".join(f"- {it['name']} : ₹{it['price']}" for it in rep["payload"])
            elif isinstance(rep, dict) and rep.get("type") == "cart":
                items = rep["payload"]["items"]
                total = rep["payload"]["total"]
                st.session_state.last_bot = (
                    "Cart:\n" +
                    "\n".join(f"- {it['name']} x{it['qty']} : ₹{it['line_total']}" for it in items) +
                    f"\n\nTotal: ₹{total}"
                )
            else:
                st.session_state.last_bot = str(rep)
        except Exception as e:
            st.session_state.last_bot = f"Network error: {e}"

        # clear input
        st.session_state.single_input = ""

    st.button("Send", on_click=send_message)

with col2:
    st.markdown("### Info")
    st.markdown("- Commands on the left")
    st.markdown("- Chatbox on the right")
    st.markdown("- Only latest reply shown")
