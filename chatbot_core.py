# chatbot_core.py
# Restaurant chatbot core logic
# Assignment brief (local file path): /mnt/data/cia1-1-2025-2026-Even.docx.pdf

import re
import threading

# -----------------------------
# Intent regex patterns
# -----------------------------
# Small-talk and high-priority patterns placed first.
patterns = {
    # small talk / greetings
    "greeting": r"\b(hi+|hii+|hello+|hey+|hiya|yo|sup|howdy|heyy+)\b",
    "how_are_you": r"\b(how are you|how r u|how's it going|hows it going|how are u|what's up|whats up|you good|you ok)\b",
    "thanks": r"\b(thanks|thank you|thankyou|thx|ty|tysm|thank u)\b",
    "bye": r"\b(bye|goodbye|see you|see ya|cya|take care|talk later)\b",

    # customer questions & recommendations
    "recommendation": r"\b(best|recommend(?:ed)?|suggest(?:ed)?|what (should i|get me) (try|order))\b.*\b(item|dish|menu|food|meal)\b",
    "popular_items": r"\b(popular|most (ordered|popular)|most loved|top seller|best seller)\b",
    "veg_options": r"\b(veg(?:etarian)?|vegan|plant[- ]based|vegetarian|non[- ]veg|nonveg)\b.*\b(options|items|dishes|availability)\b|\b(veg options|vegetarian options|vegan options)\b",
    "spicy_level": r"\b(spicy|spice level|how spicy|mild|medium|hot)\b",
    "combo_deals": r"\b(combo|combo deal|deal|offer|discount|special)\b",
    "portion_size": r"\b(portion|serving|size|half|small|large|portion size)\b",
    "dietary_info": r"\b(allergen|allergy|gluten|calorie|calories|nut|contains)\b",
    "kids_menu": r"\b(kid|children|child|kids)\b.*\b(menu|option|meal)\b",
    "chef_special": r"\b(chef'?s special|special today|today's special|signature)\b",
    "wait_time_dinein": r"\b(wait|wait time|how long).*?(table|dine in|dine-in|seating)\b",
    "delivery_area": r"\b(deliver(?:y)? area|do you deliver|delivery area|deliver to|deliveries to)\b",

    # restaurant domain intents
    "menu_request": r"\b(menu|what(?:'s| is) on the menu|show (me )?(the )?menu)\b",
    "item_details": r"\b(how (much|much is)|price|cost|calories).*(\b[A-Za-z ]+\b)",
    "place_order": r"\b(order|i want|i'd like|can i have|please get me).*(pizza|burger|sandwich|meal|combo|sushi|wrap|pasta|taco|fries|drink|dessert)\b",
    "add_item": r"\b(add|also add|plus).*(one|two|\d+)?\s*(pizza|burger|side|drink|fries|dessert|extra)\b",
    "remove_item": r"\b(remove|cancel|delete).*(pizza|burger|item|order|fries|drink|dessert)\b",
    "order_status": r"\b(order status|track order|where.*order|order.*(status|track|tracking))\b",
    "delivery_time": r"\b(delivery|deliver).* (time|when|eta|estimate|arriv)\b",
    "table_booking": r"\b(book|reserve|reservation).*(table|seat|seats)\b",
    "booking_cancel": r"\b(cancel).*(reservation|booking|table)\b",
    "payment_query": r"\b(payment|pay|payment methods|cash|card|upi|online).*(how|accept|options|can|do)\b",
    "opening_hours": r"\b(open|opening|hours|timing|close|closing).*(today|tomorrow|mon|tue|wed|thu|fri|sat|sun)?\b",
    "specials_and_offers": r"\b(offer|discount|special|today's special|deal|combo).*(on|for)?\b"
}

# -----------------------------
# Menu and static responses
# -----------------------------
MENU = {
    "margherita pizza": 299,
    "pepperoni pizza": 349,
    "cheese burger": 199,
    "veggie burger": 179,
    "french fries": 99,
    "chocolate brownie": 129,
    "coke": 49,
    "orange juice": 79,
    "pasta alfredo": 259,
    "chicken wrap": 189
}

static_responses = {
    "menu_request": "We have pizzas, burgers, wraps, fries, desserts and beverages. Use 'show menu' to see the full list.",
    "order_status": "Please provide your order id (e.g., ORDER1) and I'll check the status.",
    "delivery_time": "Typical delivery time is 30-45 minutes depending on location.",
    "payment_query": "We accept Cash, Card, and UPI (Google Pay/PhonePe).",
    "opening_hours": "We are open from 10:00 AM to 11:00 PM every day.",
    "specials_and_offers": "Today's special: Buy 1 Get 1 on select pizzas!"
}

# -----------------------------
# Thread-safe in-memory session storage (demo only)
# -----------------------------
session = {"cart": {}, "orders": {}, "next_order_id": 1, "bookings": {}}
session_lock = threading.Lock()

# -----------------------------
# Helper functions
# -----------------------------
def show_menu():
    """Return menu as a list of dicts."""
    return [{"name": name.title(), "price": price} for name, price in MENU.items()]

