"""yoker-cli — the interactive chat CLI for yoker.

The W3 extraction of yoker-core's app layer (DEC-08.3): the ``chat``
REPL plus the ``run``/``loop`` non-interactive commands, in a flat
import namespace.

Surfaces (DEC-22):

  - ``yoker-cli [...]`` — the standalone console script
    (:mod:`yoker_cli.__main__`; ``chat`` is the default command).
  - ``yoker cli [...]`` — the umbrella (:mod:`yoker_dispatch.__main__`)
    pops the ``cli`` namespace token and calls this package's
    ``main()`` (entry point ``yoker.commands`` → ``yoker_cli.__main__``).

This module is pure data (import-light, side-effect free): no Agent,
backend, UI, or dispatch logic here — the app lives in
:mod:`yoker_cli.__main__` and the handler modules.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
