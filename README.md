# BotTheater 🎭

Les nouvelles pièces et spectacles annoncés à Phnom Penh, postés automatiquement dans un canal Telegram public, avec le lien vers l'annonce d'origine. 100 % gratuit, sans IA payante.

## Comment ça marche
Toutes les ~15 minutes, le bot :
1. lit les **chaînes et groupes Telegram** de la liste (ex. The Last Stage), les **pages web** (agenda du Petit Journal) et les **flux RSS** (Cambodian Living Arts, ou des pages Facebook converties en RSS) ;
2. garde ce qui parle de théâtre : tout, pour une source 100 % théâtre ; sinon, il faut un mot-clé en khmer, français ou anglais ;
3. ignore ce qu'il a déjà publié, même si deux sources relaient la même annonce ;
4. poste dans le canal : source, début du texte, traduction si l'annonce est en khmer, date et heure si elles sont faciles à repérer, **lien vers l'original**.

À la première lecture d'une source, il ne publie rien : il note où il en est, pour ne pas inonder le canal avec d'anciens messages.

## Mise en route (≈ 30 min, à faire toi-même)

### 1. Le bot et le canal
1. Dans Telegram, ouvre **@BotFather** → `/newbot`.
   - Nom affiché : `BotTheater`.
   - Nom d'utilisateur : il **doit finir par « bot »** (`@BotTheater` est refusé). Essaie `BotTheaterBot`, `BotTheater_bot` ou `TheatrePhnomPenhBot`.
   - BotFather te donne un **jeton** (BOT_TOKEN). Garde-le secret.
2. Crée un **canal public** (ex. `@TheatrePhnomPenh`), puis ajoute le bot comme **administrateur** avec le droit de publier.

### 2. Le compte « lecteur » (pour lire les groupes Telegram)
1. Va sur https://my.telegram.org (connexion avec ton numéro, code reçu dans Telegram) → *API development tools*, et remplis le formulaire :
   - **App title** : `BotTheater`
   - **Short name** : `bottheater` (5 à 32 lettres ou chiffres, sans espace)
   - **URL** : laisser vide
   - **Platform** : **Desktop**. Ce choix ne change rien au fonctionnement : le programme tourne sur un ordinateur ou un serveur, et n'importe quelle option marcherait.
   - **Description** : facultatif, par ex. « Lit les annonces de théâtre ».

   Tu obtiens **api_id** (un nombre) et **api_hash** (une suite de lettres et chiffres). Garde-les secrets.
2. Le compte peut être le tien ou un deuxième numéro. Il ne fait que lire.

### 3. Tester sur ton PC
```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```
(On passe par `python -m pip` car Windows peut bloquer `pip.exe` : « Une stratégie de contrôle d'application a bloqué ce fichier ».)
Copie `.env.example` en `.env` et remplis BOT_TOKEN, CHANNEL_ID, TG_API_ID, TG_API_HASH. Puis :
```powershell
.venv\Scripts\python login.py
```
Telegram t'envoie un code : tape-le. Copie la ligne `TG_SESSION=…` affichée dans `.env`. **Cette clé ouvre ton compte : ne la donne à personne.**

Essai sans rien envoyer (affiche les 3 dernières annonces de chaque source) :
```powershell
.venv\Scripts\python main.py --dry-run --backfill 3
```
Vrai test dans le canal (mets d'abord un canal de test privé dans CHANNEL_ID) :
```powershell
.venv\Scripts\python main.py --backfill 2
```

### 4. Le faire tourner tout seul, gratuitement (GitHub Actions)
1. Crée un compte GitHub, puis un dépôt **public** (illimité et gratuit ; en privé, le quota gratuit ne suffit pas pour une passe toutes les 15 min). Le dépôt ne contient aucune clé : elles vont dans les secrets.
2. Envoie-y tous les fichiers du dossier (sauf `.env`, déjà exclu par `.gitignore`).
3. Dépôt → *Settings* → *Secrets and variables* → *Actions* → ajoute 5 secrets : `BOT_TOKEN`, `CHANNEL_ID`, `TG_API_ID`, `TG_API_HASH`, `TG_SESSION`.
4. Onglet *Actions* → *BotTheater* → **Run workflow** pour un premier essai. Ensuite, il tourne tout seul.

Bon à savoir : GitHub met en pause les tâches planifiées d'un dépôt sans activité pendant 60 jours. Le bot enregistre sa mémoire (`state.json`) à chaque nouveauté, ce qui compte comme activité. Si ça s'arrête quand même, un clic sur *Enable workflow* suffit.

## Ajouter des sources
Tout se passe dans `sources.yaml` :
- **Chaîne ou groupe Telegram** : le nom après `t.me/`. Beaucoup de pages Facebook de théâtre indiquent leur Telegram dans « À propos ».
- **Page Facebook sans Telegram** : crée un flux gratuit sur rss.app ou fetchrss.com à partir de l'adresse de la page, puis ajoute-le en `type: rss`. Les offres gratuites sont limitées : garde-les pour 2 à 5 pages importantes.
- **Mots-clés** : la liste `keywords` du même fichier.

## Fichiers
| Fichier | Rôle |
|---|---|
| `main.py` | une passe complète |
| `sources.yaml` | sources, mots-clés, langue de traduction |
| `readers.py` | lecture Telegram / pages web / RSS |
| `filters.py` | mots-clés, dates, anti-doublons, traduction gratuite |
| `publisher.py` | mise en forme et envoi dans le canal |
| `state.py` → `state.json` | mémoire de ce qui a déjà été vu |
| `login.py` | connexion unique du compte lecteur |
| `test_filters.py` | tests hors ligne : `python -m unittest test_filters` |
