import os
import base64
import hashlib
import pandas as pd
import streamlit as st


# SETTINGS

st.set_page_config(
    page_title="Application Pictures Zelda",
    page_icon="🗝️",
    layout="wide"
)

USERS_CSV_PATH = os.path.join("data", "users.csv")

ZELDA_IMAGE_URLS = [
    "https://upload.wikimedia.org/wikipedia/en/2/2a/Link_Artwork_LAR.png",
    "https://upload.wikimedia.org/wikipedia/en/8/84/Princess_Zelda_Artwork_LAR.png",
    "https://upload.wikimedia.org/wikipedia/en/4/4a/Ganon_Artwork_LAR.png",
    "https://upload.wikimedia.org/wikipedia/en/2/2f/Midna_Artwork_Twilight_Princess.png",
    "https://upload.wikimedia.org/wikipedia/en/7/7b/Skull_Kid_Artwork.png",
    "https://upload.wikimedia.org/wikipedia/en/6/6f/Tingle_Artwork.png",
]

# je mets True UNIQUEMENT pour générer les hashes, puis remets False ensuite
GENERATE_HASH_MODE = False



# SESSION STATE

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = None
if "role" not in st.session_state:
    st.session_state.role = None
if "page" not in st.session_state:
    st.session_state.page = "Accueil"



# HASH UTILS

def _b64e(b: bytes) -> str:
    return base64.b64encode(b).decode("utf-8")

def _b64d(s: str) -> bytes:
    return base64.b64decode(s.encode("utf-8"))

def hash_password(plain_password: str, iterations: int = 150_000) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${_b64e(salt)}${_b64e(dk)}"

def verify_password(plain_password: str, stored: str, iterations: int = 150_000) -> bool:
    try:
        algo, salt_b64, hash_b64 = stored.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        salt = _b64d(salt_b64)
        expected = _b64d(hash_b64)
        dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
        return hashlib.compare_digest(dk, expected)
    except Exception:
        return False



# CSV UTILS

def load_users() -> pd.DataFrame:
    if not os.path.exists(USERS_CSV_PATH):
        st.error(f"Fichier introuvable : {USERS_CSV_PATH}")
        st.stop()

    df = pd.read_csv(USERS_CSV_PATH)

    required_cols = {"name", "password", "email", "failed_login_attemps", "logged_in", "role"}
    missing = required_cols - set(df.columns)
    if missing:
        st.error(f"Colonnes manquantes dans users.csv : {missing}")
        st.stop()

    df["name"] = df["name"].astype(str)
    df["password"] = df["password"].astype(str)
    df["email"] = df["email"].astype(str)
    df["role"] = df["role"].astype(str)
    df["failed_login_attemps"] = pd.to_numeric(df["failed_login_attemps"], errors="coerce").fillna(0).astype(int)
    df["logged_in"] = df["logged_in"].astype(str).str.lower().isin(["true", "1", "yes", "y", "vrai"])

    return df

def save_users(df: pd.DataFrame) -> None:
    df_to_save = df.copy()
    df_to_save["logged_in"] = df_to_save["logged_in"].astype(bool)
    df_to_save.to_csv(USERS_CSV_PATH, index=False)

def set_logged_in(df: pd.DataFrame, username: str, value: bool) -> None:
    mask = df["name"] == username
    if mask.any():
        df.loc[mask, "logged_in"] = bool(value)
        save_users(df)


# =========================
# PAGES
# =========================
def page_login(df_users: pd.DataFrame) -> None:
    st.title("🔐 Authentification")
    st.write("Je me connecte pour accéder à l'accueil et à l'album Zelda.")

    with st.form("login_form"):
        username = st.text_input("Nom d'utilisateur")
        password = st.text_input("Mot de passe", type="password")
        submitted = st.form_submit_button("Se connecter")

    if not submitted:
        return

    username = (username or "").strip()

    user_rows = df_users[df_users["name"] == username]
    if user_rows.empty:
        st.error("Utilisateur inconnu.")
        return

    stored_hash = str(user_rows["password"].iloc[0])

    if not verify_password(password, stored_hash):
        st.error("Mot de passe incorrect.")
        return

    # succès
    set_logged_in(df_users, username, True)

    st.session_state.authenticated = True
    st.session_state.username = username
    st.session_state.role = str(user_rows["role"].iloc[0])
    st.session_state.page = "Accueil"

    st.success("Connexion réussie ✅")
    st.rerun()

def page_home() -> None:
    st.title("🏠 Accueil")
    st.write("Bienvenue sur mon application Streamlit Zelda.")
    st.info("Menu à gauche pour ouvrir l'album.")

def page_album() -> None:
    st.title("🖼️ Album Zelda")
    st.write("Objectif : afficher 3 images par ligne.")
    cols = st.columns(3)
    for i, url in enumerate(ZELDA_IMAGE_URLS):
        with cols[i % 3]:
            st.image(url, use_container_width=True)

def sidebar_nav(df_users: pd.DataFrame) -> None:
    st.sidebar.markdown(f"**Bienvenue {st.session_state.username}**")

    choice = st.sidebar.radio("Menu", ["Accueil", "Album Zelda"])
    st.session_state.page = choice

    if st.sidebar.button("Déconnexion"):
        try:
            set_logged_in(df_users, st.session_state.username, False)
        except Exception:
            pass

        st.session_state.authenticated = False
        st.session_state.username = None
        st.session_state.role = None
        st.session_state.page = "Accueil"
        st.rerun()



# MAIN

def main():
    # Mode génération de hash (temporaire)
    if GENERATE_HASH_MODE:
        st.title("Génération de hash (temporaire)")
        st.write("Hash megane / zelda123 :")
        st.code(hash_password("zelda123"))
        st.write("Hash link / masterSword :")
        st.code(hash_password("masterSword"))
        st.stop()

    df_users = load_users()

    if not st.session_state.authenticated:
        page_login(df_users)
        return

    sidebar_nav(df_users)

    if st.session_state.page == "Accueil":
        page_home()
    else:
        page_album()

if __name__ == "__main__":
    main()