

# traitement/nettoyage.py
# Nettoie les données brutes extraites par scrape_details.py
# Lit depuis  : data/brutes/offres_brutes.json
# Sauvegarde  : data/nettoyees/offres_nettoyees.csv

import json
import csv
import re
import os
import sys

# --- NLTK : bibliothèque de traitement du langage naturel ---
# On l'utilise pour : tokenisation, stop words, lemmatisation
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer

# Téléchargement automatique des ressources NLTK nécessaires
# Ces fichiers sont téléchargés une seule fois sur votre machine
# 'punkt'        : modèle de tokenisation (découpe le texte en mots)
# 'stopwords'    : liste des mots vides par langue
# 'punkt_tab'    : tables de données pour punkt (requis dans versions récentes)
# nltk.download('punkt',     quiet=True)
# nltk.download('stopwords', quiet=True)
# nltk.download('punkt_tab', quiet=True)

# Import de la config (chemins des dossiers)
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'scraping'))
from config import DATA_BRUTES, DATA_NETTOYEES


# ============================================================
# ÉTAPE 1 — NETTOYAGE BASIQUE DU TEXTE
# ============================================================

def nettoyer_texte(texte):
    """
    Nettoie un texte brut extrait du HTML.

    Opérations effectuées dans l'ordre :
        1. Suppression des balises HTML résiduelles (<b>, <i>, etc.)
        2. Remplacement des entités HTML (&amp; &nbsp; etc.)
        3. Suppression des caractères de contrôle (\r \t)
        4. Normalisation des espaces multiples et sauts de ligne
        5. Suppression des espaces en début/fin de chaîne

    Paramètre:
        texte (str) : texte brut à nettoyer

    Retourne:
        str : texte nettoyé, ou chaîne vide si l'entrée est None
    """

    # Sécurité : si la valeur est None (champ non trouvé), on retourne ""
    if not texte:
        return ""

    # Conversion en string (au cas où ce serait un int ou autre)
    texte = str(texte)

    # 1. Suppression des balises HTML résiduelles
    # re.sub() : remplace toutes les occurrences d'un pattern regex
    # '<[^>]+>' : correspond à tout ce qui commence par < et finit par >
    # Exemple : "<b>texte</b>" → "texte"
    texte = re.sub(r'<[^>]+>', ' ', texte)

    # 2. Remplacement des entités HTML courantes
    # Ces entités peuvent subsister après le parsing BeautifulSoup
    texte = texte.replace('&amp;',  '&')
    texte = texte.replace('&nbsp;', ' ')
    texte = texte.replace('&lt;',   '<')
    texte = texte.replace('&gt;',   '>')
    texte = texte.replace('&eacute;', 'é')

    # 3. Suppression des caractères de contrôle
    # \r : retour chariot (Windows)
    # \t : tabulation
    texte = texte.replace('\r', ' ')
    texte = texte.replace('\t', ' ')

    # 4. Normalisation des sauts de ligne multiples
    # '\n{2,}' : deux sauts de ligne ou plus → remplacé par un seul
    texte = re.sub(r'\n{2,}', '\n', texte)

    # 5. Normalisation des espaces multiples
    # ' {2,}' : deux espaces ou plus → remplacé par un seul espace
    texte = re.sub(r' {2,}', ' ', texte)

    # 6. Suppression des espaces autour des tirets (nettoyage esthétique)
    # Exemple : "Télécom  -  Secteur" → "Télécom - Secteur"
    texte = re.sub(r'\s*-\s*', ' - ', texte)

    # 7. Strip final : supprime espaces/sauts de ligne en début et fin
    return texte.strip()


def dedoublonner_liste(liste):
    """
    Supprime les doublons d'une liste EN CONSERVANT L'ORDRE.

    Pourquoi ne pas utiliser set() ?
    → set() ne préserve pas l'ordre des éléments.
    → dict.fromkeys() préserve l'ordre (Python 3.7+).

    Exemple : ["A", "B", "A", "C"] → ["A", "B", "C"]
    """
    return list(dict.fromkeys(liste))


# ============================================================
# ÉTAPE 2 & 3 & 4 — TOKENISATION, STOP WORDS, LEMMATISATION
# ============================================================

