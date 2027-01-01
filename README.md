# FediBolão 2.3.1

Bot em Python para publicar no Fediverso via GoToSocial. O [workflow](.github/workflows/fedibolao.yml) vem **com a agenda de publicações pausada**. A execução manual simula por padrão. As datas e os preços dos exemplos são fictícios.

## Planilhas de administração e prestação de contas

Use o [guia de instalação e operação](docs/planilhas.md) e o [modelo para Apps Script](planilhas/FediBolao.js). O administrador escolhe quando atualizar os dados públicos e quando habilitar as cópias privadas. Os pagamentos iniciais devem cobrir pelo menos um jogo. Os adicionais são livres após confirmação. O aporte do organizador completa o próximo jogo sem criar participação. O rateio é igual por pessoa confirmada e exige decisão do administrador.

**Migração da Mega da Virada**. A configuração agora usa B2, B3 e B4 da aba BOT. Antes de ativar, ajuste o CSV da edição ou mantenha a referência antiga apenas em uma configuração própria.

## Preparar uma edição

1. Comece com [modelo.yaml](config/modelo.yaml) ou copie [lotofacil-2027.yaml](config/lotofacil-2027.yaml) ou [mega-2027.yaml](config/mega-2027.yaml). Salve a cópia em `config/` com um nome novo por concurso, usando letras minúsculas sem acentos, números e hífens.
2. Ajuste nome, CW, hashtag, preço, data limite das apostas, horários locais e fuso. Use preços sem separador de milhar. O campo `contagem_dias` define quando começa a contagem regressiva. Edite os [modelos](modelos/) preservando os campos entre chaves.
3. Em **Settings → Secrets and variables → Actions → Secrets**, configure os cinco secrets abaixo. São os mesmos da versão anterior e atendem a uma edição por vez. Confira as URLs e o Pix antes de trocar de edição.
4. Em **Actions → FediBolão → Run workflow**, informe o nome do arquivo sem a extensão. Deixe o envio desmarcado. Confira a prévia no passo **Processar edição**. Para testar outra data, use AAAA-MM-DDTHH:MM no fuso local. Apenas a data representa meia-noite. A simulação usa o estado já salvo, oculta o Pix e o link e não grava nada.
5. Para autorizar envios, crie a variável de repositório `FEDIBOLAO_ATIVO` em **Variables** com o valor `sim`. Para pausar, remova a variável ou mude para `nao`. Isso vale para as próximas execuções, inclusive comunicados. A variável sozinha não agenda nada.

| Secret | Conteúdo |
|---|---|
| PLANILHA_CSV | URL HTTPS do CSV da aba, como `https://docs.google.com/spreadsheets/d/ID/export?format=csv&gid=GID` |
| PLANILHA_LINK | Link público para prestação de contas |
| CHAVE_PIX | Chave que será divulgada nos posts de inscrição |
| MASTODON_URL | URL HTTPS da instância GoToSocial |
| MASTODON_TOKEN | Token autorizado a publicar status |

### Aba BOT

Use apenas dados públicos e agregados. A URL do CSV seleciona a aba. Exporte números sem símbolos de moeda ou separadores de milhar. Para centavos use ponto ou vírgula decimal. Jogos possíveis deve ser a parte inteira da divisão da arrecadação pelo preço unitário.

| A | B |
|---|---|
| Jogos | 125 |
| Arrecadação | 750.00 |
| Participantes | 42 |

Os três YAML exigem B2 a B8. Antes de ativar, instale o script atualizado e exporte a prestação conforme o [guia de migração](docs/planilhas.md). Para CSV legado, somente em configuração própria, use `verificar_exportacao: false`. Isso dispensa os metadados e permite omitir arrecadação e participantes, sem monitoramento de sincronização.

## Operações manuais

Marque **Autorizar envio real ou ativação da agenda** somente após conferir a simulação. Limpe a data de teste. Os logs, os inputs e o histórico do repositório podem ser públicos.

- **campanha** aguarda o início. A primeira execução válida anuncia a abertura. Cada execução seguinte publica uma atualização ou confirma que não houve novidades. Uma mudança nos indicadores lidos conta como atualização. O acréscimo de jogos aparece apenas se positivo.
- **encerrar** antecipa o balanço final sem Pix. A edição fica encerrada. Normalmente, a primeira execução de campanha no limite de encerramento ou depois dele faz isso automaticamente. Sem agenda, é preciso executar manualmente.
- **comunicado** envia o texto informado com o CW da edição, mesmo após o encerramento. Não consulta a planilha. O mesmo texto só é enviado uma vez por edição.

O estado em `estados/<edicao>.json` guarda quantidade, assinatura do CSV e identificadores de publicação. Uma nova edição começa sem histórico. Repetir uma execução salva do Actions não repete o envio. Uma nova execução manual de campanha é um novo pedido de publicação.

## Painel da versão 2.3.1

