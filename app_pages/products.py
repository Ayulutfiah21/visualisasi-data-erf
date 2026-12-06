import streamlit as st

from src.views import products

products.render(st.session_state["ctx"])
