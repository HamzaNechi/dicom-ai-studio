from io import BytesIO

import numpy as np
import torch
import torchxrayvision as xrv
import pydicom

from pydicom.pixels import apply_modality_lut


class DicomAIService:

    def __init__(self):
        self.model = None
        self.device = "cpu"
        self.cache_dir = "/models/torchxrayvision"

    def load_model(self):
        print("========== CHARGEMENT DENSENET-121 ==========")

        torch.set_num_threads(4)

        self.model = xrv.models.DenseNet(
            weights="densenet121-res224-all",
            cache_dir=self.cache_dir,
            apply_sigmoid=True,
        )

        self.model = self.model.to(self.device)
        self.model.eval()

        print("Modèle IA chargé.")
        print("Device:", self.device)
        print("Catégories:", len(self.model.pathologies))

    def analyze(self, dicom_bytes: bytes):

        if self.model is None:
            raise RuntimeError("Le modèle IA n'est pas chargé.")

        # Lecture DICOM
        ds = pydicom.dcmread(BytesIO(dicom_bytes))

        if "PixelData" not in ds:
            raise ValueError("Le fichier DICOM ne contient pas de pixels.")

        if int(getattr(ds, "NumberOfFrames", 1)) != 1:
            raise ValueError("Les séries multi-images ne sont pas supportées.")

        # Extraction des pixels et conversion des valeurs physiques
        image = ds.pixel_array
        image = apply_modality_lut(image, ds)
        image = np.asarray(image, dtype=np.float32)

        if image.ndim != 2:
            raise ValueError(
                "Cette première version accepte uniquement "
                "les images DICOM en niveaux de gris 2D."
            )

        if not np.isfinite(image).all():
            raise ValueError("L'image DICOM contient des valeurs invalides.")

        # Inversion des images MONOCHROME1
        if getattr(ds, "PhotometricInterpretation", "") == "MONOCHROME1":
            image = image.max() + image.min() - image

        # Normalisation robuste vers 0-255
        low, high = np.percentile(image, [1, 99])

        if high <= low:
            raise ValueError("L'image DICOM ne contient pas assez de contraste.")

        image = np.clip(image, low, high)
        image = (image - low) / (high - low) * 255.0

        # Prétraitement attendu par TorchXRayVision
        image = xrv.datasets.normalize(image, 255)

        # Ajouter la dimension du canal : (1, H, W)
        image = image[np.newaxis, ...]

        # Recadrage et redimensionnement
        transform = xrv.datasets.XRayCenterCrop()
        image = transform(image)

        resize = xrv.datasets.XRayResizer(224)
        image = resize(image)

        # Ajouter uniquement la dimension du batch : (1, 1, 224, 224)
        tensor = torch.from_numpy(
            np.asarray(image, dtype=np.float32)
        ).unsqueeze(0)

        # Inférence CPU
        with torch.inference_mode():
            output = self.model(tensor.to(self.device))

        scores = output[0].cpu().numpy()

        results = [
            {
                "finding": name,
                "score": round(float(score), 5),
            }
            for name, score in zip(self.model.pathologies, scores)
        ]

        results.sort(key=lambda item: item["score"], reverse=True)

        return {
            "model": "DenseNet-121",
            "device": self.device,
            "image_size": list(image.shape[-2:]),
            "findings": results,
            "disclaimer": (
                "Résultats expérimentaux d'un modèle IA. "
                "Ne constituent pas un diagnostic médical."
            ),
        }


ai_service = DicomAIService()
