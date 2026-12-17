"""Entry point of the dashboard: streamlit run app.py. Each page is a file in views/."""
import streamlit as st

st.set_page_config(page_title="פשיעה מדווחת ברשויות המקומיות בישראל", page_icon="📊", layout="wide", initial_sidebar_state="collapsed")

from crimeviz import ui  # noqa: E402  (after set_page_config)

ui.setup()

pages = [
    st.Page("views/home.py", title="דף הבית", icon=":material/home:", default=True),
    st.Page("views/q1_socioeconomic.py", title="שאלה 1: חברה וכלכלה", icon=":material/payments:", url_path="q1"),
    st.Page("views/q2_spatial.py", title="שאלה 2: מרחב וצפיפות", icon=":material/map:", url_path="q2"),
    st.Page("views/q3_temporal.py", title="שאלה 3: לאורך זמן", icon=":material/timeline:", url_path="q3"),
    st.Page("views/about.py", title="נתונים והגדרות", icon=":material/dataset:", url_path="data"),
]
st.navigation(pages, position="top").run()
