# London Student Living

**London Student Living** est une application web Django de gestion des résidences universitaires privées à Londres. Elle centralise la recherche de logements, le dépôt et le traitement des candidatures, les réservations, les paiements et le suivi du séjour étudiant.

---

## Fonctionnalités prévues

### Partie publique
- Page d'accueil et présentation de la plateforme
- Catalogue des résidences et logements avec recherche et filtres (quartier, budget, type, équipements)
- Consultation des détails et des tarifs

### Espace étudiant
- Inscription, connexion et gestion du profil
- Dépôt de candidatures, justificatifs et gestion des garants
- Suivi des candidatures et réponse aux propositions
- Réservations, accords d'occupation, factures et paiements
- Demandes de maintenance, réclamations et réservation des espaces communs

### Espace agent & administration
- Gestion des étudiants, agents et rôles (`ADMISSION`, `FINANCE`, `MAINTENANCE`, `RECEPTION`, `RESPONSABLE`, `ADMIN`)
- Gestion des résidences, bâtiments, logements, tarifs et disponibilités
- Étude des candidatures, envoi des propositions et suivi des réservations
- Suivi financier, maintenance, réclamations et états des lieux

---

## Stack technique

- **Backend** : Python 3.14, Django 6.1.x
- **Base de données** : SQLite (développement local)
- **Frontend** : Django Templates, HTML5, CSS3 (thème vert sauge & crème)
- **Médias** : Pillow

---

## Structure du projet

```text
london_student_living/
├── config/           # Configuration globale (settings.py, urls.py)
├── core/             # Pages publiques (Accueil, Services, À propos, Contact)
├── accounts/         # Utilisateurs personnalisés (email), rôles, profils, auth
├── residences/       # Résidences, bâtiments, logements, filtres
├── applications/     # Candidatures, propositions, réservations
├── templates/        # Templates HTML partagés et par application
├── static/           # CSS, images et ressources statiques
├── manage.py
└── README.md
```

---

## Modèle de comptes

STUDENT  : inscription publique via /comptes/inscription/

AGENT    : création interne par l'administrateur, avec un ou plusieurs Role (ADMISSION, FINANCE, MAINTENANCE, RECEPTION, RESPONSABLE, ADMIN).

La connexion s'effectue via un formulaire unique (/comptes/connexion/) avec redirection automatique vers /comptes/espace-etudiant/ ou /comptes/espace-agent/.


---

## Installation et lancement en local

Bash

### 1. Cloner le dépôt
git clone <URL_DU_DEPOT_GITHUB>
cd london_student_living

### 2. Créer et activer l'environnement virtuel
python -m venv .venv

#### Windows PowerShell :
.venv\Scripts\Activate.ps1
#### Linux / macOS :
source .venv/bin/activate

### 3. Installer les dépendances


pip install --upgrade pip

pip install "Django>=6.1,<6.2" pillow

### 4. Appliquer les migrations
python manage.py migrate

### 5. Créer un compte super-administrateur
python manage.py createsuperuser

### 6. Lancer le serveur de développement
python manage.py runserver


L'application est accessible sur http://127.0.0.1:8000/.

---

pour les test, ajoutez des logement depuis http://127.0.0.1:8000/admin