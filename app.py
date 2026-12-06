from datetime import date, timedelta
import re
import streamlit as st
from planner import ItineraryPlanner, PlannerError

st.set_page_config(page_title="TravelMate AI | Group 176", page_icon="🧭", layout="wide")
planner = ItineraryPlanner()

if "prefs" not in st.session_state:
    st.session_state.prefs = {
        "start_date": date.today() + timedelta(days=7),
        "end_date": date.today() + timedelta(days=8),
        "budget": 12000.0, "people": 2, "interests": ["nature", "history"]
    }
if "itinerary" not in st.session_state:
    st.session_state.itinerary = None
if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": "Hello! I am TravelMate AI. Set your trip details in the sidebar and generate a plan. You can then ask me to change the dates, budget or interests."
    }]

if "confirmation" not in st.session_state:
    st.session_state.confirmation = None

def confirm_plan():
    if not st.session_state.itinerary:
        return "Please generate an itinerary first using the sidebar."
    try:
        saved = planner.confirm_itinerary(st.session_state.itinerary)
        st.session_state.confirmation = saved.read_bytes()
        return f"Demo itinerary confirmed. Confirmation record saved to `{saved}`. No real booking was made."
    except OSError as exc:
        return f"Unable to save the confirmation: {exc}"

def make_plan():
    st.session_state.confirmation = None
    st.session_state.itinerary = None
    p = st.session_state.prefs
    st.session_state.itinerary = planner.build_itinerary(
        p["start_date"], p["end_date"], p["budget"], p["interests"], p["people"]
    )

st.title("🧭 TravelMate AI")
st.caption("Group 176 · Conversational AI Assignment 1 · Bengaluru sample itinerary planner")
st.info("This Phase I prototype uses a fixed synthetic attraction catalogue and deterministic dialogue logic. It does not make real bookings.")

with st.sidebar:
    st.header("Plan your trip")
    with st.form("trip_form"):
        start = st.date_input("Start date", value=st.session_state.prefs["start_date"])
        end = st.date_input("End date", value=st.session_state.prefs["end_date"])
        budget = st.number_input("Total budget (₹)", min_value=500, max_value=500000, value=int(st.session_state.prefs["budget"]), step=500)
        people = st.number_input("Number of travellers", min_value=1, max_value=10, value=int(st.session_state.prefs["people"]))
        interests = st.multiselect(
            "Interests",
            ["nature", "history", "science", "culture", "wildlife", "adventure", "shopping", "art", "food"],
            default=st.session_state.prefs["interests"]
        )
        submitted = st.form_submit_button("✨ Generate itinerary", use_container_width=True)
    if submitted:
        st.session_state.prefs = {"start_date": start, "end_date": end, "budget": float(budget), "people": int(people), "interests": interests}
        try:
            make_plan()
            st.session_state.messages.append({"role":"assistant","content":"I have generated a draft itinerary. Review the day-wise plan and tell me if you want to change the dates, budget or interests."})
        except PlannerError as exc:
            st.error(str(exc))
    st.divider()
    st.caption("Supported chat corrections")
    st.code("Change budget to 15000\nI prefer nature and food\nChange dates to 2026-12-10 to 2026-12-12\nChange my trip to 2 days\nConfirm my itinerary", language="text")

left, right = st.columns([1.35, 1])
with left:
    st.subheader("Your itinerary")
    itinerary = st.session_state.itinerary
    if itinerary:
        m1, m2, m3 = st.columns(3)
        m1.metric("Attractions", itinerary["attractions_scheduled"])
        m2.metric("Estimated spend", f"₹{itinerary['estimated_total']:,.0f}")
        m3.metric("Budget remaining", f"₹{itinerary['remaining_budget']:,.0f}")
        st.caption(f"{itinerary['destination']} · {itinerary['start_date']} to {itinerary['end_date']} · {itinerary['travellers']} traveller(s)")
        for day_num, day in enumerate(itinerary["days"], start=1):
            with st.expander(f"Day {day_num} · {day['date']} · {len(day['attractions'])} stops · ₹{day['estimated_cost']:,.0f}", expanded=True):
                if not day["attractions"]:
                    st.warning("No attraction could be scheduled within the remaining budget and opening-hour constraints.")
                for item in day["attractions"]:
                    st.markdown(f"**{item['start']}–{item['end']} · {item['name']}**")
                    st.caption(f"{item['category'].title()} · {item['area']} · Open {item['open']}–{item['close']} · Tickets ₹{item['ticket_cost']}")
                    st.write(item["description"])
                st.caption(day["note"])
        for warning in itinerary["warnings"]:
            st.warning(warning)
        if st.button("✅ Confirm and save this itinerary", type="primary"):
            response = confirm_plan()
            st.session_state.messages.append({"role": "assistant", "content": response})
            if st.session_state.confirmation is None:
                st.error(response)
        if st.session_state.confirmation is not None:
            st.success("Demo itinerary confirmed.")
            st.caption("No external travel reservation was made.")
            st.download_button("Download confirmed itinerary JSON", data=st.session_state.confirmation, file_name="confirmed_itinerary.json", mime="application/json")
    else:
        st.markdown("Choose dates, budget and interests in the sidebar, then select **Generate itinerary**.")
        st.write("The planner checks the synthetic attraction catalogue, operating hours and estimated costs.")

with right:
    st.subheader("Chat with TravelMate")
    chat_area = st.container(height=480, border=True)
    with chat_area:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
    user_msg = st.chat_input("E.g. Change my interests to nature and food")
    if user_msg:
        st.session_state.messages.append({"role":"user","content":user_msg})
        normalized = re.sub(r"[^a-z0-9\s]", "", user_msg.lower()).strip()
        if normalized in {"confirm", "confirm itinerary", "confirm my itinerary", "yes confirm my itinerary", "yes confirm", "confirm booking", "yes proceed", "finalize my trip", "confirm my trip", "confirm this itinerary"}:
            response = confirm_plan()
        else:
            try:
                new_prefs, changes = planner.apply_chat_update(user_msg, st.session_state.prefs)
            except PlannerError as exc:
                new_prefs, changes = st.session_state.prefs, []
                response = str(exc)
            else:
                response = None
            if response is not None:
                pass
            elif changes:
                st.session_state.prefs = new_prefs
                try:
                    make_plan()
                    response = "I updated the trip context: " + "; ".join(changes) + ". I have regenerated the itinerary. Please review the revised plan."
                except PlannerError as exc:
                    response = "I understood the change, but could not generate a valid plan: " + str(exc)
            else:
                response = ("I can currently update budget (for example, 'change budget to 15000'), "
                            "interests ('I prefer nature and food'), travel dates using YYYY-MM-DD to YYYY-MM-DD, "
                            "trip duration ('Change my trip to 2 days'), or traveller count ('4 travellers'). Say confirm my itinerary to confirm a generated plan. Use the sidebar for the initial trip setup.")
        st.session_state.messages.append({"role":"assistant","content":response})
        st.rerun()

with st.expander("About this prototype and data"):
    st.write("The attraction records, ticket prices and operating hours are synthetic demonstration data created for this assignment. Validate real-world details independently before using this planner for an actual trip.")
    st.write("The Phase I conversational layer uses rule-based entity extraction and session state. No external LLM, live maps, live availability, payment or booking API is connected.")
