# Recuperar um envio confirmado sem publicar novamente

1. Bloqueie os envios com FEDIBOLAO_ATIVO diferente de sim. Não repita o processamento. Confira no perfil o post, sua URL e a hora. Verifique se o evento já está em estados/EDICAO.json na main. Se estiver, não reaplique o patch.
2. Se o job salvar falhou após o envio, baixe o artefato controle-N da tentativa correspondente em Actions (retenção de sete dias). Extraia controle.patch fora do checkout. Use uma cópia limpa e atualizada da main. Confira o diff e confirme a edição, o evento, a URL e a quantidade de jogos. Recupere apenas o estado da edição afetada.
3. Substitua EDICAO pelo identificador real e execute a partir da raiz do checkout.

```sh
git pull --ff-only
git apply --check --index --include=estados/EDICAO.json ../controle.patch
git apply --index --include=estados/EDICAO.json ../controle.patch
git diff --cached
python -m unittest -b
git commit -m "Recupera estado de publicação já confirmada"
git push origin HEAD:main
```

4. Se o patch conflitar, não force a aplicação. Compare o histórico mais recente com o evento confirmado. Preserve eventos posteriores. Recupere os identificadores ausentes em eventos e o registro em historico apenas uma vez. Só atualize assinatura, jogos, arrecadacao e encerrado se o envio recuperado for o mais recente da campanha. Se faltar o artefato, reconstrua apenas dados verificáveis e mantenha a pausa até reconciliar as divergências.
5. Confira o registro na main, execute status e simule a campanha sem envio. Uma nova execução manual de campanha cria um novo evento. Mantenha os envios bloqueados até a revisão do administrador.

O teste test_recuperar_sem_repostar reproduz a restauração do patch e confirma que o mesmo turno não é publicado duas vezes.
