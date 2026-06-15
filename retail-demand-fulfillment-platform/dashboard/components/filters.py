import streamlit as st

def build_where(f):
    w = []
    if f.get("date_from"):
        w.append(f"d.full_date >= '{f['date_from']}'")
    if f.get("date_to"):
        w.append(f"d.full_date <= '{f['date_to']}'")
    if f.get("category") and f["category"] != "All":
        w.append(f"dp.category = '{f['category']}'")
    if f.get("region") and f["region"] != "All":
        w.append(f"dl.region = '{f['region']}'")
    if f.get("segment") and f["segment"] != "All":
        w.append(f"dc.segment = '{f['segment']}'")
    return w
