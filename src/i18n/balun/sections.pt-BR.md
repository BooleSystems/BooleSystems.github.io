<!-- translation-source-sha256: c2d9d11213bc360c -->
## Status

O Balun 0.6.0 implementa todas as chamadas de sistema da ABI 0.34 do BooleOS e
é testado contra o BooleOS 0.34.0, no Linux e no Windows. Os programas em modo
texto funcionam: `hello`, `init`, `cat`, `forktest` e o shell (`ls`, `cd`,
`mkdir`, `cat`, `run`, `ps`, `lspci`, pipes, programas em segundo plano). O
Raster, o desktop do BooleOS, também funciona, numa janela com teclado e
mouse. O selftest do BooleOS passa em todas as 50 checagens que roda, e os
programas de compatibilidade binária que o BooleOS guarda em `tools/compat`
(programas compilados da 0.27 à 0.34) também passam. Uma falha num programa
que não seja o primeiro encerra só aquele programa, como no BooleOS 0.30. Os
programas começam com `argc`, `argv` e um `envp` vazio, registradores limpos e
um estado de ponto flutuante novo, e o `seek` move a posição de um arquivo,
como no BooleOS 0.31. As chamadas de disco do instalador (0.32) enxergam o
disco do Balun como um disco ATA FAT16 de 32 MB com o volume sempre montado,
então o acesso direto a setores e a formatação são recusados, como o BooleOS
recusa num disco montado, e o `install` avisa isso; o Balun nunca escreve
setores diretamente.

| Balun | ABI do BooleOS | Testado contra           |
|-------|----------------|--------------------------|
| 0.1.0 | 0.28           | BooleOS 0.28.0-nightly   |
| 0.1.1 | 0.28           | BooleOS 0.28.0 (estável) |
| 0.2.0 | 0.29           | BooleOS 0.29.0 (estável) |
| 0.3.0 | 0.31           | BooleOS 0.31.0 (estável), Linux e Windows |
| 0.4.0 | 0.32           | BooleOS 0.32.0 (estável), Linux e Windows |
| 0.5.0 | 0.32           | BooleOS 0.32.0 (estável), Linux e Windows |
| 0.5.1 | 0.32           | BooleOS 0.32.0 (estável), Linux e Windows |
| 0.5.2 | 0.32           | BooleOS 0.33.0, Linux e Windows           |
| 0.6.0 | 0.34           | BooleOS 0.34.0 (estável), Linux e Windows |

Cada versão do Balun mira a última versão do BooleOS (a branch `stable` do
BooleOS). A cada nova versão estável do BooleOS, o CI do Balun roda contra
ela, e uma versão nova do Balun só sai quando aquela versão do BooleOS traz
algo que o Balun precisa suportar (uma ABI nova, chamadas de sistema novas ou
alteradas). A `nightly` do BooleOS é só observada, como aviso do que a
próxima versão vai mudar. Os passos estão no
[CONTRIBUTING.md](CONTRIBUTING.md).

Todo programa do BooleOS compilado desde a 0.28 carrega uma nota de ABI.
`balun --info PROGRAM` mostra pra qual ABI um programa foi compilado. Um
programa compilado pra uma ABI mais nova que a do Balun é recusado (código de
saída 126); um compilado pra uma ABI mais antiga, ou sem nota nenhuma
(compilado antes da 0.28), roda com um aviso.

## Diferenças em relação ao BooleOS

- O `pageref` responde o que o BooleOS responderia: o Balun conta, pra cada
  página do programa convidado, quantos processos compartilham ela depois do
  `fork()`, e a primeira escrita numa página compartilhada dá a quem escreveu
  uma cópia própria (quem copia é o Linux). Uma diferença: um `read` pra
  dentro de um buffer dá a quem lê uma cópia própria do buffer inteiro de uma
  vez, enquanto o BooleOS copia só as páginas em que escreve.
- O PCI mostra o barramento da máquina em que o BooleOS é testado (a máquina
  `pc` padrão do QEMU: host bridge 440FX, ISA e IDE PIIX3, ACPI PIIX4, VGA),
  sem a placa de rede e sem BARs. Os dispositivos são só nomes: não dá pra
  fazer nada com eles.
- Não tem dispositivos USB nem de rede. Sem placa de rede, `icmp_echo`
  retorna -ENODEV e `ping` -1, como numa máquina com BooleOS sem placa.
- O framebuffer é sempre 1024x768 em 32 bits. A janela abre nesse tamanho,
  ou menor quando a tela não tem espaço, e sempre mantém o formato 4:3:
  depois de redimensionada ela volta a esse formato, então a imagem ocupa a
  janela toda, sem barras pretas (uma janela maximizada ou em tela cheia
  ainda pode ter barras). O mouse é o ponteiro da janela: os movimentos
  chegam ao programa como movimentos relativos, e cada vez que um programa
  assume a tela o Balun primeiro leva o ponteiro dele pro canto superior
  esquerdo e depois pra onde o ponteiro da janela está. Em cima da janela só
  aparece o ponteiro do próprio programa (o Raster desenha um): o cursor do
  sistema hospedeiro fica escondido ali.
- Uma falha no primeiro programa encerra a sessão (no BooleOS, ele é o shell
  do boot); uma falha em qualquer outro programa imprime a linha `[FAULT]
  stopped` do BooleOS e encerra só aquele programa.
- `clock(MONOTONIC)` conta desde o início da sessão do Balun em ticks de
  10 ms, como o `uptime`; `clock(REALTIME)` retorna -ENODEV, como no BooleOS
  0.29.
- Chamadas que falham retornam os mesmos códigos de erro negativos que o
  BooleOS retorna (`-ENOENT`, `-EBADF`, `-EFAULT`, ...;
  `kernel/nos_errno.h`), e um número de chamada desconhecido retorna -ENOSYS.
- O `meminfo` e as colunas RUNS e ESP do `ps` são aproximações: os números
  que o BooleOS tira do próprio gerenciador de memória e do escalonador não
  existem no Linux.
- Os programas rodam tão rápido quanto o sistema hospedeiro deixa, então tudo
  que fica em loop esperando um timer (`spintest`) roda muito mais rápido que
  no QEMU.
