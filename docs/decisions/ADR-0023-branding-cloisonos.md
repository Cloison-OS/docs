# ADR-0023 — Nom du produit : CloisonOS

- **Statut** : DÉCIDÉ (2026-12-12, porteur) ; vérification d'antériorité par un conseil en propriété industrielle **OUVERT**
- **Remplace** : [ADR-0001](ADR-0001-branding.md) (AegiX OS)
- **Liens** : [ADR-0022](ADR-0022-tooling-names.md) (nommage des outils, révisé le même jour), [journal du 2026-12-12](../history/2026-12-12-naming-session.md)

## Contexte

Le nom AegiX OS (ADR-0001) n'est pas tenable :
- domaines aegix.fr, aegix.com et aegix.io déjà enregistrés ;
- compte ou organisation GitHub `aegix` déjà pris ;
- sociétés d'édition logicielle et de cybersécurité portant déjà ce nom ou un nom proche.

Les critères de l'ADR-0001 restent valables : nom unique et cherchable (domaines, GitHub), déposable en classes 9 et 42, prononçable en français et en anglais, filiation lisible, récit porté par le slogan, déclinable en modules.

Constat de la recherche du 2026-12-12 : en sécurité, tout mot existant lié à la fortification (aegis, rempart, bastion, oppidum…) et tout composé anglais générique (Cloud-, Net-, -Guard, -Shield) est déjà occupé par un acteur du secteur.

## Décision

**CloisonOS**. Slogan conservé : **« No need for a plan B »**.

Le nom s'appuie sur le *cloisonnement*, vocabulaire de l'ANSSI et de SecNumCloud, et sur l'image de la **cloison étanche** : une brèche dans un compartiment ne coule pas le navire. C'est le principe des Enclaves et des Perimeters.

Accroche [PROPOSÉ] : « CloisonOS — the sovereign stronghold for isolated domains ». Le porteur a validé cette formule pour OppidOS, nom abandonné depuis ; sa reprise pour CloisonOS reste à confirmer.

Déclinaisons :
- flavors : **CloisonOS Flex** et **CloisonOS Locked** (ADR-0010) ;
- outils : CLI `cloison`, démons `cloison-*`, namespace cloud-init `cloison:` (ADR-0022, révision du 2026-12-12).

## Vérifications (2026-12-12)

Méthode : RDAP ou whois pour les domaines, API publiques pour les forges et registres, recherche web pour les marques. L'INPI, l'EUIPO et TMview refusent les requêtes automatisées : le volet marques repose sur les pages indexées et **ne remplace pas une recherche d'antériorité**.

| Contrôle | Résultat |
|---|---|
| Domaines `cloisonos` : .com, .net, .org, .io, .info, .eu, .fr, .de, .ch, .be, .dev, .app, .tech, .cloud, .sh, .co, .ai, .security, .systems, .network | tous libres |
| GitHub `cloisonos`, `cloison-os`, `cloisonos-project`, `cloisonos-dev`, `getcloisonos` | libres |
| GitLab, Codeberg, Docker Hub, PyPI, npm, crates.io, registre OpenTofu | libres |
| X, LinkedIn, Mastodon (infosec.exchange), YouTube | libres |
| GitHub `cloison` (mot seul) | pris : `cesar-kunz/cloison`, moteur JavaScript en Rust, hors sécurité |
| Marques CLOISON, CLOISONNE, KLOISON en classes 9 et 42 (INPI, EUIPO, USPTO, via recherche web) | aucune trouvée |
| CLOISONE (INPI FR 3153490) | expirée ; cloisons du bâtiment (classes 6, 19, 37) : sans conflit |
| Sociétés de cybersécurité ou de réseau nommées « Cloison » | aucune trouvée |

## Alternatives étudiées

| Nom | Statut | Raison |
|---|---|---|
| AegiX OS | REMPLACÉ | domaines, GitHub et sociétés homonymes (ADR-0001) |
| AegisBSD | REJETÉ | « Aegis » saturé en sécurité ; confusion avec la famille de chiffrements AEGIS |
| Oppidix, OppidOS, OppiDom | REJETÉ | marques OPPIDA et Oppida apave (Apave, CESTI et PASSI, classes 9 et 42) et OPPIDUM (Oppidum Operations s.r.o., USA et Madrid, chiffrement et conseil en sécurité) ; Oppidix exposé en plus aux Éditions Albert René (suffixe -ix) |
| RempartOS | REJETÉ | Rempart Detect, RempartOps (déjà rejeté par l'ADR-0001) |
| SovSense, SecSense | REJETÉ | élément « -sense » des marques pfSense (Netgate) et OPNsense (Deciso), mêmes produits ; « Sov » lu « Soviet » en anglais |
| Barbacane | REJETÉ | API gateway open source du même nom (barbacane.dev) |
| PavoisOS | non retenu | libre partout, sans homonyme ; prononciation anglaise difficile. Repli si CloisonOS tombe |
| Brigantis, Teichix, Bretesk, Clypeo | non retenus | connotation (« brigand »), prononciation ou récit faible |
| Vallum, Phylax, Invar, Merlon, Glacis, Ravelin, Castrum, Oppidum, Nemeton… | REJETÉ | mots existants, pris partout |
| CloudShield, NetGuard, WireGuard, Enclave OS | REJETÉ | déjà pris (relevé du porteur) |

## Risques et points ouverts

- [OUVERT] **Recherche d'antériorité par un conseil en propriété industrielle** (INPI, EUIPO, OMPI), y compris recherche phonétique dans l'UE.
- [OUVERT] **Caractère descriptif** : « cloisonnement » est un terme courant en sécurité réseau. La forme composée « CloisonOS » réduit le risque de refus ou de marque faible sans l'éliminer. Le terme générique « cloisonnement » reste libre d'usage dans le discours produit.
- [OUVERT] **Prononciation anglaise** (« kloy-zon ») et association à l'émail *cloisonné* : à accompagner (prononciation indiquée sur le site, logo).
- [OUVERT] **Réservation** des domaines (au minimum .com, .eu, .fr, .io, .org) et de l'organisation GitHub `cloisonos`.

## Révision (2026-12-12) — identité visuelle
Kit de logo fourni par le porteur et intégré au corpus : [docs/brand/](../brand/README.md) (SVG, PNG, ICO, couleurs, police Exo 2 Bold sous OFL).
- **Graphie [DÉCIDÉ, 2026-12-12]** : « CloisonOS » et « Cloison-OS » sont équivalents et tous deux reconnus. **« CloisonOS » est la graphie de référence** : plus simple visuellement, et sans tiret, qui pose des problèmes d'intégration technique (identifiants, noms de paquets, variables, `os-release`). « Cloison-OS » reste l'identifiant de l'organisation GitHub et du domaine `cloison-os.fr`.
- **Logo [DÉCIDÉ]** : texte du logo à passer en « CloisonOS » ; produire une **version contrastée** et une **version mode sombre** (texte clair).
- [OUVERT] Organisation GitHub : renommer `Cloison-OS` en `CloisonOS`, ou réserver une seconde organisation `CloisonOS` pour verrouiller les deux graphies (comme pour les domaines). Recommandation : **ne pas renommer** (un renommage libère l'ancien identifiant, que n'importe qui peut alors reprendre) ; détenir les deux, `CloisonOS` restant une organisation de réservation sans dépôt, dont le profil renvoie vers `Cloison-OS`.
- [OUVERT] Dépôt de la marque figurative avec la marque verbale.
