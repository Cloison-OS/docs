# ADR-0012 — Réduction paranoïaque de la surface, aucun interpréteur

- **Statut** : DÉCIDÉ (objectif v0 et absence d'interpréteurs) ; méthode PROPOSÉ

## Décision
- v0 : déterminer le **niveau maximal de durcissement possible** et retirer tous les paquets superflus.
- **Aucun interpréteur** (python, perl, ruby, node, tcl) sur l'appliance ; uniquement sur le builder poudriere.

## Faisabilité
Perl hors de la base depuis FreeBSD 5 ; Python jamais dans la base. Stack runtime : BIRD2, strongSwan, HAProxy en C ; CrowdSec, Coraza en Go ; Lynis en shell (sh reste). Note : `flua` (Lua) est dans la base FreeBSD — son sort est à trancher dans l'inventaire [OUVERT].

## Méthode proposée
- `src.conf` `WITHOUT_*` massif : compilateur/toolchain, sendmail, ftp, ppp, bluetooth, wireless, NIS, LPR, jeux, documentation, debug…
- **Inventaire binaire par binaire** avec justification (livrable v0).
- Contrôle CI : aucun interpréteur dans l'image finale.
