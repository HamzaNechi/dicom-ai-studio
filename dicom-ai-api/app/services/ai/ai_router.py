from app.services.ai.model_registry import model_registry


class AIRouter:

    def select_model(self, dicom_info: dict):
        return model_registry.select_model(dicom_info)


ai_router = AIRouter()
