from app.schemas.system_schema import MasterKeyResponse, SystemInfoResponse
from app.service.key_service_client import KeyServiceClient


class SystemService:
    """Read administrator-facing CP-ABE system metadata."""

    def __init__(self, key_service_client: KeyServiceClient | None = None) -> None:
        self._key_service = key_service_client

    def get_initialization_info(self) -> SystemInfoResponse:
        """Return public configuration and a masked master-key representation."""
        return SystemInfoResponse.model_validate(self.key_service.system_info())

    def reveal_master_key(self) -> MasterKeyResponse:
        """Return the master key after the administrator's explicit warning."""
        return MasterKeyResponse.model_validate(self.key_service.reveal_master_key())

    @property
    def key_service(self) -> KeyServiceClient:
        """Create the configured key-service client on first use."""
        if self._key_service is None:
            self._key_service = KeyServiceClient()
        return self._key_service
