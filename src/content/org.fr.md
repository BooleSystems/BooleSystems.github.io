BooleSystems crée des logiciels open source écrits entièrement par IA. Une personne décide quoi construire et dans quel ordre ; Claude Code écrit le code, les tests et la documentation, commit après commit. Personne ne tape l'implémentation à la main, et les projets l'annoncent d'emblée.

Cela ne marche que si les contrôles sont stricts, donc tous les projets suivent les mêmes règles :

- **Des règles écrites, pas de la mémoire.** Chaque dépôt a un `CLAUDE.md` avec ses conventions, sa définition de « terminé » et sa checklist de publication. Chaque session d'IA le lit avant de commencer.
- **Les tests décident de ce qui sort.** Le travail arrive sur `nightly`. Il passe sur `current` seulement après la réussite de la suite de tests automatisés, et sur `stable` seulement après la réussite d'un contrôle de publication plus strict, fait sur le fichier exact qui sera publié.
- **Tout est public.** Le code, l'historique, les journaux des modifications et les feuilles de route sont publics sur GitHub.
