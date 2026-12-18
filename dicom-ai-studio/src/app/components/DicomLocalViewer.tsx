
"use client";

import { useEffect, useMemo, useState } from "react";
import { DicomViewer } from "@01x/dicom-viewer-react";
import { createLocalFileDataSource } from "@01x/dicom-viewer-core/local";
import type {
  LocalFileDataSource,
  SkippedFile,
} from "@01x/dicom-viewer-core/local";
import type { ViewerMessages } from "@01x/dicom-viewer-core";

type SelectedDicomInstance = {
  study_instance_uid: string;
  series_instance_uid: string;
  sop_instance_uid: string;
};

export type SelectedDicomSeries = {
  studyInstanceUID: string;
  seriesInstanceUID: string;
  modality: string;

  instances: {
    sopInstanceUID: string;
    instanceNumber: number | undefined;
  }[];

  stacks: {
    index: number;
    reconstructable: boolean;
    spacingMm?: number;
    sopInstanceUIDs: string[];
  }[];

  loadInstanceBytes: (
    sopInstanceUID: string
  ) => Promise<ArrayBuffer>;
};

type Props = {
  files: { id: string; file: File }[];
  selectedInstance: SelectedDicomInstance | null;
  onSeriesSelect: (series: SelectedDicomSeries | null) => void;
};

type StudyData = Awaited<
  ReturnType<LocalFileDataSource["getStudy"]>
>;

const frenchMessages: Partial<ViewerMessages> = {
  viewerLabel: "Visionneuse DICOM",
  toolPan: "Déplacer",
  measurementsPanel: "Mesures",
};