Em **Actions → FediBolão → Run workflow**, escolha a operação. Use a branch principal.

| Operação | Resultado |
|---|---|
| `validar` | Confere campos, fuso, preço, datas, horários e referências das células sem acessar serviços. |
| `simular-campanha` | Gera o artefato **simulacao** com simulacao.txt em UTF-8, exemplos cronológicos com dados fictícios e os modelos da edição. Os horários são ilustrativos. Dispensa credenciais e não altera a campanha. |
| `conexoes` | Consulta o CSV e o endpoint de verificação da conta separadamente. Não publica nem testa a permissão de escrita. |
| `status` | Mostra a edição agendada ou a pausa e a autorização global de envios. |
| `ativar` | Exige edição própria, autorização marcada, FEDIBOLAO_ATIVO igual a sim e conexões válidas. Registra a edição e a hora de ativação sem postar. |
| `pausar` | Limpa a agenda de qualquer edição, mesmo com o envio desmarcado. Não cancela uma execução já iniciada. |

O arquivo [agenda.json](agenda.json) vazio (`{}`) bloqueia os posts automáticos. Ele é gerenciado pelo workflow. A variável FEDIBOLAO_ATIVO sozinha nunca cria uma agenda. Para trocar a edição ou interromper uma campanha use **pausar** antes de alterar os secrets. A variável funciona como bloqueio global adicional. Se usada sozinha, mantém o período agendado e o monitor pode apontar lacunas quando os envios forem liberados novamente.

O GitHub verifica a agenda aproximadamente a cada dez minutos. Sem autorização global o job agendado é ignorado. Os limites opcionais `hora_inicio` e `hora_encerramento` usam HH:MM no fuso configurado. A abertura é inclusiva e o encerramento exclusivo. Sem eles, as datas abrangem dias inteiros. O primeiro horário de publicação elegível anuncia a abertura. O balanço sai na primeira execução a partir do limite final. O GitHub pode atrasar ou omitir execuções. O bot usa o último horário elegível do dia, sem repor todos os atrasados. Pause após o balanço.

### Histórico e avisos

Cada envio confirmado grava em `estados/<edicao>.json` o evento, a URL pública, data com deslocamento e fuso. Não há preenchimento retroativo. Se faltar a URL na resposta, confira o perfil antes de tentar de novo.

A issue **FediBolão — revisão necessária** mostra reduções de jogos ou arrecadação em relação ao último estado confirmado e horários automáticos sem confirmação após 60 minutos. Uma redução por si só não bloqueia o envio. Uma arrecadação insuficiente bloqueia. O monitor roda nas próprias verificações agendadas durante a campanha, a partir da última ativação. Não detecta uma interrupção total do Actions enquanto ela durar. Confira os avisos no log e acompanhe as issues. A simulação não gera avisos externos.

## Falhas e testes

Em falha de uma execução de envio, o workflow tenta abrir uma issue pública com o link da execução, se ainda não houver uma aberta com o mesmo título. Habilite Issues e acompanhe as notificações do repositório. Feche a issue após resolver. Se o workflow nem iniciar, esse alerta não será gerado.

O bot só grava o estado após resposta de sucesso e usa uma chave de idempotência por evento. Se a publicação funcionar e o push falhar, confira o perfil e [reconcilie o estado](docs/recuperacao.md) antes de tentar novamente. A proteção do servidor contra duplicações pode expirar. A branch precisa aceitar commits do GitHub Actions.

Com Python 3.12 e Node.js 22, execute os testes sem credenciais ou publicações reais.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
```

## Calendário das inscrições

Defina apenas `data_limite_apostas` no YAML de cada edição, no formato AAAA-MM-DD. A abertura ocorre no mesmo dia do mês anterior ou no último dia disponível desse mês. O último dia de inscrições é quatro dias corridos antes do limite. A operação `validar` mostra os instantes calculados no fuso da edição. Arquivos antigos com `inicio` e `encerramento` continuam válidos quando não há data limite.

| Edição | Último dia para apostar (provisório) | Abertura | Último dia de inscrições |
|---|---|---|---|
| Lotofácil da Independência | 07/09/2027 | 07/08/2027 | 03/09/2027 |
| Mega da Virada | 31/12/2027 | 30/11/2027 | 27/12/2027 |

Confirme os prazos e preços com a Caixa antes da ativação. Os dois exemplos usam dias completos. O arquivo modelo demonstra também horários opcionais.

## Manutenção

O comando `python bot.py` chama [fedibolao/app.py](fedibolao/app.py). O pacote separa calendário, leitura, textos, transporte HTTP e estado. Os testes em [tests](tests/) usam dados fictícios. Os arquivos de edição ficam em [config](config/) e os textos em [modelos](modelos/).

- [Histórico de mudanças](CHANGELOG.md)
- [Permissões, testes e lançamentos](docs/manutencao.md)
- [Recuperação após falha no push](docs/recuperacao.md)
