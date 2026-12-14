# -*- coding: utf-8 -*-
"""Vinculación por alias (RF-20) y apariciones conjuntas (RF-29).

Un titular nombra a una empresa si contiene alguno de sus alias como palabra completa,
sin distinguir mayúsculas ni tildes. Lo usan el proceso de carga (carga/relaciones.py) y la API.
"""
import itertools
import re
import unicodedata


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " " + re.sub(r"[^a-z0-9]+", " ", t).strip() + " "


def nombrados(titulo: str, alias: dict[str, list[str]]) -> set[str]:
    """Símbolos de los activos que el titular nombra. `alias`: símbolo → textos ya normalizados (sin espacios extremos).

    Un alias que solo aparece dentro del alias más largo de otra empresa no cuenta: "Cencosud Shopping"
    nombra a Cencosud Shopping, no también a Cencosud; "Enel Américas" no nombra a Enel Chile.
    """
    t = normalizar(titulo)
    tramos: dict[str, list[tuple[int, int]]] = {}
    for s, textos in alias.items():
        for a in textos:
            k = t.find(f" {a} ")
            while k >= 0:
                tramos.setdefault(s, []).append((k + 1, k + 1 + len(a)))
                k = t.find(f" {a} ", k + 1)
    def cubierto(s, ini, fin):
        return any(o != s and i <= ini and fin <= f and (f - i) > (fin - ini) for o, l in tramos.items() for i, f in l)
    return {s for s, l in tramos.items() if any(not cubierto(s, i, f) for i, f in l)}


def pares(simbolos: set[str]):
    return itertools.combinations(sorted(simbolos), 2)
