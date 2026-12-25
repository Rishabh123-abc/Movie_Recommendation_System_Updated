"""Content-based recommendation using TF-IDF and cosine similarity."""
from concurrent.futures import ThreadPoolExecutor

import requests
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from tmdb_api import details, tmdb


def safe_details(movie_id):
    try:
        return details(movie_id)
    except requests.RequestException:
        return None


def tags(m):
    """Turn a movie's facts into one string for the model."""
    join = lambda items: [x["name"].replace(" ", "") for x in items]
    crew = m["credits"]["crew"]
    words = (join(m["genres"]) * 2 + join(m["keywords"]["keywords"])
             + join(m["credits"]["cast"][:4])
             + join([c for c in crew if c["job"] == "Director"]) * 2)
    return " ".join(words) + " " + (m.get("overview") or "")


@st.cache_data(ttl=3600, show_spinner=False)
def recommend(movie_id, n=10):
    """Content-based ranking: TF-IDF + cosine similarity on live candidates."""
    chosen = details(movie_id)
    lang = chosen.get("original_language")
    series = chosen.get("belongs_to_collection")
    pool = tmdb(f"/collection/{series['id']}")["parts"] if series else []
    genres = "|".join(str(g["id"]) for g in chosen["genres"])
    pool += tmdb("/discover/movie", with_original_language=lang,
                 with_genres=genres, sort_by="popularity.desc")["results"]
    pool += chosen["recommendations"]["results"] + chosen["similar"]["results"]
    ids = list(dict.fromkeys(m["id"] for m in pool if m["id"] != movie_id))[:40]
    if not ids:
        return []
    with ThreadPoolExecutor(3) as ex:
        movies = [m for m in ex.map(safe_details, ids) if m]
    if not movies:
        raise requests.ConnectionError("No candidate movies loaded")
    matrix = TfidfVectorizer(stop_words="english").fit_transform(
        [tags(chosen)] + [tags(m) for m in movies])
    scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    # Small bonus for the same language and the same film series
    for i, m in enumerate(movies):
        if m.get("original_language") == lang:
            scores[i] += 0.15
        other = m.get("belongs_to_collection")
        if series and other and other["id"] == series["id"]:
            scores[i] += 0.3
    return [movies[i] for i in scores.argsort()[::-1][:n]]
