<!-- translation-source-sha256: c2d9d11213bc360c -->
## Estado

Balun 0.6.0 implementa todas las llamadas al sistema de la ABI de BooleOS 0.34
y está probado con BooleOS 0.34.0, en Linux y en Windows. Los programas en modo
texto funcionan: `hello`, `init`, `cat`, `forktest` y el shell (`ls`, `cd`,
`mkdir`, `cat`, `run`, `ps`, `lspci`, tuberías, programas en segundo plano).
También funciona Raster, el escritorio de BooleOS, en una ventana con el teclado
y el mouse. El selftest de BooleOS pasa las 50 comprobaciones que ejecuta, y
también pasan los programas de compatibilidad binaria que BooleOS guarda en
`tools/compat` (programas compilados para las versiones 0.27 a 0.34). Un fallo
en un programa que no sea el primero termina solo ese programa, como en BooleOS
0.30. Los programas empiezan con `argc`, `argv` y un `envp` vacío, los registros
limpios y un estado de punto flotante nuevo, y `seek` mueve la posición de un
archivo, como en BooleOS 0.31. Las llamadas de disco del instalador (0.32) ven
el disco de Balun como un disco ATA FAT16 de 32 MB cuyo volumen está siempre
montado, así que el acceso directo a sectores y el formateo se rechazan igual
que BooleOS los rechaza en un disco montado, e `install` lo dice; Balun nunca
escribe sectores directamente.

| Balun | ABI de BooleOS | Probado con             |
|-------|-------------|-------------------------|
| 0.1.0 | 0.28        | BooleOS 0.28.0-nightly  |
| 0.1.1 | 0.28        | BooleOS 0.28.0 (estable) |
| 0.2.0 | 0.29        | BooleOS 0.29.0 (estable) |
| 0.3.0 | 0.31        | BooleOS 0.31.0 (estable), Linux y Windows |
| 0.4.0 | 0.32        | BooleOS 0.32.0 (estable), Linux y Windows |
| 0.5.0 | 0.32        | BooleOS 0.32.0 (estable), Linux y Windows |
| 0.5.1 | 0.32        | BooleOS 0.32.0 (estable), Linux y Windows |
| 0.5.2 | 0.32        | BooleOS 0.33.0, Linux y Windows          |
| 0.6.0 | 0.34        | BooleOS 0.34.0 (estable), Linux y Windows |

Cada versión de Balun apunta a la última versión de BooleOS (la rama `stable`
de BooleOS). Con cada nueva versión estable de BooleOS, la CI de Balun se
ejecuta contra ella, y solo sale una versión nueva de Balun cuando esa versión
de BooleOS trae algo que Balun tiene que soportar (una ABI nueva, llamadas al
sistema nuevas o cambiadas). La rama `nightly` de BooleOS solo se vigila, como
aviso de lo que cambiará la próxima versión. Los pasos están en
[CONTRIBUTING.md](CONTRIBUTING.md).

Todo programa de BooleOS compilado desde la 0.28 lleva una nota de ABI. `balun
--info PROGRAM` muestra la ABI para la que se compiló un programa. Un programa
compilado para una ABI más nueva que la de Balun se rechaza (código de salida
126); uno compilado para una ABI más antigua, o sin ninguna nota (compilado
antes de la 0.28), se ejecuta con una advertencia.

## Diferencias con BooleOS

- `pageref` responde lo mismo que respondería BooleOS: Balun cuenta, para cada
  página del invitado, cuántos procesos la comparten después de `fork()`, y la
  primera escritura en una página compartida le da a quien escribe su propia
  copia (la copia la hace Linux). Hay una diferencia: un `read` hacia un búfer
  le da a quien lee su propia copia de todo el búfer de una vez, mientras que
  BooleOS copia solo las páginas que escribe.
- PCI muestra el bus de la máquina en la que se prueba BooleOS (la máquina `pc`
  predeterminada de QEMU: puente de host 440FX, PIIX3 ISA e IDE, PIIX4 ACPI,
  VGA), sin la tarjeta de red y sin BAR. Los dispositivos son solo nombres: no
  se puede hacer nada con ellos.
- No hay dispositivos USB ni de red. Sin tarjeta de red, `icmp_echo` devuelve
  -ENODEV y `ping` -1, como en una máquina BooleOS que no la tiene.
- El framebuffer es siempre de 1024x768 a 32 bits. La ventana se abre con ese
  tamaño, o más pequeña si no cabe en la pantalla, y siempre conserva su forma
  4:3: después de cambiar de tamaño vuelve a esa forma, así que la imagen la
  llena sin barras negras (una ventana maximizada o a pantalla completa todavía
  puede tenerlas). El mouse es el puntero de la ventana: los movimientos llegan
  al programa como movimientos relativos, y cada vez que un programa toma la
  pantalla, Balun lleva primero su puntero a la esquina superior izquierda y
  luego a donde está el puntero de la ventana. Sobre la ventana solo se ve el
  puntero del propio programa (Raster dibuja uno): el cursor del anfitrión se
  oculta ahí.
- Un fallo en el primer programa termina la sesión (en BooleOS ese es el shell
  de arranque); un fallo en cualquier otro programa imprime la línea `[FAULT]
  stopped` de BooleOS y termina solo ese programa.
- `clock(MONOTONIC)` cuenta desde el inicio de la sesión de Balun en ticks de
  10 ms, como `uptime`; `clock(REALTIME)` devuelve -ENODEV, como en BooleOS
  0.29.
- Las llamadas que fallan devuelven los mismos códigos de error negativos que
  devuelve BooleOS (`-ENOENT`, `-EBADF`, `-EFAULT`, ...; `kernel/nos_errno.h`),
  y un número de llamada desconocido devuelve -ENOSYS.
- `meminfo` y las columnas RUNS y ESP de `ps` son aproximaciones: los números
  que BooleOS obtiene de su propio gestor de memoria y de su planificador no
  existen en Linux.
- Los programas se ejecutan tan rápido como lo permita el anfitrión, así que
  todo lo que espera en bucle a un temporizador (`spintest`) va mucho más
  rápido que en QEMU.
