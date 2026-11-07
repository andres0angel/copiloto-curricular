"""Compila el informe final (docs/informe/*.md) a PDF con pandoc y XeLaTeX.

Orden: portada, resumen y abstract, índices, glosario, capítulos 1–10, referencias y anexos.
Antes de compilar:
  - convierte "*Tabla X.Y. Título*" + tabla en una tabla con leyenda (entra en el índice de tablas);
  - convierte imagen + "*Figura X.Y. Título*" en una figura con leyenda (entra en el índice de figuras);
  - avisa de los marcadores ⟨…⟩ que quedan pendientes.

Requiere pandoc ≥ 3 y una distribución de LaTeX con XeLaTeX. Salida: docs/informe/informe_final.pdf
(con --tex deja también el .tex para revisarlo).

Uso:
    python scripts/construir_informe.py [--tex]
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "docs/informe"
CAPITULOS = ["01_introduccion", "02_marco_conceptual", "03_estado_del_arte", "04_metodologia", "05_diseno",
             "06_implementacion", "07_resultados", "08_discusion", "09_limitaciones", "10_conclusiones"]

ENCABEZADO = r"""
\usepackage{fontspec}
\newfontfamily\simbolos{DejaVu Sans}
\usepackage{newunicodechar}
\newunicodechar{✓}{{\simbolos ✓}}
\newunicodechar{✗}{{\simbolos ✗}}
\newunicodechar{⟨}{{\simbolos ⟨}}
\newunicodechar{⟩}{{\simbolos ⟩}}
\newunicodechar{∖}{{\simbolos ∖}}
\newunicodechar{⊆}{{\simbolos ⊆}}
\newunicodechar{ℤ}{{\simbolos ℤ}}
\newunicodechar{⇒}{{\simbolos ⇒}}
\newunicodechar{→}{{\simbolos →}}
\newunicodechar{≥}{{\simbolos ≥}}
\newunicodechar{≤}{{\simbolos ≤}}
\newunicodechar{×}{{\simbolos ×}}
\newunicodechar{†}{{\simbolos †}}
\newunicodechar{·}{{\simbolos ·}}
\newunicodechar{∀}{{\simbolos ∀}}
\newunicodechar{∈}{{\simbolos ∈}}
\newunicodechar{∩}{{\simbolos ∩}}
\newunicodechar{⌈}{{\simbolos ⌈}}
\newunicodechar{⌉}{{\simbolos ⌉}}
\newunicodechar{⁺}{\textsuperscript{+}}
\usepackage{float}
\floatplacement{figure}{!htbp}
\usepackage{etoolbox}
\AtBeginEnvironment{longtable}{\footnotesize}
\usepackage{caption}
\captionsetup{labelformat=empty,font=small,skip=6pt}
\captionsetup[table]{position=top}
\usepackage{fvextra}
\DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,breakanywhere,commandchars=\\\{\},fontsize=\footnotesize}
\let\verbatim\relax\let\endverbatim\relax
\DefineVerbatimEnvironment{verbatim}{Verbatim}{breaklines,breakanywhere,fontsize=\footnotesize}
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\nouppercase{\leftmark}}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\thepage}\renewcommand{\headrulewidth}{0pt}}
\renewcommand{\chaptermark}[1]{\markboth{#1}{}}
\usepackage{titlesec}
\titleformat{\chapter}[block]{\normalfont\LARGE\bfseries}{}{0pt}{}
\titlespacing*{\chapter}{0pt}{0pt}{18pt}
\AtBeginDocument{%
  \renewcommand{\contentsname}{Contenido}%
  \renewcommand{\listfigurename}{Índice de figuras}%
  \renewcommand{\listtablename}{Índice de tablas}%
  \renewcommand{\tablename}{Tabla}}
\setlength{\emergencystretch}{3em}
"""


def portada(m: dict) -> str:
    return rf"""
\begin{{titlepage}}
\centering
{{\large {m['universidad']}\\ {m['sede']} · {m['facultad']}\par}}
\vspace{{3cm}}
{{\LARGE\bfseries {m['titulo']}\par}}
\vspace{{0.6cm}}
{{\large {m['subtitulo']}\par}}
\vspace{{2.5cm}}
{{\large {m['autor']}\par}}
\vspace{{1.5cm}}
{{Trabajo presentado como {m['modalidad']} para optar al título de\\ Ingeniero de Sistemas e Informática\par}}
\vspace{{1cm}}
{{Director: {m['director']}\par}}
\vfill
{{{m['programa']}\\ {m['facultad']}\\ {m['universidad']}\\ {m['ciudad']}\\ {m['anio']}\par}}
\end{{titlepage}}
\pagenumbering{{roman}}
"""


_TABLA = re.compile(r"^\*(Tabla [A-Z0-9]+(?:\.[0-9]+)?\. [^*\n]+)\*\n\n((?:\|.*\n)+)", re.M)
_FIGURA = re.compile(r"^!\[[^\]]*\]\(([^)]+)\)(\{[^}\n]*\})?\n\n\*(Figura [0-9]+\.[0-9]+\. [^*\n]+)\*$", re.M)


_LISTA = re.compile(r"^\s*(?:[-*+] |\d+\. )")


def separar_listas(texto: str) -> str:
    """Pandoc exige una línea en blanco antes de una lista; en GitHub no hace falta. La agrega (fuera de bloques de código)."""
    salida, en_codigo = [], False
    for linea in texto.split("\n"):
        if linea.lstrip().startswith("```"):
            en_codigo = not en_codigo
        elif not en_codigo and _LISTA.match(linea) and salida and salida[-1].strip() \
                and not _LISTA.match(salida[-1]) and not salida[-1].startswith(("|", "  ", "\t")):
            salida.append("")
        salida.append(linea)
    return "\n".join(salida)


def preparar(texto: str) -> str:
    texto = separar_listas(texto)
    texto = _TABLA.sub(lambda m: f"{m.group(2)}\n: {m.group(1)}\n", texto + "\n")
    texto = _FIGURA.sub(lambda m: f"![{m.group(3)}]({m.group(1)}){m.group(2) or ''}", texto)
    return texto


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    meta = yaml.safe_load((DIR / "metadatos.yaml").read_text(encoding="utf-8"))
    partes = ["```{=latex}\n" + portada(meta) + "\n```\n"]
    partes.append(preparar((DIR / "00_preliminares.md").read_text(encoding="utf-8")).replace(
        "# Glosario {.unnumbered}",
        "```{=latex}\n\\tableofcontents\n\\listoffigures\n\\listoftables\n```\n\n# Glosario {.unnumbered}"))
    faltan = []
    for i, c in enumerate(CAPITULOS):
        ruta = DIR / f"{c}.md"
        if not ruta.exists():
            faltan.append(ruta.name)
            continue
        texto = preparar(ruta.read_text(encoding="utf-8"))
        if i == 0:
            texto = "```{=latex}\n\\clearpage\\pagenumbering{arabic}\n```\n\n" + texto
        partes.append(texto)
    for extra in ("referencias.md", "anexos.md"):
        if (DIR / extra).exists():
            partes.append(preparar((DIR / extra).read_text(encoding="utf-8")))
    documento = "\n\n".join(partes)
    pendientes = sorted(set(re.findall(r"⟨([^⟩]{0,80})⟩", documento)))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "informe.md").write_text(documento, encoding="utf-8")
        (tmp / "encabezado.tex").write_text(ENCABEZADO, encoding="utf-8")
        # Algunas instalaciones de TeX Live no traen lmodern.sty; el informe no lo usa (fuentes por fontspec)
        (tmp / "lmodern.sty").write_text("\\ProvidesPackage{lmodern}\n", encoding="utf-8")
        args = ["pandoc", str(tmp / "informe.md"), "--from", "markdown+tex_math_dollars+pipe_tables+implicit_figures",
                "--pdf-engine=xelatex", "--top-level-division=chapter", "-H", str(tmp / "encabezado.tex"),
                "--resource-path", str(DIR), "-V", "documentclass=report", "-V", "papersize=letter",
                "-V", "geometry:margin=2.5cm", "-V", "fontsize=11pt", "-V", "lang=es", "-V", "mainfont=Liberation Serif",
                "-V", "sansfont=Liberation Sans", "-V", "monofont=DejaVu Sans Mono", "-V", "mathfont=DejaVu Math TeX Gyre",
                "-V", "linkcolor=black", "-V", "urlcolor=blue", "-V", "colorlinks=true", "--metadata", f"title-meta={meta['titulo']}",
                "--metadata", f"author-meta={meta['autor']}"]
        env = {**__import__("os").environ, "TEXINPUTS": f"{tmp}:"}
        if "--tex" in argv:
            subprocess.run(args + ["-s", "-o", str(DIR / "informe_final.tex")], check=True, env=env)
        r = subprocess.run(args + ["-o", str(tmp / "informe_final.pdf")], capture_output=True, text=True, env=env)
        if r.returncode != 0:
            print(r.stderr[-3000:], file=sys.stderr)
            return r.returncode
        shutil.copy(tmp / "informe_final.pdf", DIR / "informe_final.pdf")
        faltantes = sorted(set(re.findall(r"Missing character: There is no (\S+)", r.stderr)))
        if faltantes:
            print("Caracteres sin glifo en la fuente (agregarlos a ENCABEZADO con newunicodechar):", " ".join(faltantes))
    print(DIR / "informe_final.pdf")
    if faltan:
        print("Capítulos que aún no existen:", ", ".join(faltan))
    if pendientes:
        print(f"Marcadores pendientes ({len(pendientes)}):")
        for p in pendientes:
            print("  ⟨" + p + "⟩")
    return 0


if __name__ == "__main__":
    sys.exit(main())
