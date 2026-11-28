FROM python:3.11-slim
WORKDIR /app

# 1. Dépendances d'abord : couche la plus lente, réutilisée tant que requirements.txt ne change pas
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 2. Atelier 6 : le code n'est plus copié dans /app, on installe le package logiai
#    --no-deps : les dépendances sont déjà installées avec requirements.txt (versions exactes)
#    on supprime /tmp/build après, sinon il resterait une 2e copie du code
COPY pyproject.toml /tmp/build/
COPY logiai/ /tmp/build/logiai/
RUN pip install --no-cache-dir --no-deps /tmp/build && rm -rf /tmp/build

# 3. Les données et le modèle (ce qui change le plus souvent en dernier)
COPY data/ ./data/
COPY models/ ./models/

ENV LOGIAI_HOME=/app

# Pour aller plus loin : l'API ne tourne pas en root
RUN useradd --create-home --uid 1000 logiai
USER logiai

EXPOSE 8000
CMD ["uvicorn", "logiai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
