# SUIVIE-AFFAIRES

Site de suivi des affaires de TIB CONSTRUCTION (marché, facturation, commandes, marge), publié sur GitHub Pages : https://benjitib.github.io/SUIVIE-AFFAIRES/

## Arborescence
- `index.html` : le site (fichier unique, données lues dans Supabase)
- `logo-tib.svg`, `logo-tib-clair.svg` : logos
- `outils/snapshot.py` : transforme les réponses Graneet en données Supabase
- `outils/reduire.py` : réduit les réponses Graneet aux champs utiles
- `outils/SYNCHRO.md` : procédure de la synchro quotidienne
- `CLAUDE.md` : règles pour les sessions Claude sur ce repo

## Synchro automatique
Une tâche planifiée récupère chaque matin les données Graneet (lecture seule) et met à jour Supabase ; le site les affiche directement.
