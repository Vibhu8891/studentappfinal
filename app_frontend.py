import streamlit as st
import pandas as pd
import requests

st.set_page_config(page_title="Student Records", layout="wide")
st.title("Student Records")

API_BASE = st.secrets.get("API_BASE", "http://127.0.0.1:8000")

c1, c2, c3, c4 = st.columns([2, 3, 2, 1])

with c1:
    uploaded = st.file_uploader("Import Excel (.xlsx / .xls)", type=["xlsx", "xls"], label_visibility="visible")
    if uploaded is not None:
        with st.spinner("Uploading and parsing..."):
            files = {"file": (uploaded.name, uploaded.getvalue(), uploaded.type)}
            try:
                r = requests.post(f"{API_BASE}/upload", files=files, timeout=60)
                if r.ok:
                    st.success(f"Imported {r.json()['total']} students.")
                else:
                    st.error(r.json().get("detail", "Upload failed."))
            except Exception as e:
                st.error(f"Could not upload: {e}")

with c2:
    q = st.text_input("Search by ID or Name", placeholder="Type ID or Name…", label_visibility="visible")

with c3:
    sort_by = st.selectbox("Sort by", ["ID", "Name", "Class"], index=0)

with c4:
    sort_dir = st.selectbox("Order", ["asc", "desc"], index=0)

st.divider()

fc1, fc2 = st.columns([2, 6])
with fc1:
    class_filter = st.text_input("Filter by Class", placeholder="e.g., 9-B")

def fetch_students():
    params = {"q": q or None, "class_filter": class_filter or None, "sort_by": sort_by, "sort_dir": sort_dir}
    try:
        r = requests.get(f"{API_BASE}/students", params=params, timeout=60)
        if r.ok:
            data = r.json()
            return pd.DataFrame(data["students"]), data["total"], None
        else:
            return pd.DataFrame(), 0, r.json().get("detail", "Error fetching students.")
    except Exception as e:
        return pd.DataFrame(), 0, str(e)

df, total, err = fetch_students()

if err:
    st.warning(err)
    if "No data uploaded" in err:
        st.info("Please import an Excel file to begin.")
else:
    st.caption(f"Showing {total} record(s)")
    display_cols = [c for c in ["ID", "Name", "Class"] if c in df.columns]
    extra_cols = [c for c in df.columns if c not in display_cols]
    st.dataframe(df[display_cols + extra_cols], use_container_width=True, hide_index=True)
