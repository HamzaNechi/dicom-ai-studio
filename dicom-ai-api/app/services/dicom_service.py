from io import BytesIO

import pydicom


class DicomService:

    @staticmethod
    def inspect(dicom_bytes: bytes) -> dict:
        """Lit les métadonnées et vérifie la présence des pixels DICOM."""

        try:
            ds = pydicom.dcmread(
                BytesIO(dicom_bytes),
                stop_before_pixels=False,
                force=False,
            )
        except Exception as exc:
            raise ValueError(
                "Fichier invalide ou format DICOM non reconnu."
            ) from exc

        modality = str(getattr(ds, "Modality", "UNKNOWN")).upper()
        number_of_frames = int(getattr(ds, "NumberOfFrames", 1))

        pixel_data_available = any(
            tag in ds
            for tag in ("PixelData", "FloatPixelData", "DoubleFloatPixelData")
        )

        image_modalities = {
            "CR", "DX", "CT", "MR", "US", "PT",
            "NM", "MG", "XA", "RF", "OT", "SC",
        }

        return {
            "valid_dicom": True,
            "modality": modality,
            "sop_class_uid": str(getattr(ds, "SOPClassUID", "")),
            "study_instance_uid": str(getattr(ds, "StudyInstanceUID", "")),
            "series_instance_uid": str(getattr(ds, "SeriesInstanceUID", "")),
            "sop_instance_uid": str(getattr(ds, "SOPInstanceUID", "")),
            "body_part": str(getattr(ds, "BodyPartExamined", "")),
            "view_position": str(getattr(ds, "ViewPosition", "")),
            "rows": int(getattr(ds, "Rows", 0)),
            "columns": int(getattr(ds, "Columns", 0)),
            "number_of_frames": number_of_frames,
            "photometric_interpretation": str(
                getattr(ds, "PhotometricInterpretation", "")
            ),
            "pixel_data_available": pixel_data_available,
            "is_image_candidate": (
                modality in image_modalities and pixel_data_available
            ),
            
        }


dicom_service = DicomService()
