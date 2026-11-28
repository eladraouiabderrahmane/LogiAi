"""Commande logiai-predict : prédire le retard d'une livraison sans passer par l'API."""

import argparse
import json
import sys
from pathlib import Path

# TODO 1 : la fonction de prédiction (méthode predict de la classe Predictor) et le seuil
from logiai.config import ALERT_THRESHOLD, MODEL_PATH
from logiai.predict import Predictor


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="logiai-predict")
    parser.add_argument("fichier", help="fichier JSON d'une livraison")
    args = parser.parse_args(argv)

    chemin = Path(args.fichier)
    if not chemin.exists():
        print(f"Fichier introuvable : {chemin}", file=sys.stderr)
        return 1

    livraison = json.loads(chemin.read_text(encoding="utf-8"))

    # le modèle n'est pas dans le package, il faut qu'il soit dans LOGIAI_HOME/models
    if not MODEL_PATH.exists():
        print(f"Modèle introuvable : {MODEL_PATH}", file=sys.stderr)
        print("Définissez LOGIAI_HOME (dossier qui contient models/) ou lancez python -m logiai.train", file=sys.stderr)
        return 1

    # TODO 2 : calculer la probabilité de retard
    proba = Predictor(MODEL_PATH).predict(livraison)["probabilite_retard"]

    # TODO 3 : afficher le résultat avec l'alerte si on dépasse le seuil
    texte = f"Probabilité de retard : {round(proba * 100)} %"
    if proba >= ALERT_THRESHOLD:
        texte += " (ALERTE)"
    print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
