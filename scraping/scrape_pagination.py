

# scrape_pagination.py
# Gère la pagination : collecte les URLs sur plusieurs pages
# Importe la fonction de base depuis scrape_emploi.py (principe DRY)

import sys
import os
import time
import random
import csv

# Permet d'importer depuis le dossier scraping/ (même dossier)
sys.path.append(os.path.dirname(__file__))

from scrape_emploi import get_job_urls   # ← import de VOTRE fonction déjà écrite
from config import KEYWORD, MAX_PAGES, DELAY_MIN, DELAY_MAX, DATA_BRUTES


# ============================================================
# STRATÉGIE A — Nombre fixe de pages
# ============================================================
def scrape_strategie_A(keyword, max_pages):
    """
    Scrape un nombre FIXE de pages, sans vérifier si elles sont vides.

    Avantage  : simple, prévisible
    Limite    : peut scraper des pages vides en fin de résultats
    """
    all_urls = []

    print(f"\n[STRATÉGIE A] '{keyword}' sur {max_pages} pages")
    print("=" * 55)

    for page_num in range(1, max_pages + 1):
        urls_page = get_job_urls(keyword, page=page_num)

        # extend() ajoute chaque élément de urls_page dans all_urls
        # append() aurait ajouté la liste entière comme UN seul élément
        all_urls.extend(urls_page)

        print(f"  [+] Page {page_num} : {len(urls_page)} offres | Cumul : {len(all_urls)}")

        if page_num < max_pages:
            delai = random.uniform(DELAY_MIN, DELAY_MAX)
            print(f"  [~] Pause {delai:.1f}s...")
            time.sleep(delai)

    return all_urls


# ============================================================
# STRATÉGIE B — Détection automatique de la fin
# ============================================================
def scrape_strategie_B(keyword, max_pages=50):
    """
    Scrape jusqu'à ce qu'une page soit vide OU que max_pages soit atteint.
    max_pages ici est un FILET DE SÉCURITÉ pour éviter une boucle infinie.

    Avantage  : s'arrête exactement quand il n'y a plus d'offres
    Limite    : nécessite un max_pages de sécurité
    """
    all_urls = []
    page_num = 1

    print(f"\n[STRATÉGIE B] '{keyword}' — arrêt automatique à la page vide")
    print("=" * 55)

    # Boucle while : continue TANT QUE la page n'est pas vide
    # C'est la différence clé avec le for de la stratégie A
    while page_num <= max_pages:
        urls_page = get_job_urls(keyword, page=page_num)

        # Condition d'arrêt : page vide = plus d'offres = fin des résultats
        if not urls_page:
            print(f"  [!] Page {page_num} vide — fin des résultats détectée.")
            break  # On sort de la boucle proprement

        all_urls.extend(urls_page)
        print(f"  [+] Page {page_num} : {len(urls_page)} offres | Cumul : {len(all_urls)}")

        delai = random.uniform(DELAY_MIN, DELAY_MAX)
        print(f"  [~] Pause {delai:.1f}s...")
        time.sleep(delai)

        page_num += 1  # On passe à la page suivante

    return all_urls


# ============================================================
# SAUVEGARDE CSV (étape 3.4 du TP)
# ============================================================
def sauvegarder_urls_csv(urls, nom_fichier="urls_collectees.csv"):
    """
    Sauvegarde la liste des URLs dans un fichier CSV.
    Pourquoi CSV ? Format simple, lisible, et réutilisable par les scripts suivants.
    """
    # Création du dossier data/brutes/ s'il n'existe pas encore
    os.makedirs(DATA_BRUTES, exist_ok=True)

    chemin = os.path.join(DATA_BRUTES, nom_fichier)

    # newline='' : évite les lignes vides doubles sur Windows
    # encoding='utf-8' : gère les caractères spéciaux (accents, etc.)
    with open(chemin, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["url"])          # En-tête de colonne
        for url in urls:
            writer.writerow([url])        # Une URL par ligne

    print(f"\n[✓] {len(urls)} URLs sauvegardées dans : {chemin}")


# ============================================================
# BLOC PRINCIPAL
# ============================================================
if __name__ == "__main__":

    # --- STRATÉGIE A ---
    urls_A = scrape_strategie_A(KEYWORD, max_pages=MAX_PAGES)

    print(f"\n{'='*55}")
    print(f"[A] Total : {len(urls_A)} URLs")

    # --- STRATÉGIE B ---
    urls_B = scrape_strategie_B(KEYWORD, max_pages=50)

    print(f"\n{'='*55}")
    print(f"[B] Total : {len(urls_B)} URLs")

    # --- SAUVEGARDE ---
    # On utilise les résultats de la Stratégie B (plus complète)
    sauvegarder_urls_csv(urls_B)
