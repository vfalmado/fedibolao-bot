# Histórico do FediBolão

## Não lançado

## 2.2.0

- As edições calculam a abertura e o encerramento das inscrições a partir da data limite das apostas. Os prazos de 2027 são provisórios.
- Código separado por responsabilidade, testes isolados e dependências fixadas para Python 3.12.
- Testes automáticos em pushes e pull requests. Permissões distintas para processar a edição, gravar estado e criar avisos.
- Recuperação do estado por artefato após falha no push. Removido o estado legado da versão 1.0.
- Documentação de manutenção e lançamentos pelo GitHub Releases.

## 2.1.0

- Painel de controle da agenda, horários de abertura e fechamento, validação e teste de conexões.
- Simulação completa em TXT, histórico por edição e alertas de reduções e atrasos.

## 2.0.0

- Configurações por edição e modelos de mensagens para abertura, atualizações com ou sem novidades, contagem regressiva e balanço.
- Simulação individual, comunicados manuais, validação da planilha e proteção contra reenvios.
