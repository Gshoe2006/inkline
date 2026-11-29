# Dépannage

## Le bord du dessin est coupé

Ton imprimante n'atteint pas le bord du papier. Choisis-la dans **Édition → Paramètres… → Impression → Imprimante** : l'aperçu hachure le bord qu'elle n'atteint pas, et **Imprimer → Papier** indique quelle **Marge** suffit. Choisis cette marge.

## La page sort trop petite ou trop grande

Imprime **Affichage → Page de test de l'imprimante** à 100 % et mesure ses carrés avec une règle. S'ils n'ont pas la bonne taille, choisis « Taille réelle » ou 100 % dans la boîte d'impression, et désactive « Ajuster à la page » ou « Mise à l'échelle ». Vérifie que **Imprimer → Papier → Taille** correspond au papier de l'imprimante : Lettre US ou A4.

## Un livret à plier et agrafer sort dans le désordre

Imprime en recto verso, retournement sur le bord court, et garde les feuilles dans l'ordre où elles sortent. Les dos des cartes de mémoire se retournent sur le bord long.

## Les lettres changent sur un autre ordinateur

Les labyrinthes de mots et les pages de prénom utilisent les polices installées sur ton ordinateur, donc leurs lettres peuvent varier un peu d'un ordinateur à l'autre. Les polices d'écriture et de Plus facile à lire viennent avec Inkline, et les PDF contiennent les polices qu'ils utilisent, donc un PDF est pareil partout.

Si le texte japonais s'affiche en carrés vides (□), aucune police japonaise n'a été trouvée. Inkline est livré avec Noto Sans JP, mais certains paquets l'enlèvent : installe une police japonaise comme Noto Sans CJK JP (sous Linux, le paquet fonts-noto-cjk) et redémarre Inkline.

## Mises à jour

Au premier démarrage, Inkline demande s'il doit rechercher les mises à jour. **Aide → Rechercher des mises à jour…** cherche tout de suite, et **Aide → Rechercher les mises à jour automatiquement** choisit quand : **Jamais**, **Au démarrage d'Inkline**, ou aussi quand Inkline est fermé. Quand une nouvelle version existe, choisis **Mettre à jour maintenant**, **Nouveautés**, **Plus tard** ou **Ignorer cette version**.

- « Impossible de rechercher les mises à jour » : vérifie la connexion internet et réessaie.
- Un Flatpak, un Snap ou une copie lancée depuis le code source se met à jour par ce biais, pas par Inkline : il ouvre plutôt la page de la version.
- **Aide → Nouveautés** montre ce qui a changé dans cette version.

## Inkline est lent

Les grands livrets, affiches et séries pour la classe prennent du temps à dessiner : un message montre l'avancement, et **Annuler** (ou Échap) l'arrête. **150 ppp** dans **Imprimer → Papier → Résolution** dessine plus vite.

## Les réglages semblent bizarres

**Préréglages → Repartir de zéro (par défaut)** remet toutes les options. **Édition → Paramètres…** montre ce avec quoi commencent les nouveaux projets.

## Toujours bloqué ?

**Aide → À propos d'Inkline** montre ta version. Signale le problème sur la page GitHub d'Inkline, en précisant ta version et ton système.

Voir aussi : [Impression](printing.md), [Projets et préréglages](projects-and-presets.md).
