# ADR-0020 — Audit natif et conformité BP-028

- **Statut** : objectif BP-028 niveau E **DÉCIDÉ** ; outillage **PROPOSÉ**

## Décidé
Cible **ANSSI BP-028 niveau E (Élevé)**, guide initialement Linux, adapté à FreeBSD. « Aucune place à l'improvisation ». Outils d'audit natifs intégrés à la distribution (porteur citait Lynis, OpenSCAP, CIS-CAT, YASAT ou équivalent BSD).

## Proposé
- **Lynis** (fonctionne sur FreeBSD) comme base.
- OpenSCAP et CIS-CAT faibles/absents sur FreeBSD : ne pas compter dessus.
- **Référentiel de contrôles maison** : chaque règle BP-028 → contrôle automatisé + remédiation, as-code, exposé via l'API, exportable en rapport. Différenciateur : « BP-028 niveau E prouvé en continu ».
- L'audit vérifie aussi la cohérence TS ↔ NAT ↔ règles, la priorité de classement des Perimeters, les profils `custom` « non validés », la flavor.
