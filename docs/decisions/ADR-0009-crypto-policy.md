# ADR-0009 — Politique cryptographique : ANSSI uniquement, sans dégradation

- **Statut** : DÉCIDÉ (2026-12-11)

## Décision
- CloisonOS **ne propose pas et ne compile pas** de protocoles dont la survie, la sécurité ou le durcissement posent problème : **IKEv1**, DES/3DES, MD5, SHA-1, groupes DH < 2048, etc.
- Uniquement des suites **solides et validées ANSSI**. **Aucune dégradation** : un pair qui n'accepte pas une suite conforme ne monte pas ; l'API le **refuse à la déclaration**.
- S'applique à **Flex comme à Locked** (socle commun non négociable).

## Conséquences
- strongSwan compilé sans IKEv1 ni algorithmes faibles ; même logique pour OpenSSL, OpenSSH et la chaîne.
- La liste des « jamais compilés » devient un **livrable de conformité**.
- Remplace la formulation antérieure « meilleure suite acceptée par le pair, écart documenté ».
- GW Azure policy-based (IKEv1) hors périmètre. Cohérent avec le rejet de FTPS (ADR-0017, proposé).
