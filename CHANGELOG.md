# Histórico do FediBolão

## Não lançado

## 2.3.1

- Script único para modelos e arquivos vazios, datas de recebimento e confirmação de fechamento e rateio.
- Conferência dos jogos possíveis, da edição e da idade da prestação. Atualize o Apps Script e exporte a aba BOT antes de ativar uma edição.
- Menos gravações nas planilhas, cache de dependências, testes concentrados na integração contínua e monitoramento limitado às últimas 48 horas.

## 2.3.0

- Modelo de administração privada com prestação de contas separada, identificadores permanentes e auditoria de pagamentos por Pix.
- Contribuição inicial mínima de um jogo, adicionais livres e aporte complementar do organizador após conciliação.
- Orçamento, registro de apostas, prêmios e rateio igualitário com decisão humana e conciliação de centavos.
- A Mega da Virada passa a ler B2, B3 e B4 da aba BOT. Migre a planilha antes de ativar.
- Backup privado opcional, testes financeiros e verificação local do CSV público.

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
