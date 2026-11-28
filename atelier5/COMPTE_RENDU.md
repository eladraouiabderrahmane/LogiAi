# Compte rendu : conteneuriser et déployer LogiAI avec Docker

**Noms :** EL ADRAOUI Abderrahmane  **Groupe :** G3

Environnement : Windows 11, Docker Desktop 29.2.1 (moteur Linux WSL2), Python 3.11.9. Au départ, `python -m pytest` donne **54 passed**.

## 1. Premier constat : ça ne marche que chez moi

| Ce que le projet suppose | Qui le garantit aujourd'hui |
|---|---|
| Python 3.11 et des bibliothèques compatibles avec `model.joblib` (même version de scikit-learn) | moi, avec `.venv` et `requirements.txt` (versions en `>=`, donc pas vraiment garanties) |
| Le fichier `.env` avec les deux clés | moi (il n'est pas dans Git) |
| Des données générées et un modèle entraîné dans `data/` et `models/` | moi, avec `python -m logiai.dataset` puis `python -m logiai.train` (ignorés par Git) |
| Deux terminaux : `uvicorn` sur 8000, puis `python -m http.server 5500` pour la page | moi |
| Les ports 8000 et 5500 libres, la bonne origine dans la liste CORS | moi |

> **Si je donne mon dossier à un camarade, il doit** installer la bonne version de Python, créer un `.venv`, installer les dépendances (et espérer obtenir la même version de scikit-learn), créer son `.env`, générer les données, entraîner le modèle, puis lancer deux serveurs dans deux terminaux sur les bons ports.
>
> **Avec Docker**, il crée son `.env` puis tape `docker compose up -d --build`.

## 2. Mes fichiers

### `.dockerignore`
```
.venv/
.venv_test/
venv/
.git/
.gitignore
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
build/
dist/
*.egg-info/
.env
.vscode/
.idea/
docs/
tests/
```

### `Dockerfile` (API)
```dockerfile
FROM python:3.11-slim
WORKDIR /app

# 1. Dépendances d'abord : couche la plus lente, réutilisée tant que requirements.txt ne change pas
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 2. Le code, puis les données et le modèle (ce qui change le plus souvent en dernier)
COPY logiai/ ./logiai/
COPY data/ ./data/
COPY models/ ./models/

ENV LOGIAI_HOME=/app

# Pour aller plus loin : l'API ne tourne pas en root
RUN useradd --create-home --uid 1000 logiai
USER logiai

EXPOSE 8000
CMD ["uvicorn", "logiai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

`LOGIAI_HOME` : dans l'Atelier 4, `config.py` calculait la racine uniquement à partir de l'emplacement du fichier, donc la variable n'aurait servi à rien. J'ai modifié la ligne pour que le code la lise :
```python
ROOT = Path(os.getenv("LOGIAI_HOME") or Path(__file__).resolve().parent.parent)
```

J'ai aussi séparé les dépendances : `requirements.txt` ne contient plus que l'exécution (c'est lui qui va dans l'image), et `requirements-dev.txt` ajoute `pytest` et `httpx`. `scikit-learn` est figé en `==1.8.0`, la version qui a entraîné le modèle.

### `web/Dockerfile`
```dockerfile
FROM nginx:alpine
# Le contexte de build est la racine du projet : chemins en web/ et nginx/
COPY web/index.html /usr/share/nginx/html/index.html
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

### `nginx/default.conf`
```nginx
server {
    listen 80;
    server_name localhost;

    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # Swagger servi par /api/docs charge /openapi.json : on le relaie aussi à l'API
    location = /openapi.json {
        proxy_pass http://api:8000/openapi.json;
    }

    location /api/ {
        proxy_pass http://api:8000/;                 # TODO 1
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;     # TODO 2
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_connect_timeout 5s;  # API arrêtée : 502 en 3 s au lieu d'un 504 après 60 s
    }
}
```

### `web/index.html` : la ligne modifiée
```js
const API_URL = '/api/v1/predict';
```
J'ai aussi fait deux petites corrections, à cause de l'étape 8. La réponse est lue avec `reponse.json().catch(() => null)`, parce qu'une 502 de Nginx est une page HTML et non du JSON. Et `messageErreur` traite maintenant les codes 502 et 504.

### `docker-compose.yml`
```yaml
services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: logiai-api
    ports:
      - "8001:8000"            # TODO 1 : hôte:conteneur
    env_file:
      - .env                   # TODO 2 : les clés, hors de l'image
    environment:
      LOGIAI_HOME: /app
    volumes:
      - ./models:/app/models   # TODO 3 : modèle et données lus depuis le disque
      - ./data:/app/data
    healthcheck:               # TODO 4 : /health depuis le conteneur (l'image slim n'a pas curl)
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
      interval: 30s
      timeout: 5s
      retries: 3
      start_period: 10s

  web:
    build:
      context: .
      dockerfile: web/Dockerfile
    container_name: logiai-web
    ports:
      - "8080:80"
    depends_on:                # TODO 5 : attendre que l'API soit saine
      api:
        condition: service_healthy
```

## 3. Activité 1 : l'API seule dans un conteneur

```
> docker images logiai
IMAGE        ID             DISK USAGE   CONTENT SIZE
logiai:1.0   2a5d348923a0        736MB          167MB

> docker ps
IMAGE        COMMAND                  STATUS         PORTS                    NAMES
logiai:1.0   "uvicorn logiai.api.…"   Up 4 seconds   0.0.0.0:8001->8000/tcp   logiai-api-test

> curl.exe http://localhost:8001/health
{"status":"ok","model_loaded":true,"auth_configured":true}

POST /v1/predict sans clé      -> 401
POST /v1/predict avec ma clé   -> 200 {"probabilite_retard":0.732,"alerte":true,"seuil":0.4,"model_version":"1.0"}
```

Vérification : `.env` n'est pas dans l'image. `docker run --rm logiai:1.0 ls -a /app` affiche seulement `data logiai models requirements.txt`, et `whoami` dans le conteneur répond `logiai` (pas root).

### Trois expériences pour casser le conteneur

| Expérience | Prévu | Obtenu | Explication |
|---|---|---|---|
| 1. Sans `--env-file` | `/health` OK, mais 401 avec ma clé | `/health` : `{"status":"ok","model_loaded":true,"auth_configured":false}` ; `/v1/predict` avec ma clé : **401** `Clé API invalide` | `.env` est exclu de l'image par `.dockerignore`, et le conteneur ne voit pas mon disque : sans `--env-file`, `LOGIAI_API_KEY` vaut `None`, et une clé non configurée n'est jamais valide. |
| 2. Sans `-p 8001:8000` | curl échoue | conteneur `Up`, colonne PORTS `8000/tcp` (non publié) ; `curl` : **`Failed to connect to localhost port 8001`** ; depuis l'intérieur, `/health` répond | `EXPOSE` ne fait que documenter le port. Seul `-p` ouvre un port sur l'hôte et le relie au conteneur. |
| 3. `--host 127.0.0.1` (image `logiai:test`) | curl échoue malgré `-p` | port publié `0.0.0.0:8001->8000/tcp`, logs `Uvicorn running on http://127.0.0.1:8000` ; `curl` : **`Empty reply from server`** | Dans le conteneur, 127.0.0.1 est le conteneur lui-même. Le trafic redirigé par Docker arrive sur l'interface réseau du conteneur, où uvicorn n'écoute pas. Il faut `0.0.0.0`. |

## 4. Sprint 2 : Docker Compose

```
> docker compose config        (aucune erreur)
> docker compose up -d --build
 Container logiai-api Waiting
 Container logiai-api Healthy
 Container logiai-web Started

> docker compose ps
NAME         STATUS                   PORTS
logiai-api   Up 7 seconds (healthy)   0.0.0.0:8001->8000/tcp
logiai-web   Up 1 second              0.0.0.0:8080->80/tcp
```
L'ordre se voit bien : `web` ne démarre qu'après le passage de `api` à `Healthy`.

### Test de bout en bout (étape 4)
- `http://localhost:8080` : avec ma clé et la livraison de `livraison.json`, la page affiche **« Probabilité de retard : 73.2 %. Alerte : livraison à risque. »**
- `http://localhost:8001/docs` : Swagger répond (200) ; `http://localhost:8001/health` : `{"status":"ok","model_loaded":true,"auth_configured":true}`.

### Étape 5 : les mêmes appels par Nginx (port 8080)

| Requête | Code |
|---|---|
| `GET /api/health` | **200** |
| `POST /api/v1/predict` sans clé | **401** |
| `POST /api/v1/predict` avec une fausse clé | **401** |
| `POST /api/v1/predict` avec la bonne clé | **200** |

Les logs de l'API montrent que Nginx a retiré le préfixe : `172.24.0.3 - "POST /v1/predict HTTP/1.1" 200 OK`. L'adresse 172.24.0.3 est celle du conteneur `web` sur le réseau Docker.

### Étape 6 : F12, onglet Network
- La requête part vers **`http://localhost:8080/api/v1/predict`**, la même origine que la page.
- **Pas de requête OPTIONS préliminaire.** Page et API sont sur la même origine (même schéma, hôte et port), donc le navigateur n'applique pas CORS. Preuve indirecte : le middleware CORS de l'API n'autorise que l'origine 5500, et un `OPTIONS` envoyé à la main avec `Origin: http://localhost:8080` reçoit **400**. Si le navigateur faisait un preflight, la page ne marcherait pas, or elle marche.

### Étape 7 : observer
`docker compose logs --tail=30 api` montre le démarrage d'uvicorn, les healthchecks (`127.0.0.1 - "GET /health" 200`, appel interne) et les appels relayés par Nginx (`172.24.0.3`).

`docker stats` :

| Conteneur | CPU | Mémoire | Réseau (in / out) | Processus (PIDS) |
|---|---|---|---|---|
| logiai-api | 0.36 % | 119.7 MiB / 7.57 GiB | 6.25 kB / 4.71 kB | 36 |
| logiai-web | 0.00 % | 13.1 MiB / 7.57 GiB | 7.79 kB / 13.5 kB | 17 |

L'API (Python, scikit-learn, pandas, modèle chargé) pèse environ 9 fois plus en mémoire que Nginx.

### Étape 8 : casser puis réparer
`docker compose stop api`, puis envoi d'une livraison depuis la page :
- **Reçu :** Nginx répond **502 Bad Gateway**, une page HTML. Dans les logs de `web` : `connect() failed (113: Host is unreachable) while connecting to upstream`.
- Premier essai, avant mon réglage : le premier appel attendait **60 s** puis renvoyait **504 Gateway Timeout**. Nginx avait gardé l'ancienne IP du conteneur et attendait la connexion. Avec `proxy_connect_timeout 5s`, on obtient un 502 en 3 s.
- **Affiché par la page :** avec le code de l'Atelier 4, `reponse.json()` plantait sur la page HTML et on voyait « API injoignable : le serveur est-il lancé ? Sinon, blocage CORS possible… », un message trompeur puisqu'il n'y a plus de CORS. Après correction : **« L'API ne répond pas derrière Nginx (service arrêté ?). Réessayez dans un instant. »**
- `docker compose start api` : l'API repasse `healthy` et la même requête renvoie 200. La page n'a pas besoin d'être rechargée.

### Étape 9 : le volume
```
> docker compose exec api ls -la /app/models
-rwxrwxrwx 1 root root 3553 model.joblib
-rwxrwxrwx 1 root root  367 model_info.json
```
- **Nouveau `model.joblib` :** j'ai relancé `python -m logiai.train` sous Windows. La date du fichier dans le conteneur est passée de 21:23:46 à 21:32:00 sans aucune reconstruction, car le bind mount `./models:/app/models` montre le dossier de mon disque et masque la copie faite par l'image. Il faut quand même un `docker compose restart api`, parce que l'API charge le modèle une seule fois au démarrage (`lifespan`).
- **Un changement dans `logiai/` :** il **n'est pas vu**. Le code a été copié par `COPY logiai/` au build et n'est pas monté. Il faut `docker compose up -d --build`.

## 5. Questions de compréhension

1. **Différence entre une image et un conteneur ?** L'image est un modèle figé, en couches en lecture seule : Python, bibliothèques, code, modèle. Le conteneur est un processus isolé créé à partir de l'image, avec une couche inscriptible éphémère. Une même image peut lancer plusieurs conteneurs, et supprimer un conteneur ne supprime pas l'image.
2. **Pourquoi le navigateur appelle `/api/v1/predict` et pas `api:8000` ?** Le nom `api` n'existe que dans le DNS interne du réseau Docker, pas sous Windows. Le chemin relatif part vers l'hôte et le port de la page (`localhost:8080`), c'est-à-dire vers Nginx, qui lui sait joindre `api:8000`.
3. **Pourquoi `depends_on` seul ne suffit pas ?** Il garantit seulement l'ordre de démarrage : le conteneur `api` est lancé, mais uvicorn et le modèle ne sont peut-être pas encore prêts. Avec `condition: service_healthy`, Compose attend que le healthcheck (`/health`) réussisse avant de démarrer `web`.
4. **Pourquoi `/health` doit rester public ?** Le healthcheck appelle `/health` sans clé. S'il était protégé, il recevrait 401, `urlopen` lèverait une erreur, l'API ne serait jamais `healthy` et `web` ne démarrerait jamais. Il ne révèle de toute façon aucun secret : seulement `model_loaded` et `auth_configured`.
5. **Le reverse proxy protège-t-il l'API ?** Non. Nginx relaie, il ne vérifie rien : c'est toujours FastAPI qui contrôle `X-API-Key`. Et tant que le port 8001 est publié, on peut contourner Nginx complètement (voir ADR 004). La clé tapée dans la page reste aussi visible dans l'onglet Network.

## 6. Pour aller plus loin
- **Utilisateur non-root :** `USER logiai` (uid 1000) dans le `Dockerfile` ; `whoami` répond `logiai`.
- **Dépendances séparées :** `requirements.txt` pour l'exécution (dans l'image), `requirements-dev.txt` pour les tests (`pip install -r requirements-dev.txt`).
- **Clés longues et aléatoires :** mon `.env` utilise des clés générées par `secrets.token_urlsafe(24)`.
- **Ce qui resterait insuffisant en production :** pas de HTTPS, donc la clé circule en clair. Le port 8001 est publié, ce qui permet de contourner Nginx. Une seule clé est partagée par tous les utilisateurs, sans expiration, et elle est saisie dans une page web. Il n'y a ni limitation de débit ni journalisation centralisée, et l'image de base `nginx:alpine` n'est pas figée à une version précise.

## 7. Pull request
Lien : https://github.com/eladraouiabderrahmane/LogiAi/pull/2
