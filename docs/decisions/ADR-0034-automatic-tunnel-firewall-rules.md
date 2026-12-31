# ADR-0034 — Règles de pare-feu automatiques par tunnel, alias gérés par un parent

- **Statut** : principes **DÉCIDÉ** (2026-12-23, porteur) ; plafond de débit par tunnel nomade : tâche future, valeur par défaut 20/10 Mbit/s **DÉCIDÉ** (2026-12-23, porteur) ; mécanismes pf, nommage, limites, ordre d'évaluation et réglages du plafond **PROPOSÉ** ; révision du 2026-12-24 : filtre de source du mode ANY (ADR-0035) ; révision du 2026-12-24 (arbitrages de la mise en œuvre) : nommage des ancres par identifiants numériques, double notation identifiant et UUID, limite des ancres, comportement DNS **DÉCIDÉ**
- **Liens** : [ADR-0004](ADR-0004-isolation-enclaves.md) (Enclaves), [ADR-0005](ADR-0005-perimeter.md) (Perimeter), [ADR-0006](ADR-0006-ipsec-attachment-model.md) (binding, `default`, sonde), [ADR-0019](ADR-0019-remote-access-vpn.md) (VPN nomade, TCP ou UDP explicite), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (`edge`), [ADR-0031](ADR-0031-dns-upstream-dot-fdn.md), [ADR-0030](ADR-0030-time-sync-ntpd-rs-nts.md), [ADR-0032](ADR-0032-admin-interface-services.md) (autres parents de règles automatiques), helpers#5 (relais TCP)

## Contexte
Un tunnel IPsec a besoin d'ouvertures sur la couche **chiffrée** : IKE, ESP ou TCP selon le transport. Les saisir à la main contredit la doctrine « zéro improvisation » : l'API dérive les mécanismes de l'intention. Il en va de même des autres services de la plateforme (DHCP, DNS, NTS, administration). OPNsense et pfSense montrent ces règles dans une section « automatiques » distincte, que l'on voit mais que l'on ne modifie pas.

## Décision (DÉCIDÉ 2026-12-23, porteur)
1. **Règles automatiques par tunnel.** Chaque tunnel génère son jeu de règles de pare-feu, restreint aux adresses sources de son champ distant (`remote`). Ces règles naissent et disparaissent avec le tunnel.
2. **Côté Enclave, sur le trafic chiffré seulement.** Les règles automatiques du tunnel filtrent la couche externe, celle de l'Enclave qui porte la terminaison. Le Perimeter vient **après**, sur le trafic déchiffré, selon les bindings (ADR-0006). La segmentation est ainsi nette : l'Enclave pour le chiffré, le Perimeter pour le clair.
3. **Alias automatique des sources.** Les adresses du champ `remote` forment un alias, utile quand le tunnel en mentionne plusieurs. Son nom est dérivé de celui du tunnel. L'alias reste dans l'Enclave et n'est **pas** porté dans les Perimeters.
4. **Objets gérés par un parent, en lecture seule.** Un alias ou une règle rattaché à l'UUID d'un objet parent est automatiquement en lecture seule. On le modifie par son parent, ici le tunnel. L'audit s'en trouve simplifié : chaque objet automatique désigne son parent.
5. **Section « Automatiques » visible.** L'utilisateur voit clairement les règles automatiques, regroupées par parent : tunnels, DHCP, DNS (ADR-0031), NTS (ADR-0030), accès d'administration (ADR-0032), etc.
6. **Ouvertures selon le transport**, depuis l'alias vers l'adresse de terminaison :
   - **UDP** : ESP (protocole 50), UDP 500 et UDP 4500 ;
   - **TCP** (RFC 9329) : **TCP 4500 par défaut**. Une option **« Port Forward »** permet de proposer un autre port ouvert, typiquement 443, redirigé vers 4500. Aucune ouverture UDP dans ce mode.
