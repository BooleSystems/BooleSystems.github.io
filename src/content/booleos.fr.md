BooleOS est un système d'exploitation x86 32 bits expérimental, écrit de zéro en C99 et en assembleur NASM. Il n'y a ni Linux ni BSD en dessous, et pas de libc. Il démarre via GRUB (Multiboot2, BIOS et UEFI), exécute les programmes utilisateur en ring 3 avec leurs propres espaces d'adressage, et a son propre ordonnanceur, son système de fichiers, ses pilotes et sa pile réseau.

Chaque ligne est écrite par Claude Code. Le mainteneur donne la direction avec la feuille de route ; l'IA implémente chaque phase, la teste dans QEMU avec un banc de test automatisé, écrit la documentation et publie la version. Les contributions suivent la même règle : les pull requests doivent être générées par IA et porter une ligne de co-auteur qui le dit ([CONTRIBUTING.md](https://github.com/BooleSystems/BooleOS/blob/stable/CONTRIBUTING.md)).

L'objectif de la 1.0 est de faire tourner DOOM.
