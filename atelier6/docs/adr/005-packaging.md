# ADR 005 : packaging de LogiAI

## Question 1 : pourquoi `>=` dans pyproject.toml et `==` dans requirements.txt ?
- **Choix :** `pyproject.toml` donne des versions minimales (`scikit-learn>=1.3`), parce que c'est une bibliothèque : elle doit pouvoir s'installer à côté d'autres packages. `requirements.txt` fige `scikit-learn==1.8.0`, parce qu'il décrit *notre* environnement d'exécution (l'image Docker), qui doit être le même que celui qui a entraîné `model.joblib`.
- **Ce que l'autre choix ferait perdre :** avec `==` dans pyproject, pip refuserait d'installer logiai dès qu'un autre package demande une autre version (conflits). Avec `>=` dans requirements.txt, on perdrait la reproductibilité. On l'a vu à l'étape 5 : le wheel installé tout seul a tiré scikit-learn 1.9.1, et on a eu un `InconsistentVersionWarning` au chargement du modèle.

## Question 2 : le modèle fait-il partie du package ?
- **Choix :** non, il reste à côté, dans `models/`, trouvé grâce à `LOGIAI_HOME`. Le wheel ne contient que le code (vérifié avec `zipfile -l`).
- **Ce que l'autre choix ferait perdre :** si le modèle était dans le wheel, il faudrait refaire une nouvelle version du package à chaque réentraînement, même sans aucun changement de code. On perdrait aussi le volume Docker de l'Atelier 5, qui permet de changer de modèle sans reconstruire l'image. L'inconvénient de notre choix : il faut livrer `models/` avec le wheel et penser à définir `LOGIAI_HOME`.
