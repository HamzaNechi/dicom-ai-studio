
"use client";

import { useRef, useState, useEffect } from "react";
import DicomLocalViewer, {
  type SelectedDicomSeries,
} from "./components/DicomLocalViewer";

type DicomFile = {
  id: string;
  file: File;
};

type Finding = {
  finding: string;
  score: number;
};

type AIResult = {
  analysis_available: boolean;
  model?: string;
  device?: string;
  image_size?: number[];
  findings?: Finding[];
  disclaimer?: string;
  message?: string;
  dicom?: {
    modality: string;
    body_part: string;
    rows: number;
    columns: number;
    number_of_frames: number;
  };
  ai?: {
    available: boolean;
    model_name?: string;
    reason?: string;
    task?: string;
  };
};

const API_URL = "http://localhost:8000";


type SelectedDicomInstance = {
  study_instance_uid: string;
  series_instance_uid: string;
  sop_instance_uid: string;
};



export default function Home() {
  const inputRef = useRef<HTMLInputElement>(null);

  const [files, setFiles] = useState<DicomFile[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [status, setStatus] = useState("Waiting for examination");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState<AIResult | null>(null);
  const [selectedInstance, setSelectedInstance] =
  useState<SelectedDicomInstance | null>(null);
  const [selectedSeries, setSelectedSeries] =
  useState<SelectedDicomSeries | null>(null);



  

  const selectedFile = files.find((item) => item.id === selected);

  function handleFiles(selectedFiles: FileList | null) {
    if (!selectedFiles || selectedFiles.length === 0) return;

    const imported = Array.from(selectedFiles).map((file) => ({
      id: crypto.randomUUID(),
      file,
    }));

    setFiles((previous) => [...previous, ...imported]);
    setSelected(imported[0].id);
    setResult(null);
    setIsAnalyzing(false);
    setStatus(`${imported.length} file(s) imported`);

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  function removeFiles() {
    setFiles([]);
    setSelected(null);
    setResult(null);
    setIsAnalyzing(false);
    setStatus("Waiting for examination");

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  function selectFile(id: string) {
    setSelected(id);
    setResult(null);
    setStatus("File selected. Ready for analysis.");
  }

  async function analyzeSelectedFile() {
    if (!selectedFile || isAnalyzing) return;

    setIsAnalyzing(true);
    setResult(null);
    setStatus("Inspecting DICOM and selecting AI model...");

    try {
      const formData = new FormData();
      formData.append("file", selectedFile.file);

      const response = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "AI analysis failed."
        );
      }

      if (typeof data.analysis_available !== "boolean") {
        throw new Error("Invalid response received from AI service.");
      }

      if (
        data.analysis_available === true &&
        !Array.isArray(data.findings)
      ) {
        throw new Error("AI findings are missing from the API response.");
      }

      setResult(data);

      if (data.analysis_available === false) {
        setStatus("DICOM recognized — AI model not available.");
      } else {
        setStatus("Analysis completed successfully.");
      }
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Unable to connect to the AI service.";

      setResult(null);
      setStatus(`Analysis error: ${message}`);
    } finally {
      setIsAnalyzing(false);
    }
  }



  useEffect(() => {
    if (!selectedFile) {
      setSelectedInstance(null);
      return;
    }

    const controller = new AbortController();

    async function inspectSelectedFile() {
      try {
        const formData = new FormData();
        formData.append("file", selectedFile!.file);

        const response = await fetch(`${API_URL}/inspect`, {
          method: "POST",
          body: formData,
          signal: controller.signal,
        });

        if (!response.ok) {
          throw new Error("Impossible d'inspecter le fichier DICOM.");
        }

        const data = await response.json();
        const dicom = data.dicom;

        if (
          !dicom?.study_instance_uid ||
          !dicom?.series_instance_uid ||
          !dicom?.sop_instance_uid
        ) {
          throw new Error("Identifiants DICOM manquants.");
        }

        setSelectedInstance({
          study_instance_uid: dicom.study_instance_uid,
          series_instance_uid: dicom.series_instance_uid,
          sop_instance_uid: dicom.sop_instance_uid,
        });
      } catch (error) {
        if (!controller.signal.aborted) {
          setSelectedInstance(null);
          console.error("DICOM inspection error:", error);
        }
      }
    }

    inspectSelectedFile();

    return () => controller.abort();
  }, [selectedFile?.id]);

  return (
    <main className="min-h-screen bg-[#090d16] text-slate-100">
      <header className="flex h-16 items-center justify-between border-b border-white/10 px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-500 font-black text-slate-950">
            D
          </div>

          <div>
            <h1 className="font-semibold tracking-wide">
              DICOM AI Studio
            </h1>
            <p className="text-[11px] text-slate-500">
              Medical imaging workspace
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span className="hidden text-xs text-slate-500 sm:block">
            Experimental environment
          </span>

          <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-400">
            ● Local prototype
          </span>
        </div>
      </header>

      <div className="p-5 lg:p-7">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">
              Imaging workspace
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Import, visualize and analyze medical examinations.
            </p>
          </div>

          <button
            onClick={() => inputRef.current?.click()}
            className="rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
          >
            + Import DICOM files
          </button>

          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".dcm,.dicom,application/dicom"
            className="hidden"
            onChange={(event) => handleFiles(event.target.files)}
          />
        </div>

        <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_360px]">
          <section className="min-w-0 overflow-hidden rounded-xl border border-white/10 bg-[#111827]">
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
              <div>
                <h3 className="text-sm font-semibold">
                  DICOM Viewer
                </h3>
                <p className="text-xs text-slate-500">
                  Image visualization workspace
                </p>
              </div>

              <span className="text-xs text-slate-500">
                {files.length} file(s)
              </span>
            </div>

            <div className="bg-[#05080e]">
              <DicomLocalViewer
                  files={files}
                  selectedInstance={selectedInstance}
                  onSeriesSelect={setSelectedSeries}
                />
            </div>

            <div className="border-t border-white/10 p-4">
              <div className="mb-3 flex items-center justify-between">
                <h4 className="text-sm font-medium">
                  Imported files
                </h4>

                {files.length > 0 && (
                  <button
                    onClick={removeFiles}
                    className="text-xs text-red-400 hover:text-red-300"
                  >
                    Clear all
                  </button>
                )}
              </div>

              {files.length === 0 ? (
                <p className="text-xs text-slate-600">
                  No files imported yet.
                </p>
              ) : (
                <div className="max-h-36 space-y-2 overflow-y-auto">
                  {files.map((item) => (
                    <button
                      key={item.id}
                      onClick={() => selectFile(item.id)}
                      className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs ${
                        selected === item.id
                          ? "border-cyan-500/50 bg-cyan-500/10"
                          : "border-white/5 bg-white/[0.02]"
                      }`}
                    >
                      <span className="truncate pr-3">
                        {item.file.name}
                      </span>

                      <span className="shrink-0 text-slate-500">
                        {(item.file.size / 1024).toFixed(1)} KB
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </section>

          <aside className="overflow-hidden rounded-xl border border-white/10 bg-[#111827]">
            <div className="border-b border-white/10 p-4">
              <div className="flex items-center gap-2">
                <span className="text-xl text-cyan-400">✳</span>

                <div>
                  <h3 className="text-sm font-semibold">
                    AI Imaging Assistant
                  </h3>
                  <p className="text-xs text-slate-500">
                    Experimental analysis
                  </p>
                </div>
              </div>
            </div>

            <div className="space-y-5 p-4">
              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-500">
                  Examination
                </p>

                <div className="rounded-lg border border-white/10 bg-[#0b111d] p-3">
                  <p className="break-all text-sm">
                    {selectedFile
                      ? selectedFile.file.name
                      : "No examination selected"}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    {status}
                  </p>
                </div>
              </div>

              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-500">
                  Analysis
                </p>

                <div className="min-h-48 rounded-lg border border-white/10 bg-[#0b111d] p-4">
                  {isAnalyzing ? (
                    <div className="py-8 text-center">
                      <div className="mx-auto mb-3 h-8 w-8 animate-spin rounded-full border-2 border-slate-600 border-t-cyan-400" />

                      <p className="text-sm font-medium">
                        Analyzing examination...
                      </p>

                      <p className="mt-2 text-xs text-slate-500">
                        Local AI model · CPU inference
                      </p>
                    </div>
                  ) : result ? (
                    <div className="space-y-4">
                      {result.analysis_available === false ? (
                        <>
                          <div>
                            <p className="text-sm font-semibold text-amber-400">
                              AI model not available
                            </p>

                            <p className="mt-2 text-sm text-slate-300">
                              {result.message ||
                                result.ai?.reason ||
                                "No compatible AI model is available."}
                            </p>
                          </div>

                          {result.dicom && (
                            <div className="space-y-1 border-t border-white/10 pt-3 text-xs text-slate-400">
                              <p>
                                Modality: {result.dicom.modality}
                              </p>

                              <p>
                                Image: {result.dicom.rows} ×{" "}
                                {result.dicom.columns}
                              </p>

                              <p>
                                Frames: {result.dicom.number_of_frames}
                              </p>

                              {result.dicom.body_part && (
                                <p>
                                  Body part: {result.dicom.body_part}
                                </p>
                              )}
                            </div>
                          )}

                          <p className="text-xs leading-5 text-slate-500">
                            The DICOM file was recognized, but an AI
                            model for this examination has not been
                            integrated yet.
                          </p>
                        </>
                      ) : (
                        <>
                          <div>
                            <p className="text-sm font-semibold text-emerald-400">
                              Analysis completed
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              Model: {result.model || "Unknown"} · Device:{" "}
                              {result.device || "Unknown"}
                            </p>

                            <p className="text-xs text-slate-500">
                              Image:{" "}
                              {result.image_size?.join(" × ") ??
                                "Unavailable"}
                            </p>
                          </div>

                          <div>
                            <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                              Model findings
                            </p>

                            <div className="space-y-3">
                              {(result.findings ?? []).map((item) => (
                                <div key={item.finding}>
                                  <div className="mb-1 flex justify-between gap-2 text-xs">
                                    <span className="text-slate-300">
                                      {item.finding.replaceAll("_", " ")}
                                    </span>

                                    <span className="text-cyan-400">
                                      {(item.score * 100).toFixed(1)}%
                                    </span>
                                  </div>

                                  <div className="h-1.5 overflow-hidden rounded-full bg-slate-700">
                                    <div
                                      className="h-full rounded-full bg-cyan-400"
                                      style={{
                                        width: `${Math.max(
                                          0,
                                          Math.min(item.score * 100, 100)
                                        )}%`,
                                      }}
                                    />
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>

                          <p className="border-t border-white/10 pt-3 text-[11px] leading-5 text-amber-400">
                            {result.disclaimer ||
                              "Experimental AI results. Not a medical diagnosis."}
                          </p>
                        </>
                      )}
                    </div>
                  ) : (
                    <div className="py-6 text-center">
                      <div className="mb-3 text-2xl text-slate-600">
                        ✧
                      </div>

                      <p className="text-sm font-medium">
                        No AI report available
                      </p>

                      <p className="mt-2 text-xs leading-5 text-slate-500">
                        Select a DICOM file and launch the local AI
                        analysis.
                      </p>
                    </div>
                  )}
                </div>
              </div>

              <button
                disabled={!selectedFile || isAnalyzing}
                onClick={analyzeSelectedFile}
                className="w-full rounded-lg bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {isAnalyzing
                  ? "Analyzing..."
                  : "✳ Analyze examination"}
              </button>

              <p className="text-center text-[11px] leading-5 text-slate-600">
                Experimental AI scores only. Not a medical diagnosis.
                Results require qualified physician review.
              </p>
            </div>
          </aside>
        </div>
      </div>
    </main>
  );
}
