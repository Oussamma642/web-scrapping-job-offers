
# ce fichier  va lire urls_collectees.csv, visiter chaque URL d'offre, et extraire les détails de chaque offre.

# urls_collectees.csv
#        ↓
#   Lire chaque URL        (csv)
#        ↓
#   Visiter la page        (requests)
#        ↓
#   Extraire les détails   (BeautifulSoup)
#        ↓
#   Stocker en JSON        (json)

# scrape_details.py
# Visite chaque URL collectée et extrait les détails de l'offre
# Lit depuis : data/brutes/urls_collectees.csv
# Sauvegarde : data/brutes/offres_brutes.json

import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import random
import os
import sys

# Import de la configuration centrale
sys.path.append(os.path.dirname(__file__))
from config import HEADERS, DATA_BRUTES, DELAY_MIN, DELAY_MAX


def extraire_details_offre(url):
    """
    Visite une URL d'offre et extrait tous les détails disponibles.

    Paramètre:
        url (str) : l'URL complète de la page de détail d'une offre

    Retourne:
        dict : dictionnaire contenant tous les champs extraits
               ou None si la page est inaccessible
    """

    try:
        # --- REQUÊTE HTTP ---
        response = requests.get(url, headers=HEADERS, timeout=10)

        if response.status_code != 200:
            print(f"  [!] Erreur HTTP {response.status_code} : {url}")
            return None

        # --- PARSING ---
        # On transforme le HTML brut en arbre navigable
        soup = BeautifulSoup(response.text, 'html.parser')

        # Dictionnaire qui va contenir tous les champs de l'offre
        # On initialise chaque champ à None — si on ne trouve pas la balise,
        # le champ existera quand même (pas d'erreur KeyError plus tard)
        offre = {
            "url"             : url,
            "titre"           : None,
            "secteur"         : None,
            "experience"      : None,
            "region"          : None,
            "nb_postes"       : None,
            "niveau_etude"    : None,
            "competences"     : [],   # liste vide par défaut (plusieurs compétences)
            "type_contrat"    : None,
            "teletravail"     : None,
            "date_publication": None,
            "date_limite"     : None,
        }

        # -------------------------------------------------------
        # 1. TITRE DU POSTE — balise <h1>
        # -------------------------------------------------------
        # .find() retourne le PREMIER élément trouvé (il n'y a qu'un <h1> par page)
        h1 = soup.find('h1')
        if h1:
            # .get_text() extrait le texte brut sans les balises HTML
            # strip=True supprime les espaces et sauts de ligne autour du texte
            offre["titre"] = h1.get_text(strip=True)

        # -------------------------------------------------------
        # 2. SECTEUR D'ACTIVITÉ — <h2 class="h2italic">
        # -------------------------------------------------------
        h2 = soup.find('h2', class_='h2italic')
        if h2:
            offre["secteur"] = h2.get_text(strip=True)

        # -------------------------------------------------------
        # 3. INFOS CLÉS — <ul class="featureInfo"> (premier bloc)
        # Contient : expérience, région, nb postes, niveau d'étude
        # -------------------------------------------------------
        feature_lists = soup.find_all('ul', class_='featureInfo')
        # find_all() retourne une LISTE de tous les <ul class="featureInfo">
        # Il y en a deux sur la page : le premier pour les infos, le second pour le contrat

        if feature_lists:
            # On travaille sur le PREMIER bloc
            premier_bloc = feature_lists[0]

            for li in premier_bloc.find_all('li'):
                # L'attribut title de chaque <li> identifie le type d'information
                titre_li = li.get('title', '')  # get() évite une erreur si 'title' absent

                if 'Expérience' in titre_li:
                    offre["experience"] = li.get_text(strip=True)

                elif 'Région' in titre_li:
                    texte = li.get_text(strip=True)
                    offre["region"] = texte

                    # Extraction du nombre de postes depuis le <b>
                    # Exemple : <b>20</b> poste(s) sur ...
                    b_tag = li.find('b')
                    if b_tag:
                        offre["nb_postes"] = b_tag.get_text(strip=True)

                elif "Niveau d'étude" in titre_li:
                    offre["niveau_etude"] = li.get_text(strip=True)

        # -------------------------------------------------------
        # 4. COMPÉTENCES (SOFT SKILLS) — <span class="tagSkills">
        # -------------------------------------------------------
        # find_all() retourne TOUS les spans de compétences (liste)
        skills = soup.find_all('span', class_='tagSkills')
        for skill in skills:
            texte = skill.get_text(strip=True)
            if texte:  # on n'ajoute pas les chaînes vides
                offre["competences"].append(texte)

        # -------------------------------------------------------
        # 5. TYPE DE CONTRAT ET TÉLÉTRAVAIL — deuxième featureInfo
        # -------------------------------------------------------
        if len(feature_lists) >= 2:
            second_bloc = feature_lists[1]

            for span in second_bloc.find_all('span', class_='tagContrat'):
                titre_span = span.get('title', '')
                texte = span.get_text(strip=True)

                if 'Type de contrat' in titre_span:
                    offre["type_contrat"] = texte

                elif 'Télétravail' in titre_span:
                    offre["teletravail"] = texte

        # -------------------------------------------------------
        # 6. DATE DE PUBLICATION ET DATE LIMITE
        # -------------------------------------------------------
        # <span class="newjob"> contient les deux dates
        newjob = soup.find('span', class_='newjob')
        if newjob:
            texte_complet = newjob.get_text(strip=True)
            offre["date_publication"] = texte_complet

            # La date limite est dans le <b> à l'intérieur du span
            # Exemple : Postulez avant le <b>13/06/2026</b>
            b_tag = newjob.find('b')
            if b_tag:
                offre["date_limite"] = b_tag.get_text(strip=True)

        return offre

    except requests.exceptions.Timeout:
        print(f"  [!] Timeout : {url}")
        return None

    except requests.exceptions.ConnectionError:
        print(f"  [!] Connexion impossible : {url}")
        return None

    except Exception as e:
        print(f"  [!] Erreur inattendue sur {url} : {e}")
        return None


