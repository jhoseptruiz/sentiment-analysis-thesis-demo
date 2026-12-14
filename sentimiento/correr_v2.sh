#!/bin/bash
cd "$(dirname "$0")"
for m in tfidf beto_finances beto finbert; do
  .venv/bin/python -u entrenar_v2.py $m > entrenar_v2_$m.log 2>&1; echo "$m exit=$?" >> entrenamientos_v2.estado
done
