from abc import ABC, abstractmethod


class BaseAIModel(ABC):

    def __init__(self, device="cpu"):
        self.device = device
        self.model = None

    @abstractmethod
    def load(self):
        pass

    @abstractmethod
    def analyze(self, dicom_bytes: bytes) -> dict:
        pass

    @abstractmethod
    def supports(self, dicom_info: dict) -> bool:
        pass
