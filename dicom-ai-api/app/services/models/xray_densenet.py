import torch
import torchxrayvision as xrv

from app.services.models.base import BaseAIModel
from app.services.ai.preprocessing.xray import preprocess_xray


class XRayDenseNet(BaseAIModel):

    def __init__(self, device="cpu"):
        super().__init__(device)
        self.cache_dir = "/models/torchxrayvision"

    def load(self):
        torch.set_num_threads(4)

        self.model = xrv.models.DenseNet(
            weights="densenet121-res224-all",
            cache_dir=self.cache_dir,
            apply_sigmoid=True,
        )

        self.model = self.model.to(self.device)
        self.model.eval()

        print("DenseNet-121 chargé sur", self.device)

    def supports(self, dicom_info: dict) -> bool:
        return (
            dicom_info.get("modality") in {"CR", "DX"}
            and dicom_info.get("body_part", "").upper()
            in {"CHEST", "THORAX"}
            and dicom_info.get("number_of_frames", 1) == 1
            and dicom_info.get("photometric_interpretation")
            in {"MONOCHROME1", "MONOCHROME2"}
            and dicom_info.get("is_image_candidate", False)
        )

    def analyze(self, dicom_bytes: bytes) -> dict:
        if self.model is None:
            raise RuntimeError("DenseNet-121 n'est pas chargé.")

        tensor = preprocess_xray(dicom_bytes)

        with torch.inference_mode():
            output = self.model(tensor.to(self.device))

        scores = output[0].cpu().numpy()

        findings = [
            {
                "finding": name,
                "score": round(float(score), 5),
            }
            for name, score in zip(self.model.pathologies, scores)
        ]

        findings.sort(key=lambda item: item["score"], reverse=True)

        return {
            "model": "DenseNet-121",
            "device": self.device,
            "image_size": list(tensor.shape[-2:]),
            "findings": findings,
            "disclaimer": (
                "Résultats expérimentaux d'un modèle IA. "
                "Ne constituent pas un diagnostic médical."
            ),
        }
