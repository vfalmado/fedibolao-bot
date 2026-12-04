name: FediBolão

on:
  schedule:
    - cron: '7 9,18 * * *'
      timezone: America/Sao_Paulo
  workflow_dispatch:

permissions:
  contents: write

concurrency:
  group: fedibolao

jobs:
  checar-planilha:
    runs-on: ubuntu-latest
    timeout-minutes: 5

    steps:
      - uses: actions/checkout@v6
        with:
          ref: ${{ github.event.repository.default_branch }}

      - uses: actions/setup-python@v6
        with:
          python-version: '3.12'

      - name: Instalar dependência
        run: python -m pip install requests

      - name: Checar a planilha
        env:
          PLANILHA_CSV: ${{ secrets.PLANILHA_CSV }}
          PLANILHA_LINK: ${{ secrets.PLANILHA_LINK }}
          CHAVE_PIX: ${{ secrets.CHAVE_PIX }}
          MASTODON_URL: ${{ secrets.MASTODON_URL }}
          MASTODON_TOKEN: ${{ secrets.MASTODON_TOKEN }}
        run: python bot.py

      - name: Guardar o estado para a próxima execução
        run: |
          git add -- fedi-bolao.estado
          if git diff --cached --quiet; then
            exit 0
          fi
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git commit -m "Atualiza estado do FediBolão"
          git push origin HEAD
