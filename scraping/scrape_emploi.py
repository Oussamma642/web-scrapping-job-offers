import requests
from bs4 import BeautifulSoup
import time
import random

def get_job_urls(keyword, page=1):
    """
    Récupère les URLs des offres d'emploi depuis la page de recherche Rekrute.
    
    Paramètres:
        keyword (str) : le mot-clé de recherche (ex: "data", "marketing")
        page (int)    : le numéro de page (défaut = 1)
    
    Retourne:
        list : liste des URLs complètes des offres trouvées sur cette page
    """

    # --- CONSTRUCTION DE L'URL ---
    # base_url : racine du site, réutilisable pour construire les URLs complètes
    base_url = "https://www.rekrute.com"

    # f-string : injection dynamique du mot-clé et du numéro de page dans l'URL
    # Exemple résultat : https://www.rekrute.com/offres.html?p=1&keyword=data
    search_url = f"{base_url}/offres.html?p={page}&keyword={keyword}"

    # --- EN-TÊTES HTTP (POLITESSE ET CONTOURNEMENT) ---
    # Sans ce header, Python envoie "python-requests/2.xx" comme identité
    # ce qui peut déclencher un blocage côté serveur.
    # On simule un navigateur Chrome pour paraître "humain".
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    print(f"[*] Tentative de scraping : {search_url}")

    try:
        # --- ENVOI DE LA REQUÊTE HTTP GET ---
        # requests.get() envoie une requête au serveur et récupère la réponse HTML
        response = requests.get(search_url, headers=headers, timeout=10)
        # timeout=10 : si le serveur ne répond pas en 10s, on abandonne proprement

        # Vérification du code de réponse HTTP
        # 200 = succès | 403 = accès refusé | 404 = page inexistante | 503 = surcharge
        if response.status_code != 200:
            print(f"[!] Erreur HTTP: Code {response.status_code}")
            return []

        # --- DÉBOGAGE (temporaire) ---
        # Sauvegarde du HTML brut pour inspecter manuellement ce que le serveur renvoie
        # À supprimer ou commenter avant la version finale du script
        with open("debug_rekrute.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("[*] HTML brut sauvegardé dans debug_rekrute.html")

        # --- PARSING HTML AVEC BEAUTIFULSOUP ---
        # BeautifulSoup transforme le HTML texte en un arbre d'objets Python
        # 'html.parser' : parseur intégré à Python, pas besoin d'installer autre chose
        soup = BeautifulSoup(response.text, 'html.parser')

        # Affichage du titre pour confirmer qu'on est sur la bonne page
        titre = soup.title.text.strip() if soup.title else "Titre introuvable"
        print(f"[*] Page récupérée : {titre}")

        # --- EXTRACTION DES URLs D'OFFRES ---
        job_links = []

        # On parcourt TOUS les liens <a href="..."> du document
        # Le filtre '/offre-emploi' dans href permet d'isoler uniquement les offres
        # (et d'ignorer les liens de navigation, footer, etc.)
        for a_tag in soup.find_all('a', href=True): # à beuatiful soup: trouve-moi toutes les balises <a> qui ont un attribut href
            
            # Pour chaque balise <a> trouvée, on extrait la valeur de l'attribut href.
            # <a href="/offre-emploi-data-analyst-...html">  →  href = "/offre-emploi-data-analyst-...html"
            href = a_tag['href']

            if '/offre-emploi' in href:
                # Reconstruction de l'URL complète (le href est relatif sur Rekrute)
                # Exemple : "/offre-emploi-data...html" → "https://www.rekrute.com/offre-emploi-data...html"
                # full_url = base_url + href
                full_url = (base_url + href).split('?')[0]

                # Dédoublonnage : on n'ajoute l'URL que si elle n'est pas déjà dans la liste
                if full_url not in job_links:
                    job_links.append(full_url)

        print(f"[+] {len(job_links)} offre(s) trouvée(s) sur cette page.")
        return job_links

    except requests.exceptions.Timeout:
        # Erreur spécifique : le serveur n'a pas répondu dans le délai imparti
        print("[!] Timeout : le serveur met trop de temps à répondre.")
        return []

    except requests.exceptions.ConnectionError:
        # Erreur spécifique : pas de connexion internet ou serveur inaccessible
        print("[!] Erreur de connexion : vérifiez votre accès réseau.")
        return []

    except Exception as e:
        # Capture générale pour toute autre erreur imprévue
        print(f"[!] Erreur inattendue : {e}")
        return []


# === BLOC PRINCIPAL D'EXÉCUTION ===
# Ce bloc ne s'exécute QUE si on lance ce fichier directement
# (pas si on l'importe depuis un autre script — bonne pratique Python)
if __name__ == "__main__":

    mot_cle = "data"
    page_cible = 1

    urls = get_job_urls(mot_cle, page=page_cible)

    print(f"\n{'='*50}")
    print(f"[RÉSULTAT] {len(urls)} URLs récupérées pour '{mot_cle}' (page {page_cible})")
    print('='*50)

    # Affichage des 5 premières URLs pour validation visuelle rapide
    for i, url in enumerate(urls[:5]):
        print(f"  {i+1}. {url}")

    # --- PAUSE POLIE ---
    # Respecte les serveurs entre deux requêtes (déduit du robots.txt)
    # Une pause ALÉATOIRE est moins détectable qu'une pause fixe
    delai = random.uniform(2, 4)
    print(f"\n[*] Pause de {delai:.1f}s avant la prochaine requête...")
    time.sleep(delai)