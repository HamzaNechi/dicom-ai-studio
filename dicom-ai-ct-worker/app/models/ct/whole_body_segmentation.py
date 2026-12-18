from pathlib import Path

import torch
from monai.networks.nets import SegResNet


class WholeBodySegmentationModel:

    def __init__(
        self,
        model_path="/models/bundles/wholeBody_ct_segmentation/models/model_lowres.pt",
        device="cpu",
    ):
        self.model_path = Path(model_path)
        self.device = torch.device(device)
        self.model = None

    def load(self):
        if not self.model_path.is_file():
            raise FileNotFoundError(str(self.model_path))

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

        if volume.ndim != 5 or volume.shape[1] != 1:
            raise ValueError(
                "Expected shape (batch, 1, depth, height, width)"
            )

        volume = volume.to(
            device=self.device,
            dtype=torch.float32,
        )

        return self.model(volume)
