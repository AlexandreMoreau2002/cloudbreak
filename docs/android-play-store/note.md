# Android — mise en production sur le Play Store (visée : 2027)

> Notes prises le **2026-12-01**. Rien n'est commencé dans le code : ce document garde ce qui a été
> constaté, pour repartir de là. Les règles Google changent souvent : **les revérifier avant de lancer
> le chantier**.

## 1. En bref

- L'app **tourne sur émulateur Android** avec la même base Expo (essai sur `mobile/` `develop`, 1.0.2).
- La **version release ne compile pas** sans un correctif (traductions, voir §4).
- Le gros chantier est **l'abonnement** : mobile et backend ne connaissent qu'Apple.
- Android était classé **V2** dans le PRD : c'est une version à part entière.

## 2. Côté Google (à lancer tôt)

| Sujet | Détail | Fiabilité |
|---|---|---|
| Compte Play Console | Environ 25 $ une fois | De mémoire |
| Test fermé | Compte perso récent : 12 testeurs Android inscrits 14 jours d'affilée avant de demander la production, puis examen par Google | [Aide Google](https://support.google.com/googleplay/android-developer/answer/14151465?hl=en-IN) |
| Statut « commerçant » | À déclarer avant le **1er février 2027**. Vendre un abonnement fait très probablement de toi un commerçant | [Article](https://smartscope.blog/en/blog/google-play-trader-status-developers-must-declare-february-2026/), source secondaire |
| Coordonnées publiques | À partir du **1er mars 2027**, téléphone et adresse d'un commerçant affichés (boîte postale acceptée) | [Article](https://shiftdelete.net/en/google-play-trader-status-developer-address-phone), source secondaire |
| Évolution possible | Google dit réfléchir à en afficher moins (annonce du 2026-11-30) | [Article](https://geekradar.co/article/google-play-trader-status-address-phone-global), source secondaire |
| Vente | Profil marchand, abonnements mensuel **4,99 €** et annuel **44,99 €**, essai 7 jours, commission d'environ 15 % | Commission de mémoire |
| Fiche | Icône, bannière, captures, formulaire de sécurité des données, classification du contenu, compte de test pour l'examen | De mémoire |
| Suppression de compte | Page web de demande de suppression, en plus de la suppression dans l'app | De mémoire |
| API cible | Android 16 (API 36) depuis le 2026-08-31 ; revérifier l'échéance 2027 | [Aide Google](https://support.google.com/googleplay/android-developer/answer/11926878?hl=en) |
| Facturation | Play Billing 8 minimum ; l'essai embarque déjà la 9.1.0 | [Google](https://developer.android.com/google/play/billing/play-developer-apis-deprecations) |

## 3. Côté code

| Sujet | État au 2026-12-01 | À faire |
|---|---|---|
| Identifiant | Expo déduit `com.alexandremoreau.cloudbreak` | L'écrire dans `android.package` |
| Icône et splash | Icône = chevron du template Expo (`assets/images/android-icon-*.png`) | Mascotte de marque, vérifier le splash |
| Plugins | La liste `plugins` de `app.config.ts` remplace celle de `app.json` | Non bloquant à l'essai (permission BILLING présente) ; à clarifier |
| Paiement mobile | `SubscriptionContext.tsx` filtre les produits non iOS et n'achète qu'avec `apple` | Offres Google, essai, achat, restauration, textes du paywall |
| Paiement backend | Vérification et webhook Apple uniquement | API Google Play, notifications temps réel, accusé de réception, migration DB, console admin |
| Notifications | Jeton Expo en place ; pas de canal Android vu dans le hook | Firebase (FCM), canal de notification |
| Liens `/sommet/…` | Universal Links iOS seulement | `assetlinks.json` côté ops, intent filters, bouton Play Store sur la page |
| Légal | CGU et confidentialité ne parlent que d'Apple | Ajouter Google (paiement, résiliation, remboursement, connexion) |

### Connexion avec Google (souhaitée)

Aujourd'hui : e-mail + mot de passe partout, « Se connecter avec Apple » sur iOS seulement. Google
n'est pas bloquant mais attendu sur Android ; à proposer **aussi sur iOS** (en gardant Apple).

- **Google Cloud** : écran de consentement OAuth, identifiants Web, Android et iOS. Déclarer les
  empreintes SHA-1 de la clé EAS **et** de la clé de signature Play (sinon ça casse depuis le Store).
- **Supabase** : activer le fournisseur Google, en dev et en prod.
- **Mobile** : `@react-native-google-signin/google-signin` (module natif, nouveau build), bouton, et la
  même logique qu'Apple (rattacher la session anonyme ou se connecter).
- **Backend** : a priori rien (JWT toujours émis par Supabase), à vérifier.
- **Cas à tester** : compte Apple avec e-mail masqué puis connexion Google → deux comptes distincts.

## 4. Résultat du premier build (2026-12-01)

Émulateur `Resizable_Experimental_API_34` (Android 14), APK release arm64 (61 Mo), langue anglaise,
serveur `dev-api`. Le lancement a créé une session invité dans le Supabase de dev.

**Passe** : génération du projet natif, bundle JavaScript, build debug (12 min 29), build release après
correctif, onboarding, recherche, score, semaine, météo, profil, écran de compte, bouton retour sur le
paywall.

### Problèmes trouvés

| Priorité | Problème | Piste |
|---|---|---|
| Bloquant | `lintVitalRelease` échoue : les clés iOS de `locales/fr.json` et `en.json` passent dans les ressources Android | Les ranger sous une clé `ios` (testé, le build passe) |
| Bloquant | Aucune offre : « Apple offers could not be loaded », bouton d'essai toujours affiché | Chantier paiement Google |
| Gênant | Le clavier masque le mot de passe et le bouton à la création de compte ([capture](captures/clavier-creation-compte.png)) | `KeyboardAvoidingView` sans `behavior` hors iOS : `account.tsx`, `reset.tsx`, `KeyboardDismissView.tsx` |
| Gênant | Heure et batterie blanches sur fond crème | Aucun style de barre d'état défini dans `src/` |
| Gênant | Barre d'onglets collée à la barre de navigation système ([capture](captures/barre-onglets.png)) | `src/app/(tabs)/_layout.tsx` : `height: 80`, `paddingBottom: 16` fixes, sans zone sûre |
| Avant le Store | Permission `SYSTEM_ALERT_WINDOW` dans l'APK release | La bloquer (`android.blockedPermissions`) |
| Avant le Store | Release signée avec la clé de debug en local | Clés fournies par EAS, profil Android à prévoir dans `eas.json` |

Paywall à l'essai : [capture](captures/paywall-sans-offres.png).

**Touche aussi iOS** : « Oui » / « Non » en dur dans `ConditionsSection.tsx` et `ScoreDetails.tsx`
(un utilisateur en anglais lit « Inversion : Non »).

**Non testé** : notifications, localisation, liens `/sommet/…`, favoris, création d'un compte, mode
sombre, vrai téléphone, AAB, build EAS.

### Refaire l'essai

1. Travailler sur une **copie hors du repo** (sans `ios/`), puis `npm ci` : copier `node_modules`
   bloque, une partie des fichiers est déchargée par iCloud.
2. `./node_modules/.bin/expo prebuild --platform android --no-install`
3. `export ANDROID_HOME="$HOME/Library/Android/sdk"` et `SENTRY_DISABLE_AUTO_UPLOAD=true`
4. `./gradlew :app:assembleRelease -PreactNativeArchitectures=arm64-v8a`
5. `adb install -r app/build/outputs/apk/release/app-release.apk`

Installés pendant l'essai : Gradle 9.3.1, SDK 36, Build-Tools 35 et 36, NDK 27.1, CMake 3.22.1.
Place prise : `~/.gradle` 7,1 Go (2,5 avant), SDK Android 8,8 Go au total. Java 21 a compilé sans souci.

## 5. Ordre conseillé

1. Ouvrir le compte Play, déclarer le statut commerçant, commencer à recruter les 12 testeurs.
2. Corriger le build et l'affichage Android.
3. Paiement Google (mobile et backend).
4. Connexion Google, notifications, liens, textes légaux.
5. Test fermé de 14 jours, puis demande d'accès à la production.
