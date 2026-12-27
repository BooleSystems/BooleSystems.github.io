BooleOS es un sistema operativo experimental para x86 de 32 bits, escrito desde cero en C99 y ensamblador NASM. No hay Linux ni BSD por debajo, ni tampoco libc. Arranca con GRUB (Multiboot2, BIOS y UEFI), ejecuta los programas de usuario en ring 3 con sus propios espacios de direcciones y tiene su propio planificador, sistema de archivos, controladores y pila de red.

Cada línea la escribe Claude Code. Quien mantiene el proyecto marca la dirección con la hoja de ruta; la IA implementa cada fase, la prueba en QEMU con un sistema de pruebas automático, escribe la documentación y publica la versión. Las contribuciones siguen la misma regla: los pull requests tienen que estar generados por IA y llevar una línea de coautoría que lo diga ([CONTRIBUTING.md](https://github.com/BooleSystems/BooleOS/blob/stable/CONTRIBUTING.md)).

El objetivo para la 1.0 es ejecutar DOOM.