'''
Le stemming réduit chaque mot à sa racine commune pour que des formes différentes du même mot soient traitées comme identiques lors de l'analyse. 
Le choix de SnowballStemmer de NLTK plutôt que spaCy parce qu'il est plus léger, 
déjà intégré à NLTK, et suffisant pour ce TP. 
La différence avec la lemmatisation c'est que le stemming tronque le mot mécaniquement 
— le résultat n'est pas toujours un vrai mot français — alors que la lemmatisation retourne toujours la forme canonique du dictionnaire."
'''

# stemming: réduire les mots à leur racine
# Initialisation du stemmer français (Snowball = algorithme de stemming)
# Pourquoi Snowball et pas un lemmatiseur ?
# → spaCy avec modèle français est plus lourd à installer.
# → SnowballStemmer est intégré à NLTK, simple, et suffisant pour ce TP.
# → La différence : lemmatisation donne "travail" depuis "travaillons",
#   le stemming donne "travail" aussi mais par troncature (moins précis, plus rapide).
stemmer = SnowballStemmer('french')

# Chargement des stop words français
# Stop words = mots très fréquents sans valeur sémantique
# Exemples : "le", "la", "de", "et", "un", "pour", "dans"...
stop_words_fr = set(stopwords.words('french'))

# Ajout de stop words spécifiques au contexte RH/emploi
# Ces mots sont fréquents dans les offres mais n'apportent pas d'information
stop_words_fr.update([
    'rekrute', 'poste', 'postes', 'offre', 'emploi',
    'maroc', 'région', 'minimum', 'plus', 'ans'
])


def traiter_texte_nlp(texte):
    """
    Applique le pipeline NLP complet sur un texte nettoyé :
        1. Tokenisation    : découpe le texte en liste de mots
        2. Mise en minuscules
        3. Filtrage        : supprime la ponctuation et les chiffres seuls
        4. Stop words      : supprime les mots vides français
        5. Stemming        : réduit chaque mot à sa racine

    Paramètre:
        texte (str) : texte déjà nettoyé par nettoyer_texte()

    Retourne:
        str : mots traités, séparés par des espaces (format CSV-friendly)
    """

    if not texte:
        return ""

    # 1. TOKENISATION
    # word_tokenize() découpe intelligemment le texte en tokens
    # Exemple : "Bac+5, ingénieur." → ["Bac+5", ",", "ingénieur", "."]
    # language='french' : utilise les règles de tokenisation françaises
    tokens = word_tokenize(texte, language='french')

    # 2. MISE EN MINUSCULES
    # Indispensable : "Data" et "data" doivent être traités comme le même mot
    tokens = [token.lower() for token in tokens]

    # 3. FILTRAGE : on garde uniquement les mots alphabétiques de longueur > 2
    # isalpha() : retourne True si le token ne contient que des lettres
    # len > 2   : supprime les mots très courts ("de", "la", "un" seront
    #             éliminés par les stop words, mais on filtre aussi "a", "y")
    tokens = [token for token in tokens if token.isalpha() and len(token) > 2]

    # 4. SUPPRESSION DES STOP WORDS
    # On ne garde que les tokens qui NE SONT PAS dans notre liste de stop words
    tokens = [token for token in tokens if token not in stop_words_fr]

    # 5. STEMMING (réduction à la racine)
    # Exemple : "confirmé", "confirmer", "confirmation" → "confirm"
    tokens = [stemmer.stem(token) for token in tokens]

    # On retourne les tokens réunis en une chaîne (plus facile à stocker en CSV)
    return ' '.join(tokens)


# ============================================================
# ÉTAPE 5 — NETTOYAGE COMPLET D'UNE OFFRE
# ============================================================

