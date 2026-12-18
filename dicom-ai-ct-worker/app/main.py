from fastapi import FastAPI

app = FastAPI(
    title="DICOM AI Studio - CT Worker",
    description="Isolated inference service for CT AI models",
    version="0.1.0",
)


@app.get("/health")
def health():
    import torch
    import monai

    return {
        "status": "ok",
        "service": "dicom-ai-ct-worker",
        "torch_version": torch.__version__,
        "monai_version": monai.__version__,
        "device": "cuda" if torch.cuda.is_available() else "cpu",
    }
