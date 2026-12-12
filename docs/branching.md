# Git workflow

## Rules
1. Nobody pushes straight to `main`. All work goes through a Pull Request.
2. Only edit files inside **your own** phase folder (plus `outputs/phaseN/`). Need to change `src/common/config.py`? Say so in the group first. It's shared by everyone.
3. Never commit anything inside `data/`. `.gitignore` already blocks it.
4. Commit small and often, with clear messages: `phase2: add negative kWh rule`.

## First time
```bash
git clone <repo-url>
cd campus-energy-pipeline
git checkout phase2-cleaning      # your branch
```

## Daily loop
```bash
git pull origin main              # get others' merged work
git merge main                    # (while on your branch)
# ... work ...
git add src/phase2_cleaning outputs/phase2
git commit -m "phase2: missing-value report"
git push origin phase2-cleaning
```
Open a PR on GitHub: `phase2-cleaning → main`. Member 5 (integrator) or one other member reviews it and merges.

## Merge order
phase1 → phase2 → phase3 & phase4 → phase5
