import streamlit as st

from src.views import performance

performance.render(st.session_state["ctx"])
