# FediBolão 2.3.1 • Controle financeiro

O [script](../planilhas/FediBolao.js) prepara dois arquivos por edição. A administração contém dados pessoais. A prestação de contas recebe apenas valores selecionados. O script não envia posts, não movimenta dinheiro e não compartilha o arquivo automaticamente.

## Migração para 2.3.1 e uso dos modelos

Faça uma cópia privada antes da migração. Em cada administração, ajuste o fuso para São Paulo e substitua o código em **Extensões → Apps Script** pelo arquivo completo do repositório ou pelo FediBolao.gs da pasta Modelos. Salve e recarregue. Para um par de modelos já criado, confira CONFIG e use **Vincular prestação de contas** com a URL do destino daquela edição. Preserve o vínculo se já estiver correto. O script substitui as fórmulas de resumo dos modelos por valores calculados na administração e exporta os mesmos totais para BOT.

1. Confira o extrato e lance cada Pix manualmente. Preencha J com a data de recebimento (data da planilha, DD/MM/AAAA ou AAAA-MM-DD). O intervalo inclui o primeiro e o último dia do bolão. APORTE pode entrar até a data limite das apostas. Datas ausentes ou inválidas geram pendências. Os horários opcionais do YAML regulam o bot, a conferência de horas é manual.
2. Após o último dia, confira inclusive os Pix lançados com atraso antes de confirmar **Recalcular administração**. Essa primeira confirmação fixa IDs e perfis elegíveis, edição, preço e prazo. Confirme novamente ao definir a decisão final sobre os prêmios. O rateio e o prêmio ficam fixos, e os repasses podem continuar. Os controles ficam na aba privada oculta _CONTROLE. Não a edite. Uma divergência bloqueia recálculo e exportação. Restaure os dados conferidos ou uma cópia anterior à decisão para corrigir um fechamento indevido.
3. Use **Atualizar prestação de contas** após cada conferência. BOT B5 a B8 registram código da edição, preço em centavos, prazo com prefixo D- e instante UTC. O bot rejeita metadados divergentes. Ao ler uma exportação com mais de 24 horas, avisa sem impedir as atualizações periódicas. O instante fica fora da comparação dos totais. O aviso mede a idade do arquivo e não detecta Pix ainda não lançados.

## Primeira instalação

1. Na sua conta Google, crie uma planilha vazia e restrita no Meu Drive, fora de pastas compartilhadas. Em **Extensões → Apps Script**, substitua o exemplo pelo conteúdo completo de [FediBolao.js](../planilhas/FediBolao.js). Salve e recarregue a planilha.
2. Como proprietário, selecione **FediBolão → Preparar edição limpa**. Revise as permissões de Planilhas e Drive antes de autorizar. Guarde o link exibido para a prestação de contas. Os dois arquivos devem continuar restritos durante a conferência.
3. Em CONFIG preencha uma linha com o código da edição (por exemplo, lotofacil-2027), modalidade, preço unitário, data limite das apostas e PENDENTE. Use os mesmos valores do YAML. Código, modalidade, preço e prazo são públicos. A justificativa é privada.
4. Cadastre uma linha por perfil em PARTICIPANTES. Use o formato @usuario@servidor e mantenha nomes civis apenas na segunda coluna. O script gera o ID uma única vez. Ordene linhas inteiras, preserve o ID e não reutilize cadastros. O administrador deve conferir se uma pessoa usa mais de um perfil.
5. Em cada nova edição, recomece com um arquivo vazio e o mesmo script. Nunca use uma cópia com dados da edição anterior como arquivo público.

## Rotina de pagamentos

Em PAGAMENTOS registre a ordem cronológica de confirmação (inteiro positivo único e estável), ID do participante, identificador Pix copiado do extrato e valor em reais com até duas casas. Use sim ou não para comprovante, conciliação e envio do aviso privado. As últimas colunas recebem pagador, referência do comprovante e data. O extrato é conferido pelo administrador.

A primeira contribuição precisa ser pelo menos igual ao preço de um jogo. Após a confirmação inicial, qualquer adicional positivo é aceito. Um pagamento inicial insuficiente fica em revisão e não é somado retroativamente. Comprovante e conciliação são necessários. A falta de aviso gera pendência sem excluir dinheiro recebido. A primeira ocorrência conciliada de um Pix reserva a transação. Resolva entradas inválidas e repetidas na origem, inclusive ao trocar um ID incorreto. Pagamentos distintos de valor idêntico são válidos.

