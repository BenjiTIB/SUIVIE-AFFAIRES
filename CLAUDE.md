# Règles du repo SUIVIE-AFFAIRES

- **Site** : un seul fichier `index.html` à la racine (GitHub Pages), données lues dans Supabase (projet SUVIE_AFFAIRES). Ne jamais recopier de données dans la page ni créer une fiche par affaire. Correctifs ciblés, ne pas relire tout le fichier.
- **outils/** : `snapshot.py` (réponses Graneet réduites → `upsert.sql`), `reduire.py` (réduction des réponses), `SYNCHRO.md` (procédure de la tâche planifiée quotidienne 5h45/6h45/7h45 Paris). La copie de `snapshot.py` dans la table Supabase `outils` est une sauvegarde : si tu modifies `outils/snapshot.py`, mets aussi à jour `public.outils` (nom='snapshot.py').
- **Graneet** : lecture seule pour la synchro ; vérifier companyId=3038 (TIB CONSTRUCTION) avant toute synchro ou écriture ; ne pas recréer de commande fournisseur si une facture en a déjà une.
- **Supabase** : seulement les colonnes utiles, pas de `select *` sur `graneet_donnees` ni `outils` ; calculs en SQL.
- Toute modification se publie par commit sur `main` (GitHub Pages se met à jour seul). Autorisation permanente : pousser directement sur `main` sans demander (après avoir poussé la branche de travail éventuelle).
- **Comptes** : toute nouvelle table doit recevoir la règle restrictive `compte_valide` (`using (public.est_valide())`), sinon un compte non validé y a accès ; toute fonction `security definer` doit vérifier `est_valide()` ou `est_admin()`.
