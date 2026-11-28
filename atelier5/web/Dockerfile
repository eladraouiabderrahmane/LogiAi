FROM nginx:alpine
# Le contexte de build est la racine du projet : chemins en web/ et nginx/
COPY web/index.html /usr/share/nginx/html/index.html
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
