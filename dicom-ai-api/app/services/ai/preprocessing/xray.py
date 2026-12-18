from io import BytesIO

import numpy as np
import pydicom
import torch
import torchxrayvision as xrv

from pydicom.pixels import apply_modality_lut


def preprocess_xray(dicom_bytes: bytes) -> torch.Tensor:
    ds = pydicom.dcmread(BytesIO(dicom_bytes))

    if "PixelData" not in ds:
        raise ValueError("Le fichier ne contient pas de données pixel.")

    if int(getattr(ds, "NumberOfFrames", 1)) != 1:
        raise ValueError("Les images multi-frames ne sont pas supportées.")

    image = ds.pixel_array
    image = apply_modality_lut(image, ds)
    image = np.asarray(image, dtype=np.float32)

    if image.ndim != 2:
        raise ValueError("Une image radiographique 2D est requise.")

    if not np.isfinite(image).all():
        raise ValueError("L'image contient des valeurs invalides.")

    if getattr(ds, "PhotometricInterpretation", "") == "MONOCHROME1":
        image = image.max() + image.min() - image

    low, high = np.percentile(image, [1, 99])

    if high <= low:
        raise ValueError("L'image ne contient pas assez de contraste.")

    image = np.clip(image, low, high)
    image = (image - low) / (high - low) * 255.0

    image = xrv.datasets.normalize(image, 255)
    image = image[np.newaxis, ...]

    image = xrv.datasets.XRayCenterCrop()(image)
    image = xrv.datasets.XRayResizer(224)(image)

    tensor = torch.from_numpy(
        np.asarray(image, dtype=np.float32)
    ).unsqueeze(0)

    return tensor
