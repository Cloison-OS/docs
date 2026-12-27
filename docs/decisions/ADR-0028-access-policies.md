# ADR-0028 — Politiques d'accès par compte et groupe (source, jours, heures) et certificats SSH à la demande

- **Statut** : **PROPOSÉ** (2026-12-13, piste de réflexion du porteur) ; § 4 (certificats SSH) **caduc** : aucun SSH dans le produit (ADR-0029)
- **Liens** : [ADR-0016](ADR-0016-privilege-model.md) (privilèges), [ADR-0018](ADR-0018-authentication.md) (authentification), [ADR-0022](ADR-0022-tooling-names.md) (CLI `cloison`), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclave `mgmt`), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (mini-PKI), [ADR-0027](ADR-0027-ssh-policy.md) (SSH)

## Contexte
Les comptes de service (population `cloison-service`, ADR-0027 § 1) n'ont pas de second facteur : l'automatisation ne saisit pas de code TOTP. Les sources autorisées sont prévues dans les règles d'accès console, IHM et SSH, mais ces règles ne sont pas rattachées aux comptes. Le porteur propose des **politiques** attachées à des comptes ou à des groupes, qui accordent des droits différents selon la source, le jour et l'heure, comme premier niveau d'accès à la demande (JIT).

Exemple du porteur, pour un même compte ou groupe :

| Politique | Source | Jours | Plage horaire | Droits |
|---|---|---|---|---|
| 1 | `CIDR1` | lundi à vendredi | 08:00–20:00 Europe/Paris | a, b, c |
| 2 | `CIDR2` | tous | toute la journée | e, f, g |

