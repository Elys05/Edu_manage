# EduManage

Plateforme de gestion scolaire adaptée aux établissements d'Afrique de l'Ouest (programme de mentorat FORCE-N).

## Fonctionnalités

- Connexion et inscription avec jetons JWT
- Tableau de bord selon le rôle
- Élèves, enseignants, classes et matières : création, modification, suppression
- Notes et évaluations, bulletins avec moyennes, rangs et mentions
- Absences et retards (appel par classe)
- Emploi du temps avec contrôle des conflits
- Notifications, profil et changement de mot de passe
- Gestion des comptes et rapports par classe (export CSV)

## Technologies

| Partie | Outil |
|---|---|
| Backend | Python, Django 6, Django REST framework, SimpleJWT |
| Frontend | Angular 22 |
| Base de données | PostgreSQL (SQLite possible pour un essai rapide) |
| Documentation API | drf-spectacular (Swagger, Redoc) |

## Rôles

| Rôle | Droits principaux |
|---|---|
| Administrateur | Tout, dont la gestion des comptes |
| Gestionnaire | Données scolaires, annonces, bulletins, rapports |
| Enseignant | Ses évaluations et ses notes, l'appel de ses classes |
| Élève | Consultation de ses informations |
| Parent | Consultation des informations de ses enfants |

## Installation

Prérequis : Python 3.12 ou plus, Node.js, PostgreSQL, Git.

```bash
git clone https://github.com/Elys05/Edu_manage.git
cd Edu_manage
```

### 1. Base de données

```bash
psql -U postgres -c "CREATE DATABASE edumanage;"
```

Sous Windows, si `psql` n'est pas reconnu, utiliser le chemin complet, par exemple `"C:\Program Files\PostgreSQL\18\bin\psql.exe"`.

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

Créer le fichier `backend/.env` :

```
DB_ENGINE=django.db.backends.postgresql
DB_NAME=edumanage
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
DB_HOST=localhost
DB_PORT=5432
```

Sans fichier `.env`, l'application utilise SQLite.

```bash
python manage.py migrate
python manage.py seed_data     # données de démonstration
python manage.py runserver
```

### 3. Frontend (second terminal)

```bash
cd frontend
npm install
npx ng serve --proxy-config proxy.conf.json
```

Ouvrir http://localhost:4200.

## Comptes de démonstration

Créés par `seed_data`. **À utiliser uniquement en local.**

| Rôle | Identifiant | Mot de passe |
|---|---|---|
| Administrateur | `admin` | `Admin@1234` |
| Gestionnaire | `gestionnaire` | `Gestion@1234` |
| Enseignant | `prof.diouf` | `Prof@1234` |
| Parent | `parent.boni` | `Parent@1234` |
| Élève | `christine.boni` | `Eleve@1234` |

## API

Documentation interactive, backend lancé : http://127.0.0.1:8000/api/docs/

| Adresse | Contenu |
|---|---|
| `/api/auth/` | `login`, `register`, `refresh`, `profile`, `password` |
| `/api/users/` | Comptes (administrateur) |
| `/api/eleves/`, `/api/enseignants/` | Élèves et enseignants |
| `/api/classes/`, `/api/matieres/`, `/api/school-years/` | Organisation scolaire |
| `/api/evaluations/`, `/api/notes/`, `/api/bulletins/` | Résultats |
| `/api/absences/` | Présences |
| `/api/emplois-du-temps/` | Emploi du temps |
| `/api/notifications/` | Annonces |
| `/api/projects/` | Projets |
| `/api/dashboard/stats`, `/api/rapports/classes` | Statistiques |

## Tests

```bash
cd backend
python manage.py test

cd ../frontend
npx ng test --watch=false
```

## Organisation du code

```
backend/
  authentication/   comptes et rôles
  academics/        élèves, enseignants, classes, notes, bulletins, emploi du temps
  attendance/       absences
  communication/    notifications
  core/             années scolaires, projets, tableau de bord, rapports
  config/           réglages
frontend/src/app/   une page par dossier, connexion dans auth/
```

## Limites actuelles

- La session expire après 2 heures : il faut se reconnecter.
- Les bulletins doivent être regénérés après une modification de notes.
- La configuration fournie est faite pour le développement. Avant une mise en ligne : `DEBUG=False`, `SECRET_KEY` propre, hôtes et CORS restreints, mots de passe de démonstration supprimés.
