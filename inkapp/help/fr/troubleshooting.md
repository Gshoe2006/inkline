# Dépannage

## Le bord du dessin est coupé

Ton imprimante n'atteint pas le bord du papier. Choisis-la dans **Édition → Paramètres… → Impression → Imprimante** : l'aperçu hachure le bord qu'elle n'atteint pas, et **Imprimer → Papier** indique quelle **Marge** suffit. Choisis cette marge.

## La page sort trop petite ou trop grande

Imprime **Affichage → Page de test de l'imprimante** à 100 % et mesure ses carrés avec une règle. S'ils n'ont pas la bonne taille, choisis « Taille réelle » ou 100 % dans la boîte d'impression, et désactive « Ajuster à la page » ou « Mise à l'échelle ». Vérifie que **Imprimer → Papier → Taille** correspond au papier de l'imprimante : Lettre US ou A4.

## Un livret à plier et agrafer sort dans le désordre

Imprime en recto verso, retournement sur le bord court, et garde les feuilles dans l'ordre où elles sortent. Les dos des cartes de mémoire se retournent sur le bord long.

## Les lettres changent sur un autre ordinateur

Les labyrinthes de mots et les pages de prénom utilisent les polices installées sur ton ordinateur, donc leurs lettres peuvent varier un peu d'un ordinateur à l'autre. Les polices d'écriture et de Plus facile à lire viennent avec Inkline, et les PDF contiennent les polices qu'ils utilisent, donc un PDF est pareil partout.

Le texte japonais, chinois ou coréen s'affiche en carrés vides (□) quand aucune police n'est trouvée pour lui. Inkline est livré avec Noto Sans JP, SC et KR, mais certains paquets les enlèvent : installe Noto Sans CJK (sous Linux, le paquet fonts-noto-cjk) et redémarre Inkline.

## Mises à jour

Au premier démarrage, Inkline demande s'il doit rechercher les mises à jour. **Aide → Rechercher les mises à jour…** cherche tout de suite, et **Aide → Rechercher les mises à jour automatiquement** choisit quand : **Jamais**, **Au démarrage d'Inkline**, ou aussi quand Inkline est fermé. Quand une nouvelle version est publiée, choisis **Mettre à jour maintenant**, **Nouveautés**, **Plus tard** ou **Ignorer cette version**.

- « Impossible de rechercher les mises à jour » : vérifie la connexion internet et réessaie.
- Un Flatpak, un Snap ou une copie lancée depuis le code source se met à jour par ce biais, pas par Inkline : il ouvre plutôt la page de la publication.
- **Aide → Nouveautés** montre ce qui a changé dans ta version.

## Inkline est lent

Les grands livrets, affiches et séries pour la classe prennent du temps à dessiner : un message montre l'avancement, et **Annuler** (ou Échap) l'arrête. **150 ppp** dans **Imprimer → Papier → Résolution** dessine plus vite.

## Les réglages semblent bizarres

**Préréglages → Repartir de zéro (par défaut)** remet toutes les options par défaut. **Édition → Paramètres…** montre ce avec quoi commencent les nouveaux projets.

## Les jeux des anciens projets

Les projets, gabarits et réglages enregistrés avec Inkline 6.6 ou une version plus ancienne montrent exactement les mêmes jeux qu'avant. Inkline 7.0 crée les kakuros un peu différemment : après **Nouveau dessin**, les kakuros d'un ancien projet sont créés de la nouvelle façon, avec d'autres chiffres de départ. Tous les autres jeux sont créés comme avant.

## Toujours bloqué ?

**Aide → À propos d'Inkline** montre ta version. **Aide → Signaler un problème…** ouvre un rapport de bogue sur la page GitHub d'Inkline, avec ta version et ton système déjà remplis, et **Aide → Suggérer une fonctionnalité…** en ouvre un pour une idée. Il faut un compte GitHub ; **Copier les détails** te donne le texte pour le transmettre autrement.

## Désinstaller Inkline

Si Inkline recherche les mises à jour quand il est fermé, désactive-le d'abord : **Aide → Rechercher les mises à jour automatiquement → Jamais**. Ensuite, retire Inkline selon la façon dont tu l'as installé :

- Windows : Paramètres → Applications → Inkline → Désinstaller, ou `winget uninstall Gshoe2006.Inkline`. Une copie portable : supprime son dossier.
- Mac : fais glisser Inkline des Applications vers la Corbeille, ou `brew uninstall --cask inkline`.
- Linux : `sudo apt remove inkline`, `sudo dnf remove inkline` ou `sudo pacman -R inkline` ; `flatpak uninstall io.github.gshoe2006.Inkline` ; `sudo snap remove inkline` ; pour le `.run`, `sh ~/.local/share/inkline/uninstall.sh`. Une AppImage : supprime le fichier.
- Android : appuie longuement sur l'icône d'Inkline et choisis Désinstaller.

Tes projets et pages enregistrées restent là où tu les as enregistrés. Les réglages, préréglages et listes de classe d'Inkline restent aussi, et une nouvelle installation reprend là où tu t'étais arrêté : pour les retirer, supprime le dossier `%APPDATA%\Inkline` sous Windows, ou `~/.config/inkline` sur Mac ou Linux (Flatpak : `~/.var/app/io.github.gshoe2006.Inkline`). Un Snap et Android les retirent avec l'application.

Voir aussi : [Impression](printing.md), [Projets et préréglages](projects-and-presets.md).