def nettoyer_offre(offre_brute):
    """
    Applique tout le pipeline de nettoyage sur une offre brute.

    Paramètre:
        offre_brute (dict) : une offre telle que lue depuis offres_brutes.json

    Retourne:
        dict : offre avec tous les champs nettoyés + champs NLP ajoutés
    """

    # --- NETTOYAGE BASIQUE DE TOUS LES CHAMPS TEXTE ---
    titre    = nettoyer_texte(offre_brute.get('titre',    ''))
    secteur  = nettoyer_texte(offre_brute.get('secteur',  ''))
    exp      = nettoyer_texte(offre_brute.get('experience', ''))
    region   = nettoyer_texte(offre_brute.get('region',   ''))
    niveau   = nettoyer_texte(offre_brute.get('niveau_etude', ''))
    contrat  = nettoyer_texte(offre_brute.get('type_contrat', ''))
    teletrav = nettoyer_texte(offre_brute.get('teletravail', ''))
    date_pub = nettoyer_texte(offre_brute.get('date_publication', ''))
    date_lim = offre_brute.get('date_limite', '')   # date déjà propre (format JJ/MM/AAAA)
    nb_post  = offre_brute.get('nb_postes', '')

    # Dédoublonnage + nettoyage de chaque compétence
    competences_brutes = offre_brute.get('competences', [])
    competences_propres = dedoublonner_liste([
        nettoyer_texte(c) for c in competences_brutes if c
    ])
    # Stockage sous forme de chaîne séparée par " | " (lisible en CSV)
    competences_str = ' | '.join(competences_propres)

    # --- PIPELINE NLP sur les champs riches en texte ---
    # On applique la tokenisation/stemming sur le titre et le secteur
    # (les champs les plus utiles pour une analyse ultérieure)
    titre_nlp   = traiter_texte_nlp(titre)
    secteur_nlp = traiter_texte_nlp(secteur)

    # --- CONSTRUCTION DU DICTIONNAIRE NETTOYÉ ---
    return {
        "url"              : offre_brute.get('url', ''),
        "titre"            : titre,
        "titre_nlp"        : titre_nlp,       # version tokenisée/stemmée du titre
        "secteur"          : secteur,
        "secteur_nlp"      : secteur_nlp,
        "experience"       : exp,
        "region"           : region,
        "nb_postes"        : nb_post,
        "niveau_etude"     : niveau,
        "competences"      : competences_str,
        "type_contrat"     : contrat,
        "teletravail"      : teletrav,
        "date_publication" : date_pub,
        "date_limite"      : date_lim,
    }


# ============================================================
# SAUVEGARDE CSV
# ============================================================

def sauvegarder_csv_nettoye(offres_nettoyees, nom_fichier="offres_nettoyees.csv"):
    """
    Sauvegarde les offres nettoyées en CSV.
    """
    os.makedirs(DATA_NETTOYEES, exist_ok=True)
    chemin = os.path.join(DATA_NETTOYEES, nom_fichier)

    if not offres_nettoyees:
        print("[!] Aucune offre à sauvegarder.")
        return

    # Les colonnes = les clés du premier dictionnaire
    colonnes = list(offres_nettoyees[0].keys())

    with open(chemin, 'w', newline='', encoding='utf-8-sig') as f:
        # utf-8-sig : ajoute un BOM (Byte Order Mark)
        # Nécessaire pour que Excel (Windows) affiche correctement les accents
        writer = csv.DictWriter(f, fieldnames=colonnes)
        writer.writeheader()         # écrit la ligne d'en-têtes
        writer.writerows(offres_nettoyees)  # écrit toutes les lignes d'un coup

    print(f"[✓] {len(offres_nettoyees)} offres nettoyées sauvegardées dans : {chemin}")


# ============================================================
# BLOC PRINCIPAL
# ============================================================

if __name__ == "__main__":

    # --- Chargement du JSON brut ---
    chemin_json = os.path.join(DATA_BRUTES, "offres_brutes.json")

    with open(chemin_json, 'r', encoding='utf-8') as f:
        offres_brutes = json.load(f)

    print(f"[*] {len(offres_brutes)} offres brutes chargées.")
    print("=" * 55)

    # --- Nettoyage de chaque offre ---
    offres_nettoyees = []
    for i, offre in enumerate(offres_brutes, start=1):
        offre_propre = nettoyer_offre(offre)
        offres_nettoyees.append(offre_propre)

        # Affichage de progression tous les 10 traitements
        if i % 10 == 0 or i == len(offres_brutes):
            print(f"  [*] {i}/{len(offres_brutes)} offres traitées...")

    # --- Sauvegarde ---
    sauvegarder_csv_nettoye(offres_nettoyees)

    # --- Aperçu de la première offre nettoyée ---
    print("\n--- Aperçu de la 1ère offre nettoyée ---")
    for cle, valeur in offres_nettoyees[0].items():
        print(f"  {cle:20s} : {str(valeur)[:80]}")
