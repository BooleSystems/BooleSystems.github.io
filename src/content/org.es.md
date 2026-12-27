BooleSystems hace software de código abierto escrito por completo por IA. Una persona decide qué se construye y en qué orden; Claude Code escribe el código, las pruebas y la documentación, commit a commit. Nadie escribe la implementación a mano, y los proyectos lo dicen desde el principio.

Eso solo funciona si los controles son estrictos, así que todos los proyectos siguen las mismas reglas:

- **Reglas escritas, no memoria.** Cada repositorio tiene un `CLAUDE.md` con sus convenciones, su definición de terminado y su lista de comprobación para publicar. Cada sesión de IA lo lee antes de empezar.
- **Las pruebas deciden qué se publica.** El trabajo llega a `nightly`. Pasa a `current` solo cuando supera las pruebas automáticas, y a `stable` solo cuando un control de publicación más estricto pasa sobre el mismo archivo que se va a publicar.
- **Todo a la vista.** El código, el historial, los registros de cambios y las hojas de ruta son públicos en GitHub.
