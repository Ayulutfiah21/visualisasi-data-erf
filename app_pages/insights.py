import streamlit as st

from src.views import insights

insights.render(st.session_state["ctx"])
