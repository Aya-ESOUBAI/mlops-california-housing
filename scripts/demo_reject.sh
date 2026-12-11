#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."

BACKUP=$(mktemp -d)
cp reports/gate_decision.json reports/model_comparison.json "$BACKUP"/
restore() {
  cp "$BACKUP"/gate_decision.json "$BACKUP"/model_comparison.json reports/
  echo "Rapports restaurés."
}
trap restore EXIT

cp evidence/phase4/gate_decision_candidate_B_reject.json reports/gate_decision.json
cp evidence/phase4/model_comparison_candidate_B.json reports/model_comparison.json

echo "== Décision de la gate pour le candidat B (retours +30 %) =="
.venv/bin/python - <<'PY'
import json
g = json.load(open("reports/gate_decision.json"))
print("Décision :", g["decision"])
for r in g["rules"]:
    if not r["passed"]:
        print("Règle en échec :", r["name"], "| observé", round(r["observed"], 4), "| seuil", r["threshold"])
PY

echo
echo "== make promote-staging =="
make promote-staging
echo "Code de sortie : $? (refus attendu, les alias ne bougent pas)"
