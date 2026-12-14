# CHILO'S MONASTIR — Smart Menu

Menu digital (par QR Code) pour le restaurant **CHILO'S** à Monastir, Tunisie.

Le client scanne le QR Code posé sur sa table et consulte immédiatement le menu
sur son téléphone : catégories, plats, photos, descriptions et prix.

> **Ce site sert uniquement à CONSULTER le menu.**
> Aucune commande, aucun panier, aucun paiement, aucune livraison,
> aucune réservation de table — aucune fonctionnalité d'achat n'existe.

---

## Sommaire

1. [Aperçu](#1-aperçu)
2. [Fonctionnalités](#2-fonctionnalités)
3. [Stack technique](#3-stack-technique)
4. [Structure du projet](#4-structure-du-projet)
5. [Installation](#5-installation)
6. [Premier lancement](#6-premier-lancement)
7. [Guide d'utilisation de l'administration](#7-guide-dutilisation-de-ladministration)
8. [QR Code & impression](#8-qr-code--impression)
9. [Multilingue](#9-multilingue)
10. [API REST](#10-api-rest)
11. [Déploiement](#11-déploiement)
12. [Sécurité](#12-sécurité)
13. [Vérification des données du menu](#13-vérification-des-données-du-menu)
14. [Dépannage](#14-dépannage)

---

## 1. Aperçu

- **Site public** (`/`) : menu consultable, optimisé mobile-first, thème noir /
  rouge inspiré de l'identité réelle de CHILO'S.
- **Tableau de bord privé** (`/admin`) : gestion complète des produits,
  catégories, prix, images, traductions et informations du restaurant.
- **QR Code** : PNG téléchargeable + chevalet de table imprimable.

Identité visuelle reproduite : fond noir, titres de section **rouge effet
pinceau**, typographie blanche condensée en majuscules, prix sur fond rouge,
photo à côté de chaque plat.

## 2. Fonctionnalités

**Côté client**
- Navigation par catégories (Sandwichs, Plats, Suppléments, Suppléments Fromage, Boissons).
- Recherche instantanée par nom de plat (FR / AR / EN, insensible aux accents).
- Fiche produit (photo, nom, prix, description si disponible, disponibilité).
- Statut « Disponible / Indisponible » et badge « À vérifier ».
- 3 langues : Français (défaut), Arabe (RTL complet), Anglais.
- Interface responsive (mobile, tablette, desktop), défilement fluide,
  animations discrètes.
- Icône de lien vers l'Instagram du restaurant.

**Côté administration**
- Connexion protégée par mot de passe (hashé).
- Ajout / modification / suppression de produits.
- Modification des prix.
- Téléversement d'images (logo, hero, photos de plats).
- Ajout / suppression de catégories.
- Traduction des noms et descriptions (FR / AR / EN).
- Disponibilité des produits (disponible / indisponible) + marquage « à vérifier ».
- Modification du logo et des informations du restaurant.
- Génération et impression du QR Code.
- Changement du mot de passe administrateur.

Toute modification apparaît **immédiatement** sur le menu public.

## 3. Stack technique

| Couche    | Technologie                         |
|-----------|-------------------------------------|
| Frontend  | HTML5, CSS3, JavaScript (vanilla)   |
| Backend   | Python 3.10+ / Flask, API REST      |
| Base      | SQLite                              |
| Auth      | Sessions + hachage `pbkdf2` (Werkzeug) |
| QR Code   | `qrcode` + `Pillow`                 |
| Serveur   | `waitress` (production, cross-platform) |

## 4. Structure du projet

```text
CHILOS/
├── app.py                # Application Flask, schéma BDD, API REST, auth, QR
├── config.py             # Configuration (clé secrète, chemins, langue par défaut)
├── database.db           # Base SQLite (créée/seeding au 1er lancement)
├── requirements.txt
├── README.md
│
├── templates/
│   ├── index.html            # Menu public
│   ├── admin_login.html      # Connexion admin
│   └── admin_dashboard.html  # Tableau de bord
│
├── static/
│   ├── css/
│   │   ├── style.css
│   │   └── admin.css
│   ├── js/
│   │   ├── main.js
│   │   └── admin.js
│   ├── images/               # favicon, QR généré
│   └── uploads/              # images téléversées
│
└── qr_codes/
    ├── chilos_qr.png             # QR Code (PNG)
    └── chilos_table_tent.png     # Chevalet de table imprimable
```

## 5. Installation

Prérequis : **Python 3.10+**.

### Windows (PowerShell)

```powershell
cd "c:\projet sm\CHILOS"

# 1. Environnement virtuel
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Dépendances
pip install -r requirements.txt

# 3. Base de données + menu
python -m flask --app app init-db

# 4. Lancer
python app.py
```

### macOS / Linux

```bash
cd chilos
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m flask --app app init-db
python app.py
```

Ouvrir ensuite : **http://localhost:5000**

> La base `database.db` est créée et remplie automatiquement au premier
> lancement si elle n'existe pas.

## 6. Premier lancement

Identifiants par défaut (à changer immédiatement) :

| Utilisateur | Mot de passe      |
|-------------|-------------------|
| `admin`     | `ChilosSmart2026` |

- **Changer le mot de passe** : dashboard → onglet **Mon compte**, ou en ligne de commande :

  ```powershell
  python -m flask --app app set-password
  ```

- Pour définir d'autres identifiants dès l'installation, utiliser les variables
  d'environnement `ADMIN_USERNAME` / `ADMIN_PASSWORD` **avant** `init-db`.

## 7. Guide d'utilisation de l'administration

Accès : **http://localhost:5000/admin**

| Onglet          | Ce que vous pouvez faire |
|-----------------|--------------------------|
| **Produits**    | Bouton *+ Ajouter un produit*. Remplir catégorie, nom (FR obligatoire), noms AR/EN, prix, descriptions, photo (téléverser ou coller une URL), puis cocher *Disponible*. Utiliser les icônes crayon / poubelle pour modifier ou supprimer. Le filtre en haut permet d'afficher une seule catégorie. |
| **Catégories**  | Ajouter ou supprimer une section (Sandwichs, Plats…), choisir une icône et un ordre d'affichage. Une catégorie ne peut être supprimée que si elle est vide. |
| **Restaurant**  | Nom, ville, accroches et messages d'accueil (FR/AR/EN), Instagram, téléphone, adresse, devise, logo et image d'accueil. |
| **QR Code**     | Voir/télécharger le QR Code, saisir l'URL publique définitive puis **Régénérer le QR Code**, et **Imprimer** le chevalet de table. |
| **Mon compte**  | Modifier le mot de passe (8 caractères minimum). |

**Ajouter une photo de plat** : onglet Produits → ouvrir un produit →
*Choisir* à côté du champ « Photo du plat ». Formats acceptés : `png, jpg,
jpeg, webp, gif` (5 Mo maximum). L'image est copiée dans `static/uploads/`.

Tous les textes de l'interface (boutons, catégories, messages) sont traduits
automatiquement en FR/AR/EN ; seuls les **contenus du menu** (noms, descriptions)
sont saisis par l'administrateur pour chaque langue.

## 8. QR Code & impression

Générer le QR Code et le chevalet :

```powershell
python -m flask --app app qr
```

Fichiers produits :
- `qr_codes/chilos_qr.png` — QR Code brut (et copie dans `static/images/`).
- `qr_codes/chilos_table_tent.png` — chevalet de table A6 prêt à imprimer.
- Impression directe possible aussi depuis dashboard → **QR Code** → *Imprimer*.

> **Important** : par défaut le QR pointe vers `http://localhost:5000`, qui ne
> fonctionne que sur la machine locale. **Avant d'imprimer pour le restaurant**,
> mettez l'URL réelle du site dans *QR Code → URL publique du menu* puis
> **Régénérer**, ou définissez la variable `PUBLIC_BASE_URL` et relancez
> `flask --app app qr`.

## 9. Multilingue

- **Français** = langue par défaut.
- **Arabe** = mise en page RTL complète (`dir="rtl"`), police Cairo.
- **Anglais** = traduction de l'interface.
- Sélecteur de langue dans l'en-tête (FR / ع / EN), mémorisé dans le navigateur.
- Lien direct : `http://<site>/?lang=ar` (ou `fr`, `en`).

## 10. API REST

Public (lecture seule) :

```
GET  /api/menu              → réglages + catégories + produits
GET  /api/product/<id>      → détail d'un produit
GET  /health                → {"status": "ok"}
```

Administration (session requise, en-tête `X-CSRF-Token` pour toute écriture) :

```
POST   /api/login                       Se connecter
POST   /api/logout                      Se déconnecter
GET    /api/admin/session               État de session + jeton CSRF
GET    /api/admin/products              Lire tout le menu
POST   /api/admin/products              Créer un produit
PUT    /api/admin/products/<id>         Modifier un produit
DELETE /api/admin/products/<id>         Supprimer un produit
POST   /api/admin/categories            Créer une catégorie
PUT    /api/admin/categories/<id>       Modifier une catégorie
DELETE /api/admin/categories/<id>       Supprimer une catégorie
GET    /api/admin/settings              Lire les informations
PUT    /api/admin/settings              Enregistrer les informations
POST   /api/admin/upload                Téléverser une image (multipart, champ "file")
POST   /api/admin/qr                    Régénérer le QR Code
POST   /api/admin/password              Changer le mot de passe
```

## 11. Déploiement

### Option A — Serveur (VPS Windows/Linux) avec Waitress

```powershell
# Variables d'environnement (recommandé)
$env:SECRET_KEY       = "une-chaine-aleatoire-longue"
$env:PUBLIC_BASE_URL  = "https://menu.chilos.tn"
$env:ADMIN_PASSWORD   = "un-mot-de-passe-solide"

.\.venv\Scripts\waitress-serve.exe --listen=0.0.0.0:8000 app:app
```

Le site est alors accessible sur `http://<ip>:8000`. Placez un reverse proxy
(Nginx / IIS) devant pour le HTTPS, puis utilisez l'URL HTTPS dans le QR Code.

### Option B — Render (hébergement cloud)

1. Pousser le projet sur un dépôt Git.
2. Créer un **Web Service** pointant vers le dépôt.
3. Build : `pip install -r requirements.txt`
4. Start : `gunicorn app:app` (ajouter `gunicorn` aux dépendances côté Linux)
   ou `waitress-serve --listen=0.0.0.0:$PORT app:app`.
5. Variables d'environnement : `SECRET_KEY`, `PUBLIC_BASE_URL`, `ADMIN_PASSWORD`.
6. **Disque persistant** indispensable : la base SQLite (`database.db`) et le
   dossier `static/uploads/` doivent être conservés entre les déploiements.

### Points d'attention en production

- Définir `SECRET_KEY` (sinon une clé locale est générée dans `.secret_key`).
- Définir `PUBLIC_BASE_URL` sur le domaine réel **avant** de générer le QR Code.
- Désactiver le mode debug (`FLASK_DEBUG=0`).
- Sauvegarder régulièrement `database.db`.

## 12. Sécurité

- Mot de passe administrateur haché (`pbkdf2-sha256`), jamais stocké en clair.
- Sessions serveur + cookie `HttpOnly` / `SameSite=Lax`.
- Jeton **CSRF** exigé sur toute requête d'écriture de l'administration.
- Toutes les entrées sont validées (noms requis, prix numérique ≥ 0, catégorie
  existante) et les requêtes SQL sont paramétrées.
- Téléversement d'images limité en taille (5 Mo) et en extension
  (`png, jpg, jpeg, webp, gif`), renommage aléatoire des fichiers.
- L'administration est en `noindex, nofollow` (non référencée).

> Le serveur de développement Flask n'est pas destiné à la production :
> utilisez Waitress ou Gunicorn derrière un reverse proxy HTTPS.

## 13. Vérification des données du menu

Le menu a été transcrit depuis la photo du menu fournie :

- **Sandwichs** : Chawarma 10.9, Chich Taouk 10.9, Kebab Poulet 10.9,
  Escalope Panée 11.5, Kebab Viande 12.5
- **Plats** : Chawarma 19.9, Chich Taouk 19.9, Kebab Poulet 19.9,
  Escalope Crispy 23, Kebab Viande 23.9, Plat Chilo's 25
- **Suppléments** : Brochette Kebab Viande 8, Brochette Chich Taouk 6,
  Brochette Kebab Poulet 6, Chawarma 6, Escalope Crispy 6
- **Suppléments Fromage** : Mozzarella 3, Raclette Fumée 4, Portion Frites (Crinkle) 5
- **Boissons** : Eau 0.5L 1, Canette 2

**À vérifier par l'administrateur** : le bas du menu d'origine était partiellement
masqué par l'interface Instagram. La catégorie **Boissons** est donc marquée
« À vérifier » et l'article **Canette** porte le badge « à vérifier ».
Aucune description de plat n'a été inventée : les champs description sont vides
et peuvent être complétés depuis le tableau de bord.

## 14. Dépannage

| Problème | Solution |
|----------|----------|
| `python` introuvable | Utiliser `py` (Windows) ou `python3`. |
| Le QR ne s'ouvre pas sur le téléphone | Le QR pointe encore vers `localhost`. Mettre l'URL réelle puis Régénérer. |
| Images non affichées | Vérifier la connexion (les photos de démonstration sont des liens) puis remplacer par des photos réelles via l'administration. |
| Mot de passe oublié | `python -m flask --app app set-password`. |
| Repartir de zéro | Supprimer `database.db` puis `flask --app app init-db`. |

---

© CHILO'S MONASTIR — Menu digital. Consultation uniquement.
