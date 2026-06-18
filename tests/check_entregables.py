#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_entregables.py — Verificación automática de entregables
Datathon WiDS 2026

Comprueba que el repositorio de un equipo contiene todos los entregables
OBLIGATORIOS antes del cierre del evento.

Se usa de dos maneras:

  1) Por GitHub Classroom (autograding): cada check se corre por separado
     como un test individual. Un código de salida 0 = test aprobado.

        python tests/check_entregables.py readme
        python tests/check_entregables.py notebook
        python tests/check_entregables.py submission
        python tests/check_entregables.py requirements
        python tests/check_entregables.py reporte

  2) Localmente, para revisar todo de una sola vez antes de hacer push:

        python tests/check_entregables.py all

No requiere dependencias externas: usa solo la librería estándar de Python.
"""

import csv
import os
import re
import sys
from pathlib import Path

# Raíz del repositorio = carpeta padre de /tests
ROOT = Path(__file__).resolve().parent.parent

# Códigos ANSI para que la salida en Actions sea legible
OK = "\033[92m✓\033[0m"
NO = "\033[91m✗\033[0m"
WARN = "\033[93m!\033[0m"


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def find_files(patterns, where=None):
    """Devuelve los archivos del repo que matchean alguna extensión/patrón."""
    base = ROOT if where is None else (ROOT / where)
    if not base.exists():
        return []
    found = []
    for p in base.rglob("*"):
        # Ignorar carpetas internas de git / venv / checkpoints
        parts = set(p.parts)
        if parts & {".git", ".github", "__pycache__", ".ipynb_checkpoints",
                    "venv", ".venv", "env", "node_modules"}:
            continue
        if p.is_file() and any(p.name.lower().endswith(pat) for pat in patterns):
            found.append(p)
    return found


def fail(msg):
    print(f"{NO} {msg}")
    sys.exit(1)


def passed(msg):
    print(f"{OK} {msg}")
    sys.exit(0)


# --------------------------------------------------------------------------- #
# Checks individuales
# --------------------------------------------------------------------------- #
def check_readme():
    """README.md presente y con la sección de integrantes del equipo."""
    readme = ROOT / "README.md"
    if not readme.exists():
        fail("No se encontró README.md en la raíz del repositorio.")
    text = readme.read_text(encoding="utf-8", errors="ignore").lower()
    if len(text.strip()) < 80:
        fail("El README.md está casi vacío. Agreguen descripción e integrantes.")
    keywords = ["integrante", "equipo", "team", "miembro", "autor", "participante"]
    if not any(k in text for k in keywords):
        fail("El README.md no menciona a los integrantes del equipo. "
             "Agreguen una sección con los nombres del team.")

    # Placeholders de la plantilla que DEBEN reemplazarse.
    # (Editar esta lista si cambian el texto de la plantilla.)
    placeholders_obligatorios = ["_completar_"]
    placeholders_recomendados = ["@usuario"]

    pendientes = [p for p in placeholders_obligatorios if p in text]
    if pendientes:
        fail("El README.md todavía tiene placeholders sin reemplazar: "
             + ", ".join(f"«{p}»" for p in pendientes)
             + ". Completen los nombres de los integrantes y el nombre del equipo.")

    sugeridos = [p for p in placeholders_recomendados if p in text]
    if sugeridos:
        print(f"{WARN} Quedan placeholders recomendados sin completar: "
              + ", ".join(f"«{p}»" for p in sugeridos)
              + " (sus usuarios de GitHub).")

    passed("README.md presente, con integrantes y sin placeholders pendientes.")


def check_notebook():
    """Al menos un notebook .ipynb (preferiblemente en notebooks/)."""
    nb = find_files([".ipynb"])
    if not nb:
        fail("No se encontró ningún notebook .ipynb. "
             "Suban su código a la carpeta notebooks/.")
    in_folder = [p for p in nb if "notebooks" in {x.lower() for x in p.parts}]
    if not in_folder:
        print(f"{WARN} Hay notebooks pero ninguno en la carpeta notebooks/ "
              f"(se recomienda moverlos ahí).")
    passed(f"Notebook(s) encontrado(s): {len(nb)}.")


def _read_header(path):
    """Lee la primera fila (cabecera) de un CSV de forma tolerante."""
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        reader = csv.reader(f)
        for row in reader:
            if row and any(cell.strip() for cell in row):
                return [c.strip() for c in row]
    return []


def _count_data_rows(path):
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        return max(sum(1 for _ in f) - 1, 0)


def check_submission():
    """
    submission.csv presente en submissions/ y con el MISMO formato
    (mismas columnas) que sample_submission.csv, si este existe en el repo.
    """
    # CSVs del equipo en submissions/ (excluyendo el sample_submission de referencia)
    subs = [p for p in find_files([".csv"], where="submissions")
            if "sample" not in p.name.lower()]
    # plan B: cualquier csv del repo que parezca un submission
    if not subs:
        subs = [p for p in find_files([".csv"])
                if "submission" in p.name.lower()
                and "sample" not in p.name.lower()]
    if not subs:
        fail("No se encontró ningún submission .csv en la carpeta submissions/. "
             "Guarden allí su archivo (ej. submission_2026-03-01.csv). "
             "Ojo: sample_submission.csv es solo la referencia de formato, no cuenta como envío.")

    # Tomamos el submission más reciente por fecha de modificación
    sub = max(subs, key=lambda p: p.stat().st_mtime)
    header = _read_header(sub)
    if not header:
        fail(f"El archivo {sub.name} está vacío o no tiene cabecera.")
    if _count_data_rows(sub) < 1:
        fail(f"El archivo {sub.name} no contiene filas de predicciones.")

    # Comparar contra sample_submission.csv si existe
    samples = [p for p in find_files([".csv"]) if "sample_submission" in p.name.lower()]
    if samples:
        expected = _read_header(samples[0])
        if [h.lower() for h in header] != [h.lower() for h in expected]:
            fail(f"Las columnas de {sub.name} no coinciden con sample_submission.csv.\n"
                 f"    Esperado: {expected}\n"
                 f"    Encontrado: {header}")
        passed(f"{sub.name}: formato correcto (columnas idénticas a sample_submission.csv).")
    else:
        if len(header) < 2:
            fail(f"{sub.name} debería tener al menos 2 columnas (id + predicción).")
        print(f"{WARN} No se encontró sample_submission.csv para comparar; "
              f"validación de columnas omitida.")
        passed(f"{sub.name}: archivo de predicciones válido ({len(header)} columnas).")


def check_requirements():
    """Declaración de dependencias: requirements.txt, environment.yml o pyproject.toml."""
    # Archivos simples: basta con que existan y no estén vacíos.
    simple = [ROOT / "requirements.txt",
              ROOT / "environment.yml",
              ROOT / "environment.yaml"]
    found = [p for p in simple if p.exists() and p.stat().st_size > 0]
    if found:
        passed(f"Entorno reproducible declarado: {found[0].name}.")

    # pyproject.toml: solo válido si realmente declara dependencias.
    pyproject = ROOT / "pyproject.toml"
    if pyproject.exists():
        text = pyproject.read_text(encoding="utf-8", errors="ignore")
        if ("[project]" in text and "dependencies" in text) or "[tool.poetry" in text:
            passed("Entorno reproducible declarado: pyproject.toml.")
        fail("Existe pyproject.toml pero no declara dependencias. "
             "Agreguen la lista en [project].dependencies (o usen requirements.txt).")

    fail("Falta la declaración de dependencias (requirements.txt, environment.yml "
         "o pyproject.toml). Es necesaria para que el código sea reproducible.")


def check_reporte():
    """
    Reporte ejecutivo: aceptamos un PDF/PPTX/slides en el repo
    O un enlace al reporte (Google Drive/Slides) referenciado en el README.
    """
    docs = find_files([".pdf", ".pptx", ".key"])
    docs = [p for p in docs if "report" in p.name.lower()
            or "reporte" in p.name.lower()
            or "report" in {x.lower() for x in p.parts}
            or "reporte" in {x.lower() for x in p.parts}]
    if docs:
        passed(f"Reporte ejecutivo encontrado en el repo: {docs[0].name}.")

    readme = ROOT / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8", errors="ignore")
        link_pat = re.compile(
            r"(drive\.google\.com|docs\.google\.com|"
            r"https?://\S+\.pdf|https?://\S+(slides|presentation)\S*)",
            re.IGNORECASE)
        if link_pat.search(text):
            passed("Enlace al reporte ejecutivo referenciado en el README.md.")

    fail("No se encontró el reporte ejecutivo (PDF/slides en el repo) ni un enlace "
         "al reporte en el README.md. Suban el PDF a la carpeta reporte/ o peguen "
         "el enlace de Google Drive en el README.")


# --------------------------------------------------------------------------- #
# Orquestación
# --------------------------------------------------------------------------- #
CHECKS = {
    "readme": check_readme,
    "notebook": check_notebook,
    "submission": check_submission,
    "requirements": check_requirements,
    "reporte": check_reporte,
}


def run_all():
    """Corre todos los checks sin abortar, e imprime un resumen final."""
    results = {}
    for name, fn in CHECKS.items():
        print(f"\n=== {name.upper()} ===")
        # Cada check llama a sys.exit; lo capturamos para el resumen.
        try:
            fn()
        except SystemExit as e:
            results[name] = (e.code == 0)
    print("\n" + "=" * 42)
    print("  RESUMEN DE ENTREGABLES OBLIGATORIOS")
    print("=" * 42)
    for name in CHECKS:
        mark = OK if results.get(name) else NO
        print(f"  {mark}  {name}")
    total = sum(1 for v in results.values() if v)
    print("=" * 42)
    print(f"  {total}/{len(CHECKS)} checks aprobados")
    sys.exit(0 if total == len(CHECKS) else 1)


def main():
    if len(sys.argv) < 2:
        print("Uso: python tests/check_entregables.py "
              "[readme|notebook|submission|requirements|reporte|all]")
        sys.exit(2)
    target = sys.argv[1].lower()
    if target == "all":
        run_all()
    elif target in CHECKS:
        CHECKS[target]()
    else:
        print(f"Check desconocido: {target}")
        sys.exit(2)


if __name__ == "__main__":
    main()
