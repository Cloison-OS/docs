# ADR-0016 — Modèle de privilèges : root inatteignable, pas de break-glass en Locked

- **Statut** : pas de break-glass en Locked **DÉCIDÉ** ; détails **DÉCIDÉ** (2026-12-20, porteur, A11)

## Contexte
Porteur : renommer root et ne laisser aucun moyen concret de devenir root aux utilisateurs finaux (sauf Flex).

## Détails (DÉCIDÉ 2026-12-20)
- **Ne pas renommer root** (uid 0 compte ; casse d'outils ; obscurité).
- **Locked** : root verrouillé, pas de login, console `insecure` (`/etc/ttys`), `su` retiré de la build, ni sudo ni doas, administration via API RBAC par Enclave, pas de SSH ; « on ne répare pas en shell, on reconstruit ».
- **Flex** : `doas` limité et journalisé.

## Décidé
**Aucun break-glass en Locked** (procédure à défi signé par clé hors ligne écartée). Recours = **reconstruction à la dernière bonne configuration connue**, ce qui impose une reprise infaillible (ADR-0017).

Note : le « compte brise-glace » d'authentification (ADR-0018) est un compte console de l'interface fermée, pas un accès root. Précision du 2026-12-20 (B27) : en Locked, la console du fournisseur reste ouverte à ce compte local + TOTP (ADR-0029), mais elle ne donne que le menu de la console fermée (ADR-0017), jamais un shell. « Pas de login » s'entend donc comme : aucun login shell, aucun login root.
