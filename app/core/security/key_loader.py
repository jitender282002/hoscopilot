from pathlib import Path
from typing import Dict, Optional, TypeVar, Protocol, runtime_checkable

# Define a generic type variable for settings
T = TypeVar('T', bound='SettingsProtocol')


@runtime_checkable
class SettingsProtocol(Protocol):
    """Protocol defining the settings interface needed by the key loader."""
    JWT_PRIVATE_KEY_PATH: Optional[Path]
    JWT_PUBLIC_KEY_PATH: Optional[Path]
    JWT_PRIVATE_KEY: Optional[str]
    JWT_PUBLIC_KEY: Optional[str]
    ENV: str


class KeyLoader:
    """Handles loading and validation of JWT keys.

    This class is responsible for loading JWT keys from files or environment variables,
    with proper error handling and environment-aware behavior.
    """

    def __init__(self, settings: SettingsProtocol):
        self.settings = settings

    def load_keys(self) -> Dict[str, str]:
        """Load JWT keys based on the provided settings.

        Returns:
            Dictionary containing the loaded key values

        Raises:
            RuntimeError: If there's an error loading either key in production
        """
        result: Dict[str, str] = {}

        # Only load private key if it's not already set and path is provided
        if not self.settings.JWT_PRIVATE_KEY and self.settings.JWT_PRIVATE_KEY_PATH:
            try:
                result["JWT_PRIVATE_KEY"] = self._read_key_file(
                    self.settings.JWT_PRIVATE_KEY_PATH
                )
            except Exception as exc:
                if self.settings.ENV == 'production':
                    raise RuntimeError(
                        f"Failed to load JWT private key: {exc}"
                    ) from exc
                # In development, we can continue without keys for better DX

        # Only load public key if it's not already set and path is provided
        if not self.settings.JWT_PUBLIC_KEY and self.settings.JWT_PUBLIC_KEY_PATH:
            try:
                result["JWT_PUBLIC_KEY"] = self._read_key_file(
                    self.settings.JWT_PUBLIC_KEY_PATH
                )
            except Exception as exc:
                if self.settings.ENV == 'production':
                    raise RuntimeError(
                        f"Failed to load JWT public key: {exc}"
                    ) from exc
                # In development, we can continue without keys for better DX

        return result

    def _read_key_file(self, path: Path) -> str:
        """Read and validate a key file.

        Args:
            path: Path to the key file

        Returns:
            The key contents as a string

        Raises:
            FileNotFoundError: If the key file doesn't exist
            RuntimeError: If there's an error reading the file
        """
        if not path.is_file():
            raise FileNotFoundError(f"Key file not found: {path}")

        try:
            return path.read_text(encoding='utf-8').strip()
        except Exception as exc:
            raise RuntimeError(f"Failed to read key file {path}: {exc}") from exc
