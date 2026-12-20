"""Local Streamlit host for the bundled React vault."""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from vault_service import handle, view_data
from vision import Scanner

st.set_page_config(page_title="OptiCrypt · Private vault", layout="wide", initial_sidebar_state="collapsed")
vault_ui = components.declare_component("opticrypt", path=str(Path(__file__).with_name("frontend").resolve()))


@st.cache_resource(show_spinner=False)
def scanner():
    return Scanner()


def process_event():
    event = st.session_state.get("vault_ui")
    # The UI acknowledges receipt with an empty event to release sensitive widget data.
    if not event or not isinstance(event, dict) or event.get("id") == st.session_state.get("last_action"):
        return
    st.session_state.last_action = event.get("id")
    st.session_state.response = handle(event, scanner)


st.html("""<style>
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer {display:none!important}
[data-testid="stMainBlockContainer"] {max-width:none!important;padding:0!important;}
[data-testid="stMain"] {overflow:hidden!important;background:#f5f7fc}
iframe[title$="opticrypt"] {width:100%!important;height:100dvh!important;display:block;border:0}
</style>""")
vault_ui(key="vault_ui", on_change=process_event, data=view_data(),
         reply=st.session_state.pop("response", None), default=None)
