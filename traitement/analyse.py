# traitement/analyse.py
# Analyse exploratoire des offres d'emploi nettoyées
# Lit depuis  : data/nettoyees/offres_nettoyees.csv
# Sauvegarde  : data/analysees/ (graphiques + rapport JSON)

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
from collections import Counter
from wordcloud import WordCloud
import os
import sys
import re
import json

# Import de la configuration
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'scraping'))
from config import DATA_NETTOYEES, DATA_ANALYSEES

# --- Police matplotlib pour les accents français ---
# Sans ça, matplotlib affiche des carrés à la place des accents
matplotlib.rcParams['font.family'] = 'DejaVu Sans'

# Dossier de sortie pour les graphiques
os.makedirs(DATA_ANALYSEES, exist_ok=True)


# ============================================================
# CHARGEMENT DES DONNÉES
# ============================================================

def charger_donnees():
    """
    Charge le CSV nettoyé dans un DataFrame pandas.

    Pourquoi pandas ?
    → pandas représente les données sous forme de tableau (DataFrame)
    → Il offre des fonctions puissantes pour filtrer, grouper, compter
    → C'est la bibliothèque standard pour l'analyse de données en Python
    """
    chemin = os.path.join(DATA_NETTOYEES, "offres_nettoyees.csv")

    # encoding='utf-8-sig' : cohérent avec la façon dont on a sauvegardé le CSV
    df = pd.read_csv(chemin, encoding='utf-8-sig')

    print(f"[*] {len(df)} offres chargées.")
    print(f"[*] Colonnes disponibles : {list(df.columns)}")
    return df


# ============================================================
# CORRECTION DE LA COLONNE RÉGION
# ============================================================

def extraire_ville(region_brute):
    """
    Extrait le nom de la ville depuis le champ région nettoyé.
    
    Exemple d'entrée : "1poste(s) sur Rabat et région - Maroc"
    Exemple de sortie : "Rabat"

    On utilise une regex pour capturer le mot après "sur"
    """
    if not isinstance(region_brute, str):
        return "Non précisé"

    # Regex : cherche le mot (ou groupe de mots) entre "sur" et "et région" ou "-"
    # \s+ : un ou plusieurs espaces
    # ([A-ZÀ-Ÿa-zà-ÿ\s/]+?) : capture les lettres (y compris accents) de façon non-greedy
    match = re.search(r'sur\s+([A-ZÀ-Ÿa-zà-ÿ\s/]+?)(?:\s+et région|\s+-)', region_brute)
    if match:
        return match.group(1).strip()

    # Si "Tout le Maroc" est mentionné
    if 'tout le maroc' in region_brute.lower():
        return "Tout le Maroc"

    return "Non précisé"


# ============================================================
# ÉTAPE 1 — EXTRACTION DES COMPÉTENCES TECHNIQUES
# ============================================================

# Liste de mots-clés techniques dans le domaine data/IT
# Cette approche par dictionnaire est simple, explicable, et efficace pour un TP
COMPETENCES_TECHNIQUES = [
    # Langages
    'python', 'sql', 'java', 'javascript', 'scala', 'r',
    # Data & BI
    'powerbi', 'power bi', 'tableau', 'spark', 'hadoop',
    'airflow', 'kafka', 'databricks', 'snowflake',
    # Cloud
    'aws', 'azure', 'gcp', 'cloud',
    # ML/IA
    'machine learning', 'deep learning', 'nlp', 'tensorflow',
    'pytorch', 'scikit', 'ia', 'intelligence artificielle',
    # Bases de données
    'oracle', 'postgresql', 'mysql', 'mongodb', 'elasticsearch',
    # DevOps
    'docker', 'kubernetes', 'git', 'devops', 'linux',
    # Méthodes
    'agile', 'scrum', 'api', 'etl', 'data warehouse',
]


def extraire_competences_techniques(df):
    """
    Identifie les compétences techniques dans le titre et le secteur de chaque offre.

    Approche : on cherche chaque mot-clé de notre liste dans le texte de l'offre.
    C'est une approche par dictionnaire (keyword matching) — simple et transparente.

    Retourne:
        list : liste de TOUTES les compétences trouvées (avec répétitions pour le comptage)
    """
    toutes_competences = []

    for _, row in df.iterrows():
        # iterrows() parcourt le DataFrame ligne par ligne
        # _ : index de la ligne (on n'en a pas besoin ici)
        # row : la ligne courante sous forme de Series (dict-like)

        # On construit un texte combiné titre + secteur + competences (tout en minuscules)
        texte = ' '.join([
            str(row.get('titre', '')),
            str(row.get('secteur', '')),
            str(row.get('competences', '')),
            str(row.get('titre_nlp', '')),
        ]).lower()

        # for competence in COMPETENCES_TECHNIQUES:
        #     if competence in texte:
        #         toutes_competences.append(competence)
        for competence in COMPETENCES_TECHNIQUES:
            # \b = word boundary : "r" ne matche plus dans "engineer"
            pattern = r'\b' + re.escape(competence) + r'\b'
            if re.search(pattern, texte):
                toutes_competences.append(competence)
        
    return toutes_competences


