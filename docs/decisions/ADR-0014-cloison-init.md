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
