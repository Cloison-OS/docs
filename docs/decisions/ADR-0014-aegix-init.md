# ADR-0014 — aegix-init : initialisation compatible cloud-init

- **Statut** : DÉCIDÉ (agent Go) ; chaîne secrets/signature PROPOSÉ
- **Liens** : [overview.md §3](../architecture/overview.md), ADR-0015

## Contexte
Le porteur veut un support cloud-init étendu à nos besoins. cloud-init est en **Python** (modules tiers Python aussi) → contraire à ADR-0012. **nuageinit** (natif FreeBSD ≥ 14.1, Lua/`flua`) ne couvre qu'un sous-ensemble et n'est pas extensible proprement.

## Décision
Agent **`aegix-init` en Go** :
- datasources : NoCloud, ConfigDrive, metadata Scaleway, OpenStack, AWS ;
- sous-ensemble utile de `#cloud-config` (hostname, clés SSH, utilisateurs, réseau) ;
- namespace d'extension **`aegix:`** (Enclaves, Perimeters, tunnels, profils) **appliqué via l'API** avec les mêmes validations qu'en exploitation ;
- `runcmd`, `bootcmd`, scripts : **refusés en Locked**, acceptés en Flex.

Argument PRA (DÉCIDÉ) : rebuild **« à la dernière bonne configuration connue »** ; **cloud-init porte le socle, jamais de secret** ; OpenTofu pour ce qui porte des secrets.

```yaml
#cloud-config
hostname: fw-par1-a
aegix:
  enclaves:
    - name: agences
      tunnels:
        - name: ipsec-lyon
          profile: fortinet-fortigate-route@7.4
```

## Proposé
- OpenTofu **dépose** les secrets dans **OpenBAO** ; `aegix-init` reçoit un **token wrappé à usage unique** (response wrapping, TTL court) ou une identité de bootstrap, puis tire PSK/certificats/clés. Chiffrement natif de l'état OpenTofu si des secrets y transitent.
- **Export continu** de la configuration déclarative complète (sans secrets), **signée et versionnée** dans Git ; `aegix-init` vérifie la signature avant application.
- Chaîne : OpenTofu (infra + secrets → OpenBAO) → cloud-init `aegix:` → OpenBAO → firewall conforme, sans intervention humaine.
