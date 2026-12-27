<!-- translation-source-sha256: c2d9d11213bc360c -->
## État

Balun 0.6.0 implémente tous les appels système de l'ABI de BooleOS 0.34 et
est testé avec BooleOS 0.34.0, sous Linux et sous Windows. Les programmes en
mode texte fonctionnent : `hello`, `init`, `cat`, `forktest` et le shell
(`ls`, `cd`, `mkdir`, `cat`, `run`, `ps`, `lspci`, les tubes, les programmes
en arrière-plan). Raster, le bureau de BooleOS, fonctionne aussi, dans une
fenêtre avec le clavier et la souris. Le selftest de BooleOS réussit les 50
vérifications qu'il exécute, et les programmes de compatibilité binaire que
BooleOS garde dans `tools/compat` (compilés pour les versions 0.27 à 0.34)
réussissent aussi. Un plantage dans un programme autre que le premier ne met
fin qu'à ce programme, comme sur BooleOS 0.30. Les programmes démarrent avec
`argc`, `argv` et un `envp` vide, des registres propres et un état de virgule
flottante neuf, et `seek` déplace la position dans un fichier, comme sur
BooleOS 0.31. Les appels disque de l'installateur (0.32) voient le disque de
Balun comme un disque ATA FAT16 de 32 Mo dont le volume est toujours monté.
L'accès direct aux secteurs et le formatage sont donc refusés comme BooleOS
les refuse sur un disque monté, et `install` le signale ; Balun n'écrit
jamais de secteurs bruts.

| Balun | ABI de BooleOS | Testé avec              |
|-------|----------------|-------------------------|
| 0.1.0 | 0.28           | BooleOS 0.28.0-nightly  |
| 0.1.1 | 0.28           | BooleOS 0.28.0 (stable) |
| 0.2.0 | 0.29           | BooleOS 0.29.0 (stable) |
| 0.3.0 | 0.31           | BooleOS 0.31.0 (stable), Linux et Windows |
| 0.4.0 | 0.32           | BooleOS 0.32.0 (stable), Linux et Windows |
| 0.5.0 | 0.32           | BooleOS 0.32.0 (stable), Linux et Windows |
| 0.5.1 | 0.32           | BooleOS 0.32.0 (stable), Linux et Windows |
| 0.5.2 | 0.32           | BooleOS 0.33.0, Linux et Windows          |
| 0.6.0 | 0.34           | BooleOS 0.34.0 (stable), Linux et Windows |

Chaque version de Balun vise la dernière version de BooleOS (la branche
`stable` de BooleOS). À chaque nouvelle version stable de BooleOS, la CI de
Balun s'exécute dessus, et une nouvelle version de Balun ne sort que si cette
version de BooleOS apporte quelque chose que Balun doit prendre en charge
(une nouvelle ABI, des appels système nouveaux ou modifiés). La branche
`nightly` de BooleOS est seulement surveillée, pour savoir à l'avance ce que
la prochaine version changera. Les étapes sont dans
[CONTRIBUTING.md](CONTRIBUTING.md).

Chaque programme BooleOS compilé depuis la 0.28 porte une note d'ABI.
`balun --info PROGRAM` affiche l'ABI pour laquelle un programme a été
compilé. Un programme compilé pour une ABI plus récente que celle de Balun
est refusé (code de sortie 126) ; un programme compilé pour une ABI plus
ancienne, ou sans aucune note (compilé avant la 0.28), s'exécute avec un
avertissement.

## Différences avec BooleOS

- `pageref` répond ce que BooleOS répondrait : pour chaque page invitée,
  Balun compte combien de processus la partagent après `fork()`, et la
  première écriture dans une page partagée donne à celui qui écrit sa propre
  copie (c'est Linux qui copie). Une différence : un `read` dans un tampon
  donne d'un coup au lecteur sa propre copie du tampon entier, alors que
  BooleOS ne copie que les pages où il écrit.
- PCI montre le bus de la machine sur laquelle BooleOS est testé (la machine
  `pc` par défaut de QEMU : pont hôte 440FX, ISA et IDE PIIX3, ACPI PIIX4,
  VGA), sans la carte réseau et sans BAR. Les périphériques ne sont que des
  noms : on ne peut rien en faire.
- Pas de périphériques USB ni réseau. Sans carte réseau, `icmp_echo` renvoie
  -ENODEV et `ping` -1, comme sur une machine BooleOS qui n'en a pas.
- Le framebuffer est toujours en 1024x768 sur 32 bits. La fenêtre s'ouvre à
  cette taille, ou plus petite si l'écran n'a pas la place, et garde toujours
  sa forme 4:3 : après un redimensionnement elle reprend cette forme, donc
  l'image la remplit sans bandes noires (une fenêtre maximisée ou en plein
  écran peut quand même en avoir). La souris est le pointeur de la fenêtre :
  les mouvements arrivent au programme sous forme de mouvements relatifs, et
  chaque fois qu'un programme prend l'écran, Balun déplace d'abord son
  pointeur dans le coin supérieur gauche, puis là où se trouve le pointeur de
  la fenêtre. Au-dessus de la fenêtre, seul le pointeur du programme
  s'affiche (Raster en dessine un) : le curseur de l'hôte y est masqué.
- Un plantage du premier programme met fin à la session (sur BooleOS, c'est
  le shell de démarrage) ; un plantage de tout autre programme affiche la
  ligne `[FAULT] stopped` de BooleOS et ne met fin qu'à ce programme.
- `clock(MONOTONIC)` compte depuis le début de la session Balun en ticks de
  10 ms, comme `uptime` ; `clock(REALTIME)` renvoie -ENODEV, comme sur
  BooleOS 0.29.
- Les appels qui échouent renvoient les mêmes codes d'erreur négatifs que
  BooleOS (`-ENOENT`, `-EBADF`, `-EFAULT`, ... ; `kernel/nos_errno.h`), et un
  numéro d'appel inconnu renvoie -ENOSYS.
- `meminfo` et les colonnes RUNS et ESP de `ps` sont des approximations : les
  chiffres que BooleOS tire de son propre gestionnaire de mémoire et de son
  ordonnanceur n'existent pas sous Linux.
- Les programmes tournent aussi vite que l'hôte le permet, donc tout ce qui
  boucle sur un minuteur (`spintest`) va bien plus vite que sous QEMU.