As edições manuais recalculam a administração. Após importações, erros ou edições simultâneas, use **Recalcular administração**. Verifique SITUACAO, AUDITORIA e RESUMO antes de exportar. Se houver erro, os totais anteriores podem permanecer na tela. Não edite as saídas calculadas.

## Aporte e apostas

O resumo divide os centavos confirmados pelo custo unitário e descarta a parte fracionária para contar jogos. Se sobrar dinheiro, o aporte necessário corresponde ao preço menos a sobra. Quando o saldo é múltiplo exato do preço, o complemento é zero.

Após conciliar as contribuições, registre o complemento efetivamente recebido em PAGAMENTOS com ID **APORTE**, na próxima ordem e com seu próprio Pix. Valor divergente fica em revisão. O complemento não cria participante nem direito adicional. Se o organizador também participa, registre separadamente a contribuição comum com seu ID permanente.

Em APOSTAS informe o número do concurso, quantidade de jogos simples, custo pago e uma referência privada única por recibo. Confira saldo, gastos e alertas de orçamento. Só concurso, quantidade e custo saem para a prestação de contas.

## Prêmios e distribuição

1. Confira e encerre os pagamentos antes do rateio. Faça backup e não altere a lista de confirmados durante os repasses. Registre cada prêmio líquido uma única vez em PREMIACOES e indique se foi recebido.
2. A decisão inicial é PENDENTE. Para distribuir, selecione DISTRIBUIR na CONFIG. Cada pessoa confirmada recebe uma parte igual do prêmio recebido, independentemente dos valores e da quantidade de contribuições. Para fechar centavos, cada ID em ordem crescente recebe no máximo um centavo extra até esgotar a diferença. Confira esse critério antes de aprovar os pagamentos.
3. Se o administrador concluir que distribuir é inviável, selecione INVIAVEL e informe justificativa e destino na coluna F. Não há limite automático nem reinvestimento presumido. Divulgue a decisão e o destino sem dados privados.
4. Lance cada pagamento efetivo em REPASSES com ID, valor e comprovante privado único. RATEIO compara previsto, pago e a pagar. RESULTADOS mostra o saldo. Nunca importe dados bancários para a prestação de contas.

## Prestação de contas e conexão do bot

Use **Atualizar prestação de contas** para enviar uma fotografia dos dados, após revisão. O arquivo público não acompanha alterações privadas até nova exportação. Não use abas adicionais nem armazene dados privados nesse destino. Apenas o administrador deve ter acesso de edição.

- RESUMO e PARTICIPANTES mostram totais, perfis, quantidades e valores. CONTRIBUICOES lista cada valor confirmado por perfil. O complemento aparece separado no resumo.
- APOSTAS, RESULTADOS e RATEIO mostram respectivamente gastos, premiação e valores autorizados por perfil.
- BOT contém B2 (jogos possíveis), B3 (arrecadação confirmada incluindo aporte) e B4 (participantes únicos), além dos rótulos. Sem símbolos monetários ou agrupamento de milhares.

Revise todas as abas antes de liberar o destino como leitor por link. Em janela anônima, confira o arquivo público e o CSV e verifique que a administração e a pasta de backups negam acesso. Use apenas o ID do arquivo público e o gid da aba BOT em PLANILHA_CSV. Configure PLANILHA_LINK com o link da prestação de contas. Execute conexoes e uma simulação. A agenda é independente.

## Cópias e restauração

Como proprietário, use **Criar cópia privada** antes de mudanças importantes. **Ativar cópia diária** cria uma cópia imediatamente e instala um gatilho diário na faixa das 3h de Brasília. O script guarda as cópias no Meu Drive em pasta privativa identificada pelo ID do arquivo. Em cada execução, move para a lixeira apenas cópias da mesma edição com mais de 30 dias. O backup abrange a administração e referências, não o conteúdo de arquivos externos. Revise as permissões e os alertas de falha do Apps Script. Para interromper a rotina, remova o acionador backup.

Para restaurar, pause os envios, faça uma cópia restrita do backup escolhido e confira CONFIG, IDs, transações e comprovantes contra o extrato. Verifique o script vinculado, recalcule e compare o resumo. Crie um novo destino restrito usando **Criar destino após restauração** se faltar o vínculo. Exporte, revise anonimamente após autorizar a leitura, atualize os links do bot e reinstale o backup. Não execute Preparar edição limpa sobre a restauração.
