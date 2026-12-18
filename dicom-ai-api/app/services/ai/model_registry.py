from app.services.models.base import BaseAIModel
from app.services.models.xray_densenet import XRayDenseNet


class ModelRegistry:

    def __init__(self):
        self.models: dict[str, BaseAIModel] = {}

    def register(self, model_id: str, model: BaseAIModel):
        self.models[model_id] = model

    def load_all(self):
        for model_id, model in self.models.items():
            print(f"Chargement du modèle : {model_id}")
            model.load()

    def select_model(self, dicom_info: dict):
        for model_id, model in self.models.items():
            if model.supports(dicom_info):
                return {
                    "available": True,
                    "model": model_id,
                    "model_name": model.__class__.__name__,
                }, model

        return {
            "available": False,
            "model": None,
            "reason": self._unsupported_reason(dicom_info),
        }, None

    def _unsupported_reason(self, dicom_info: dict) -> str:
        modality = dicom_info.get("modality", "UNKNOWN")

        messages = {
            "CR": "Aucun modèle compatible avec cette radiographie.",
            "DX": "Aucun modèle compatible avec cette radiographie.",
            "CT": "Modèle CT à intégrer.",
            "MR": "Modèle IRM à intégrer.",
            "US": "Modèle échographie à intégrer.",
            "PT": "Modèle PET à intégrer.",
            "NM": "Modèle médecine nucléaire à intégrer.",
            "MG": "Modèle mammographie à intégrer.",
        }

        if not dicom_info.get("is_image_candidate", False):
            return "Ce fichier n'est pas une image DICOM compatible."

        return messages.get(
            modality,
            f"Aucun modèle IA disponible pour la modalité {modality}.",
        )


model_registry = ModelRegistry()

model_registry.register(
    "densenet121-res224-all",
    XRayDenseNet(device="cpu"),
)
