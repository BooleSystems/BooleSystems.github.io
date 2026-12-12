O Balun roda no Linux programas feitos pro BooleOS. Ele carrega o programa do BooleOS num processo comum do Linux e responde ele mesmo as chamadas de sistema, usando os arquivos, pipes e terminal do Linux, então o programa roda num terminal sem precisar ligar o BooleOS numa máquina virtual.

Ele começou em dezembro de 2026 como ferramenta de teste do BooleOS. Os testes dele compilam os programas de usuário do BooleOS a partir da branch nightly e rodam eles no Balun a cada push e uma vez por dia, então quando uma mudança de um lado quebra o outro, isso aparece rápido. O código é dividido em dois: o lado do BooleOS, que é igual em qualquer sistema, e uma camada do sistema hospedeiro, que por enquanto é o Linux.

Assim como o BooleOS, ele é escrito pelo Claude Code. O nome vem da eletrônica: um balun é o pequeno transformador que liga uma linha balanceada a uma desbalanceada, dois lados que levam o mesmo sinal de jeitos diferentes.
