# pylint: disable = invalid-name
"""
AI Travel Agent — Streamlit front end.

Visual language: this is a search-and-approve tool for flights and hotels,
so the design borrows from actual travel documents — boarding passes,
luggage tags, departure boards — rather than generic dashboard chrome.
Agent/graph logic is unchanged from upstream; only presentation is new.
"""
import os
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage

from agents.agent import Agent, extract_text

st.set_page_config(page_title="AI Travel Agent", page_icon="🎫", layout="centered")


# --------------------------------------------------------------------------
# Design system — tokens live here so the rest of the CSS just references them
# --------------------------------------------------------------------------
def render_design_system():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@500;600&display=swap');

        :root {
            --ink-navy: #14213D;
            --manila: #EFE6D0;
            --manila-deep: #E4D8B8;
            --brass: #B98B2E;
            --runway-teal: #2C6E6B;
            --stamp-coral: #C8465A;
            --charcoal: #24262B;
            --paper-line: rgba(20, 33, 61, 0.18);
        }

        html, body, [data-testid="stAppViewContainer"] {
            background: var(--manila);
            color: var(--charcoal);
            font-family: 'Inter', sans-serif;
        }

        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stToolbar"] { right: 1rem; }

        /* Kill Streamlit's default top padding so our header bar sits flush */
        .block-container { padding-top: 1.25rem; max-width: 760px; }

        /* Focus states — always visible, brass ring, never removed */
        *:focus-visible {
            outline: 3px solid var(--brass) !important;
            outline-offset: 2px;
        }

        @media (prefers-reduced-motion: reduce) {
            * { animation: none !important; transition: none !important; }
        }

        /* ---------------- Departure-board header ---------------- */
        .gate-header {
            background: var(--ink-navy);
            border-radius: 10px;
            padding: 1.4rem 1.6rem 1.1rem 1.6rem;
            margin-bottom: 1.6rem;
            box-shadow: 0 6px 0 rgba(20,33,61,0.15);
            animation: rise 0.5s ease-out;
        }
        @keyframes rise {
            from { opacity: 0; transform: translateY(-6px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .gate-eyebrow {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            letter-spacing: 0.16em;
            color: var(--brass);
            text-transform: uppercase;
            margin-bottom: 0.3rem;
        }
        .gate-title {
            font-family: 'Space Grotesk', sans-serif;
            font-weight: 700;
            font-size: 2rem;
            color: #F6F1E0;
            letter-spacing: 0.01em;
            margin: 0;
        }
        .gate-sub {
            font-family: 'Inter', sans-serif;
            font-size: 0.95rem;
            color: rgba(246,241,224,0.72);
            margin-top: 0.35rem;
        }
        .gate-rule {
            margin-top: 0.9rem;
            border: none;
            border-top: 1px dashed rgba(246,241,224,0.28);
        }

        /* ---------------- Section eyebrows (structure, not decoration) ---------------- */
        .section-eyebrow {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            color: var(--runway-teal);
            margin: 1.6rem 0 0.5rem 0;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        .section-eyebrow::after {
            content: "";
            flex: 1;
            border-top: 1px dashed var(--paper-line);
        }

        /* ---------------- Boarding-pass card (the signature element) ---------------- */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #FBF7EC;
            border: none !important;
            border-radius: 14px;
            padding: 0.4rem 0.2rem;
            position: relative;
            box-shadow:
                0 1px 0 rgba(20,33,61,0.06),
                0 10px 24px -12px rgba(20,33,61,0.35);
        }
        /* corner rivets, like a luggage tag / ticket stub */
        [data-testid="stVerticalBlockBorderWrapper"]::before,
        [data-testid="stVerticalBlockBorderWrapper"]::after {
            content: "";
            position: absolute;
            width: 9px; height: 9px;
            border-radius: 50%;
            background: var(--brass);
            box-shadow: inset 0 1px 2px rgba(0,0,0,0.35);
            top: 14px;
        }
        [data-testid="stVerticalBlockBorderWrapper"]::before { left: 14px; }
        [data-testid="stVerticalBlockBorderWrapper"]::after { right: 14px; }

        .ticket-no {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            letter-spacing: 0.1em;
            color: var(--brass);
            text-align: right;
            padding: 0 1.1rem;
            margin-top: -0.2rem;
        }

        .perforation {
            border: none;
            border-top: 2px dashed var(--paper-line);
            margin: 0.9rem 1.1rem 1rem 1.1rem;
        }

        /* ---------------- Inputs ---------------- */
        [data-testid="stTextArea"] textarea {
            background: #FFFDF7;
            border: 1.5px solid var(--paper-line);
            border-radius: 8px;
            font-family: 'Inter', sans-serif;
            font-size: 0.98rem;
            color: var(--charcoal);
        }
        [data-testid="stTextArea"] textarea:focus {
            border-color: var(--brass);
        }
        [data-testid="stTextInput"] input {
            background: #FFFDF7;
            border: 1.5px solid var(--paper-line);
            border-radius: 8px;
        }

        /* ---------------- Buttons ---------------- */
        [data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button {
            background: var(--brass);
            color: #201400;
            border: none;
            border-radius: 8px;
            font-family: 'Space Grotesk', sans-serif;
            font-weight: 600;
            letter-spacing: 0.01em;
            padding: 0.55rem 1.1rem;
            transition: transform 0.12s ease, box-shadow 0.12s ease;
            box-shadow: 0 3px 0 #8a6820;
        }
        [data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 0 #8a6820;
            color: #201400;
        }
        [data-testid="stButton"] button:active, [data-testid="stFormSubmitButton"] button:active {
            transform: translateY(1px);
            box-shadow: 0 2px 0 #8a6820;
        }

        /* ---------------- Radio as pill toggle ---------------- */
        [data-testid="stRadio"] > div {
            gap: 0.4rem;
        }
        [data-testid="stRadio"] label {
            background: #FBF7EC;
            border: 1.5px solid var(--paper-line);
            border-radius: 999px;
            padding: 0.25rem 0.9rem;
        }

        /* ---------------- Results panel ---------------- */
        .itinerary-panel {
            background: #FBF7EC;
            border-radius: 14px;
            padding: 1.2rem 1.4rem;
            box-shadow: 0 10px 24px -14px rgba(20,33,61,0.35);
            font-family: 'Inter', sans-serif;
        }
        .itinerary-panel h2, .itinerary-panel h3 {
            font-family: 'Space Grotesk', sans-serif;
        }
        .stamp {
            display: inline-block;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.75rem;
            letter-spacing: 0.14em;
            color: var(--stamp-coral);
            border: 2px solid var(--stamp-coral);
            border-radius: 6px;
            padding: 0.15rem 0.6rem;
            transform: rotate(-3deg);
            margin-bottom: 0.7rem;
        }

        /* ---------------- Sidebar as a hanging luggage tag ---------------- */
        [data-testid="stSidebar"] {
            background: var(--ink-navy);
        }
        [data-testid="stSidebar"] * {
            color: #F6F1E0 !important;
        }
        .tag-wrap {
            background: #FBF7EC;
            border-radius: 10px;
            padding: 0.9rem;
            position: relative;
            margin-top: 0.6rem;
        }
        .tag-wrap::before {
            content: "";
            position: absolute;
            top: -14px; left: 50%;
            transform: translateX(-50%);
            width: 14px; height: 14px;
            border-radius: 50%;
            background: var(--ink-navy);
            border: 3px solid var(--brass);
        }
        .tag-caption {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.7rem;
            letter-spacing: 0.1em;
            color: var(--ink-navy) !important;
            text-align: center;
            margin-top: 0.5rem;
            text-transform: uppercase;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def populate_envs(sender_email, receiver_email, subject):
    os.environ['FROM_EMAIL'] = sender_email
    os.environ['TO_EMAIL'] = receiver_email
    os.environ['EMAIL_SUBJECT'] = subject


def send_email(sender_email, receiver_email, subject, thread_id):
    try:
        populate_envs(sender_email, receiver_email, subject)
        config = {'configurable': {'thread_id': thread_id}}
        st.session_state.agent.graph.invoke(None, config=config)
        st.success('Email sent.')
        for key in ['travel_info', 'thread_id']:
            st.session_state.pop(key, None)
    except Exception as e:
        st.error(f"Couldn't send the email: {e}")


def initialize_agent():
    if 'agent' not in st.session_state:
        st.session_state.agent = Agent()


def render_header():
    st.markdown(
        """
        <div class="gate-header">
            <div class="gate-eyebrow">Flight + Hotel Search Agent</div>
            <h1 class="gate-title">✈ AI Travel Agent</h1>
            <div class="gate-sub">Describe the trip. It searches live flights and hotels, then hands you the itinerary to review before anything's emailed.</div>
            <hr class="gate-rule" />
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar():
    with st.sidebar:
        st.markdown('<div class="tag-wrap">', unsafe_allow_html=True)
        st.image('images/ai-travel.png')
        st.markdown('<div class="tag-caption">Gate Agent · LangGraph</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div style="margin-top:1.2rem; font-size:0.85rem; line-height:1.5; opacity:0.85;">
            Every search runs through three steps: look up flights and hotels,
            draft the itinerary, then pause for your approval before sending
            anything by email.
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_query_card():
    st.markdown('<div class="section-eyebrow">Trip details</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<div class="ticket-no">TICKET · AI-TRAVEL-AGENT</div>', unsafe_allow_html=True)
        st.markdown('<hr class="perforation" />', unsafe_allow_html=True)
        user_input = st.text_area(
            "Where are you headed?",
            height=160,
            key='query',
            placeholder="e.g. I want to travel to Amsterdam from Madrid, October 1–7. Find flights and 4-star hotels.",
            label_visibility="collapsed",
        )
        st.markdown('<hr class="perforation" />', unsafe_allow_html=True)
        search_clicked = st.button("Search flights & hotels ▸", use_container_width=True)
    return user_input, search_clicked


def process_query(user_input):
    if not user_input.strip():
        st.error("Add a destination and dates first — the agent needs something to search for.")
        return

    try:
        thread_id = str(uuid.uuid4())
        st.session_state.thread_id = thread_id

        messages = [HumanMessage(content=user_input)]
        config = {'configurable': {'thread_id': thread_id}}

        with st.spinner("Checking flights and hotels..."):
            result = st.session_state.agent.graph.invoke({'messages': messages}, config=config)

        st.session_state.travel_info = extract_text(result['messages'][-1].content)

    except Exception as e:
        err_text = str(e)
        if "NOT_FOUND" in err_text and "no longer available" in err_text:
            st.error(
                "The configured Gemini model has been retired by Google. "
                "Add or update GEMINI_MODEL in your .env file to a current model ID "
                "(check https://ai.google.dev/gemini-api/docs/models) and restart the app."
            )
        elif "RESOURCE_EXHAUSTED" in err_text or "429" in err_text:
            st.error(
                "Gemini rate limit or free-tier quota hit. Wait a moment and try again, "
                "or make sure GEMINI_MODEL in .env is a Flash-family model — Pro models "
                "have no free-tier quota."
            )
        else:
            st.error(f"The search hit a snag: {e}")


def render_results():
    st.markdown('<div class="section-eyebrow">Your itinerary</div>', unsafe_allow_html=True)
    st.markdown('<div class="itinerary-panel">', unsafe_allow_html=True)
    st.markdown('<span class="stamp">Ready for review</span>', unsafe_allow_html=True)
    st.write(st.session_state.travel_info)
    st.markdown('</div>', unsafe_allow_html=True)


def render_email_form():
    st.markdown('<div class="section-eyebrow">Send it by email</div>', unsafe_allow_html=True)
    send_email_option = st.radio(
        "Email this itinerary?", ('No', 'Yes'), label_visibility="collapsed", horizontal=True
    )
    if send_email_option == 'Yes':
        with st.form(key='email_form'):
            sender_email = st.text_input('Your email')
            receiver_email = st.text_input('Send to')
            subject = st.text_input('Subject', 'Your travel itinerary')
            submitted = st.form_submit_button('Send email')

        if submitted:
            if sender_email and receiver_email and subject:
                send_email(sender_email, receiver_email, subject, st.session_state.thread_id)
            else:
                st.error('Fill in your email, the recipient, and a subject first.')


def main():
    render_design_system()
    initialize_agent()
    render_header()
    render_sidebar()

    user_input, search_clicked = render_query_card()

    if search_clicked:
        process_query(user_input)

    if 'travel_info' in st.session_state:
        render_results()
        render_email_form()


if __name__ == '__main__':
    main()
