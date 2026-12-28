"""Sphinx configuration for the yoker-cli documentation.

Per DEC-19, yoker-cli maintains its own Read-the-Docs site next to its
code. Deliberately import-free: the site documents the CLI surface, not
the internals (API docs for the SDK live in yoker-core's site).
"""

project = "yoker-cli"
copyright = "2026, Christophe VG"
author = "Christophe VG"

extensions = [
  "myst_parser",
]

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]

# MyST configuration
myst_enable_extensions = ["colon_fence", "deflist"]
