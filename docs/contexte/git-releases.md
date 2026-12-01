# Releases, stories et reviews

Sorti de `CLAUDE.md` pour alléger le contexte chargé à chaque session. Ce fichier fait autorité sur son sujet.

### Releases (`release/X.Y.Z`)

Premier cas : `release/1.0.0`, créée le 2026-11-01 dans `backend`, `mobile` et `ops` à partir de `develop` (CI verte). La racine n'a pas de branche release.

- **`release/X.Y.Z` ne reçoit que des correctifs** (aucune feature). Un bug trouvé en TestFlight / QA se corrige dans une PR `fix/<nom>` **vers `release/X.Y.Z`** (squash), puis **est reporté dans `develop`** (merge ou cherry-pick). Sans ce report, le bug reviendrait à la release suivante. Les features continuent sur `develop`.
- **Les builds EAS (TestFlight / App Store) partent de `release/X.Y.Z` du mobile**, jamais de `develop`.
- **Environnements pendant une release** (décidé le 2026-11-06) : le **dev sert d'environnement de test** — `dev-api` (backend) suit `release/X.Y.Z` pendant la QA (au lieu de `develop`), Supabase dev, Apple Sandbox. La QA TestFlight se fait avec un build EAS **profil `staging`** (vise `dev-api`/`dev-ops`). La **prod reste vierge** : aucun compte de test dessus, un seul test de fumée (build `production`, compte réel supprimé ensuite) avant la soumission. L'app Dokploy prod suit `release/X.Y.Z` tant que la release n'est pas livrée, puis bascule sur `main` après le merge `--no-ff`. **Supabase prod = projet séparé** (`cloudbreak-prod`) ; un build `production` échoue volontairement si `EXPO_PUBLIC_SUPABASE_URL` / `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` ne sont pas définies dans EAS.
- **Apple en prod** : le backend `APPLE_ENVIRONMENT=Production` accepte aussi les transactions **Sandbox** (review Apple, TestFlight), marquées `apple_environment='Sandbox'` ; le dev reste Sandbox seul. Voir `backend/docs/security.md` (2026-11-06).
- **Livraison** (après QA validée, une fois l'environnement de prod prêt — une fois basculée sur `main`, l'app Dokploy prod redéploie à chaque merge dans `main`) : dans chaque submodule, `release/X.Y.Z` → `main` en **merge commit `--no-ff`** (pas de squash : `main` et `develop` doivent partager l'historique, sinon conflits au retour), tag annoté `vX.Y.Z` poussé, GitHub Release avec notes, puis `main` → `develop` (merge retour). Racine : bump des refs + `docs/versions.md`.
- **Hotfix prod** : branche depuis `main`, PR vers `main`, tag patch (`vX.Y.Z+1`), puis report dans `develop` et dans la release en cours s'il y en a une.
- Ne jamais taguer ni merger dans `main` sans accord explicite d'Alexandre.

### Début de story

1. Lire la story dans `_bmad-output/planning-artifacts/epics.md` (ACs, FRs couverts).
2. Créer la sous-page Notion de checklist de test sous « Cloudbreak - mer de nuage » (`page_id: 325964bd-a185-8035-8585-ff14ef1f76c6`), titre `✅ Tests story {num} — {titre court}` : impact front/back, tests auto, un bloc par AC, résumé.
3. Écrire les tests avant le code (TDD léger : test rouge → implémentation minimale → refactor).

### Clôture de story

1. Merge PR en squash sur `develop`.
2. Cocher la checklist Notion ; `sprint-status.yaml` → `done` (ou `review` avec commentaire).
3. `TODO.md` : **retirer** l'entrée (pas de section « Mergé » : l'historique est dans git et `sprint-status.yaml`).
4. Docs : `docs/story-{epic}-{num}-{slug}.md` dans le submodule ; `backend/docs/product-audit.md` ; `security.md` (backend et/ou mobile) si auth, data, API, secrets ou ports ; README du submodule si installation ou commandes changent ; ce `CLAUDE.md` si stack, structure, conventions ou formule changent.
5. Repo racine : `git add <submodule>` + commit `chore:` + `docs/versions.md`.
6. Remettre le local sur `develop` : `git checkout develop && git pull`, supprimer la branche locale, supprimer la branche distante si elle reste.
7. Réinstaller les dépendances si `package.json` ou `requirements*.txt` ont changé.
8. `git status` propre dans chaque submodule et à la racine.
9. Proposer la story suivante à partir de `epics.md` et `sprint-status.yaml`.

### Reviews après story

- `stairs-import-fixer` (agent projet, `.claude/agents/`) : applique la règle d'escalier des imports.
- `cloudbreak-dev-reviewer` : patterns, ACs, doc.
- `cloudbreak-security` : si la story touche auth, data, API, secrets ou StoreKit.

Ces deux derniers sont cités dans les CLAUDE.md des submodules mais ne figurent pas dans `.claude/agents/` du repo : leur source (setup global ou autre) reste à confirmer.
