# ADR-0036 — Dépôts CloisonOS : identité d'installation, limites de débit, exposition par CloisonOS

- **Statut** : principes **DÉCIDÉ** (2026-12-24, porteur) ; identité par clé et preuve de travail, en remplacement d'un sel embarqué, **DÉCIDÉ** (2026-12-24, porteur) ; sel embarqué **REJETÉ** ; formats, paramètres, statistiques, frontal et miroirs **PROPOSÉ** ; conservation des données, repli en cas d'attaque volumétrique **OUVERT**
- **Liens** : [ADR-0035](ADR-0035-geoip-ip-reputation.md) (listes GéoIP et réputation), [ADR-0012](ADR-0012-attack-surface-reduction.md) (B22, base paquet par paquet jusqu'au dépôt CloisonOS), [ADR-0009](ADR-0009-crypto-policy.md) (profil TLS, ECDSA P-384), [ADR-0021](ADR-0021-deployment-target-scaleway.md) (Scaleway, deux AZ), [ADR-0022](ADR-0022-tooling-names.md) (noms `cloison-*`), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (`cloison-secretd`), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked) ; module WAF : cloisonos#14

## Contexte
Les appliances téléchargeront leurs mises à jour (paquets de la base et des composants `cloison-*`) et leurs listes GéoIP et réputation (ADR-0035) depuis des dépôts CloisonOS. Ces dépôts sont publics par nature : il faut les protéger des abus sans les fermer, mesurer leur usage sans surveiller les intégrations, et rester crédible en les exposant avec le produit lui-même.

## Décision (DÉCIDÉ 2026-12-24, porteur)
1. **Dépôts CloisonOS** pour les paquets et pour les données signées (listes GéoIP et réputation).
2. **Limite de débit stricte par adresse IP source.**
3. **Identité d'installation obligatoire.** Chaque installation génère une identité unique, présentée dans un en-tête à chaque requête. Sans identité, les dépôts ne répondent pas.
4. **Statistiques anonymes.** L'identité sert aux limites et à des statistiques agrégées. Aucune donnée de l'intégration n'est collectée : ni configuration, ni topologie, ni nom, ni adresse interne.
5. **Pas de sel embarqué ; une clé par installation et une preuve de travail.** Le contrôle de l'authenticité d'une identité ne repose pas sur un secret embarqué dans l'image (voir § Rejeté). Chaque installation possède sa propre clé, et son identité coûte une preuve de travail.
6. **À terme, exposition par CloisonOS seulement.** Les dépôts sont stockés dans des buckets Scaleway privés, joints par l'accès privé du VPC, et exposés seulement par des instances CloisonOS, avec la GéoIP et la réputation d'ADR-0035.

## Rejeté
- **Sel embarqué pour prouver l'origine CloisonOS** (REJETÉ 2026-12-24). Le code est public (BSD-2-Clause) et l'image est téléchargeable : tout secret embarqué s'extrait, et n'importe qui peut calculer des identités « valides ». Ce serait de l'obfuscation, pas un contrôle. Seule une attestation matérielle (TPM) prouverait l'origine ; elle reste une option future (§ Identité, 6).

## Identité d'installation (PROPOSÉ)
1. **Clé** : ECDSA P-384, profil d'ADR-0009 (la famille 25519 est écartée pour les signatures, ADR-0027), générée et conservée par l'appliance (`cloison-secretd`, ADR-0026), jamais exportée.
2. **Identifiant** : empreinte SHA-256 de la clé publique (SPKI). C'est l'identité présentée aux dépôts.
3. **Preuve de possession** : la clé sert de certificat client TLS 1.3, auto-signé. Le frontal accepte tout certificat, ne vérifie aucune chaîne, et en déduit l'empreinte. Personne ne peut donc présenter l'identité d'une autre installation sans sa clé privée, ni rejouer une requête. Aucun protocole de signature maison.
4. **Preuve de travail** : un tampon, transmis dans l'en-tête, montre qu'un calcul coûteux a été fait pour cette clé et pour la période en cours (§ Preuve de travail).
5. **Rotation mensuelle** : une nouvelle clé, donc une nouvelle identité et un nouveau tampon, à chaque période. Les identités de deux mois différents ne sont pas reliables entre elles ; les statistiques restent justes au mois.
6. **Attestation TPM** : option future, pour les plateformes qui offrent un TPM ou un vTPM (disponibilité chez Scaleway OUVERT, ADR-0021). Elle prouverait l'origine, au prix d'une complexité et d'un identifiant matériel à protéger.

## Preuve de travail (PROPOSÉ)
1. **Principe** : trouver un nombre (`nonce`) tel que SHA-256(`"CloisonOS-PoW-v1"` ‖ empreinte ‖ période ‖ `nonce`) commence par *D* bits à zéro. Il faut en moyenne 2^*D* essais pour le trouver, et un seul calcul pour le vérifier.
2. **Difficulté initiale** : *D* = 28, soit environ 2,7 × 10⁸ essais : de quelques dizaines de secondes à quelques minutes sur un cœur, selon la présence des instructions SHA du processeur. Calcul en tâche de fond, à basse priorité, au premier démarrage puis à chaque rotation, un peu avant la nouvelle période.
3. **Paramètres publiés** par les dépôts (difficulté, période en cours), dans un document signé. La période précédente reste acceptée quelques jours, pour les appliances en retard.
4. **Vérification sans état** : le frontal recalcule un hachage, sans base des identités. Rien n'est enregistré pour vérifier une identité.
5. **Ce que la preuve de travail empêche, et ce qu'elle n'empêche pas** : elle rend coûteuse la fabrication d'identités en masse, donc le contournement des quotas par identité. Elle ne prouve pas que l'appliance est CloisonOS. Un attaquant équipé de GPU calcule SHA-256 bien plus vite qu'une appliance : la protection réelle est la combinaison du coût par identité, du quota par identité et de la limite par adresse IP. Si des abus apparaissent, la difficulté monte, ou la fonction passe à une fonction coûteuse en mémoire (Argon2id), moins favorable aux GPU (OUVERT).

## En-tête et requêtes (PROPOSÉ)
- En-tête `Cloison-Install`, par exemple : `v=1; period=2026-12; pow=<nonce en base64url>; version=0.1.0; flavor=flex; arch=amd64`.
- Contenu limité à ce qui sert aux statistiques et à la compatibilité : version, flavor, architecture. L'identité elle-même vient du certificat client.
- Sans certificat client ou sans tampon valide, réponse `403` avec un corps explicite, sans autre contenu.

## Limites de débit (PROPOSÉ)
1. **Deux niveaux**, cumulés :
   - par adresse source (IPv4 /32, IPv6 /64), pour les clients sans identité valide et contre les fabriques d'identités : par exemple 300 requêtes par 10 minutes, 8 connexions simultanées ;
   - par identité : par exemple 120 requêtes par 10 minutes et 4 Gio par jour.

   La limite par identité permet de relever la limite par adresse pour les sorties partagées (NAT d'entreprise, CGNAT, cloud), sans ouvrir les dépôts à une source anonyme.
2. **Réponses** : `429` avec `Retry-After` ; au-delà, table `overload` de pf, purgée après expiration, comme pour le mode ANY (ADR-0034).
3. **Côté appliance** : heure de mise à jour tirée au hasard dans une fenêtre de 6 heures, reprise avec attente exponentielle, respect de `Retry-After`.

## Statistiques et données personnelles (PROPOSÉ)
1. **Publiées** : nombre d'identités distinctes par jour et par mois, par version, flavor et architecture. Rien d'autre, ni pays, ni adresse.
2. **Calcul** : l'ensemble des identités du jour est tenu en mémoire et détruit en fin de journée ; seuls les totaux sont écrits.
3. **Adresses IP** : tenues en mémoire le temps de la fenêtre de limitation, jamais écrites sur disque. Les événements d'abus sont journalisés avec une adresse tronquée (IPv4 /24, IPv6 /48).
4. **Qualification** : une adresse IP est une donnée personnelle, et une identité stable un pseudonyme. Le mot « anonyme » s'applique aux statistiques publiées ; les données en transit sont pseudonymes et traitées pour la protection du service. Une politique de confidentialité publique décrit ce traitement ; son texte est à faire valider (DPO ou conseil).
5. **Durées de conservation** : journal des abus et retour arrière des totaux (OUVERT).

## Intégrité (PROPOSÉ)
1. **Le frontal ne fait pas partie de la chaîne de confiance.** Les paquets sont signés par la clé du dépôt `pkg`, et les données par une clé distincte (ECDSA P-384), toutes deux hors ligne, comme la clé de signature des versions du client Windows. Un frontal compromis ne peut pas distribuer un paquet ou une liste modifiés.
2. **Ancres de confiance** : compilées dans l'image en Locked, configurées en Flex.
3. **Données** : numéro de série croissant et date d'expiration, pour refuser un retour à une ancienne liste ou une liste périmée servie par un tiers (ADR-0035, garde-fous).

## Exposition (PROPOSÉ)
1. **Stockage** : buckets Scaleway Object Storage dans un **projet dédié aux dépôts**, sans accès public (politique de bucket), joints par l'accès privé du VPC (point d'accès `s3-vpc.<région>.scw.eu`). Cet accès ouvre tous les buckets de la région au réseau privé désigné : d'où le projet dédié. La fonction était annoncée en bêta privée, à Paris seulement ; disponibilité à confirmer.
2. **Frontal** : deux instances CloisonOS, une par AZ (ADR-0021). Un service Go, `cloison-repod`, termine le TLS (profil ADR-0009), vérifie l'identité et la preuve de travail, applique les quotas, sert depuis un cache local sur ZFS et lit les buckets par le réseau privé. Pas de Lua ni d'autre interpréteur (invariant). Le pf de l'appliance applique la réputation et les limites par source avant le service.
3. **GéoIP sur les dépôts** : disponible, mais pas active par défaut. Les appliances sont partout, et les listes GéoIP passent elles-mêmes par ces dépôts. En cas d'attaque, restriction temporaire aux pays où les statistiques montrent des installations.
4. **Attaques volumétriques** : un pf n'absorbe pas une attaque massive comme un CDN. On s'appuie sur la protection anti-DDoS de Scaleway et sur les deux AZ ; un repli (miroir de secours en lecture seule) reste OUVERT.
5. **Hors périmètre** : le téléchargement des images d'installation et le site public, servis ailleurs.

## Miroirs et sites isolés (PROPOSÉ)
- Un **miroir interne** est une installation CloisonOS avec **une** identité, qui se synchronise depuis les dépôts. Les appliances derrière lui ne joignent jamais les dépôts publics. C'est le mode attendu des sites isolés et des contextes BP-028 niveau E.
- Le miroir vérifie les signatures sans les remplacer : les appliances gardent les mêmes ancres de confiance.

## Conséquences
- Toute appliance doit avoir une identité avant sa première mise à jour ; l'instantané des listes de l'image couvre la période d'attente (ADR-0035).
- Les dépôts deviennent le premier déploiement de production de CloisonOS, et donc une démonstration du produit.
- Une politique de confidentialité publique accompagne l'ouverture des dépôts.
- B22 (ADR-0012) se referme quand le dépôt CloisonOS publie la base paquet par paquet.
