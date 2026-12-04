# Política de segurança

## Versões suportadas

Apenas a versão mais recente publicada recebe correções de segurança.

## Reportando uma vulnerabilidade

Não abra issue pública. Use o canal privado do GitHub:

https://github.com/diegobelarmino/inspecao/security/advisories/new

Inclua:

- versão afetada e versão do Python
- como reproduzir, com o menor exemplo possível
- impacto que você enxerga

Retorno em até 7 dias. Se a falha for confirmada, a correção é publicada e você é creditado no release, a menos que prefira anonimato.

## Escopo

Este pacote não faz rede, não executa código externo e não lê arquivos além dos que você passar explicitamente. As entradas mais prováveis de abuso são:

- CSV com campos muito grandes ou malformados (`inspecao lote`)
- valores não numéricos em atributos usados por `Faixa`
- identificadores duplicados em um lote

Relatos sobre esses pontos são bem-vindos mesmo que não sejam exploráveis.
