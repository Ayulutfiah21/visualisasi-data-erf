import streamlit as st

from src.views import forecast

forecast.render(st.session_state["ctx"])