7. **Champ `remote` à `*`** : la règle est ouverte à toute source (mode ANY), cas normal d'une terminaison nomade. Des **mesures de sécurité et de limitation** s'appliquent alors (voir PROPOSÉ, § 3).
8. **Sonde.** Une règle automatique autorise l'ICMP echo-request vers la sonde `203.0.113.254/32` (TEST-NET-3, ADR-0006).
9. **Plafond de débit par tunnel, en mode nomade : tâche future.** Elle sera menée quand toute la partie VPN sera stabilisée et testable. Le plafond sera paramétrable, en **Mbit/s**, avec une valeur par défaut de **20 Mbit/s en réception et 10 Mbit/s en envoi** par tunnel, vu du poste nomade. Ce plafond assure l'équité entre utilisateurs ; il ne dimensionne pas la passerelle.

## Mise en œuvre (PROPOSÉ)
1. **pf** : une ancre par tunnel, `cloison/<enclave>/tunnel/<uuid>`, chargée de façon atomique (`pfctl -a … -f`). L'alias est une table `persist`, mise à jour par `pfctl -T replace` sans recharger les règles. L'ancre de la section « Automatiques » est évaluée **avant** les règles saisies, comme dans OPNsense ; une règle saisie ne peut donc pas contredire une règle automatique.
2. **Nommage de l'alias** : `tun_<nom>`, en caractères `[a-z0-9_]`. pf limite les noms de table à 31 caractères : au-delà, ou en cas de collision, le nom est tronqué et reçoit un suffixe de hachage de l'UUID (`tun_<début>_<6 hex>`). Le nom affiché reste celui du tunnel.
3. **Mode ANY** :
   - limites par source sur les états (`max-src-states`), sur les connexions TCP (`max-src-conn`, `max-src-conn-rate`) et sur le débit de paquets (`max-pkt-rate`) ;
   - table `overload` des sources abusives, purgée après expiration, avec journalisation ;
   - côté relais TCP, ses propres plafonds s'ajoutent : par origine IPv4 ou par /64 IPv6, délai d'inactivité (helpers#9).

   Le mode ANY est refusé pour un tunnel de site à site : il n'est autorisé qu'aux terminaisons nomades, et il est marqué comme tel dans l'audit.
   **Aucune PSK en mode ANY** (DÉCIDÉ, 2026-12-27, porteur) : une terminaison dont le champ `remote` vaut `*` n'accepte que l'authentification par certificat ; la déclaration avec `authentication: psk` est refusée. La règle vaut par elle-même, indépendamment du rôle, et tiendrait si le mode ANY s'ouvrait un jour à d'autres rôles (ADR-0019, règles anti-Evil Twin).
4. **Pairs désignés par un nom DNS** : l'API résout le nom par le résolveur de la plateforme (ADR-0031) et met la table à jour à chaque expiration du TTL. Toute mise à jour est journalisée, en IPv4 et en IPv6.
5. **Sortant** : la passerelle peut initier vers le pair. L'ancre contient donc aussi un `pass out` vers l'alias, avec les mêmes protocoles et ports, en `keep state`.
6. **Port Forward** : une règle `rdr` du port choisi vers 4500 sur l'adresse de terminaison, plus l'ouverture du port choisi. Le port 4500 reste ouvert.
7. **Sonde** : la règle est générée pour chaque tunnel, rattachée à son tunnel parent et limitée en débit (`max-pkt-rate`). L'echo-reply passe par l'état. Cette règle porte sur du trafic **déchiffré** : elle s'applique donc dans le Perimeter `default` (ADR-0006). C'est la seule règle automatique de tunnel hors de l'Enclave, et elle n'utilise pas l'alias.

## Plafond de débit nomade (PROPOSÉ)
1. **Justification du défaut 20/10 Mbit/s** pour une bureautique classique :
   - une visioconférence HD demande 2 à 4 Mbit/s en réception et 1,5 à 3 Mbit/s en envoi ;
   - un partage d'écran demande 1 à 2 Mbit/s ;
   - le reste (messagerie, web interne, applications métier) consomme moins de 1 Mbit/s en moyenne.

   20 Mbit/s laisse passer une visioconférence et une synchronisation de fichiers en même temps, et un fichier de 100 Mo en 40 s. Le défaut reste sous la capacité mesurée d'un tunnel, 77 à 114 Mbit/s sur le banc (helpers#11), si bien que le plafond joue son rôle.
2. **Tolérance aux pointes** : quelques mégaoctets au débit de la ligne avant l'application du plafond (`burst` des pipes `dummynet`). L'ouverture d'une page ou d'un document reste ainsi immédiate.
3. **Tunnel complet** : si tout le trafic du poste passe par la passerelle, Internet compris, la valeur recommandée est **50/20 Mbit/s**. En tunnel partagé, limité aux ressources internes, 20/10 Mbit/s suffit.
4. **Mécanisme** : `dummynet`, avec un pipe par tunnel, rattaché à l'adresse virtuelle attribuée et créé ou supprimé avec la session. C'est à confirmer avec la tâche ; ALTQ est l'alternative.
5. **Dimensionnement global**, distinct du plafond : le débit de la passerelle divisé par le nombre de nomades actifs en même temps. Une alerte est émise sur ce total, par exemple 200 nomades dont 30 % actifs à 3 Mbit/s en moyenne, soit environ 180 Mbit/s.

## Conséquences
- Plus aucune ouverture manuelle pour un tunnel. Une déclaration incohérente est refusée à la déclaration, par exemple un mode ANY sur un tunnel de site à site, ou un port de Port Forward déjà pris.
- Le modèle d'objets gagne la relation « géré par » (UUID du parent) et l'état lecture seule qui en découle, pour les alias comme pour les règles.
- L'audit liste les règles automatiques par parent, et signale les terminaisons en mode ANY.

## Révision du 2026-12-24
- **Filtre de source du mode ANY** : un tunnel en mode ANY peut désigner des alias GéoIP, de réputation et d'exceptions ([ADR-0035](ADR-0035-geoip-ip-reputation.md)). Les règles restent générées et en lecture seule ; l'utilisateur agit sur le paramètre du tunnel et sur le contenu des alias.

## Révision du 2026-12-24 : arbitrages de la mise en œuvre (porteur)
Issus de l'application des règles sur un pf réel (cloisonos#36, helpers#12). Elle prime sur la mise en œuvre (§ 1, § 4 et § 7) là où elle diffère.

1. **Double notation des objets** (DÉCIDÉ). Chaque objet porte un **identifiant numérique incrémental**, unique dans son parent et jamais réutilisé, et un **UUID**. L'API, la CLI et l'interface web acceptent les deux notations, par exemple `/enclaves/2/tunnels/42` ou `/enclaves/<uuid>/tunnels/<uuid>`. L'audit enregistre les deux.
2. **Chemins d'ancre par identifiants numériques** (DÉCIDÉ). pf n'admet pas de chemin d'ancre de plus de 63 caractères, et un UUID en occupe 36 : le chemin `cloison/<enclave>/perimeter/default/sonde/<uuid>` n'était pas chargeable. Les ancres suivent la structure des routes de l'API, en identifiants numériques seulement :
   - tunnel : `cloison/enclaves/<id>/tunnels/<id>` ;
   - sonde : sous le Perimeter `default`, `cloison/enclaves/<id>/perimeters/<id>/…` (segment final PROPOSÉ : `probes/<id du tunnel>`) ;
   - le pire cas, identifiants sur cinq chiffres, tient en 53 caractères.

   Ce patron vaut pour toutes les couches (Perimeters, bindings, interfaces, services), et la route `/enclaves` porte les appels globaux (`list`, `status`…).
3. **Limite des ancres** (DÉCIDÉ). pf limite par défaut les ancres à 512 sous FreeBSD 15.2, et chaque tunnel en utilise deux. La limite est relevée automatiquement au multiple de 512 supérieur (`set limit anchors`), sans toucher au reste de la configuration, jamais abaissée, avec un plafond de 16 384 ancres (environ 8 000 tunnels) ; au-delà, la déclaration est refusée.
4. **Panne de résolution DNS** (DÉCIDÉ). Les adresses connues restent dans l'alias, sans durée maximale : vider l'alias couperait le tunnel. Nouvel essai après 30 s, doublé jusqu'à 10 min ; un `NXDOMAIN` est traité comme une panne ; une alerte est émise.
5. **TTL** borné entre 30 s et 1 h (DÉCIDÉ).
6. **Nom qui ne se résout pas à la déclaration** : refus (DÉCIDÉ). La reprise après redémarrage conserve les dernières adresses connues, pour ne pas bloquer un tunnel pendant une panne DNS (PROPOSÉ).
7. **Constats de mise en œuvre** : le vidage d'une ancre se fait en trois appels (`pfctl -F all` échoue sur une ancre sans table) ; une table `persist` survit au rechargement de son ancre, donc le chargement supprime les tables orphelines.

## Révision du 2026-12-26 : alerte de panne DNS (porteur)
L'alerte du point 4 de la révision du 2026-12-24 est émise au **troisième échec consécutif** de résolution d'un pair, au niveau syslog **`LOG_ALERT`** (DÉCIDÉ, cloisonos#36).

## Révision du 2026-12-29 : `cloison-pfd` et Enclaves (jalon J3, porteur)
1. **Un seul `cloison-pfd`** (DÉCIDÉ), dans `system`. Chaque Enclave a son propre pf : le démon agit sur celui de l'Enclave que désigne le chemin de l'ancre. Il est limité à `edge` dans le MVP.
2. **Ordre** (DÉCIDÉ) : règles indispensables, classes d'adresses, puis ancres des tunnels et règles saisies ([ADR-0037](ADR-0037-interface-address-classes.md), révision du même jour). Un tunnel reste soumis aux classes de l'interface.
3. **Marque des règles de tunnel** (PROPOSÉ, essayé) : le filtrage Ethernet ne laisse sortir que les paquets marqués par le filtrage IP. Chaque règle `pass` d'un tunnel porte donc cette marque ; `cloison-pfd` refuse une règle qui ne l'a pas.
4. **Limites de pf** (PROPOSÉ, essayé) : un rechargement du jeu principal conserve ancres, tables et états, mais pas la limite des ancres. Toutes les limites sont donc écrites dans le jeu principal.

## Révision du 2026-12-31 : place des Perimeters et de la sonde (A52)
1. **Deux générateurs** (DÉCIDÉ) : `cloison-pfd` garde les règles de la couche chiffrée ; `cloison-enclave` génère celles des Perimeters ([ADR-0005](ADR-0005-perimeter.md)). Les deux sont visibles dans « Automatiques », en lecture seule, sous leur parent : tunnel ou Perimeter.
2. **Ordre** (PROPOSÉ) : règles indispensables, classes d'adresses, protection des adresses de l'appliance, tunnels, Perimeters, sondes, puis refus de tout le reste, journalisé.
3. **Ancre d'un Perimeter** (PROPOSÉ) : `cloison/enclaves/<id>/perimeters/<id>`. Elle compte dans la limite des ancres.
4. **Sonde** (PROPOSÉ) : sa règle est limitée à l'interface de son tunnel ; la sonde ne répond qu'à travers un tunnel.
5. **Champ `remote` d'un tunnel nomade et identité** : le mode ANY ouvre la couche chiffrée à toute source ; l'admission d'un poste dépend de son seul certificat ([ADR-0019](ADR-0019-remote-access-vpn.md), révision du 2026-12-31).
