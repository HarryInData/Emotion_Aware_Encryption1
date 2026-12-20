"""Run with streamlit run python/app.py --server.address 127.0.0.1."""
from pathlib import Path
from uuid import uuid4

import cv2
import streamlit as st
import streamlit.components.v1 as components

from db_manager import DatabaseManager, EXPRESSIONS, StorageError
from vision import FRAMES, ScanError, Scanner

st.set_page_config(page_title="OptiCrypt · Expression vault", layout="centered")
camera = components.declare_component("vault_camera", path=str(Path(__file__).with_name("camera").resolve()))
state = st.session_state
TIPS = {
    "happy": "Smile with both corners of your mouth raised.",
    "neutral": "Relax your brow and mouth, with your eyes open.",
    "surprise": "Raise your eyebrows, widen your eyes and open your mouth.",
    "angry": "Bring your eyebrows down and together, and press your lips together.",
    "sad": "Lift your inner eyebrows and turn the corners of your mouth down.",
}


@st.cache_resource(show_spinner=False)
def scanner():
    return Scanner()


def save(db):
    st.subheader("Lock a message")
    with st.form("new", clear_on_submit=True):
        name = st.text_input("Message name", max_chars=120, placeholder="Travel notes")
        body = st.text_area("Private message", height=155, max_chars=10000)
        role = st.selectbox("Expression to unlock", list(EXPRESSIONS),
                            format_func=lambda n: EXPRESSIONS[n].title())
        submit = st.form_submit_button("Encrypt and save", type="primary")
    if submit:
        try:
            file_id, key = db.save(name, body, role)
        except ValueError as error:
            st.error(str(error))
            return
        st.success(f"Saved message #{file_id}. Copy the key now.")
        st.code(key, language=None)
        st.warning("This key disappears on your next action. Store it separately. Lost keys cannot be recovered.")
        st.button("Hide key")


def display_report(report):
    st.subheader("Scan results")
    st.write(f"Highest score · {report.label.title()} · {report.scores[report.label]:.0%}")
    st.caption(f"{report.votes} of {FRAMES} frames strongly support this expression.")
    with st.expander("All seven expression scores"):
        for label, score in sorted(report.scores.items(), key=lambda pair: -pair[1]):
            st.progress(min(score, 1.0), text=f"{label.title()} · {score:.1%}")
        st.caption("Model scores are estimates and can be wrong. They do not measure feelings.")


def capture(db, target, file_id=None):
    st.write(f"**Show a {target} expression**")
    st.caption(TIPS[target])
    if st.button("Cancel scan"):
        reset()
        st.rerun()
    with st.spinner("Loading local vision models. The first scan downloads about 5 MB…"):
        engine = scanner()
    if "capture_id" not in state:
        state.capture_id = uuid4().hex
    placeholder = st.empty()
    with placeholder.container():
        frames = camera(frames=FRAMES, key=state.capture_id, default=None)
    if frames is None:
        return
    placeholder.empty()
    # Each burst is consumed once, including errors. A rerun gets a new camera.
    state.pop("capture_id", None)
    with st.spinner("Checking face quality and comparing all five frames…"):
        report = engine.scan(frames)
    if not report.stable:
        st.warning("The expression changed or the scores were too close. Hold it steady and retry.")
    elif not report.matches(target):
        st.warning(f"Expression mismatch. Try {target} again.")
    elif file_id is None:
        st.success("Practice scan matched.")
    else:
        key = state.pop("pending_key")
        state.pop("pending_file", None)
        try:
            message = db.unlock(file_id, key, report)
        except (ValueError, PermissionError) as error:
            st.error(str(error))
        else:
            st.success("Message unlocked")
            st.code(message, language=None, wrap_lines=True)
        st.button("Back to vault")
        display_report(report)
        return
    display_report(report)
    st.button("Scan again")


def reset():
    for field in ("pending_key", "pending_file", "capture_id"):
        state.pop(field, None)


def unlock(db):
    files = db.files()
    if not files:
        st.info("Your vault is empty. Use Encrypt to save your first message.")
        return
    chosen = st.selectbox("Saved message", files, format_func=lambda f: f"#{f[0]} · {f[1]}",
                          on_change=reset)
    file_id, _, role = chosen
    if role not in EXPRESSIONS:
        st.error("Unknown expression code. This message cannot be opened.")
        return
    if state.get("pending_file") != (file_id, role):
        reset()
        st.caption(f"Required expression · {EXPRESSIONS[role].title()}")
        with st.form("key_entry", clear_on_submit=True):
            key = st.text_input("Decryption key", type="password", max_chars=100)
            if st.form_submit_button("Continue to camera", type="primary"):
                if not key.strip():
                    st.error("Enter your saved key first.")
                else:
                    state.pending_key = key
                    state.pending_file = (file_id, role)
                    st.rerun()
    else:
        capture(db, EXPRESSIONS[role], file_id)


st.title("OptiCrypt")
st.caption("Private message vault  /  Local expression scan")
mode = st.radio("Mode", ["Encrypt", "Unlock", "Practice"], horizontal=True,
                label_visibility="collapsed", on_change=reset)
st.divider()
try:
    if mode == "Practice":
        goal = st.selectbox("Try an expression", list(EXPRESSIONS.values()), on_change=reset)
        capture(None, goal)
    else:
        database = DatabaseManager()
        if mode == "Encrypt":
            save(database)
        else:
            unlock(database)
except ScanError as error:
    st.warning(str(error))
    st.button("Retry capture")
except StorageError as error:
    reset()
    st.error(str(error))
except (OSError, cv2.error):
    reset()
    st.error("Vision unavailable. Check network and disk permissions, then run python python/models.py and retry.")
    st.button("Retry")
st.divider()
st.caption("For local, single-user use. Frames go to this Streamlit server for analysis. "
           "The key protects the message. Expression matching does not verify identity or liveness.")
