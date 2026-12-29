"""
Configuration management for jcsdks.
Handles SDK root path configuration and environment variables.
"""

import os
import re
from pathlib import Path

# Environment variable name for SDK root (explicit multi-kit root)
SDK_ROOT_ENV = "JAVACARD_SDK_ROOT"

# Oracle JavaCard SDK installer environment variables
JC_HOME_ENV = "JC_HOME"
JC_HOME_PROP = "jc.home"
JC_HOME_TOOLS_ENV = "JC_HOME_TOOLS"


def _looks_like_kit(path: Path) -> bool:
    """Return True if the directory looks like a single JavaCard SDK kit."""
    return (path / "bin").is_dir() and (path / "lib").is_dir()


def _resolve_sdk_root():
    """
    Resolve the SDK root directory and an optional explicit kit directory.

    Priority:
      1. JAVACARD_SDK_ROOT — explicit multi-kit root directory
      2. JC_HOME / jc.home — Oracle SDK installer variable pointing to a kit
      3. JC_HOME_TOOLS — JavaCard 3.2+ tools package (single kit-like dir)

    Returns:
        tuple: (root_path: str, explicit_kit: Path | None)
    """
    explicit = os.environ.get(SDK_ROOT_ENV, "").strip()
    if explicit:
        p = Path(explicit)
        if p.is_dir():
            return str(p), None

    for env_name in (JC_HOME_ENV, JC_HOME_PROP):
        val = os.environ.get(env_name, "").strip()
        if val:
            p = Path(val)
            if p.is_dir():
                if _looks_like_kit(p):
                    # JC_HOME points to a single kit: use its parent as root
                    return str(p.parent), p
                return str(p), None

    val = os.environ.get(JC_HOME_TOOLS_ENV, "").strip()
    if val:
        p = Path(val)
        if p.is_dir():
            if _looks_like_kit(p):
                # 3.2+ tools package name does not match jc*_kit: treat as kit
                return str(p.parent), p
            return str(p), None

    return "", None


def get_sdk_root() -> str:
    """
    Get the SDK root path from environment variables.

    Resolution priority:
      JAVACARD_SDK_ROOT > JC_HOME / jc.home > JC_HOME_TOOLS

    Returns:
        str: SDK root path if resolved, empty string otherwise
    """
    root, _ = _resolve_sdk_root()
    return root


def set_sdk_root(path: str) -> bool:
    """
    Set the SDK root path in environment variable.
    
    Args:
        path: Path to SDK root directory
        
    Returns:
        bool: True if path is valid and set successfully
    """
    try:
        sdk_path = Path(path)
        if not sdk_path.exists() or not sdk_path.is_dir():
            return False
        
        os.environ[SDK_ROOT_ENV] = str(sdk_path)
        return True
    except Exception:
        return False

def get_sdk_paths() -> list:
    """
    Get paths to all detected SDKs.
    
    Returns:
        list: List of Path objects to SDK directories
    """
    root, explicit_kit = _resolve_sdk_root()
    if not root:
        return []

    sdk_root_path = Path(root)
    sdk_paths = []
    seen = set()

    try:
        # Look for directories matching jcXXX_kit pattern (starts with jc followed by a digit)
        for item in sdk_root_path.iterdir():
            if item.is_dir() and re.match(r'^jc\d.*_kit$', item.name, re.IGNORECASE):
                sdk_paths.append(item)
                seen.add(item.resolve())
        # Include the kit pointed to by JC_HOME / JC_HOME_TOOLS even if its
        # directory name does not match the jc*_kit pattern.
        if explicit_kit is not None and explicit_kit.resolve() not in seen:
            sdk_paths.append(explicit_kit)
        return sdk_paths
    except Exception:
        return []

def get_sdk_names() -> list:
    """
    Get names of all detected SDKs.
    
    Returns:
        list: List of SDK directory names
    """
    return [sdk.name for sdk in get_sdk_paths()]