def find_menu_item(name):
    """Simple substring match (case-insensitive) to find a menu item."""
    if not name:
        return None
    name = name.strip().lower()
    for item in MENU:
        if name in item:
            return item
    return None

def add_to_cart(item_name, qty=1):
    item = find_menu_item(item_name)
    if not item:
        return False, f"Sorry, we don't have '{item_name}' on the menu."
    with session_lock:
        session['cart'][item] = session['cart'].get(item, 0) + qty
    return True, f"Added {qty} x {item.title()} to your cart."

def remove_from_cart(item_name):
    item = find_menu_item(item_name)
    if not item:
        return False, f"Item '{item_name}' not found on the menu."
    with session_lock:
        if item not in session['cart']:
            return False, f"Item '{item_name}' not in cart."
        session['cart'].pop(item)
    return True, f"Removed {item.title()} from your cart."

def place_order_from_cart():
    with session_lock:
        if not session['cart']:
            return False, "Your cart is empty. Add items before placing an order."
        order_id = f"ORDER{session['next_order_id']}"
        total = sum(MENU[item] * qty for item, qty in session['cart'].items())
        session['orders'][order_id] = {"items": dict(session['cart']), "total": total, "status": "Preparing"}
        session['next_order_id'] += 1
        session['cart'].clear()
    return True, f"Order placed successfully! Your order id is {order_id}. Total: ₹{total}. Estimated delivery: 35 mins."

def handle_booking(command):
    m = re.search(r"for\s+(\d+)", command, re.IGNORECASE)
    seats = int(m.group(1)) if m else 2
    with session_lock:
        booking_id = f"BOOK{len(session['bookings'])+1}"
        session['bookings'][booking_id] = {"seats": seats, "status": "Confirmed"}
    return f"Table booked for {seats} people. Your booking id is {booking_id}."

