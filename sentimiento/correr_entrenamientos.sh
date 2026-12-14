#!/bin/bash
cd "$(dirname "$0")"
.venv/bin/python entrenar_finbert_multi.py > entrenar_finbert_multi.log 2>&1; echo "finbert exit=$?" >> entrenamientos.estado
.venv/bin/python entrenar_beto_finances.py > entrenar_beto_finances.log 2>&1; echo "beto_finances exit=$?" >> entrenamientos.estado
