from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from app.services.dicom_service import dicom_service
from app.services.ai.ai_router import ai_router
from app.services.ai.model_registry import model_registry


MAX_FILE_SIZE = 50 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("========== DICOM AI STUDIO ==========")
    await run_in_threadpool(model_registry.load_all)
    print("========== API READY ==========")
    yield


app = FastAPI(
    title="DICOM AI Studio API",
    description="Local DICOM inspection and progressive AI analysis",
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3003"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def read_dicom_file(file: UploadFile) -> bytes:
    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="Fichier vide.")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Fichier trop volumineux (50 Mo maximum).",
        )

    return content


@app.get("/")
def root():
    return {
        "service": "DICOM AI Studio API",
        "version": "0.4.0",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "dicom-ai-studio-api",
        "version": "0.4.0",
        "models": {
            model_id: model.model is not None
            for model_id, model in model_registry.models.items()
        },
    }


@app.post("/inspect")
async def inspect_dicom(file: UploadFile = File(...)):
    content = await read_dicom_file(file)

    try:
        info = await run_in_threadpool(
            dicom_service.inspect,
            content,
        )

        model_info, _ = ai_router.select_model(info)

        return {
            "dicom": info,
            "ai": model_info,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/analyze")
async def analyze_dicom(file: UploadFile = File(...)):
    content = await read_dicom_file(file)

    try:
        info = await run_in_threadpool(
            dicom_service.inspect,
            content,
        )

        model_info, selected_model = ai_router.select_model(info)

        if selected_model is None:
            return {
                "analysis_available": False,
                "dicom": info,
                "ai": model_info,
                "message": model_info["reason"],
            }

        if selected_model.model is None:
            raise HTTPException(
                status_code=503,
                detail=f"Le modèle {model_info['model']} n'est pas chargé.",
            )

        result = await run_in_threadpool(
            selected_model.analyze,
            content,
        )

        result["analysis_available"] = True
        result["dicom"] = info
        result["ai"] = model_info

        return result

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    except HTTPException:
        raise

    except Exception as exc:
        print("Erreur analyse DICOM:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Erreur interne pendant l'analyse DICOM.",
        )
