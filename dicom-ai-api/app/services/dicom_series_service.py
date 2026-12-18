from pathlib import Path

import numpy as np
import pydicom


class DicomSeriesService:

    def load_ct_series(self, file_paths: list[str]) -> tuple[np.ndarray, dict]:
        """
        Charge une série CT et reconstruit un volume 3D en unités HU.

        Retourne :
            volume: ndarray float32 (Z, Y, X)
            metadata: géométrie et informations DICOM
        """

        if not file_paths:
            raise ValueError("Aucun fichier DICOM fourni.")

        slices = []
        reference = None

        for file_path in file_paths:
            path = Path(file_path)

            if not path.is_file():
                raise ValueError(f"Fichier introuvable : {path}")

            try:
                ds = pydicom.dcmread(str(path))
            except Exception as exc:
                raise ValueError(
                    f"Impossible de lire le fichier {path.name}: {exc}"
                ) from exc

            if str(ds.get("Modality", "")).upper() != "CT":
                raise ValueError(f"{path.name} n'est pas une image CT.")

            if not hasattr(ds, "PixelData"):
                raise ValueError(f"PixelData absent : {path.name}")

            if int(ds.get("NumberOfFrames", 1)) != 1:
                raise ValueError(
                    f"Les CT multi-frames ne sont pas encore pris en charge : {path.name}"
                )

            if "ImageOrientationPatient" not in ds:
                raise ValueError(f"Orientation absente : {path.name}")

            if "ImagePositionPatient" not in ds:
                raise ValueError(f"Position absente : {path.name}")

            if "PixelSpacing" not in ds:
                raise ValueError(f"PixelSpacing absent : {path.name}")

            orientation = np.asarray(
                ds.ImageOrientationPatient, dtype=np.float64
            )
            position = np.asarray(
                ds.ImagePositionPatient, dtype=np.float64
            )
            pixel_spacing = np.asarray(
                ds.PixelSpacing, dtype=np.float64
            )

            if orientation.shape != (6,) or position.shape != (3,):
                raise ValueError(f"Géométrie DICOM invalide : {path.name}")

            if not np.isfinite(orientation).all():
                raise ValueError(f"Orientation invalide : {path.name}")

            if not np.isfinite(position).all():
                raise ValueError(f"Position invalide : {path.name}")

            if not np.isfinite(pixel_spacing).all() or np.any(pixel_spacing <= 0):
                raise ValueError(f"PixelSpacing invalide : {path.name}")

            row_direction = orientation[:3]
            column_direction = orientation[3:]

            normal = np.cross(row_direction, column_direction)
            normal_length = np.linalg.norm(normal)

            if not np.isclose(normal_length, 1.0, atol=1e-4):
                raise ValueError(f"Orientation non orthonormale : {path.name}")

            projection = float(np.dot(position, normal))

            if reference is None:
                reference = {
                    "series_uid": str(ds.get("SeriesInstanceUID", "")),
                    "study_uid": str(ds.get("StudyInstanceUID", "")),
                    "rows": int(ds.Rows),
                    "columns": int(ds.Columns),
                    "orientation": orientation,
                    "pixel_spacing": pixel_spacing,
                    "normal": normal,
                    "modality": "CT",
                }

            else:
                if str(ds.get("SeriesInstanceUID", "")) != reference["series_uid"]:
                    raise ValueError("Les fichiers appartiennent à plusieurs séries.")

                if str(ds.get("StudyInstanceUID", "")) != reference["study_uid"]:
                    raise ValueError("Les fichiers appartiennent à plusieurs études.")

                if int(ds.Rows) != reference["rows"] or int(ds.Columns) != reference["columns"]:
                    raise ValueError("Dimensions différentes entre les coupes.")

                if not np.allclose(
                    orientation, reference["orientation"], atol=1e-4
                ):
                    raise ValueError("Orientations différentes entre les coupes.")

                if not np.allclose(
                    pixel_spacing, reference["pixel_spacing"], atol=1e-4
                ):
                    raise ValueError("PixelSpacing différent entre les coupes.")

            pixels = ds.pixel_array.astype(np.float32)

            if pixels.ndim != 2:
                raise ValueError(f"Image CT non 2D : {path.name}")

            if pixels.shape != (reference["rows"], reference["columns"]):
                raise ValueError(f"Dimensions de pixels incorrectes : {path.name}")

            slope = float(ds.get("RescaleSlope", 1))
            intercept = float(ds.get("RescaleIntercept", 0))

            if not np.isfinite(slope) or not np.isfinite(intercept):
                raise ValueError(f"RescaleSlope/Intercept invalide : {path.name}")

            hu = pixels * slope + intercept

            if not np.isfinite(hu).all():
                raise ValueError(f"Valeurs de pixels non finies : {path.name}")

            slices.append({
                "projection": projection,
                "position": position,
                "pixels": hu,
                "instance_number": int(ds.get("InstanceNumber", 0)),
            })

        slices.sort(key=lambda item: item["projection"])

        projections = np.array(
            [item["projection"] for item in slices],
            dtype=np.float64,
        )

        differences = np.diff(projections)

        if np.any(differences <= 1e-5):
            raise ValueError("Positions de coupes dupliquées ou invalides.")

        if len(slices) > 1:
            slice_spacing = float(np.median(differences))
            spacing_regular = bool(
                np.allclose(differences, slice_spacing, rtol=0.01, atol=0.01)
            )
        else:
            slice_spacing = float("nan")
            spacing_regular = False

        volume = np.stack(
            [item["pixels"] for item in slices],
            axis=0,
        ).astype(np.float32)

        metadata = {
            "modality": "CT",
            "series_instance_uid": reference["series_uid"],
            "study_instance_uid": reference["study_uid"],
            "shape_zyx": list(volume.shape),
            "spacing_zyx_mm": [
                slice_spacing,
                float(reference["pixel_spacing"][0]),
                float(reference["pixel_spacing"][1]),
            ],
            "orientation_patient": reference["orientation"].tolist(),
            "origin_patient": slices[0]["position"].tolist(),
            "number_of_slices": len(slices),
            "slice_spacing_regular": spacing_regular,
            "hu_min": float(volume.min()),
            "hu_max": float(volume.max()),
            "hu_mean": float(volume.mean()),
        }

        return volume, metadata


dicom_series_service = DicomSeriesService()
