O BooleOS é um sistema operacional x86 de 32 bits, experimental, escrito do zero em C99 e assembly NASM. Não tem Linux nem BSD por baixo, nem libc. Ele dá boot pelo GRUB (Multiboot2, BIOS e UEFI), roda programas de usuário no ring 3 com espaço de endereçamento próprio, e tem seu próprio escalonador, sistema de arquivos, drivers e pilha de rede.

Cada linha dele é escrita pelo Claude Code. O mantenedor define o rumo pelo roadmap; a IA implementa cada fase, testa no QEMU com um harness automático, escreve a documentação e faz a release. Contribuições seguem a mesma regra: pull requests precisam ser gerados por IA e ter o trailer de coautoria que comprova isso ([CONTRIBUTING.md](https://github.com/BooleSystems/BooleOS/blob/stable/CONTRIBUTING.md)).

A meta da 1.0 é rodar DOOM.
