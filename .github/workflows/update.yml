name: Mise a jour des jeux

on:
  schedule:
    - cron: "0 3 * * *"        # chaque jour a 03:00 UTC : nouveaux jeux
    - cron: "0 4 * * 0"        # chaque dimanche a 04:00 UTC : reverification des liens
  workflow_dispatch:
    inputs:
      recheck:
        description: "Reverifier les liens (true) ou chercher les nouveaux jeux (false)"
        default: "false"

permissions:
  contents: write

jobs:
  update:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install requests beautifulsoup4
      - name: Lancer le script
        env:
          JSON_PATH: json/apkvision4.json
        run: |
          if [ "${{ github.event.schedule }}" = "0 4 * * 0" ] || [ "${{ github.event.inputs.recheck }}" = "true" ]; then
            python scripts/update_games.py --recheck
          else
            python scripts/update_games.py --full
          fi
      - name: Enregistrer les changements
        run: |
          git config user.name "github-actions"
          git config user.email "actions@github.com"
          git add json/
          git diff --cached --quiet || git commit -m "Mise a jour automatique des jeux"
          git push
