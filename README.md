# FediBolão 2.0

Bot em Python para publicar no Fediverso via GoToSocial. O [workflow](.github/workflows/fedibolao.yml) vem **sem agendamento**. A execução manual simula por padrão. As datas e os preços dos exemplos são fictícios.

## Preparar uma edição

1. Copie [lotofacil-2027.yaml](config/lotofacil-2027.yaml) para a aba de indicadores ou [mega-2027.yaml](config/mega-2027.yaml) para continuar lendo apenas E2. Salve a cópia em `config/` com um nome novo por concurso, usando letras minúsculas sem acentos, números e hífens.
2. Ajuste nome, CW, hashtag, preço, datas inclusivas, horários locais e fuso. Use preços sem separador de milhar. O campo `contagem_dias` define quando começa a contagem regressiva. Edite os [modelos](modelos/) preservando os campos entre chaves.
3. Em **Settings → Secrets and variables → Actions → Secrets**, configure os cinco secrets abaixo. São os mesmos da versão anterior e atendem a uma edição por vez. Confira as URLs e o Pix antes de trocar de edição.
4. Em **Actions → FediBolão → Run workflow**, informe o nome do arquivo sem a extensão. Deixe o envio desmarcado. Confira a prévia no passo **Processar edição**. Para testar outra data, use AAAA-MM-DD. A simulação usa o estado já salvo, oculta o Pix e o link e não grava nada.
5. Para autorizar envios, crie a variável de repositório `FEDIBOLAO_ATIVO` em **Variables** com o valor `sim`. Para pausar, remova a variável ou mude para `nao`. Isso vale para as próximas execuções, inclusive comunicados. A variável sozinha não agenda nada.

| Secret | Conteúdo |
|---|---|
| PLANILHA_CSV | URL HTTPS do CSV da aba, como `https://docs.google.com/spreadsheets/d/ID/export?format=csv&gid=GID` |
| PLANILHA_LINK | Link público para prestação de contas |
| CHAVE_PIX | Chave que será divulgada nos posts de inscrição |
| MASTODON_URL | URL HTTPS da instância GoToSocial |
| MASTODON_TOKEN | Token autorizado a publicar status |

### Aba BOT opcional

Use apenas dados públicos e agregados. A URL do CSV seleciona a aba. Exporte números sem símbolos de moeda ou separadores de milhar. Para centavos use ponto ou vírgula decimal. A arrecadação, quando presente, precisa cobrir os jogos informados.

| A | B |
|---|---|
| Jogos | 125 |
| Arrecadação | 750.00 |
| Participantes | 42 |

Com os cabeçalhos na linha 1, os valores ficam em B2, B3 e B4. Jogos exige inteiro não negativo. Participantes também exige inteiro quando preenchido. Remova as entradas opcionais de `celulas` ou deixe essas células vazias para omitir os indicadores do balanço.

## Operações manuais

Marque **Publicar de verdade** somente após conferir a simulação. Limpe a data de teste. Os logs, os inputs e o histórico do repositório podem ser públicos.

- **campanha** aguarda o início. A primeira execução válida anuncia a abertura. Cada execução seguinte publica uma atualização ou confirma que não houve novidades. Qualquer mudança nos valores do CSV conta como atualização. O acréscimo de jogos aparece apenas se positivo.
- **encerrar** antecipa o balanço final sem Pix. A edição fica encerrada. Normalmente, a primeira execução de campanha após o último dia de inscrições faz isso automaticamente. Sem agenda, é preciso executar manualmente.
- **comunicado** envia o texto informado com o CW da edição, mesmo após o encerramento. Não consulta a planilha. O mesmo texto só é enviado uma vez por edição.

O estado em `estados/<edicao>.json` guarda quantidade, assinatura do CSV e identificadores de publicação. O arquivo antigo `fedi-bolao.estado` é ignorado. Uma nova edição começa sem histórico. Repetir uma execução salva do Actions não repete o envio. Uma nova execução manual de campanha é um novo pedido de publicação.

## Agendamento futuro

Defina `FEDIBOLAO_EDICAO` com o nome da edição sem extensão e confira a simulação antes de habilitar. Para habilitar, descomente as duas linhas de agenda no workflow e autorize os envios em `FEDIBOLAO_ATIVO`. O exemplo consulta os horários aproximadamente a cada dez minutos, inclusive fora da campanha, consumindo execuções do Actions. Ajuste a frequência se necessário.

O bot processa só o horário local mais recente já alcançado no dia, uma vez por horário. O GitHub pode atrasar ou pular execuções. O balanço sai na primeira execução após a virada do prazo. Depois, pause para economizar execuções. A pausa não cancela uma execução em andamento.

## Falhas e testes

Em falha de uma execução de envio, o workflow tenta abrir uma issue pública com o link da execução, se ainda não houver uma aberta com o mesmo título. Habilite Issues e acompanhe as notificações do repositório. Feche a issue após resolver. Se o workflow nem iniciar, esse alerta não será gerado.

O bot só grava o estado após resposta de sucesso e usa uma chave de idempotência por evento. Se a publicação funcionar e o push falhar, confira o perfil e reconcilie o estado antes de tentar novamente. A proteção do servidor contra duplicações pode expirar. A branch precisa aceitar commits do GitHub Actions.

Com Python 3.12, execute os testes sem credenciais ou publicações reais.

```sh
python -m pip install requests PyYAML
python -m unittest -v
```