# -----------------------------
# Main processing function
# -----------------------------
def process_user(user):
    """
    Main intent matcher. Returns a dict:
      {"type": "text"|"menu"|"cart", "payload": ...}
    """
    user = (user or "").strip()
    if not user:
        return {"type": "text", "payload": "Please type something."}

    # Quick direct commands
    if user.lower() in ("show menu", "menu list"):
        return {"type": "menu", "payload": show_menu()}

    if user.lower().startswith("show price of"):
        item_name = user[13:].strip()
        it = find_menu_item(item_name)
        if it:
            return {"type": "text", "payload": f"{it.title()} costs ₹{MENU[it]}."}
        return {"type": "text", "payload": f"Sorry, we don't have '{item_name}'. Try 'show menu'."}

    # Iterate patterns in the dictionary order (small-talk and common questions first)
    for intent, pat in patterns.items():
        if re.search(pat, user, re.IGNORECASE):
            # -------------------------
            # Small talk intents
            # -------------------------
            if intent == "greeting":
                return {"type": "text", "payload": "Hello! 👋 How can I help you today?"}

            if intent == "how_are_you":
                return {"type": "text", "payload": "I'm great — thanks for asking! 😊 How can I assist you with your order?"}

            if intent == "thanks":
                return {"type": "text", "payload": "You're welcome! 🙌 Let me know if you need anything else."}

            if intent == "bye":
                return {"type": "text", "payload": "Goodbye! 👋 Have a great day!"}

            # -------------------------
            # Customer questions & recommendations
            # -------------------------
            if intent == "recommendation":
                # Simple recommendation logic: prefer pepperoni (non-veg) and margherita (veg)
                return {"type": "text", "payload": "Our most recommended item is the Pepperoni Pizza — it's a customer favorite. If you prefer veg, try the Margherita Pizza."}

            if intent == "popular_items":
                return {"type": "text", "payload": "Our top-sellers are: Pepperoni Pizza, Cheese Burger, and French Fries. Would you like me to add any to your cart?"}

            if intent == "veg_options":
                return {"type": "text", "payload": "Yes — we have vegetarian options like Margherita Pizza, Veggie Burger, and Pasta Alfredo. Want to see the full menu?"}

            if intent == "spicy_level":
                return {"type": "text", "payload": "We can adjust spice. Most dishes are medium by default — ask for 'mild' or 'extra spicy' when ordering."}

            if intent == "combo_deals":
                return {"type": "text", "payload": "Today's deal: Buy 1 Get 1 on select pizzas and a 20% discount on select combo meals."}

            if intent == "portion_size":
                return {"type": "text", "payload": "Our mains are full-sized servings (suitable for one person). We also offer sides if you want smaller portions."}

            if intent == "dietary_info":
                return {"type": "text", "payload": "Please tell me which dietary detail you need (e.g., 'contains nuts?' or 'gluten-free?') and I'll check for you."}

            if intent == "kids_menu":
                return {"type": "text", "payload": "Yes — we offer a kids combo (small pizza + juice). Would you like me to add one to your cart?"}

            if intent == "chef_special":
                return {"type": "text", "payload": "Today's chef special is the Pasta Alfredo with grilled chicken. Would you like to order it?"}

            if intent == "wait_time_dinein":
                return {"type": "text", "payload": "Current estimated wait for a table is about 10–20 minutes. Would you like to reserve a table?"}

            if intent == "delivery_area":
                return {"type": "text", "payload": "We deliver within a 7 km radius of the restaurant. Tell me your area or pincode and I'll check exact coverage."}

            # -------------------------
            # Domain intents (ordering, menu, cart)
            # -------------------------
            if intent == "menu_request":
                return {"type": "text", "payload": static_responses["menu_request"]}

            if intent == "item_details":
                # Try to capture item name at the end of the string
                m = re.search(r"(?:how.*is|price of|cost of)?\s*([A-Za-z ]+)$", user, re.IGNORECASE)
                if m:
                    it_name = m.group(1).strip()
                    it = find_menu_item(it_name)
                    if it:
                        return {"type": "text", "payload": f"{it.title()} costs ₹{MENU[it]}."}
                return {"type": "text", "payload": "Please specify the item name, e.g., 'How much is Margherita Pizza?'"}

            if intent == "place_order":
                # First try to catch "<num> <item>"
                m = re.search(r"(\d+)\s*(pizza|burger|sandwich|wrap|pasta|fries|drink|dessert|combo|meal|sushi)", user, re.IGNORECASE)
                if m:
                    qty = int(m.group(1))
                    item_short = m.group(2)
                    ok, msg = add_to_cart(item_short, qty)
                    return {"type": "text", "payload": msg}
                # Otherwise try to find a menu item by first word heuristic
                for menu_item in MENU.keys():
                    first_word = menu_item.split()[0]
                    if re.search(r"\b" + re.escape(first_word) + r"\b", user, re.IGNORECASE):
                        ok, msg = add_to_cart(menu_item, 1)
                        return {"type": "text", "payload": msg}
                return {"type": "text", "payload": "Which item would you like to order? Example: 'I want Margherita Pizza'."}

            if intent == "add_item":
                m = re.search(r"(\d+)?\s*(pizza|burger|fries|drink|dessert|side|extra)", user, re.IGNORECASE)
                qty = int(m.group(1)) if m and m.group(1) else 1
                item = m.group(2) if m else None
                if item:
                    ok, msg = add_to_cart(item, qty)
                    return {"type": "text", "payload": msg}
                return {"type": "text", "payload": "Specify what to add, e.g., 'Add 2 fries'."}

            if intent == "remove_item":
                m = re.search(r"(?:remove|cancel|delete)\s+(.*)", user, re.IGNORECASE)
                if m:
                    item_name = m.group(1).strip()
                    ok, msg = remove_from_cart(item_name)
                    return {"type": "text", "payload": msg}
                return {"type": "text", "payload": "Please say which item to remove from the cart."}

            if intent == "order_status":
                m = re.search(r"(ORDER)(\d+)", user, re.IGNORECASE)
                if m:
                    order_id = f"ORDER{m.group(2)}"
                    with session_lock:
                        if order_id in session['orders']:
                            return {"type": "text", "payload": f"Status of {order_id}: {session['orders'][order_id]['status']}."}
                        return {"type": "text", "payload": f"No order found with id {order_id}."}
                return {"type": "text", "payload": static_responses['order_status']}

            if intent == "delivery_time":
                return {"type": "text", "payload": static_responses['delivery_time']}

            if intent == "table_booking":
                return {"type": "text", "payload": handle_booking(user)}

            if intent == "booking_cancel":
                m = re.search(r"(BOOK)(\d+)", user, re.IGNORECASE)
                if m:
                    bid = f"BOOK{m.group(2)}"
                    with session_lock:
                        if bid in session['bookings']:
                            session['bookings'].pop(bid)
                            return {"type": "text", "payload": f"Booking {bid} cancelled."}
                        return {"type": "text", "payload": f"No booking found with id {bid}."}
                return {"type": "text", "payload": "Please provide your booking id like 'BOOK1' to cancel."}

            if intent == "payment_query":
                return {"type": "text", "payload": static_responses['payment_query']}

            if intent == "opening_hours":
                return {"type": "text", "payload": static_responses['opening_hours']}

            if intent == "specials_and_offers":
                return {"type": "text", "payload": static_responses['specials_and_offers']}

    # -------------------------
    # Fallbacks and cart commands
    # -------------------------
    if user.lower() == "show cart":
        with session_lock:
            if not session['cart']:
                return {"type": "text", "payload": "Your cart is empty."}
            items = [{"name": k.title(), "qty": v, "line_total": MENU[k]*v} for k, v in session['cart'].items()]
            total = sum(MENU[k]*v for k, v in session['cart'].items())
            return {"type": "cart", "payload": {"items": items, "total": total}}

    if user.lower() == "place order":
        ok, msg = place_order_from_cart()
        return {"type": "text", "payload": msg}

    if user.lower().startswith("status order"):
        return {"type": "text", "payload": static_responses['order_status']}

    # Default fallback
    return {"type": "text", "payload": "Sorry, I didn't understand that. Try 'show menu', 'order', 'show cart', or 'book a table'."}
