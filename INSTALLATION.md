# Rétablissement sur Vercel

Pour remplacer la version H1–H6 en panne, mettre à jour uniquement `api/main.py` et `templates/index.html` ou déployer cette archive complète. Aucun script SQL à lancer pour ce dépannage.

Si la migration a échoué avant toute modification des tables EDT, le code reprend la clé publiable historique du projet EDT et fonctionne en mode 4 créneaux, P1 et P2. Le mode historique masque les options qui nécessitent les nouvelles colonnes et refuse les imports incompatibles. Les accès publics à la base restent ceux de l’ancien projet. Prévoir la migration sécurisée après rétablissement.

Si la migration a déjà retiré les droits de la clé publique, définir SUPABASE_SERVICE_ROLE_KEY dans les variables privées de production du projet Vercel avant le redéploiement. Ne jamais placer cette clé dans le dépôt. Utiliser uniquement une clé du projet correspondant à SUPABASE_URL.

Définir SESSION_SECRET avec une valeur aléatoire privée et stable. En son absence, le serveur dérive une clé de session distincte de la clé serveur si celle-ci est disponible. Sans les deux variables, chaque instance génère sa propre clé temporaire et un changement d’instance peut nécessiter une nouvelle connexion.

Pour vérifier le rétablissement, ouvrir /login, se connecter, puis contrôler une fiche existante et son URL ICS. Le test tests/test_vercel.py lance le vrai SDK Supabase dans un processus neuf et simule les réponses de la base.

---

# Mise à jour CESI EDT

## Installer sur Vercel et Supabase

1. Sauvegarder la base existante. Vérifier que le projet Supabase de l’EDT contient bien `public.users` avec `username` et `password_hash`, et `public.plannings` avec `slug`, `creator`, `name`, `year`, `updated_at`, `events_p1`, `events_p2`, `maquette_data` et `teachers_data`. Le schéma de gestion des commandes fourni séparément ne contient pas ces tables. La migration ne crée pas une application vierge.
2. Préparer les variables privées Vercel pour la nouvelle version. Définir `SUPABASE_URL` avec l’URL du projet EDT, `SUPABASE_SERVICE_ROLE_KEY` avec sa clé serveur service_role et `SESSION_SECRET` avec une chaîne aléatoire longue et stable, générée par exemple avec `python -c "import secrets;print(secrets.token_urlsafe(48))"`. Ne jamais les exposer au navigateur. Les utilisateurs devront se reconnecter.
3. Prévoir la bascule au même moment que le déploiement. Dans SQL Editor de la base EDT, exécuter `migration_edt.sql`. Le script réserve l’accès direct aux trois tables au serveur pour les clients de l’application. L’ancienne version utilisant une clé publique cessera de fonctionner. Vérifier au préalable les éventuelles autres applications utilisant directement ces tables avec les rôles anon ou authenticated.
4. Déployer le contenu du dossier à la racine du projet Vercel existant. Conserver le domaine et le relais ICS déjà utilisés. Vérifier sur le relais que les chemins P3 et les sous-groupes sont transmis. Le code de ce relais externe ne figure pas dans l’archive.
5. Contrôler une promotion existante, ses deux flux ICS et son tableau de bord. Créer une promotion de test en mode 6, importer le classeur fourni et vérifier que seule P1 apparaît. Pour tester P3, dupliquer l’onglet EDT P1 dans Excel deux fois, nommer les copies EDT P2 et EDT P3, puis recalculer et enregistrer. Utiliser uniquement des séances de test pour ces copies.

## Utilisation

- Les plannings existants démarrent avec 4 créneaux et 2 promos. Une nouvelle fiche a aussi deux promos jusqu’au premier import. Tout utilisateur connecté peut modifier le format via la roue dentée. Le changement de format laisse les heures déjà enregistrées intactes.
- L’import remplace toutes les séances et détermine les promos par les onglets consécutifs EDT P1 à EDT P3, même sans séance. Chaque semaine doit contenir H1 à H4 ou H1 à H6. Une promo omise est retirée avec ses séances et son flux. Enregistrer le classeur après recalcul des dates dans Excel. Les salles sont conservées si les dates, heures et groupes restent compatibles.
- Le classeur fourni reste en P1 avec deux demi-groupes. H1 et H2 gardent le contenu du matin. H4 et H5 reprennent les anciennes H3 et H4. H3 et H6 sont libres pour de nouveaux cours, sauf les mentions de vacances, jours fériés, rattrapages et périodes en entreprise reprises du créneau précédent. Vérifier les durées des cours et des examens avant diffusion. L’onglet Examens P1 indépendant reste celui du modèle d’origine.
- Les plages proposées sont 08h30–09h40, 09h40–10h50, 10h50–12h00, 13h30–14h50, 14h50–16h10 et 16h10–17h30. Les horaires du classeur font foi lors de l’import. Les boutons H1 à H6 dans le planificateur sont des raccourcis modifiables pour chaque séance.
- Tout utilisateur connecté peut renommer, changer l’année, renseigner un code analytique et un responsable, archiver et restaurer. Le nom du responsable est un champ de recherche sans effet sur les droits. Le créateur reste recherchable. Les fiches sans créateur sont accessibles dans « Toutes les promos ».
- L’archivage masque la fiche dans les vues actives et conserve les abonnements. La suppression exige la saisie du nom exact et retire définitivement la fiche, ses données et les favoris associés. Le renommage conserve les URL.
- Les favoris sont personnels. « Mes promos » regroupe les fiches créées avec le compte connecté. Dans chaque onglet, l’étoile à côté de la recherche filtre les favoris et la boîte d’archives affiche les fiches archivées. On peut combiner plusieurs termes indépendamment de la casse et des accents.

## Vérification hors production

Dans le dossier du projet, installer les dépendances avec `python -m pip install -r requirements.txt pytest httpx`, puis exécuter `python -m pytest -q` et `node tests_volume_horaire.cjs`. Les tests Python simulent Supabase. L’installation en production et le relais ICS externe restent à vérifier sur l’infrastructure cible.
