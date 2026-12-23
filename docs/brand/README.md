# Identité visuelle CloisonOS

Kit de logo intégré au corpus le 2026-12-12 (fourni par le porteur). Graphie de référence : **CloisonOS** ; « Cloison-OS » reste reconnu (ADR-0023). Fond transparent ; texte vectorisé (tracés), aucune police à installer.

![Logo horizontal](png/cloison-os-logo-horizontal-h128.png)

## Fichiers

| Dossier | Fichier | Usage |
|---|---|---|
| `svg/` | `cloison-os-logo.svg` | logo carré (icône + texte) |
| `svg/` | `cloison-os-logo-horizontal.svg` | logo horizontal (en-têtes, site, README) |
| `svg/` | `cloison-os-icone.svg` | icône détaillée (≥ 64 px) |
| `svg/` | `cloison-os-icone-simplifiee.svg` | icône simplifiée (≤ 48 px) |
| `png/` | `cloison-os-logo-{128,256,512,1024}.png` | logo carré |
| `png/` | `cloison-os-logo-horizontal-h{128,512}.png` | logo horizontal, hauteur 128 ou 512 px |
| `png/` | `cloison-os-icone-{16…1024}.png` | icône ; 16, 24, 32 et 48 px = version simplifiée |
| `svg/` | `cloison-os-bouclier.svg` | **bouclier seul**, sans les arcs : petites tailles (voir Règles d'usage) |
| `png/` | `cloison-os-bouclier-{16,24,32,48,64,256}.png` | bouclier seul, rendu du SVG |
| `ico/` | `favicon.ico`, `cloison-os.ico` (identiques) | 16, 24, 32, 48, 64, 128, 256 px |

## Couleurs

| Nom | Valeur | Rôle |
|---|---|---|
| Marine | `#0A1C40` | texte, contour du bouclier |
| Bleu | `#1746B8` | tour, arc |
| Rouge | `#E3051B` | arc |
| Blanc | `#FFFFFF` | arc, fond du bouclier |
| Brique | `#9CC6F2` → `#2F6CC4` | dégradé du mur |

## Typographie
Police de référence : **Exo 2 Bold** (licence SIL Open Font License). Le texte des logos est vectorisé ; la police n'est nécessaire que pour composer de nouveaux visuels.

## Règles d'usage
- Ne pas déformer, recolorer ni réorganiser les éléments ; utiliser le SVG dès que possible.
- Icône simplifiée en dessous de 48 px (favicon, barres d'onglets).
- **Bouclier seul** (DÉCIDÉ 2026-12-23, porteur) pour les très petites tailles où le logo complet, large à cause des arcs, rend le bouclier illisible : zone de notification et barre des tâches de Windows (16 à 32 px). C'est l'icône détaillée sans ses quatre tracés d'arcs (marine et bleu-blanc-rouge), recadrée en carré ; aucun autre élément n'est modifié. Ailleurs, le logo complet reste la règle.
- Texte marine `#0A1C40` : réservé aux fonds clairs.
- Le symbole combine la tour crénelée et le cadenas (bastion), le mur de briques (cloisonnement) et l'arc bleu-blanc-rouge (souveraineté française).

## Points ouverts
- **À produire [DÉCIDÉ]** : texte du logo en « CloisonOS » (la version actuelle porte « Cloison-OS ») ; **version contrastée** ; **version mode sombre** (texte clair, contours adaptés aux fonds sombres) pour le site et les consoles.
- [OUVERT] Dépôt de la marque figurative (logo) en même temps que la marque verbale (ADR-0023).
