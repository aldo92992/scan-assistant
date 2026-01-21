class NoContentException(Exception):
    pass


class LLMResponseException(Exception):
    pass


class ValidationException(Exception):
    def __init__(self, augmented_dev_prompt, reason, corrections):
        self.augmented_dev_prompt = augmented_dev_prompt
        self.reason = reason
        self.corrections = corrections
        super().__init__(f"Validation failed: {reason}")


# Scan Service Exceptions
class ScanServiceException(Exception):
    """Base exception for scan service errors."""

    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ScanAPIException(ScanServiceException):
    """Exception raised when scan API communication fails."""

    def __init__(
        self,
        message: str,
        url: str = None,
        status_code: int = None,
        details: dict = None,
    ):
        self.url = url
        self.status_code = status_code
        super().__init__(message, details)


class ScanConfigurationException(ScanServiceException):
    """Exception raised when scan service configuration is invalid."""

    pass


class ScanValidationException(ScanServiceException):
    """Exception raised when scan data validation fails."""

    pass
