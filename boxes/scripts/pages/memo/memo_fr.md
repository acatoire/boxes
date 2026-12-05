# 📓 Mémo laser

Du réglage du générateur à la pièce assemblée : les points à vérifier pour qu'un plan
se découpe et s'emboîte du premier coup.

## Avant de générer

- **Mesurez l'épaisseur réelle** du matériau au pied à coulisse, à plusieurs endroits.
  Un contreplaqué « 3 mm » fait souvent 2,7 à 3,2 mm. Saisissez cette valeur dans
  *épaisseur* (*thickness*) : toutes les entures en dépendent.
- **Réglez la compensation *brûlage*** (*burn*) : c'est la moitié de la largeur du trait laser (le
  *kerf*). Valeur courante : 0,05 à 0,15 mm. Plus elle est grande, plus l'assemblage est
  serré.
- **Trouvez la bonne valeur une fois pour toutes** avec le générateur **BurnTest** :
  il découpe des pièces avec plusieurs valeurs de *brûlage*, gardez celle qui s'emboîte
  sans forcer ni jeu, puis notez-la avec le matériau et la machine.
- **Vérifiez la taille de la plaque** dans **⚙ Machine** : la page générateur indique si le
  plan tient sur une plaque et en estime le prix.

## Couleurs du fichier

Chaque couleur du SVG correspond à une opération. Créez un calque par couleur dans le
logiciel de la machine (LightBurn, xTool Creative Space, LaserGRBL…).

| Couleur | Rôle | Réglage machine |
|---|---|---|
| 🟥 Rouge | Découpe extérieure : le contour de la pièce | Couper, en **dernier** |
| 🟪 Magenta | Découpe intérieure : trous, fentes, encoches | Couper, **avant** le rouge |
| 🟦 Bleu | Gravure : textes, numéros, repères | Graver ou marquer (vecteur), puissance faible |
| 🩵 Cyan | Gravure profonde | Graver plus fort ou en plusieurs passes |
| ⬛ Noir | Zones pleines | Graver en remplissage (*fill* / raster) |
| 🟩 Vert | Annotations : guides de montage | **Ne pas envoyer** : désactivez ce calque |

Si votre logiciel attend d'autres couleurs, changez-les dans **🎨 Couleurs** : le fichier
téléchargé utilisera vos couleurs.

## Ordre de passage

1. **Gravures** (bleu, cyan, noir) : la pièce est encore tenue par la plaque.
2. **Découpes intérieures** (magenta) : les chutes tombent avant que la pièce ne bouge.
3. **Découpes extérieures** (rouge) : la pièce se libère en dernier.

La plupart des logiciels suivent l'ordre des calques : placez-les dans cet ordre.

## Sur la machine

1. **Importez le SVG à l'échelle 1:1**, en millimètres. Contrôlez une cote connue
   (largeur d'une pièce) avant de lancer.
2. **Attribuez les réglages** de vitesse, puissance et nombre de passes à chaque calque.
3. **Posez la plaque bien à plat** et maintenez-la (aimants, pinces, plateau nid
   d'abeille).
4. **Faites la mise au point** (focale) à la surface du matériau.
5. **Lancez le cadrage** (*frame*) pour vérifier que le plan tient sur la plaque.
6. **Testez sur une chute** si le matériau ou les réglages sont nouveaux.
7. **Découpez et surveillez** : ne quittez jamais la machine pendant un travail.

Vitesse et puissance dépendent du laser, de la lentille et du matériau : partez des
réglages du fabricant et notez ceux qui marchent dans un tableau, par matériau et
épaisseur.

## Assemblage

- **Trop serré** : baissez *brûlage* de 0,02 à 0,05 mm. **Trop lâche** : augmentez-le.
- **Ne recoupez pas tout** pour un seul défaut : poncez légèrement les entures.
- **Collez** à la colle à bois pour le bois, à la colle acrylique pour le plexiglas ;
  un assemblage bien réglé tient souvent sans colle.
- **Les traces de brûlure** s'enlèvent au papier fin ; un ruban de masquage posé avant
  la découpe les évite sur les faces visibles.

## Sécurité

- **Jamais de PVC, vinyle ou similicuir** : ils dégagent du chlore toxique et corrosif.
- **Aspiration et assistance d'air** toujours en marche.
- **Restez à côté de la machine** et gardez un extincteur à portée de main.
- **Nettoyez la lentille** régulièrement : sale, elle perd en puissance et peut casser.
