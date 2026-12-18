
class AIRouter:

    def select_model(self, dicom_info: dict) -> dict:

        modality = dicom_info["modality"]
        body_part = dicom_info["body_part"].upper()
        frames = dicom_info["number_of_frames"]
        photometric = dicom_info["photometric_interpretation"]

        # Vérification générale
        if not dicom_info["is_image_candidate"]:
            return {
                "available": False,
                "model": None,
                "reason": "Ce fichier n'est pas une image DICOM compatible."
            }

        # Première intégration : radiographie thoracique
        if modality in {"CR", "DX"}:

            if body_part not in {"CHEST", "THORAX"}:
                return {
                    "available": False,
                    "model": None,
                    "reason": (
                        "Le modèle actuel est réservé "
                        "aux radiographies thoraciques."
                    )
                }

            if frames != 1:
                return {
                    "available": False,
                    "model": None,
                    "reason": (
                        "Le modèle actuel ne prend pas en charge "
                        "les radiographies multi-frames."
                    )
                }

            if photometric not in {"MONOCHROME1", "MONOCHROME2"}:
                return {
                    "available": False,
                    "model": None,
                    "reason": (
                        "Le modèle actuel nécessite une image "
                        "radiographique en niveaux de gris."
                    )
                }

            return {
                "available": True,
                "model": "densenet121-res224-all",
                "model_name": "DenseNet-121",
                "task": "Analyse expérimentale de radiographie thoracique",
            }

        # Les autres modalités seront ajoutées progressivement
        future_modalities = {
            "CT": "Modèle CT à intégrer.",
            "MR": "Modèle IRM à intégrer.",
            "US": "Modèle échographie à intégrer.",
            "PT": "Modèle PET à intégrer.",
            "NM": "Modèle médecine nucléaire à intégrer.",
            "MG": "Modèle mammographie à intégrer.",
        }

        return {
            "available": False,
            "model": None,
            "reason": future_modalities.get(
                modality,
                f"Aucun modèle IA disponible pour la modalité {modality}."
            )
        }


ai_router = AIRouter()
