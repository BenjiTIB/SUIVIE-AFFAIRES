# Suivi des affaires – TIB

Site de suivi des chantiers (marge, achats, commandes, facturation, trésorerie, heures, devis).

- Page unique : `index.html`, publiée avec GitHub Pages.
- Données : base Supabase (projet « SUVIE_AFFAIRES »), lues et écrites directement depuis la page avec la clé publique.
- Mise à jour Graneet : chaque matin à 7 h 45 (tâche planifiée Claude), qui remplit `graneet_donnees` et le point de marge du jour.
- Les champs sur fond jaune sont des saisies manuelles, enregistrées pour tout le monde et tracées dans l'onglet Historique.
