# ADR-0014 — cloison-init : initialisation compatible cloud-init

- **Statut** : DÉCIDÉ (agent Go) ; chaîne secrets/signature PROPOSÉ
- **Liens** : [overview.md §3](../architecture/overview.md), ADR-0015

## Contexte
Le porteur veut un support cloud-init étendu à nos besoins. cloud-init est en **Python** (modules tiers Python aussi) → contraire à ADR-0012. **nuageinit** (natif FreeBSD ≥ 14.1, Lua/`flua`) ne couvre qu'un sous-ensemble et n'est pas extensible proprement.

## Décision
Agent **`cloison-init` en Go** :
- datasources : NoCloud, ConfigDrive, metadata Scaleway, OpenStack, AWS ;
- sous-ensemble utile de `#cloud-config` (hostname, clés SSH, utilisateurs, réseau) ;
- namespace d'extension **`cloison:`** (Enclaves, Perimeters, tunnels, profils) **appliqué via l'API** avec les mêmes validations qu'en exploitation ;
- `runcmd`, `bootcmd`, scripts : **refusés en Locked**, acceptés en Flex.

Argument PRA (DÉCIDÉ) : rebuild **« à la dernière bonne configuration connue »** ; **cloud-init porte le socle, jamais de secret** (ni le compte initial, ni son empreinte : il est créé sur la console, ADR-0018, 2026-12-20, B29) ; OpenTofu pour ce qui porte des secrets.

```yaml
#cloud-config
hostname: fw-par1-a
cloison:
  enclaves:
    - name: agences
      tunnels:
        - name: ipsec-lyon
          profile: fortinet-fortigate-route@7.4
```

## Proposé
- OpenTofu **dépose** les secrets dans **OpenBAO** ; `cloison-init` reçoit un **token wrappé à usage unique** (response wrapping, TTL court) ou une identité de bootstrap, puis tire PSK/certificats/clés. Chiffrement natif de l'état OpenTofu si des secrets y transitent.
- **Export continu** de la configuration déclarative complète (sans secrets), **signée et versionnée** dans Git ; `cloison-init` vérifie la signature avant application.
- Chaîne : OpenTofu (infra + secrets → OpenBAO) → cloud-init `cloison:` → OpenBAO → firewall conforme, sans intervention humaine.

## Révision du 2026-12-26 : version minimale du MVP Flex (porteur, cloisonos#44, build#31)
Elle prime sur la décision là où elle diffère. Tous les points sont DÉCIDÉ, sauf mention.

1. **Intervention au démarrage initial seulement.** Après une initialisation réussie, `cloison-init` ne rejoue plus rien, même si l'identifiant d'instance change (VM clonée, seed modifié) : il émet une alerte et n'applique rien. Le seul rejeu est une **réinitialisation demandée depuis la console**, équivalente à un retour usine avec effacement des disques. À ne pas confondre avec le redémarrage sur une configuration antérieure (ADR-0017), qui ne concerne pas `cloison-init`. `bootcmd` s'exécute donc une seule fois.
2. **Sous-ensemble `#cloud-config`** : `hostname`, `fqdn`, réseau (`network-config` v1 et v2), `write_files`, `bootcmd` et `runcmd` (Flex seulement). Les **clés SSH et les utilisateurs sont refusés** (ADR-0029 : pas de SSH ; compte initial créé à la console, B29), ce qui remplace « clés SSH, utilisateurs » de la décision. Tout champ portant un secret est refusé et journalisé ; les serveurs DNS fournis sont ignorés et journalisés (ADR-0031) ; une clé inconnue est ignorée et journalisée.
3. **Datasources sans réseau** : NoCloud et ConfigDrive. Datasources HTTP depuis une jail : lot ultérieur (B16).
4. **Aucun repli silencieux** : un `network-config` ou un `cloison:` invalide ne configure rien. Sans datasource : attribution par défaut et DHCP IPv4 sur `edge` et `mgmt`.
5. **Plages privées imposées sur `mgmt` dans tous les cas**, pas seulement en mono-interface (ADR-0025, B13). La réattribution des interfaces sera possible depuis la console.
6. **Déclaration sans interface pour `mgmt`** respectée, avec une alerte : certaines intégrations démarrent par le WAN, pour les mises à jour, puis attribuent les LAN depuis la console.
7. **`cloison:`** : `enclaves` sous **une seule forme**, une liste d'objets avec `name` (référentiel unique, ADR-0038). La déclaration validée attend la route de l'API qui l'appliquera.
8. **Analyse hors de root** : processus séparé sous `nobody`, en mode capacité Capsicum ; root contrôle de nouveau le plan reçu.
9. **Deux scripts rc** : avant `hostname` et `netif`, puis après `syslogd` ; le journal de la première étape est rejoué dans syslog avec l'heure d'origine.
10. **Flavor** : une seule source, `/etc/cloison/flavor`, **Locked par défaut** si le fichier manque, pour `cloison-init` comme pour l'API ; l'étiquette de compilation `locked` prime.
11. **Attribution des interfaces** écrite dans `/var/db/cloison-init/interfaces.json`, format versionné, consommé par le jalon Enclaves et réinscriptible par la console. Format préliminaire, à réviser (PROPOSÉ).
12. **Journal des commandes** : par défaut, le texte des commandes n'est jamais journalisé (rang, code de sortie et durée seulement). À terme, un réglage laissé à l'utilisateur final permettra un suivi détaillé des actions, à la manière d'un enregistrement de session pour les RSSI et les SIEM (PROPOSÉ).
13. **Fuzz court en CI** de l'analyseur ; `finalize` refuse de retirer nuageinit si `cloison-init` est absent.

## Révision du 2026-12-27 : nom d'hôte (porteur)
DÉCIDÉ (2026-12-27, porteur).

1. **Nom d'hôte par défaut** : `cloisonos`, quand le datasource n'en donne pas ou en donne un refusé ; un nom fourni par le datasource reste prioritaire.
2. **31 caractères au plus, sans domaine** : le nom d'hôte est un nom court, comme les noms d'objets de l'API (A32) ; le domaine est une information gérée à part. Un nom plus long est refusé, avec repli sur `cloisonos` et un événement d'audit.