def lire_urls_csv(nom_fichier="urls_collectees.csv"):
    """
    Lit le fichier CSV des URLs collectées à l'étape précédente.

    Retourne:
        list : liste des URLs (chaînes de caractères)
    """
    chemin = os.path.join(DATA_BRUTES, nom_fichier)

    urls = []

    # newline='' et encoding='utf-8' : cohérent avec la façon dont on a écrit le fichier
    with open(chemin, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        # DictReader lit chaque ligne comme un dictionnaire
        # La première ligne (en-tête "url") devient la clé
        for row in reader:
            urls.append(row['url'])

    print(f"[*] {len(urls)} URLs chargées depuis {chemin}")
    return urls


def sauvegarder_json(offres, nom_fichier="offres_brutes.json"):
    """
    Sauvegarde la liste des offres au format JSON.
    Pourquoi JSON ici (et pas CSV) ?
    → Parce que chaque offre a un champ 'competences' qui est une LISTE.
    → Le CSV ne gère pas bien les listes dans une cellule.
    → Le JSON préserve la structure imbriquée naturellement.
    """
    chemin = os.path.join(DATA_BRUTES, nom_fichier)

    with open(chemin, 'w', encoding='utf-8') as f:
        # indent=2 : formatage lisible (indenté)
        # ensure_ascii=False : préserve les caractères arabes/français (accents)
        json.dump(offres, f, ensure_ascii=False, indent=2)

    print(f"\n[✓] {len(offres)} offres sauvegardées dans : {chemin}")


# ============================================================
# BLOC PRINCIPAL
# ============================================================
if __name__ == "__main__":

    # Étape 1 : charger les URLs
    urls = lire_urls_csv()

    offres = []
    total = len(urls)

    print(f"\n[*] Début de l'extraction des détails ({total} offres)...")
    print("=" * 55)

    # Étape 2 : visiter chaque URL et extraire les détails
    for i, url in enumerate(urls, start=1):
        # enumerate(urls, start=1) : donne l'index ET la valeur
        # start=1 : on commence à compter à 1 (plus lisible que 0)
        print(f"  [{i}/{total}] {url.split('rekrute.com')[1][:60]}")

        details = extraire_details_offre(url)

        if details:
            offres.append(details)

        # Pause polie entre chaque requête
        # On ne fait pas de pause après la dernière URL (inutile)
        if i < total:
            delai = random.uniform(DELAY_MIN, DELAY_MAX)
            time.sleep(delai)

    # Étape 3 : sauvegarder en JSON
    sauvegarder_json(offres)

    # Aperçu des 2 premières offres pour validation visuelle
    print(f"\n--- Aperçu des 2 premières offres ---")
    for offre in offres[:2]:
        print(json.dumps(offre, ensure_ascii=False, indent=2))

    