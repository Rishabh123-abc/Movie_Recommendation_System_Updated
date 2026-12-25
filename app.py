"""Streamlit page. Run with: streamlit run app.py"""
import html
from pathlib import Path

import requests
import streamlit as st

import tmdb_api
from recommender import recommend
from tmdb_api import details, tmdb, trailer

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")
css = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

key = tmdb_api.api_key()
if not key:
    try:
        key = st.secrets["TMDB_API_KEY"].strip()
    except Exception:
        key = ""
if not key:
    st.error("TMDB key not found. Add it to .streamlit/secrets.toml on your computer, "
             "or to Settings, then Secrets, on Streamlit Cloud.")
    st.stop()
tmdb_api.KEY = key


def pick(movie_id):
    st.session_state.movie_id = movie_id
    st.session_state.query = ""


def trailer_button(movie_id):
    url = trailer(movie_id)
    if url:
        st.link_button("▶ Watch trailer", url)
    else:
        st.caption("No trailer found")


def grid(movies, prefix):
    for start in range(0, len(movies), 5):
        for col, m in zip(st.columns(5), movies[start:start + 5]):
            title = html.escape(m["title"])
            year = (m.get("release_date") or "")[:4] or "Year unknown"
            rating = f"⭐ {m['vote_average']:.1f}" if m.get("vote_average") else "Not rated"
            poster = (f'<img class="poster" alt="{title}" '
                      f'src="https://image.tmdb.org/t/p/w342{m["poster_path"]}">'
                      if m.get("poster_path") else '<div class="poster">No poster</div>')
            with col:
                st.markdown(f'{poster}<p class="name">{title}</p>'
                            f'<p class="meta">{year}, {rating}</p>', unsafe_allow_html=True)
                trailer_button(m["id"])
                st.button("Find similar", key=f"{prefix}{m['id']}",
                          on_click=pick, args=(m["id"],))


st.title("Movie Recommendation System")
query = st.text_input("Search for a movie", key="query",
                      placeholder="Type a title and press Enter").strip()

try:
    if query:
        results = tmdb("/search/movie", query=query)["results"][:10]
        if results:
            st.subheader("Search results")
            grid(results, "s")
        else:
            st.info("No movie found. Check the spelling or try a shorter title.")
    elif "movie_id" in st.session_state:
        chosen = details(st.session_state.movie_id)
        st.subheader(f"Because you picked {chosen['title']}")
        st.write(chosen.get("overview") or "")
        trailer_button(st.session_state.movie_id)
        with st.spinner("Finding similar movies"):
            found = recommend(st.session_state.movie_id)
        if found:
            grid(found, "r")
        else:
            st.info("No similar movies yet. Search for another title.")
    else:
        st.subheader("In cinemas now")
        grid(tmdb("/movie/now_playing")["results"][:10], "n")
except requests.RequestException:
    st.error("Couldn't reach TMDB. Check your internet and API key, then reload.")

st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")