## 1. Modèle [PROPOSÉ]
- **Politique** = **sujets** (comptes, groupes) + **conditions** + **droits**.
- **Groupe de comptes** : objet CloisonOS, distinct des groupes Unix de population (`cloison-local`, `cloison-service`…), qui ne servent qu'à sshd.
- **Conditions**, toutes requises (ET) :
  - `sources` : liste CIDR IPv4/IPv6 ;
  - `canaux` : `console`, `ihm`, `api` (la source n'a pas de sens pour la console locale) ;
  - `jours` : ISO 8601, 1 = lundi … 7 = dimanche ;
  - `plage` : heure de début et de fin locales, ou `toute-la-journée` ; une plage peut passer minuit (20:00–06:00, rattachée au jour de début) ;
  - `fuseau` : nom IANA (`Europe/Paris`) ;
  - `méthode` (facultatif) : méthode d'authentification exigée, par exemple certificat (§ 4).
- **Droits** : rôles de la CLI `cloison` et de l'API (RBAC par Enclave, ADR-0016), jamais un shell en Locked.
- **Évaluation** :
  - refus par défaut ;
  - si plusieurs politiques s'appliquent, leurs droits **s'additionnent** ;
  - pas de règle de refus explicite au départ : on ne l'ajoutera que pour un besoin avéré.

## 2. Heure et fuseau [PROPOSÉ]
- **Plages stockées en heure locale avec leur fuseau**, évaluées au moment de l'accès. Une plage stockée en UTC se décalerait d'une heure à chaque changement d'heure (08:00 à Paris = 07:00 UTC en hiver, 06:00 UTC en été).
- Horodatages des journaux et des événements : UTC.
- L'évaluation dépend de l'horloge : NTP authentifié devient indispensable (B6). Avec `securelevel` 2 (le rôle `hardening` pose 1 aujourd'hui), le noyau refuse les reculs d'horloge de plus d'une seconde, ce qui empêche de rouvrir une plage en reculant l'heure.

## 3. Points d'application [PROPOSÉ]
- **Un seul moteur de décision**, interrogé par PAM, la console, la CLI et l'API, pour que toutes ces voies appliquent les mêmes règles.
- **À la connexion** :
  - un module PAM de la phase `account` (C, sur le modèle de `pam_cloison_totp`) refuse une connexion sans politique applicable ;
  - sshd filtre déjà les sources (`from=` dans `authorized_keys`, `Match Address`), mais il ne sait rien des jours ni des heures.
- **À chaque action** : les droits dépendent du contexte, donc la CLI et l'API réévaluent la politique à chaque commande. Contexte de session : compte, source, canal, méthode d'authentification, heure d'ouverture.
- **Fin de plage** : à l'heure de fin, les sessions ouvertes sont coupées ou perdent les droits de la politique échue. sshd ne coupe pas une session quand la plage se termine.

## 4. Certificats SSH à la demande [CADUC, ADR-0029]
> SSH n'est plus proposé (ADR-0029). Cette section est conservée pour l'historique : ses garde-fous (validité courte, justificatif distinct, approbation humaine) sont à reprendre pour les jetons de l'API.

### Ce que fait un certificat OpenSSH
Un certificat OpenSSH est la clé publique de l'utilisateur, signée par une autorité de confiance de l'appliance (`TrustedUserCAKeys`). Il porte :
- un **numéro de série**, un **identifiant**, des **principals** et une **période de validité** ;
- des **options critiques** :
  - `source-address` : CIDR autorisés ;
  - `force-command` : commande imposée ;
  - `verify-required` : présence physique, pour les clés FIDO ;
- des **extensions** (`permit-pty`, transferts de ports…). Les extensions inconnues de sshd sont ignorées, donc on peut y porter les droits, par exemple `rights@cloison-os.fr`.

Avec `ExposeAuthInfo yes`, sshd transmet à la session le certificat utilisé (variable `SSH_USER_AUTH`). La CLI peut donc lire les droits accordés sans autre appel.

### Flux proposé par le porteur
1. Connexion avec la **clé seule**. Elle n'ouvre qu'une commande de demande, par une entrée `restrict,command="cloison access request",from="<CIDR>"` dans `authorized_keys`.
2. La politique applicable (§ 1) est évaluée. Si elle le permet, la mini-PKI émet un **certificat court** (5 à 15 min) qui reprend les sources, la plage horaire et les droits de cette politique.
3. Le client se reconnecte avec **clé + certificat**. sshd vérifie l'autorité, les principals, la validité et la source, puis la CLI applique les droits portés par le certificat.

### Ce que le certificat apporte, et ce qu'il n'apporte pas
- Le certificat est lié à **la même clé privée** : ce **n'est pas un second facteur d'authentification**. Qui vole la clé peut demander un certificat depuis une source autorisée, dans la plage autorisée.
- Ce qu'il apporte :
  - la clé permanente seule **ne donne aucun droit** ;
  - les droits sont **bornés dans le temps** et **liés à la source** ;
  - chaque élévation laisse une trace : numéro de série, demande, politique appliquée ;
  - la révocation se fait par liste (`RevokedKeys`), mais une validité courte la rend rarement nécessaire.
- Pour **compenser vraiment l'absence de TOTP**, il faut ajouter au moins l'un de ces éléments :
  - **clé non exportable**, stockée dans un TPM, un HSM ou PKCS#11, côté client : on ne peut pas copier la clé, seulement s'en servir sur la machine qui la détient ;
  - **approbation humaine** pour les droits sensibles : un second opérateur valide la demande. C'est le vrai accès à la demande, et le facteur supplémentaire est alors une personne ;
  - **identité de la charge de travail** : la demande passe par l'API en mTLS, avec un certificat client distinct de la clé SSH, émis par la mini-PKI. On a alors deux justificatifs distincts.

### Variante recommandée : demande par l'API, une seule connexion SSH
- La demande passe par l'API (mTLS, relais HTTPS de `mgmt`, ADR-0025), pas par une première session SSH.
- Le service se connecte ensuite **avec le certificat seul**. sshd ne connaît que l'autorité : il n'y a plus aucune clé dans `authorized_keys` pour les comptes de service.
- On évite ainsi une session SSH qui ne sert qu'à demander, et le modèle est le même que pour les fédérés (ADR-0027 § 6, certificats après OIDC).
- Le flux en deux connexions SSH reste possible quand l'API n'est pas exposée.

### Garde-fous d'émission
- **Usage unique, à confirmer** : `AuthorizedPrincipalsCommand` reçoit le numéro de série (`%s`) et l'identifiant (`%i`) du certificat. Un helper compilé (sans interpréteur, ADR-0012) pourrait refuser un certificat déjà utilisé.
- **Autorité SSH** : clé ECDSA P-384, gérée par `cloison-secretd`, distincte de l'autorité X.509 de la mini-PKI.
- **Validité courte** : elle ne dépasse jamais la fin de la plage de la politique.
- **Sessions ouvertes** : la validité n'est vérifiée qu'à l'authentification. La coupure des sessions en fin de plage (§ 3) reste nécessaire.

## 5. Autres protections des comptes de service [PROPOSÉ]
- Aucun shell : `ForceCommand` vers la CLI `cloison`.
- Une clé par usage ; date d'expiration de la clé (`expiry-time`) et du compte ; désactivation automatique d'un compte inutilisé.
- Alerte sur toute tentative refusée par une politique.
- Format des politiques : objet de configuration versionné et signé comme le reste de la configuration. Inspirations possibles : conditions IAM, Cedar, RBAC Kubernetes. Recommandé : un format CloisonOS propre, sans dépendre d'un moteur externe.

## Questions ouvertes
- Format exact des politiques et des groupes (schéma, API, CLI).
- Additivité seule, ou refus explicite.
- Coupure ou rétrogradation des sessions en fin de plage.
- Flux des certificats : par l'API (recommandé) ou en deux connexions SSH.
- Second élément pour les comptes de service : clé non exportable, approbation humaine, mTLS.
- Usage unique des certificats par `AuthorizedPrincipalsCommand` : à tester.

## Conséquences (si validé)
- Nouveau composant : moteur de décision partagé ; module PAM `account` ; autorité SSH dans `cloison-secretd`.
- ADR-0027 : comptes de service par certificats plutôt que par clés dans `authorized_keys`.
- ADR-0016 : les droits RBAC deviennent conditionnels (source, canal, jour, heure).

## Révision du 2026-12-27 : droit d'exclusion de certains blocages (porteur)
Principe **DÉCIDÉ** (2026-12-27, porteur) ; mise en œuvre **après** la gestion des comptes, groupes, comptes de service, politiques et ACL réseau, quand l'API contrôlera les droits à chaque appel.

1. Un **droit explicite** (nom PROPOSÉ : `exempt.lockout.origin`), attachable à une politique conditionnée par des sources (CIDR), permet à ces sources d'**échapper au blocage par origine** (limite des échecs de connexion, ADR-0018) et, à terme, aux bannissements croissants (cloisonos#67). Il n'existe jamais en réglage global.
2. Il **ne contourne jamais** : la limite par compte, la validation stricte des corps (ADR-0041 : tailles, `Content-Type`, schéma), le CSRF, le TLS, ni l'authentification elle-même. Un automate obsolète reste refusé sur un appel non conforme ; il ne verrouille simplement plus le reste de son réseau.
3. **Traçable et auditable** : durée de validité obligatoire ; chaque requête qui en bénéficie est journalisée avec l'identifiant de la politique ; le droit apparaît dans l'audit des politiques.
4. Le recours en cas de blocage reste la **console** (ADR-0029).