# ============================================================
# ÉTAPE 2 — NUAGE DE MOTS
# ============================================================

def generer_nuage_mots(df):
    """
    Génère un nuage de mots à partir des titres NLP de toutes les offres.
    Le nuage de mots visualise les termes les plus fréquents :
    plus un mot est grand, plus il apparaît souvent.
    """
    # Concaténation de tous les titres NLP en un seul grand texte
    texte_global = ' '.join(df['titre_nlp'].dropna().tolist())

    if not texte_global.strip():
        print("[!] Pas assez de texte pour le nuage de mots.")
        return

    # Création du nuage de mots
    # max_words=100   : on affiche les 100 mots les plus fréquents
    # background_color : couleur du fond
    # width/height    : dimensions de l'image
    wordcloud = WordCloud(
        max_words=100,
        background_color='white',
        width=1200,
        height=600,
        colormap='Blues',       # palette de couleurs
        collocations=False      # évite les paires de mots redondantes
    ).generate(texte_global)

    fig, ax = plt.subplots(figsize=(14, 7))
    ax.imshow(wordcloud, interpolation='bilinear')
    ax.axis('off')  # masque les axes (inutiles pour un nuage de mots)
    ax.set_title('Termes les plus fréquents dans les offres Data', 
                 fontsize=16, fontweight='bold', pad=15)

    chemin = os.path.join(DATA_ANALYSEES, "nuage_mots.png")
    plt.savefig(chemin, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[✓] Nuage de mots sauvegardé : {chemin}")


# ============================================================
# ÉTAPE 3 & 4 — STATISTIQUES + VISUALISATIONS
# ============================================================

def graphique_repartition_geographique(df):
    """
    Graphique en barres : répartition des offres par ville.
    Permet de voir quelles villes concentrent le plus d'offres data au Maroc.
    """
    # Application de notre fonction d'extraction de ville sur chaque ligne
    df['ville'] = df['region'].apply(extraire_ville)

    # value_counts() compte les occurrences de chaque valeur unique
    # head(10) : on garde les 10 villes les plus représentées
    top_villes = df['ville'].value_counts().head(10)

    fig, ax = plt.subplots(figsize=(12, 6))

    # Graphique en barres horizontales (plus lisible pour les noms de villes)
    bars = ax.barh(top_villes.index, top_villes.values, color='steelblue', edgecolor='white')

    # Ajout des valeurs numériques à droite de chaque barre
    for bar, val in zip(bars, top_villes.values):
        ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                str(val), va='center', fontsize=10)

    ax.set_xlabel("Nombre d'offres", fontsize=12)
    ax.set_title("Répartition géographique des offres Data (Top 10 villes)",
                 fontsize=14, fontweight='bold')
    ax.invert_yaxis()  # la ville avec le plus d'offres en haut
    plt.tight_layout()

    chemin = os.path.join(DATA_ANALYSEES, "repartition_geographique.png")
    plt.savefig(chemin, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[✓] Graphique géographique sauvegardé : {chemin}")

    return df  # on retourne df avec la colonne 'ville' ajoutée


def graphique_top_competences(competences_list):
    """
    Graphique en barres : Top 10 des compétences techniques demandées.
    """
    if not competences_list:
        print("[!] Aucune compétence technique détectée.")
        return

    # Counter() compte les occurrences de chaque élément dans la liste
    compteur = Counter(competences_list)
    top_10 = compteur.most_common(10)  # les 10 plus fréquentes

    labels = [item[0] for item in top_10]   # noms des compétences
    valeurs = [item[1] for item in top_10]  # nombre d'occurrences

    fig, ax = plt.subplots(figsize=(12, 6))

    bars = ax.bar(labels, valeurs, color='coral', edgecolor='white')

    # Valeurs au-dessus de chaque barre
    for bar, val in zip(bars, valeurs):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(val), ha='center', fontsize=10, fontweight='bold')

    ax.set_xlabel("Compétence", fontsize=12)
    ax.set_ylabel("Nombre d'offres", fontsize=12)
    ax.set_title("Top 10 des compétences techniques dans les offres Data",
                 fontsize=14, fontweight='bold')
    plt.xticks(rotation=30, ha='right')  # rotation pour lisibilité
    plt.tight_layout()

    chemin = os.path.join(DATA_ANALYSEES, "top_competences.png")
    plt.savefig(chemin, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[✓] Graphique compétences sauvegardé : {chemin}")


def graphique_types_contrat(df):
    """
    Graphique circulaire (camembert) : répartition par type de contrat.
    """
    # Nettoyage : on extrait juste le type (CDI, CDD, Stage, etc.)
    def simplifier_contrat(texte):
        if not isinstance(texte, str):
            return "Non précisé"
        texte = texte.strip()
        if not texte:
            return "Non précisé"
        # On prend uniquement le premier mot significatif
        for t in ['CDI', 'CDD', 'Stage', 'Freelance', 'Autre', 'Intérim']:
            if t.lower() in texte.lower():
                return t
        return texte[:20]  # si rien ne correspond, on tronque

    df['contrat_simple'] = df['type_contrat'].apply(simplifier_contrat)
    repartition = df['contrat_simple'].value_counts()

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.pie(repartition.values,
           labels=repartition.index,
           autopct='%1.1f%%',      # affiche le pourcentage sur chaque part
           startangle=90,          # commence à 12h
           colors=plt.cm.Set3.colors)

    ax.set_title("Répartition par type de contrat",
                 fontsize=14, fontweight='bold')
    plt.tight_layout()

    chemin = os.path.join(DATA_ANALYSEES, "types_contrat.png")
    plt.savefig(chemin, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[✓] Graphique contrats sauvegardé : {chemin}")


def graphique_experience(df):
    """
    Graphique en barres : répartition par niveau d'expérience requis.
    """
    def simplifier_experience(texte):
        if not isinstance(texte, str):
            return "Non précisé"
        if 'Débutant' in texte or '-1' in texte:
            return 'Débutant (< 1 an)'
        elif '1 à 3' in texte:
            return 'Junior (1-3 ans)'
        elif '3 à 5' in texte:
            return 'Intermédiaire (3-5 ans)'
        elif '5 à 10' in texte:
            return 'Confirmé (5-10 ans)'
        elif '10' in texte:
            return 'Senior (10+ ans)'
        return 'Non précisé'

    df['exp_simple'] = df['experience'].apply(simplifier_experience)
    repartition = df['exp_simple'].value_counts()

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(repartition.index, repartition.values,
                  color='mediumseagreen', edgecolor='white')

    for bar, val in zip(bars, repartition.values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(val), ha='center', fontsize=10, fontweight='bold')

    ax.set_ylabel("Nombre d'offres", fontsize=12)
    ax.set_title("Répartition par niveau d'expérience requis",
                 fontsize=14, fontweight='bold')
    plt.xticks(rotation=15, ha='right')
    plt.tight_layout()

    chemin = os.path.join(DATA_ANALYSEES, "repartition_experience.png")
    plt.savefig(chemin, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[✓] Graphique expérience sauvegardé : {chemin}")


# ============================================================
# RAPPORT STATISTIQUE
# ============================================================

def generer_rapport_stats(df, competences_list):
    """
    Génère un rapport statistique synthétique au format JSON.
    Ce fichier sera utilisé comme source de données pour le rapport PDF.
    """
    df['ville'] = df['region'].apply(extraire_ville)

    compteur = Counter(competences_list)

    rapport = {
        "total_offres"          : int(len(df)),
        "offres_avec_teletravail": int(df['teletravail'].str.contains('Oui', na=False).sum()),
        "top_10_villes"         : df['ville'].value_counts().head(10).to_dict(),
        "top_10_competences"    : dict(compteur.most_common(10)),
        "repartition_contrats"  : df['type_contrat'].value_counts().head(10).to_dict(),
        "repartition_experience": df['experience'].value_counts().head(8).to_dict(),
        "repartition_niveau"    : df['niveau_etude'].value_counts().head(6).to_dict(),
    }

    chemin = os.path.join(DATA_ANALYSEES, "rapport_stats.json")
    with open(chemin, 'w', encoding='utf-8') as f:
        json.dump(rapport, f, ensure_ascii=False, indent=2)

    print(f"[✓] Rapport statistique sauvegardé : {chemin}")

    # Affichage console
    print("\n" + "="*55)
    print("📊 RAPPORT STATISTIQUE")
    print("="*55)
    print(f"  Total offres collectées     : {rapport['total_offres']}")
    print(f"  Offres avec télétravail     : {rapport['offres_avec_teletravail']}")
    print(f"\n  Top 5 villes :")
    for ville, nb in list(rapport['top_10_villes'].items())[:5]:
        print(f"    - {ville:<25} : {nb} offres")
    print(f"\n  Top 5 compétences techniques :")
    for comp, nb in list(rapport['top_10_competences'].items())[:5]:
        print(f"    - {comp:<25} : {nb} offres")
    print("="*55)

    return rapport


# ============================================================
# BLOC PRINCIPAL
# ============================================================

if __name__ == "__main__":

    # 1. Chargement
    df = charger_donnees()

    print("\n[*] Lancement de l'analyse...")
    print("=" * 55)

    # 2. Extraction des compétences techniques
    print("\n[*] Extraction des compétences techniques...")
    competences = extraire_competences_techniques(df)
    print(f"  → {len(competences)} occurrences de compétences détectées")

    # 3. Génération des visualisations
    print("\n[*] Génération des graphiques...")
    generer_nuage_mots(df)
    df = graphique_repartition_geographique(df)
    graphique_top_competences(competences)
    graphique_types_contrat(df)
    graphique_experience(df)

    # 4. Rapport statistique
    print("\n[*] Génération du rapport statistique...")
    generer_rapport_stats(df, competences)

    print(f"\n[✓] Analyse terminée. Résultats dans : {DATA_ANALYSEES}")