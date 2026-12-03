# Synchro Graneet → Supabase (quotidienne)
Travaille seul, sans question, SANS sous-agent. Graneet en LECTURE SEULE. N'affiche jamais une grosse réponse. Dossier de travail /tmp/sync. R = racine du repo.
0. Graneet get_current_user : si companyId ≠ 3038, arrête-toi sans rien écrire : « ÉCHEC : Graneet est sur la société <nom> (<id>) au lieu de TIB CONSTRUCTION (3038). »
1. SUVIE_AFFAIRES execute_sql : select id, ref_code, graneet_project_id from public.chantiers where actif and graneet_project_id is not null and (derniere_synchro is null or derniere_synchro < now() - interval '12 hours') order by derniere_synchro nulls first limit 20; — 0 ligne : « Rien à faire, tout est à jour. »
2. Pour chaque chantier (P = graneet_project_id, ID = id), dossier /tmp/sync/raw_P :
 - Appels : search_projects id [P] → chantier ; search_bills project [P] _size 20 → situations ; search_orders project [P] _size 25 → commandes ; search_supplier_invoices projectId [P] _size 25 → factures. Pages à partir de 1 tant que hasMore ; lance les pages en parallèle quand totalCount est connu.
 - Réponse sauvegardée dans un fichier (trop grosse) : python3 R/outils/reduire.py <type> <fichier> raw_P/<type>_<page>.json. Réponse affichée : écris directement raw_P/<type>_<page>.json = {"data":[...]} avec UNIQUEMENT les champs listés dans R/outils/reduire.py (jamais de copie brute : ni notes, contacts, adresses, IBAN). Liste vide : {"data":[]}.
 - GRANEET_PROJET=P python3 R/outils/snapshot.py /tmp/sync/raw_P /tmp/sync/out_P ID, puis exécute le contenu de out_P/upsert.sql avec execute_sql (cat, sans commentaire).
3. Échec d'un chantier : une nouvelle tentative, sinon passe au suivant sans toucher à ses données.
4. Message final court : traités / en échec (ref_code + raison) ; marges en baisse de plus de 2 000 € sur 7 jours, calculées en SQL sur public.marge_historique (jointure chantiers pour ref_code).
