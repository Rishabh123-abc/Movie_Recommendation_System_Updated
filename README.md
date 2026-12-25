# Movie Recommender

Search any movie and get similar ones. Data comes live from TMDB.
TMDB supplies candidate movies; the app ranks them with TF-IDF and cosine
similarity on genres, keywords, cast, director and overview.

## Run
1. `pip install -r requirements.txt`
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your TMDB key.
3. `streamlit run app.py`
