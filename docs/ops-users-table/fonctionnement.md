# Tableau des comptes dans la console ops

## En une phrase

La page Utilisateurs disait « il y a 8 comptes » ; elle montre maintenant **lesquels**, avec leur email.

## L'idée, simplement

Imagine un club. Avant, la console était un compteur à la porte : elle disait combien de personnes ont une carte de membre. Maintenant, on peut ouvrir le registre : une ligne par membre, le plus récent en haut.

Comme ce registre contient des adresses personnelles, trois règles :

1. une seule personne a la clé (l'administrateur) ;
2. chaque ouverture du registre est notée dans un cahier (le journal d'audit), **avant** de montrer les pages ;
3. le cahier note « le registre a été ouvert », jamais les adresses.

## Le trajet d'une demande

```
Navigateur (/admin/users)
   |  GET /api/admin/users?offset=0        cookie de session, jamais d'email dans l'adresse
   v
Serveur ops (Next.js)
   |  vérifie la session admin
   |  GET /api/v1/admin/users?limit=50&offset=0     jeton admin
   v
Backend (FastAPI)
   |  1. vérifie le rôle admin et la liste des administrateurs
   |  2. compte les comptes, lit la page demandée
   |  3. écrit « user.list » dans le journal d'audit et l'enregistre
   |  4. seulement ensuite, renvoie les lignes
   v
Tableau affiché (rien n'est mis en cache)
```

Si l'étape 3 échoue, rien n'est renvoyé.

## Ce que montre chaque colonne

| Colonne | Sens |
|---|---|
| Email | Adresse du compte. « Adresse relais Apple » si la personne a choisi de masquer son email : un message envoyé là lui parvient, si l'expéditeur est autorisé chez Apple. |
| Inscription | Date de création du compte. |
| Connexion | Apple, Google ou Email. |
| Offre | Gratuit, Essai ou Premium (un abonnement expiré redevient Gratuit). |
| Sommets vus | Nombre de sommets **différents** consultés. |
| Dernière activité | Dernière consultation d'une prévision, ou « Jamais ». |

**Pourquoi « Sommets vus » et pas « Checks » ?** Ouvrir un seul sommet enregistre 63 prévisions d'un coup (7 jours x 9 heures). Compter les prévisions donnerait « 63 » à quelqu'un qui n'a regardé qu'un sommet.

Les visiteurs sans compte n'apparaissent pas : ils n'ont pas d'email.

## Fichiers impactés

| Dépôt | Fichier | Rôle |
|---|---|---|
| backend | `app/api/v1/endpoints/admin.py` | route `GET /admin/users` |
| backend | `app/services/admin_users.py` | lecture des comptes et audit |
| backend | `app/schemas/admin.py` | forme de la réponse |
| backend | `docs/security.md` | décision et limites |
| ops | `app/api/admin/users/route.ts` | relais côté serveur |
| ops | `src/admin/userList.ts` | appel du backend |
| ops | `src/components/admin/users/useAccounts.ts` | chargement, page suivante, erreurs |
| ops | `src/components/admin/users/AccountsTable.tsx` | tableau (ordinateur) et liste (téléphone) |
| ops | `src/content/privacy.ts` | politique de confidentialité |

## Ce qui reste interdit

Aucun export, aucune recherche par morceau d'email, aucun email dans les logs, l'audit ou les adresses web.