export default function DicomLocalViewer({
  files,
  selectedInstance,
  onSeriesSelect,
}: Props) {
  const [source, setSource] =
    useState<LocalFileDataSource | null>(null);
  const [studyUIDs, setStudyUIDs] = useState<string[]>([]);
  const [selectedStudyUID, setSelectedStudyUID] = useState("");
  const [studyData, setStudyData] = useState<StudyData | null>(null);
  const [selectedSeriesUID, setSelectedSeriesUID] = useState("");
  const [skippedFiles, setSkippedFiles] =
    useState<readonly SkippedFile[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (files.length === 0) {
      setSource(null);
      setStudyUIDs([]);
      setSelectedStudyUID("");
      setStudyData(null);
      setSelectedSeriesUID("");
      setSkippedFiles([]);
      setError("");
      onSeriesSelect(null);
      return;
    }

    let cancelled = false;

    const dataSource = createLocalFileDataSource(
      files.map((item) => item.file)
    );

    setSource(null);
    setStudyUIDs([]);
    setSelectedStudyUID("");
    setStudyData(null);
    setSelectedSeriesUID("");
    setSkippedFiles([]);
    setError("");
    setLoading(true);
    onSeriesSelect(null);

    async function loadStudies() {
      try {
        const [studies, skipped] = await Promise.all([
          dataSource.studyInstanceUIDs(),
          dataSource.skipped(),
        ]);

        if (cancelled) return;

        setSkippedFiles(skipped);

        if (studies.length === 0) {
          setError("Aucune étude DICOM valide trouvée.");
          return;
        }

        setStudyUIDs([...studies]);
        setSelectedStudyUID(studies[0]);
        setSource(dataSource);
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Erreur pendant la lecture des études DICOM."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadStudies();

    return () => {
      cancelled = true;
      dataSource.dispose();
    };
  }, [files, onSeriesSelect]);

  useEffect(() => {
    if (
      selectedInstance &&
      studyUIDs.includes(selectedInstance.study_instance_uid)
    ) {
      setSelectedStudyUID(selectedInstance.study_instance_uid);
      setSelectedSeriesUID(selectedInstance.series_instance_uid);
    }
  }, [selectedInstance, studyUIDs]);

  useEffect(() => {
    if (!source || !selectedStudyUID) {
      setStudyData(null);
      setSelectedSeriesUID("");
      onSeriesSelect(null);
      return;
    }

    let cancelled = false;

    async function loadStudyDetails() {
      try {
        setStudyData(null);
        setSelectedSeriesUID("");
        onSeriesSelect(null);

        const data = await source!.getStudy(selectedStudyUID);

        if (!cancelled) setStudyData(data);
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Impossible de charger les séries."
          );
        }
      }
    }

    loadStudyDetails();

    return () => {
      cancelled = true;
    };
  }, [source, selectedStudyUID, onSeriesSelect]);

  useEffect(() => {
    if (!source || !selectedStudyUID || !selectedSeriesUID) {
      onSeriesSelect(null);
      return;
    }

    let cancelled = false;

    async function loadSelectedSeries() {
      try {
        const series = await source!.getSeries(
          selectedStudyUID,
          selectedSeriesUID
        );

        if (cancelled) return;

        onSeriesSelect({
  studyInstanceUID: series.studyInstanceUID,
  seriesInstanceUID: series.seriesInstanceUID,
  modality: series.modality,

  instances: series.instances.map((instance) => ({
    sopInstanceUID: instance.sopInstanceUID,
    instanceNumber: instance.instanceNumber,
  })),

  stacks: series.stacks.map((stack) => ({
    index: stack.index,
    reconstructable: stack.reconstructable.ok,
    spacingMm: stack.reconstructable.ok
      ? stack.reconstructable.spacingMm
      : undefined,
    sopInstanceUIDs: stack.instances.map(
      (instance) => instance.sopInstanceUID
    ),
  })),

  loadInstanceBytes: (sopInstanceUID) =>
    source!.getInstanceBytes(
      series.studyInstanceUID,
      series.seriesInstanceUID,
      sopInstanceUID,
      series.modality
    ),
});
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Impossible de charger cette série."
          );
          onSeriesSelect(null);
        }
      }
    }

    loadSelectedSeries();

    return () => {
      cancelled = true;
    };
  }, [
    source,
    selectedStudyUID,
    selectedSeriesUID,
    onSeriesSelect,
  ]);

  const options = useMemo(
    () => (source ? { dataSource: source } : null),
    [source]
  );

  if (files.length === 0) {
    return (
      <div className="flex min-h-[460px] items-center justify-center text-slate-500">
        Import an examination to start viewing.
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-[460px] flex-col items-center justify-center gap-3 p-6 text-center text-red-400">
        <p>{error}</p>
        <button
          onClick={() => setError("")}
          className="rounded-lg border border-slate-600 px-4 py-2 text-sm text-slate-300"
        >
          Fermer
        </button>
      </div>
    );
  }

  if (loading || !options || !selectedStudyUID) {
    return (
      <div className="flex min-h-[460px] items-center justify-center text-cyan-400">
        Reading DICOM files...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-700 bg-slate-900 p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-semibold text-white">Études DICOM</h3>
          <span className="text-sm text-slate-400">
            {studyUIDs.length} étude(s) détectée(s)
          </span>
        </div>

        <select
          value={selectedStudyUID}
          onChange={(event) => setSelectedStudyUID(event.target.value)}
          className="w-full rounded-lg border border-slate-600 bg-slate-800 px-3 py-3 text-sm text-white"
        >
          {studyUIDs.map((uid, index) => (
            <option key={uid} value={uid}>
              Étude {index + 1} — {uid}
            </option>
          ))}
        </select>

        {studyData && (
          <div className="mt-4">
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-sm font-medium text-slate-300">
                Séries de cette étude
              </h4>
              <span className="text-xs text-slate-400">
                {studyData.series.length} série(s)
              </span>
            </div>

            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {studyData.series.map((series, index) => {
                const active =
                  selectedSeriesUID === series.seriesInstanceUID;

                return (
                  <button
                    key={series.seriesInstanceUID}
                    type="button"
                    onClick={() =>
                      setSelectedSeriesUID(series.seriesInstanceUID)
                    }
                    className={`rounded-lg border p-3 text-left transition ${
                      active
                        ? "border-cyan-500 bg-cyan-950/40"
                        : "border-slate-700 bg-slate-800 hover:border-slate-500"
                    }`}
                  >
                    <p className="text-sm font-medium text-white">
                      Série {series.seriesNumber ?? index + 1}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">
                      Modalité : {series.modality || "Inconnue"}
                    </p>
                    <p className="text-xs text-slate-400">
                      Description : {series.description || "Non disponible"}
                    </p>
                    <p className="text-xs text-slate-400">
                      Instances : {series.instanceCount ?? "Inconnu"}
                    </p>
                    <p className="mt-2 text-xs text-cyan-400">
                      {active ? "Série sélectionnée" : "Sélectionner"}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>

      <div className="h-[650px] w-full overflow-hidden rounded-xl bg-black">
        <DicomViewer
          key={selectedStudyUID}
          options={options}
          studyInstanceUID={selectedStudyUID}
          navigate={
            selectedInstance?.study_instance_uid === selectedStudyUID
              ? {
                  seriesInstanceUID: selectedInstance.series_instance_uid,
                  sopInstanceUID: selectedInstance.sop_instance_uid,
                  frameNumber: 1,
                }
              : undefined
          }
          theme="dark"
          palette="navy"
          messages={frenchMessages}
          onError={(err) => setError(err.message)}
        />
      </div>

      {skippedFiles.length > 0 && (
        <details className="rounded-xl border border-amber-800/50 bg-amber-950/20 p-4">
          <summary className="cursor-pointer text-sm font-medium text-amber-400">
            {skippedFiles.length} fichier(s) ignoré(s)
          </summary>
          <div className="mt-3 space-y-2">
            {skippedFiles.map((file, index) => (
              <div key={`${file.name}-${index}`} className="text-xs">
                <p className="text-slate-300">{file.name}</p>
                <p className="text-slate-500">{file.reason}</p>
              </div>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}
