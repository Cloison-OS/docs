# ADR-0036 — Dépôts CloisonOS : inscription par certificat mTLS, niveaux de service, exposition par CloisonOS

- **Statut** : principes, inscription par CSR et certificat mTLS, niveaux gratuit et souscrit, synchronisation de dépôt réservée au niveau souscrit **DÉCIDÉ** (2026-12-24, porteur) ; sel embarqué et preuve de travail **REJETÉ** (2026-12-24, porteur) ; révision du 2026-12-24 (arbitrage A30) : autorité, certificats P-384, durée, révocation, jeton, quotas de départ, inscription, frontal intégré au service de l'appliance, conservation, disponibilité en cas d'attaque **DÉCIDÉ** ; offres et prix **hors des chantiers techniques** ; stockage du compteur annuel d'inscriptions **OUVERT**
- **Liens** : [ADR-0035](ADR-0035-geoip-ip-reputation.md) (listes GéoIP et réputation), [ADR-0012](ADR-0012-attack-surface-reduction.md) (B22, base paquet par paquet jusqu'au dépôt CloisonOS), [ADR-0009](ADR-0009-crypto-policy.md) (profil TLS, ECDSA P-384), [ADR-0027](ADR-0027-ssh-policy.md) (famille 25519 écartée pour les signatures), [ADR-0021](ADR-0021-deployment-target-scaleway.md) (Scaleway, deux AZ), [ADR-0022](ADR-0022-tooling-names.md) (noms `cloison-*`), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (`cloison-secretd`), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked)

## Contexte
Les appliances téléchargeront leurs mises à jour (paquets de la base et des composants `cloison-*`) et leurs listes GéoIP et réputation (ADR-0035) depuis des dépôts CloisonOS. Pour une posture souveraine, la sécurité de ces dépôts est une étape cruciale : il faut contrôler qui y accède, sans collecter de données sur les intégrations, et maîtriser les coûts d'exposition. Beaucoup de cibles demanderont un fonctionnement isolé (*air gap*), avec un miroir interne de type Pulp ou Foreman/Katello.

## Décision (DÉCIDÉ 2026-12-24, porteur)
1. **Dépôts CloisonOS** pour les paquets et pour les données signées (listes GéoIP et réputation).
2. **Accès par certificat mTLS seulement.** Chaque installation génère sa paire de clés. Une **inscription** préalable fait signer la clé par CloisonOS, qui délivre un certificat client pour l'accès aux dépôts. Sans certificat valide, les dépôts ne répondent pas.
3. **Inscription minimale.** Elle ne demande aucune information autre qu'un texte à copier-coller : la demande de signature (CSR). Elle se fait depuis l'interface web, la CLI `cloison` ou l'API, ou, pour un site isolé, depuis un site d'inscription.
4. **Miroirs tiers.** Le même procédé délivre un certificat utilisable par un miroir interne (Pulp, Foreman/Katello, miroir CloisonOS), pour les sites isolés.
5. **Niveaux de service portés par le certificat** :
   - **gratuit** : quotas de requêtes et de bande passante qui permettent la mise à jour d'une appliance, **pas la synchronisation d'un dépôt** ;
   - **souscrit** : seul niveau qui permet la synchronisation d'un dépôt, donc les miroirs. Les coûts de transfert d'un fonctionnement isolé ne peuvent pas être autofinancés.
6. **Plafonnement des usages** du niveau gratuit, pour la maîtrise des coûts. En plus, limite stricte par adresse IP source.
7. **Correctifs de sécurité jamais bloqués** au niveau gratuit : ils ont leur propre quota, que la consommation du reste n'épuise pas. C'est la condition du délai de patch CVE.
8. **Fin de souscription sans interruption** : l'appliance revient au niveau gratuit et continue à recevoir ses correctifs.
9. **Statistiques anonymes.** Aucune donnée de l'intégration n'est collectée : ni configuration, ni topologie, ni nom, ni adresse interne.
10. **À terme, exposition par CloisonOS seulement.** Les dépôts sont stockés dans des buckets Scaleway privés, joints par l'accès privé du VPC, et exposés seulement par des instances CloisonOS, avec la GéoIP et la réputation d'ADR-0035.

## Rejeté (2026-12-24, porteur)
- **Sel embarqué pour prouver l'origine CloisonOS.** Le code est public (BSD-2-Clause) et l'image est téléchargeable : tout secret embarqué s'extrait. Ce serait de l'obfuscation, pas un contrôle.
- **Preuve de travail à chaque requête.** Elle rendait coûteuse la fabrication d'identités sans contrôler l'accès, et un attaquant équipé de GPU la calcule bien plus vite qu'une appliance. L'inscription et le certificat signé donnent un vrai contrôle : on sait ce qui a été délivré, et on peut révoquer.

## Autorité de certification (PROPOSÉ)
1. **Racine hors ligne** : clé conservée hors ligne (coffre aujourd'hui, HSM en cible), comme la clé de signature des versions. Elle ne signe que les intermédiaires et leurs listes de révocation.
2. **Un intermédiaire en ligne par niveau** : « gratuit » et « souscrit ». Le niveau d'un certificat découle de son émetteur, et aussi d'un OID de politique (sous l'arc d'entreprise 68176, ADR-0032). Changer de niveau impose une nouvelle signature.
3. **Certificats minimaux** : usage `clientAuth` seul. Le sujet du CSR est **ignoré et réécrit** : le CN devient l'empreinte SHA-256 de la clé publique, sans autre attribut. Aucune information saisie dans la demande ne se retrouve dans le certificat.
4. **Clés acceptées** : ECDSA P-384 (profil d'ADR-0009), et P-256 pour la compatibilité des miroirs tiers. RSA, la famille 25519 et toute clé plus faible sont refusés à l'inscription.
5. **Durée** : un an au plus. Au niveau souscrit, la durée s'arrête à la fin du contrat.
6. **Révocation** : liste de révocation (CRL) publiée par le frontal et vérifiée à chaque connexion. Motifs : clé compromise, abus. Pas de révocation pour une fin de souscription : le certificat expire.
7. **Registre** : seulement le numéro de série, l'empreinte, l'émetteur et les dates. Ni adresse IP, ni contact.
8. **Ancre du serveur** : le certificat serveur des dépôts est émis par une autorité CloisonOS, compilée dans l'image en Locked et configurée en Flex. L'appliance ne dépend pas des autorités publiques du web.

## Inscription (PROPOSÉ)
1. **Appliance** : `cloison-secretd` génère la clé et le CSR, jamais exportés hors de lui pour la clé. L'interface web, la CLI et l'API soumettent le CSR et installent le certificat. En ligne, l'appliance peut s'inscrire seule au niveau gratuit, au premier démarrage.
2. **Site isolé** : le CSR est copié vers le site d'inscription, le certificat est recopié en retour. Un miroir tiers génère son CSR avec ses propres outils (par exemple `openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-384`) ; la documentation donne la commande.
3. **Niveau souscrit** : le CSR est accompagné d'un **jeton opaque** remis à la souscription. La facturation connaît le lien entre jeton et client ; l'autorité ne connaît que le lien entre jeton et numéro de série ; les dépôts ne voient que le niveau. Un jeton permet un nombre borné de certificats, prévu au contrat.
4. **Passage au niveau souscrit** : la même clé peut être signée de nouveau avec le jeton ; l'ancien certificat gratuit est alors révoqué.
5. **Renouvellement** : en ligne, automatique avant l'expiration, authentifié par le certificat en cours, avec une nouvelle clé. Pour un site isolé, nouveau copier-coller.
6. **Protection de l'inscription** : c'est le seul service sans certificat, avec la CRL et les certificats des autorités. Limite stricte par source, par exemple 5 inscriptions gratuites par jour et par /24 IPv4 ou /48 IPv6, plafond global surveillé, réputation d'ADR-0035 active. Si des abus apparaissent malgré tout, une preuve de travail limitée à l'inscription sera réévaluée (OUVERT).
7. **Site d'inscription chez CloisonOS** : servi par le frontal chez Scaleway, pas par le site public, hébergé sur GitHub Pages.

## Quotas (PROPOSÉ ; valeurs initiales, ajustées sur mesure)
| | Gratuit | Souscrit |
|---|---|---|
| Requêtes | 120 par 10 minutes, 2 connexions simultanées | 1 200 par 10 minutes, 16 connexions simultanées |
| Volume, hors sécurité | 2 Gio par jour, 10 Gio par mois | selon contrat |
| Volume, correctifs de sécurité | quota séparé, 2 Gio par jour, jamais épuisé par le reste | selon contrat |
| Synchronisation de dépôt (listes complètes, toutes architectures) | refusée | autorisée |
| Images d'installation | 2 par mois | selon contrat |

- Les quotas gratuits couvrent une mise à jour majeure d'une appliance (de l'ordre de 1 à 2 Gio), pas un dépôt complet.
- Limite par adresse source (IPv4 /32, IPv6 /64) en plus, pour les clients sans certificat valide et contre les abus.
- Réponses `429` avec `Retry-After` ; au-delà, table `overload` de pf, purgée après expiration (ADR-0034).
- Côté appliance : heure de mise à jour tirée au hasard dans une fenêtre de 6 heures, attente exponentielle, respect de `Retry-After`.

## Statistiques et données personnelles (PROPOSÉ)
1. **Publiées** : nombre de certificats actifs par jour et par mois, par niveau, version, flavor et architecture. Rien d'autre, ni pays, ni adresse. Version, flavor et architecture sont transmises dans un en-tête `Cloison-Install` (par exemple `v=1; version=0.1.0; flavor=flex; arch=amd64`).
2. **Calcul** : l'ensemble des empreintes du jour est tenu en mémoire et détruit en fin de journée ; seuls les totaux sont écrits.
3. **Adresses IP** : tenues en mémoire le temps de la fenêtre de limitation, jamais écrites sur disque. Les événements d'abus sont journalisés avec une adresse tronquée (IPv4 /24, IPv6 /48).
4. **Qualification** : une adresse IP est une donnée personnelle, et une empreinte stable un pseudonyme. Le mot « anonyme » s'applique aux statistiques publiées. Au niveau souscrit, le jeton relie un certificat à un client, mais seulement dans la facturation. Une politique de confidentialité publique décrit ces traitements ; son texte est à faire valider (DPO ou conseil).
5. **Durées de conservation** : journal des abus, registre de l'autorité, totaux (OUVERT).

## Intégrité (PROPOSÉ)
1. **Le mTLS contrôle l'accès, pas l'intégrité.** Les paquets sont signés par la clé du dépôt `pkg`, et les données par une clé distincte (ECDSA P-384), toutes deux hors ligne et distinctes des autorités mTLS. Un certificat volé ou un frontal compromis ne permettent pas de distribuer un paquet ou une liste modifiés.
2. **Ancres de confiance** : compilées dans l'image en Locked, configurées en Flex.
3. **Données** : numéro de série croissant et date d'expiration, pour refuser un retour à une ancienne liste (ADR-0035, garde-fous).
4. **Miroirs** : un miroir sert les fichiers signés tels quels ; les appliances derrière lui gardent les mêmes ancres de confiance.

## Exposition (PROPOSÉ)
1. **Stockage** : buckets Scaleway Object Storage dans un **projet dédié aux dépôts**, sans accès public (politique de bucket), joints par l'accès privé du VPC (point d'accès `s3-vpc.<région>.scw.eu`). Cet accès ouvre tous les buckets de la région au réseau privé désigné : d'où le projet dédié. La fonction était annoncée en bêta privée, à Paris seulement ; disponibilité à confirmer.
2. **Frontal** : deux instances CloisonOS, une par AZ (ADR-0021). Un service Go, `cloison-repod`, termine le TLS (profil ADR-0009), vérifie le certificat client et la CRL, lit le niveau, applique les quotas, sert l'inscription, sert depuis un cache local sur ZFS et lit les buckets par le réseau privé. Pas de Lua ni d'autre interpréteur (invariant). Le pf de l'appliance applique la réputation et les limites par source avant le service.
3. **Autorités en ligne** : les intermédiaires signent dans un composant séparé du frontal (Enclave dédiée, clé dans `cloison-secretd`), pour qu'une compromission du service web ne donne pas la clé.
4. **GéoIP sur les dépôts** : disponible, pas active par défaut ; les appliances sont partout, et les listes GéoIP passent elles-mêmes par ces dépôts. En cas d'attaque, restriction temporaire aux pays où les statistiques montrent des installations.
5. **Attaques volumétriques** : on s'appuie sur la protection anti-DDoS de Scaleway et sur les deux AZ ; un repli (miroir de secours en lecture seule) reste OUVERT.
6. **Hors périmètre** : le site public et la publication des sources, servis ailleurs.

## Conséquences
- Toute appliance s'inscrit avant sa première mise à jour ; l'instantané des listes de l'image couvre l'attente (ADR-0035).
- Les sites isolés passent par un miroir au niveau souscrit ; l'ADR en fait le mode attendu des contextes BP-028 niveau E.
- Les dépôts deviennent le premier déploiement de production de CloisonOS, et une démonstration du produit.
- Une politique de confidentialité et des conditions d'usage publiques accompagnent l'ouverture. Les offres et prix du niveau souscrit font l'objet d'une décision séparée (OUVERT).
- B22 (ADR-0012) se referme quand le dépôt CloisonOS publie la base paquet par paquet.

## Révision du 2026-12-24 : arbitrage A30 (porteur)
Elle prime sur les sections précédentes là où elles diffèrent.

1. **Autorité, certificats minimaux, durée, révocation, jeton opaque, quotas** (§ Autorité 1 à 3 et 5 à 8, § Inscription 3 à 5, § Quotas) : **DÉCIDÉ**, les quotas comme valeurs de départ.
2. **Clés : P-384 seulement** (DÉCIDÉ). P-256, puis RSA 4096 en dernier recours, ne seront ajoutées que si une solution du marché (Pulp, Foreman/Katello…) se révèle incompatible, après vérification.
3. **Inscription gratuite limitée à une par jour et par adresse** (IPv4 /32, IPv6 /64), **dans la limite de trois par adresse et par an** (DÉCIDÉ). Remplace la limite par /24 et /48 (§ Inscription 6).
4. **Pas d'Enclave ni de service séparés pour les autorités et le frontal** (DÉCIDÉ) : trop à maintenir au départ. Ces fonctions sont intégrées au service API, CLI et web global de l'appliance qui expose les dépôts. Remplace § Exposition 2 et 3 pour ce qui concerne `cloison-repod` et l'Enclave dédiée ; les clés des intermédiaires restent dans `cloison-secretd`.
5. **Conservation** (DÉCIDÉ) : journal des abus (adresses tronquées) 30 jours ; registre de l'autorité, durée de validité du certificat plus un an ; totaux statistiques sans limite.
6. **Disponibilité** (DÉCIDÉ) : des dépôts dédiés aux souscriptions payantes viendront à terme. Au départ, pour des raisons de coût, une indisponibilité en cas d'attaque est acceptée.
7. **Offres et prix** : exclus des chantiers techniques pour l'instant.
8. **Listes GéoIP et réputation distribuées comme des paquets** (ADR-0035, révision du 2026-12-24) : la clé de données distincte et le numéro de série propre aux données (§ Intégrité 1 et 3) sont remplacés par la signature et la version des paquets.
9. **Compteur annuel d'inscriptions** (OUVERT) : compter trois inscriptions par adresse sur un an impose de garder une trace de l'adresse pendant un an, alors que les adresses ne sont jamais écrites sur disque (§ Statistiques 3). Recommandation : conserver seulement un HMAC de l'adresse, avec une clé renouvelée chaque année et un compteur, mentionné dans la politique de confidentialité.
