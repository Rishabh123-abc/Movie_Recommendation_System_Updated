"""Gets movie data from TMDB."""
import os
import re
from pathlib import Path

import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API = "https://api.themoviedb.org/3"


def api_key():
    """Look for the key in secrets files next to app.py, then the environment."""
    here = Path(__file__).parent
    for file in (here / ".streamlit/secrets.toml", here / ".streamlit/secrets.toml.txt",
                 here / "secrets.toml"):
        if file.exists():
            text = file.read_text(encoding="utf-8-sig", errors="ignore")
            found = re.search(r"\b[0-9a-fA-F]{32}\b", text)
            if found:
                return found.group()
    return os.getenv("TMDB_API_KEY", "").strip()


KEY = api_key()


@st.cache_resource
def session():
    """One reused connection that retries dropped or rate-limited requests."""
    s = requests.Session()
    retry = Retry(total=4, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


@st.cache_data(ttl=3600, show_spinner=False)
def tmdb(path, **params):
    r = session().get(f"{API}{path}", params={"api_key": KEY, **params}, timeout=10)
    r.raise_for_status()
    return r.json()


def details(movie_id):
    return tmdb(f"/movie/{movie_id}",
                append_to_response="credits,keywords,recommendations,similar")


def trailer(movie_id):
    """YouTube link of the movie's trailer, or None if TMDB has none."""
    try:
        videos = tmdb(f"/movie/{movie_id}/videos",
                      include_video_language="en,hi,ta,te,ml,kn,null")["results"]
    except requests.RequestException:
        return None
    found = [v for v in videos if v["site"] == "YouTube" and v["type"] == "Trailer"]
    if not found:
        return None
    best = max(found, key=lambda v: v.get("official", False))
    return f"https://www.youtube.com/watch?v={best['key']}"