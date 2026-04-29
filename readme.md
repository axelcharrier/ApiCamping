# ApiCamping 
*Ce projet est en lien avec le projet Camping disponible sur mon github*

**Pour installer ce projet, il vous suffit de le cloner et d'effectuer ces tâches :**

## 🛠 Installation

### 1. Prérequis
- **Python 3.8+** installé sur votre machine.
- Un compte **Supabase** (pour la base de données).

### 2. Cloner le projet (si ce n'est pas déjà fait)
```bash
git clone <votre-url-github>
cd ApiCamping
```

### 3. Créer un environnement virtuel (recommandé)
Il est préférable de créer un environnement virtuel pour isoler les dépendances du projet :
```bash
# Créer l'environnement
python -m venv venv

# L'activer (Mac/Linux)
source venv/bin/activate
# L'activer (Windows)
# venv\Scripts\activate
```

### 4. Installer les dépendances
Installez les packages Python requis (Flask, Supabase, etc.) présents dans le fichier `requirements.txt` :
```bash
pip install -r requirements.txt
```

### 5. Configuration des variables d'environnement
Créez un fichier `.env` à la racine du projet et ajoutez-y vos clés Supabase :
```env
SUPABASE_URL=votre_url_supabase
SUPABASE_KEY=votre_cle_anon_supabase
```

### 6. Lancer l'application
Démarrez le serveur Flask de développement :
```bash
flask run --port=5001
# ou selon votre configuration: python app.py
```
L'API devrait maintenant être accessible sur `http://localhost:5001`.

