"""yoker-core CLI scaffolding imported for the moved yoker-cli handlers.

chat/run/loop moved OUT of yoker-core in W3 (DEC-08.3), but the Clevis
config classes (:mod:`yoker.cli.commands`) and the shared helpers
(:mod:`yoker.cli.shared`, :func:`yoker.cli.sources.*`) STAY in yoker-core —
they serve the core built-ins (inspect/init/config/container) too. This
module is the single indirection point: it imports those names from
yoker-core's public SDK surface and re-exports them under the yoker_cli
namespace, so the moved handlers keep one import site.

The import happens lazily inside :func:`_core()` (triggered on first
attribute access). At module import time only stdlib + importlib run:
the plugin discovery scan imports ``yoker_cli`` (for
``__YOKER_MANIFEST__``) and any accidental Clevis/Config import here would
pull the full Config stack into every yoker process (even bare
``yoker version``) — the exact cost the manifest-as-data contract
avoids. The mypy override for ``yoker.*`` (pyproject) covers the
dynamic-import typing.
"""

from __future__ import annotations

import importlib
from typing import Any

# The yoker-core module names this facade mirrors.
_CORE_MODULES = (
  "yoker.cli.commands",
  "yoker.cli.shared",
  "yoker.cli.sources",
)

_cache: dict[str, Any] = {}


def _core() -> Any:
  """Import (once) the yoker-core CLI modules and cache their namespace."""
  if not _cache:
    for mod_name in _CORE_MODULES:
      mod = importlib.import_module(mod_name)
      _cache[mod_name] = mod
  return _cache


def __getattr__(name: str) -> Any:
  """Resolve a yoker-core CLI name (PEP 562 module __getattr__)."""
  for mod in _core().values():
    attr: Any | None = getattr(mod, name, None)
    if attr is not None:
      return attr
  raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
  """Extend dir() with everything resolvable from the yoker-core modules."""
  names = set(globals())
  for mod in _core().values():
    names.update(dir(mod))
  return sorted(names)
