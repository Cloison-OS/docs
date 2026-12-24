# ADR-0035 — GéoIP et réputation des adresses IP : alias natifs, éditables, filtre de source des tunnels

- **Statut** : principes **DÉCIDÉ** (2026-12-24, porteur) ; révision du 2026-12-24 (arbitrage A29) : objets, mécanismes pf, distribution par paquets signés, garde-fous, sources communautaires **DÉCIDÉ** ; sources directes et alias d'exceptions **REJETÉ** ; paquets « devel », sources propres de l'utilisateur **PROPOSÉ** ; placement du filtre derrière le port 443 **OUVERT**
- **Liens** : [ADR-0037](ADR-0037-interface-address-classes.md) (filtrage d'interface par classes d'adresses), [ADR-0034](ADR-0034-automatic-tunnel-firewall-rules.md) (règles automatiques par tunnel, mode ANY), [ADR-0036](ADR-0036-package-repositories.md) (dépôts qui distribuent les listes), [ADR-0004](ADR-0004-isolation-enclaves.md) (Enclaves), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (`edge`), [ADR-0010](ADR-0010-release-flavors.md) (Flex/Locked), [ADR-0020](ADR-0020-audit-compliance.md) (audit) ; module WAF : cloisonos#14 (CrowdSec)

## Contexte
Une terminaison nomade accepte toute source (`remote: "*"`, mode ANY, ADR-0034 § 7). Elle n'est aujourd'hui protégée que par des limites de débit et une table de sources abusives. pfSense et OPNsense permettent de restreindre ces sources par des alias GéoIP, mais la fonction y est ajoutée après coup et dépend d'une source unique. Les règles automatiques d'un tunnel sont en lecture seule (ADR-0034 § 4) : le filtrage doit donc s'y insérer sans les rendre éditables.

## Décision (DÉCIDÉ 2026-12-24, porteur)
1. **GéoIP et réputation natives.** CloisonOS fournit, sans module à installer, des alias **GéoIP** (pays d'origine d'une adresse) et des alias de **réputation** (adresses connues pour leurs abus).
2. **Listes maintenues dans les dépôts CloisonOS** (ADR-0036), construites à partir de sources publiques, par exemple les registres régionaux (RIR, dont le RIPE NCC), IPdeny ou MaxMind GeoLite2, sous réserve de leurs licences (§ Sources).
3. **Éditables par l'utilisateur final.** Il peut ajouter ses propres sources et ses corrections (plages ajoutées ou retirées). C'est la différence voulue avec pfSense et OPNsense.
4. **Approche hybride avec la lecture seule.** Les règles automatiques des tunnels restent en lecture seule. L'utilisateur agit sur deux choses seulement : le **filtre de source** du tunnel, qui est un paramètre de son parent, et le **contenu** des alias GéoIP et réputation, qui sont des objets à part entière. Il ne modifie jamais une règle.
5. **Portée.** Le filtre de source s'applique en priorité aux tunnels en mode ANY. Les alias sont aussi utilisables dans les règles saisies, comme tout alias.
6. **Limite assumée.** La GéoIP et la réputation réduisent le bruit (balayages, attaques en masse) ; elles n'authentifient pas. Un VPN ou un proxy résidentiel les contourne. Le contrôle reste l'authentification IKEv2 (ADR-0019).

## Objets (PROPOSÉ)
1. **Alias `geoip`** : une liste de pays (codes ISO 3166-1 alpha-2), une ou plusieurs sources, la famille (IPv4, IPv6 ou les deux), et des corrections locales.
2. **Alias `iprep`** (réputation) : une ou plusieurs sources de réputation, et des corrections locales, en particulier les faux positifs à retirer.
3. **Corrections locales** : plages ajoutées (`add`) ou retirées (`remove`), chacune avec un commentaire obligatoire, un auteur et une date d'expiration facultative. Toute correction est journalisée.
4. **Source** : objet qui décrit d'où vient une liste. Deux types :
   - **redistribuée** : servie par les dépôts CloisonOS, signée, mise à jour par l'appliance (ADR-0036) ;
   - **directe** : téléchargée par l'appliance chez le fournisseur, avec les identifiants de l'utilisateur et sous les conditions qu'il a acceptées (par exemple une clé MaxMind), ou une source propre de l'utilisateur (URL HTTPS, format liste de CIDR). Une source directe génère sa règle de sortie automatique depuis `edge`, gérée par l'objet source (ADR-0034 § 4).
5. **Filtre de source du tunnel** : paramètre du tunnel, qui désigne des alias existants.

```yaml
tunnel:
  name: nomades
  role: nomad
  remote: "*"
  source_filter:
    geoip: geo_europe_ouest     # alias geoip : pays autorisés
    reputation: rep_standard    # alias iprep : sources refusées
    exceptions: nomades_exc     # alias de plages autorisées en plus, avec expiration
```

