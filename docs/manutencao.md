# Manutenção

Use Python 3.12 em um ambiente virtual limpo. Instale com `python -m pip install -r requirements.txt`, execute `python -m pip check` e `python -m unittest -b`. Ao atualizar dependências, revise as versões diretas e transitivas, atualize o arquivo e repita a validação em ambiente limpo.

## Permissões

O workflow Testes roda em pushes e pull requests com leitura do conteúdo e sem secrets. O checkout não mantém a credencial. O workflow FediBolão usa a branch padrão. Só a etapa de processamento recebe credenciais de serviço conforme a operação. Os testes usam mocks. Apenas o job salvar recebe escrita em conteúdo e apenas avisar recebe escrita em issues.

Revise alterações em workflows antes de integrá-las. O repositório é público. Mantenha credenciais nos secrets e nunca inclua dados pessoais em YAML, entradas manuais, alertas ou mensagens de erro. O TXT usa dados fictícios. O patch contém apenas as alterações da agenda e do estado que irão para o Git. Confira os artefatos e logs de uma simulação antes de qualquer ativação.

## Lançamento

Use tags imutáveis `vMAJOR.MINOR.PATCH`. Aumente o primeiro número para incompatibilidades, o segundo para funcionalidades compatíveis e o terceiro para correções. Mova as notas de “Não lançado” para a seção da versão no CHANGELOG e mantenha a seção vazia disponível.

Após a aprovação dos testes da main, crie a release no GitHub com a tag apontando para o SHA testado. Inclua nas notas o link permanente do commit, o trecho correspondente do CHANGELOG e a execução dos testes. Confira o destino da tag e registre a validação nas issues do marco. Uma release não ativa publicações.
