# Session de la console ops — comment ça marche

## L'idée, simplement

Quand tu te connectes, la console te donne un **badge** (le cookie). Le badge contient deux choses :

- un **ticket du jour** (jeton d'accès) : valable peu de temps, vérifié à chaque visite ;
- un **bon d'échange** (jeton de renouvellement) : il sert à obtenir un nouveau ticket.

Quand le ticket est périmé, le serveur l'échange tout seul. Tu ne vois rien.

## Le bug corrigé le 2026-11-30

Le serveur reconnaissait un ticket périmé au **nom** de l'erreur (`JWTExpired`). La compilation de
production renomme ce genre de nom (`nJ`) pour raccourcir le code. Le serveur croyait donc que le
ticket était faux : « Accès refusé », jamais d'échange. Il lit maintenant le **code** de l'erreur
(`ERR_JWT_EXPIRED`), qui ne change pas.

Les tests ne l'avaient pas vu : ils simulaient la bibliothèque. Les tests de bout en bout tournent
maintenant sur le **build de production** avec un faux Supabase local.

## Les chemins possibles

```
visite /admin
   │
   ├─ pas de cookie ───────────────────────────────▶ page de connexion
   │
   ├─ ticket valide ──▶ admin ? ── oui ───────────▶ console
   │                        └──── non ───────────▶ « Accès refusé » (403)
   │
   └─ ticket périmé ──▶ échange chez Supabase
                           ├─ accepté ────────────▶ console + cookie neuf (400 jours)
                           ├─ refusé (400/403) ───▶ page de connexion
                           └─ panne ──────────────▶ « Réessayer » (503), cookie gardé

page de connexion avec session valide ───────────▶ console
« Se déconnecter » ──▶ annule la session chez Supabase ──▶ supprime le cookie
```

## Durée

Le cookie vit **400 jours** (maximum accepté par les navigateurs) et repart de zéro à chaque
renouvellement. Tant que tu reviens au moins une fois par an environ, tu restes connecté.

Contrepartie : une personne qui utilise ton navigateur a accès à la console. « Se déconnecter »
annule la session chez Supabase.

## Fichiers (repo `ops`)

| Fichier | Rôle |
|---|---|
| `src/auth/session.ts` | vérifie, renouvelle et annule la session ; durée du cookie |
| `proxy.ts` | aiguillage de chaque requête, pose le cookie renouvelé |
| `src/auth/requireAdmin.ts`, `requireAdminApi.ts` | seconde vérification des pages et des routes |
| `src/auth/actions.ts` | connexion et déconnexion |
| `app/[locale]/admin/unavailable/page.tsx` | écran « Réessayer » |
| `e2e/session.spec.ts`, `e2e/fake-supabase.mjs` | tests sur build de production |
| `http/ops-session.http` | requêtes manuelles |
