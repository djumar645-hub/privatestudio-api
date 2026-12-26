# privatestudio-api

API FastAPI avec base de données SQLite pour la gestion de projets (`/projects`).

## Prérequis

- Python 3.x
- Git
- Windows PowerShell

## Installation et lancement (Windows PowerShell)

```powershell
# Aller dans le dossier de l'API
cd "C:\Users\User Name\Desktop\PrivateStudio\apps\api"

# Activer l'environnement virtuel
.\.venv\Scripts\Activate.ps1

# Installer les dépendances (si nécessaire)
pip install -r requirements.txt

# Lancer le serveur en mode développement
uvicorn main:app --reload
