
from pathlib import Path

import torch
from monai.networks.nets import SegResNet


class WholeBodySegmentationModel:
    """
    MONAI Whole Body CT Segmentation model.

    Experimental use only. Not intended for clinical diagnosis.
    """

    def __init__(
        self,
        model_path: str = (
            "/models/bundles/wholeBody_ct_segmentation/"
            "models/model_lowres.pt"
        ),
        device: str = "cpu",
    ):
        self.model_path = Path(model_path)
        self.device = torch.device(device)
        self.model = None

    def load(self) -> None:
        if not self.model_path.is_file():
            raise FileNotFoundError(
                f"Checkpoint not found: {self.model_path}"
            )

        network = SegResNet(
            spatial_dims=3,
            in_channels=1,
            out_channels=105,
            init_filters=32,
            blocks_down=(1, 2, 2, 4),
            blocks_up=(1, 1, 1),
            dropout_prob=0.2,
        )

        state_dict = torch.load(
            self.model_path,
            map_location="cpu",
            weights_only=True,
        )

        network.load_state_dict(state_dict, strict=True)

        self.model = network.to(self.device)
        self.model.eval()

    @torch.inference_mode()
    def predict(self, volume: torch.Tensor) -> torch.Tensor:
        if self.model is None:
            raise RuntimeError("Model is not loaded")

        if volume.ndim != 5:
            raise ValueError(
                "Expected input shape: (batch, channels, depth, height, width)"
            )

        if volume.shape[1] != 1:
            raise ValueError("Expected exactly one input channel")

        volume = volume.to(
            device=self.device,
            dtype=torch.float32,
        )

        return self.model(volume)
