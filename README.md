# GMBScraper

Scraper de prospection basé sur Google Places API + extraction d'email depuis les sites web.

## 1) Installation

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

### macOS / Linux (bash)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 2) Configuration clé API

Créez un fichier `.env` à la racine du projet :

```env
GOOGLE_MAPS_API_KEY=YOUR_KEY
```

## 3) Lancer l'interface de test

```bash
streamlit run app.py
```

Puis ouvrir l'URL affichée (souvent `http://localhost:8501`).

## 4) Déployer en ligne (pour partage Head)

### Option A — Streamlit Community Cloud (simple)
1. Push le repo sur GitHub.
2. Sur Streamlit Cloud: "New app".
3. Choisis ton repo + branche + `app.py`.
4. Dans "Secrets", ajoute:
   - `GOOGLE_MAPS_API_KEY = "..."`
5. Déploie. Tu obtiens une URL publique HTTPS.

### Option B — VPS personnel (plus privé/sécurisé)
- Serveur Ubuntu + Nginx + HTTPS (Let's Encrypt) + mot de passe (Basic Auth ou SSO).
- Déploiement via Docker recommandé.

## 5) Champs exportés
- name
- email
- phone
- website
- address
- category
- rating
- reviews_count
- opening_hours
- place_id

## 6) Notes

- L'exhaustivité dépend du maillage (`--point-spacing`) et rayon de recherche (`--search-radius`).
- L'API Places impose des limites par requête; la déduplication se fait via `place_id`.
- Les emails sont extraits en priorité depuis homepage/contact/about/mentions et liens `mailto:`.