## Mécanismes pf (PROPOSÉ)
1. **Tables calculées par l'API.** Pour chaque alias, l'API calcule l'ensemble final : (pays retenus ∪ ajouts) − retraits. Le calcul se fait en Go, sur des préfixes agrégés, et ne s'appuie pas sur les entrées négatives des tables pf (`!`), dont le résultat dépend de la longueur des préfixes.
2. **Ordre fixe dans l'ancre du tunnel** (`cloison/<enclave>/tunnel/<uuid>`, ADR-0034) :
   1. `block in log quick from <rep_…>` : réputation ;
   2. `pass in quick … from <exc_…>` : exceptions du tunnel, avec les mêmes limites que le mode ANY ;
   3. `pass in quick … from <geo_…>` : pays autorisés, avec les limites du mode ANY.

   Sans filtre GéoIP, la dernière règle reste `from any`, comme aujourd'hui. Les règles restent générées et en lecture seule ; seules les tables changent.
3. **Mise à jour sans recharger les règles** : `pfctl -T replace`, atomique, par le helper privilégié qui applique déjà les règles automatiques (backlog, ADR-0034).
4. **Volume** : la limite `table-entries` de pf vaut 200 000 entrées par défaut sous FreeBSD 15.2 (relevé sur le banc le 2026-12-24). L'API connaît la taille de chaque table, refuse une déclaration qui la dépasserait, et propose de relever `set limit table-entries`.
5. **Une table par alias, partagée** entre les tunnels qui la désignent, pour ne pas dupliquer les listes en mémoire.

## Garde-fous (PROPOSÉ)
1. **Signature vérifiée** avant tout chargement d'une source redistribuée, avec un numéro de série croissant pour refuser un retour à une ancienne liste (ADR-0036).
2. **Contrôle du contenu** : format des préfixes ; refus de `0.0.0.0/0` et de `::/0` ; refus des plages privées, réservées et de documentation dans une liste de réputation (certaines listes publiques les contiennent, ce qui couperait des réseaux internes).
3. **Variation bornée** : une mise à jour qui fait varier une table de plus de 20 % (valeur proposée) est mise en attente et signalée, sauf validation explicite.
4. **Dernière version saine conservée.** Une liste vide, invalide ou en échec de signature ne remplace jamais la précédente. Une liste d'autorisation n'est jamais vidée : on ne coupe pas tous les nomades.
5. **Fraîcheur** : une alerte est émise si une source n'a pas été mise à jour depuis 7 jours (valeur proposée). Les tables restent chargées.
6. **Premier démarrage** : l'image contient un instantané daté des listes redistribuées, pour que le filtre fonctionne avant toute mise à jour.
7. **Audit** : chaque tunnel en mode ANY affiche son filtre de source, ou son absence. Une source propre de l'utilisateur est marquée « non validée » (doctrine, règle 5). En Locked, seules les sources signées sont acceptées (PROPOSÉ).

