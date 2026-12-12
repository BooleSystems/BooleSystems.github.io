A BooleSystems faz software de código aberto escrito inteiramente por IA. Uma pessoa decide o que construir e em que ordem; o Claude Code escreve o código, os testes e a documentação, commit por commit. Ninguém digita a implementação à mão, e os projetos dizem isso logo de cara.

Isso só funciona com checagens rígidas, então todo projeto segue as mesmas regras:

- **Regras escritas, não de cabeça.** Cada repositório tem um `CLAUDE.md` com as convenções, a definição de pronto e o checklist de release. Toda sessão de IA lê ele antes de começar.
- **Os testes decidem o que sai.** O trabalho entra na `nightly`. Só passa pra `current` depois que a suíte de testes automática passa, e só chega na `stable` depois de um portão de release mais rígido, rodado no próprio arquivo que vai ser publicado.
- **Tudo aberto.** Código, histórico, changelog e roadmap ficam públicos no GitHub.
