"""API key loading and validation utilities for SolaceSentry SDK.

The SDK authenticates via bearer tokens of the form ``sk_{env}_{random}``,
where *env* is a short environment identifier (e.g. ``prod``, ``stg``,
``dev``, ``test``) and *random* is an opaque alphanumeric string.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

# Pattern: sk_{environment}_{random_alphanumeric_20+}
# Examples: sk_prod_aBcDeFgH1234567890xy, sk_dev_0000aaaa1111bbbb2222
_API_KEY_PATTERN = re.compile(r"^sk_[a-zA-Z][a-zA-Z0-9]{1,10}_[a-zA-Z0-9]{20,}$")

# Default config file locations (checked in order)
_CONFIG_CANDIDATES: list[Path] = [
    Path.home() / ".solacesentry" / "credentials",
    Path.home() / ".config" / "solacesentry" / "credentials",
]

_ENV_VAR = "SOLACE_SENTRY_API_KEY"


def load_api_key(
    *,
    env_var: str = _ENV_VAR,
    config_paths: list[Path] | None = None,
) -> str:
    """Resolve a SolaceSentry API key from the environment or config files.

    Resolution order:

    1. The environment variable named *env_var* (default
       ``SOLACE_SENTRY_API_KEY``).
    2. The first readable credentials file found in *config_paths*.

    Parameters
    ----------
    env_var:
        Name of the environment variable to check.
    config_paths:
        Ordered list of file paths to probe.  Defaults to
        ``~/.solacesentry/credentials`` and
        ``~/.config/solacesentry/credentials``.

    Returns
    -------
    str
        The API key string.

    Raises
    ------
    RuntimeError
        If no API key can be found from any source.
    """
    # 1. Environment variable
    key = os.environ.get(env_var, "").strip()
    if key:
        return key

    # 2. Config files
    paths = config_paths if config_paths is not None else _CONFIG_CANDIDATES
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8").strip()
            if text:
                # The file may contain a single line with the raw key, or
                # an INI-style ``api_key = sk_...`` entry.
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith("#") or not line:
                        continue
                    # Support ``api_key = <value>`` or bare ``<value>``
                    if "=" in line:
                        _, _, value = line.partition("=")
                        value = value.strip().strip("\"'")
                    else:
                        value = line
                    if value:
                        return value
        except (OSError, PermissionError):
            continue

    raise RuntimeError(
        f"SolaceSentry API key not found. Set the {env_var} environment "
        f"variable or create a credentials file at one of: "
        f"{', '.join(str(p) for p in paths)}"
    )


def validate_api_key_format(key: str) -> bool:
    """Check whether *key* matches the expected ``sk_{{env}}_{{random}}`` pattern.

    Parameters
    ----------
    key:
        The API key string to validate.

    Returns
    -------
    bool
        ``True`` if the key matches the canonical format.

    Raises
    ------
    ValueError
        If the key does not match the expected pattern.
    """
    if not _API_KEY_PATTERN.match(key):
        raise ValueError(
            f"Invalid SolaceSentry API key format. Expected "
            f"'sk_{{env}}_{{random}}' (e.g. 'sk_prod_aBcDeFgH1234567890xy'), "
            f"got {key!r:.40}"
        )
    return True
