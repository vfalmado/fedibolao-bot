# FediBolão Bot

Bot em Python que acompanha a planilha pública de prestação de contas do FediBolão 2026 e publica atualizações no Fediverso por uma conta GoToSocial. O post informa quantos jogos podem ser comprados e inclui a chave Pix, o link da planilha e a hashtag #FediBolão. O aviso de conteúdo (CW) é `Atualização FediBolão 2026 :loterias:`.

## Como funciona

- O GitHub Actions roda o bot diariamente às **9h23 e 18h41**, no fuso `America/Sao_Paulo`. Também é possível iniciar uma execução manualmente. [Workflow](.github/workflows/fedibolao.yml)
- O bot lê a aba como CSV e usa a célula `E2` para obter a quantidade de jogos. Essa célula deve chegar no CSV como um inteiro sem separadores, por exemplo `1200`. [Código do bot](bot.py)
- A primeira leitura, quando `fedi-bolao.estado` ainda não existe, apenas cria a referência inicial. A partir daí, cada checagem publica um post. Quando os valores exportados da aba mudam, o post informa que a planilha foi atualizada. Quando estão iguais, o post informa que não houve novidades. A comparação leva em conta a aba inteira e ignora mudanças de formatação que não alteram o CSV.
- O workflow grava a assinatura da aba no repositório após a primeira leitura ou após publicar uma atualização da planilha. Se o GoToSocial rejeitar a publicação, o estado anterior é preservado para a próxima tentativa.

## Configuração

No GitHub, abra **Settings → Secrets and variables → Actions → New repository secret** e cadastre os cinco valores abaixo. Cole cada valor em uma única linha, sem aspas. Mantenha o token fora dos arquivos do repositório.

| Segredo | Valor |
| --- | --- |
| `PLANILHA_CSV` | URL pública que baixa o CSV da aba, no formato `https://docs.google.com/spreadsheets/d/ID_DA_PLANILHA/export?format=csv&gid=ID_DA_ABA`. O `gid` deve apontar para a aba com a célula `E2`. |
| `PLANILHA_LINK` | URL pública que abre a planilha no navegador. Esse é o endereço divulgado no post. |
| `CHAVE_PIX` | Chave Pix que será exibida no post público. |
| `MASTODON_URL` | URL base do GoToSocial, como `https://social.exemplo.org`, sem caminhos como `/settings`. Se o domínio da conta e o da API forem diferentes, use o da API. |
| `MASTODON_TOKEN` | Token de acesso OAuth da conta que vai publicar, com escopo `write:statuses`. Cole somente o valor do token, sem o prefixo `Bearer`. |

Para gerar o token, entre nas configurações do GoToSocial com a conta do bot. Em **Applications**, crie uma aplicação com escopo `write:statuses` e adicione `https://social.exemplo.org/settings/user/applications/callback` às URLs de retorno, usando o domínio da sua instância. Depois, abra os detalhes da aplicação, solicite um token de acesso com esse escopo e autorize a aplicação. [Documentação do GoToSocial](https://docs.gotosocial.org/en/stable/user_guide/settings/#applications)

## Executar e conferir

Abra **Actions → FediBolão → Run workflow** na branch padrão. Quando já existe uma referência inicial, uma execução manual também publica um post público, mesmo que a planilha esteja igual.

Se uma execução falhar, abra o log da etapa que falhou.

| Erro | O que conferir |
| --- | --- |
| `MissingSchema` | Confira o segredo usado na chamada que falhou. O download usa `PLANILHA_CSV` e a publicação usa `MASTODON_URL`. Ambos devem começar com `https://`. |
| Falha ao ler `E2` | Abra o link CSV em uma janela anônima. Confira se ele baixa a aba correta e se o quinto campo do segundo registro contém a quantidade como inteiro. |
| HTTP `401` ou `403` ao publicar | Confira se o token está ativo, pertence à conta do bot e tem o escopo `write:statuses`. |

## Licença

[GNU General Public License v3.0](LICENSE).
