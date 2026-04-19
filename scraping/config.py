
# config.py
# Fichier de configuration central du projet
# Modifier ici suffit pour changer le comportement de tous les scripts

import os

# --- PARAMÈTRES DE RECHERCHE ---
KEYWORD = "data"          # Mot-clé de recherche sur Rekrute
MAX_PAGES = 5             # Nombre max de pages à scraper

# --- DÉLAIS (respect du serveur) ---
DELAY_MIN = 2             # Délai minimum entre requêtes (secondes)
DELAY_MAX = 4             # Délai maximum entre requêtes (secondes)

# --- CHEMINS DES FICHIERS ---
# os.path.dirname(__file__) = dossier où se trouve config.py (= scraping/)
# os.path.join(...) construit le chemin correctement (Windows et Linux)
BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # = projet_emploi/

DATA_BRUTES    = os.path.join(BASE_DIR, "data", "brutes")
DATA_NETTOYEES = os.path.join(BASE_DIR, "data", "nettoyees")
DATA_ANALYSEES = os.path.join(BASE_DIR, "data", "analysees")

# --- EN-TÊTES HTTP ---
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# --- URL DE BASE ---
BASE_URL = "https://www.rekrute.com"