## Sources et licences (PROPOSÉ ; vérifié le 2026-12-24, à confirmer avant toute redistribution)
| Source | Nature | Conditions relevées | Proposition |
|---|---|---|---|
| Statistiques étendues des cinq RIR (AFRINIC, APNIC, ARIN, LACNIC, RIPE NCC) | Pays d'attribution, quotidien | Publiées librement ; aucune licence explicite trouvée pour les données | **Base de référence**, construite par nos soins de façon reproductible ; conditions à confirmer auprès de la NRO |
| IPdeny | Dérivée des RIR | Non vérifiées | Contrôle croisé seulement, redondante avec les RIR |
| DB-IP Lite (pays) | Géolocalisation, mensuelle | CC BY 4.0, attribution | **Redistribuée** |
| IPinfo Lite (pays, ASN) | Géolocalisation | CC BY-SA 4.0, attribution, partage à l'identique des données dérivées | **Redistribuée**, tables dérivées publiées sous la même licence |
| MaxMind GeoLite2 | Géolocalisation | Compte et clé de licence obligatoires depuis 2019 ; licence commerciale de redistribution pour un produit vendu | **Source directe** seulement, avec la clé de l'utilisateur |
| Spamhaus DROP | Réputation | Gratuite ; aucune licence de redistribution accordée ; attribution ; au plus un téléchargement par heure | **Source directe** ; redistribution seulement avec l'accord de Spamhaus |
| FireHOL level1 | Agrégat de réputation | Conditions de chaque liste amont ; contient des plages privées ; maintenance incertaine | Non retenue en l'état |
| CrowdSec | Réputation communautaire | Non redistribuable | Par le module WAF (cloisonos#14), hors de cet ADR |

Le pays d'un RIR est celui de l'attribution, pas celui de l'usage : un préfixe attribué en France peut servir ailleurs. La géolocalisation (DB-IP, IPinfo, MaxMind) est plus proche de l'usage, mais moins traçable. L'utilisateur choisit ses sources par alias ; le défaut proposé est RIR et DB-IP.

## Exceptions pour un nomade à l'étranger (OUVERT)
Un nomade hors des pays autorisés est bloqué avant l'IKE : la passerelle ne peut pas savoir qui il est. Recommandation : un alias d'exceptions par tunnel, alimenté par l'administrateur (plage ou pays ajouté temporairement, **expiration obligatoire**, journalisé), plutôt qu'une ouverture automatique. À trancher : durée maximale, et délégation éventuelle à un rôle d'exploitation.

## Conséquences
- Le mode ANY gagne un filtre de source facultatif ; ADR-0034 reste valable (révision du 2026-12-24).
- Le modèle d'objets gagne les alias `geoip` et `iprep`, les sources et les corrections, toutes auditées.
- Les dépôts distribuent des données signées en plus des paquets (ADR-0036).
- La documentation publique cite les sources et leurs attributions (DB-IP, IPinfo).

## Révision du 2026-12-24 : arbitrage A29 (porteur)
Elle prime sur les sections précédentes là où elles diffèrent.

1. **Objets, calcul et ordre** (§ Objets 1 à 3 et 5, § Mécanismes pf 1 à 5) : **DÉCIDÉ**. La gestion « CloisonOS Geo.IP » et « CloisonOS Rep.IP » est centrale et nativement intégrée : une table par alias, partagée entre les tunnels qui la désignent.
2. **Distribution par paquets, comme la base de l'OS** (DÉCIDÉ). Les listes sont redistribuées par nos soins, dans les dépôts CloisonOS, sous forme de paquets **signés et versionnés**. Elles suivent le même cycle de vie, les mêmes outils et les mêmes garde-fous que les paquets de l'OS, et héritent du système de souscription (ADR-0036). Aucun canal de données séparé n'est maintenu.
3. **Sources directes : REJETÉ.** Une source n'entre dans CloisonOS que par un paquet. MaxMind GeoLite2 et Spamhaus DROP, non redistribuables, ne sont donc pas proposées, sauf accord de licence ultérieur.
4. **Sources de départ** (DÉCIDÉ) : sources communautaires, gratuites et redistribuables, recompilées par nos soins : statistiques des cinq RIR, DB-IP Lite, IPinfo Lite. Elles seront étendues au besoin. L'outillage de construction des listes est une tâche future de faible priorité (backlog P4).
5. **Garde-fous** (DÉCIDÉ) :
   - l'appliance conserve les **trois derniers deltas** de chaque liste, à la manière de Git (plages ajoutées, plages retirées), ce qui permet de revenir en arrière face à une liste empoisonnée ;
   - un delta qui fait varier une liste de plus de **20 %** est refusé ;
   - plages interdites dans toute liste : `0.0.0.0/0` (et son équivalent IPv6 `::/0`, PROPOSÉ) ;
   - la signature et la version sont celles du paquet.

   Le filtrage des plages privées, bogons et assimilées relève d'un premier niveau distinct, porté par les interfaces ([ADR-0037](ADR-0037-interface-address-classes.md)).
6. **Signature partout, pas seulement en Locked** (DÉCIDÉ) : passant par des paquets, toute liste est signée, en Flex comme en Locked.
7. **Paquets « devel »** (PROPOSÉ) : un dépôt `devel`, signé par une clé distincte, désactivé par défaut, activable en Flex pour valider une liste ou une source avant sa publication, signalé « non validé » dans l'audit, jamais accepté en Locked.
8. **Sources propres de l'utilisateur** (PROPOSÉ, à confirmer au regard du principe 3) : par un dépôt de paquets de l'utilisateur, signé par sa clé, ajoutée comme ancre de confiance en Flex et signalée « non validée » dans l'audit. Les corrections locales restent saisies directement.
9. **Alias d'exceptions pour un nomade à l'étranger : REJETÉ pour l'instant.** La cible envisagée est un portail joignable seulement avec un certificat client, le même que celui de l'authentification VPN du nomade, qui permet de demander une ouverture et de traiter d'autres demandes du même genre.
10. **Placement du filtre derrière le port 443** (OUVERT). En TCP avec Port Forward, le port 443 sert déjà au relais IKE (`cloison-ikev2-tcpd`), et pf filtre avant le relais : un filtre GéoIP à cet endroit bloquerait aussi le portail, justement destiné aux nomades à l'étranger. En UDP, le filtre reste sur 500 et 4500, les nomades étant en NAT-T. Recommandation, à valider :
    - **pf, sur 443** : réputation et limites de débit seulement, pour tout le trafic ;
    - **démultiplexage dans le relais**, sur les premiers octets de la connexion : un flux IKE sur TCP commence par le préfixe `IKETCP` (RFC 9329), un flux TLS par un enregistrement *handshake* (`0x16`). Le flux IKE va à charon, le flux TLS au portail ;
    - **filtre GéoIP du flux IKE appliqué par le relais**, qui connaît l'adresse d'origine, sur la même table calculée par l'API (exportée en liste triée de préfixes) ; le portail reste ouvert à tous les pays, protégé par le certificat client exigé dès la poignée de main TLS ;
    - une ouverture accordée par le portail ajoute l'adresse du nomade à une table d'exceptions, consultée par pf en UDP et par le relais en TCP.
