import json
from pathlib import Path

import torch
from monai.inferers import SlidingWindowInferer

from app.models.ct.whole_body_segmentation import (
    WholeBodySegmentationModel,
)


class CTSegmentationService:

    def __init__(self):
        self.model = WholeBodySegmentationModel()
        self.labels = {}
        self.inferer = SlidingWindowInferer(
            roi_size=(96, 96, 96),
            sw_batch_size=1,
            overlap=0.25,
            mode="gaussian",
            padding_mode="replicate",
        )

    def load(self):
        self.model.load()

        metadata_path = Path(
            "/models/bundles/wholeBody_ct_segmentation/"
            "configs/metadata.json"
        )

        metadata = json.loads(metadata_path.read_text())

        channel_def = (
            metadata["network_data_format"]
            ["outputs"]["pred"]["channel_def"]
        )

        self.labels = {
            int(index): name
            for index, name in channel_def.items()
        }

        if len(self.labels) != 105:
            raise RuntimeError(
                f"Expected 105 labels, got {len(self.labels)}"
            )

        expected = set(range(105))

        if set(self.labels) != expected:
            raise RuntimeError("Invalid anatomical label indices")

    @torch.inference_mode()
    def segment(self, volume: torch.Tensor):
        if self.model.model is None:
            raise RuntimeError("CT segmentation model is not loaded")

        if volume.ndim != 5 or volume.shape[0] != 1 or volume.shape[1] != 1:
            raise ValueError(
                "Expected shape (1, 1, depth, height, width)"
            )

        volume = volume.to(
            device=self.model.device,
            dtype=torch.float32,
        )

        logits = self.inferer(
            volume,
            self.model.model,
        )

        mask = torch.argmax(logits, dim=1).squeeze(0)

        return mask.cpu()

    def get_labels(self):
        return self.labels.copy()
