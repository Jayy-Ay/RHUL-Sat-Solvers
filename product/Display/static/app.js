import { ReactDOM, html, scheduleUpdate, useEffect, useState } from "./js/runtime.js?v=20260409";
import { BOOLEAN_FORMULA_EXAMPLE, DEFAULT_GENERATOR, FORMULA_INPUT_MODES, PLAYBACK_SPEEDS, STAGES } from "./js/config.js?v=20260409";
import { buildPreviewFormulaState, changedVariablesBetween, formatAssignmentExpression, formatClause, formatFormulaExpression, formatLiteral, formatPartialAssignmentFormulaView, formatResultLabel, formatRuntime, formatVariableMapping, formatVariableName, getRunSolverName, getSolverUiMeta, installGlobalErrorHandlers, metricValue, normaliseTrace, prettifyStepType, showBootError, toSubscript } from "./js/helpers.js?v=20260409";
import { AssignmentTable, ClauseBreakdown, DecisionLevelTable, Disclosure, EmptyState, Icon, ImplicationGraph, MetricBarChart, ReasonTable, ResultChip, RunTabs, SummaryMetricsTable } from "./js/components.js?v=20260409";

installGlobalErrorHandlers();

function App() {
  const [solvers, setSolvers] = useState([]);
  const [inputMode, setInputMode] = useState("generator");
  const [formulaInput, setFormulaInput] = useState("");
  const [booleanFormulaInput, setBooleanFormulaInput] = useState(BOOLEAN_FORMULA_EXAMPLE);
  const [booleanPreview, setBooleanPreview] = useState(null);
  const [validationFormula, setValidationFormula] = useState(null);
  const [validationError, setValidationError] = useState("");
  const [generator, setGenerator] = useState(DEFAULT_GENERATOR);
  const [generationInfo, setGenerationInfo] = useState(null);
  const [selectedSolverIds, setSelectedSolverIds] = useState([
    "dpll_classical",
    "cdcl_classical",
  ]);
  const [runs, setRuns] = useState([]);
  const [activeRunId, setActiveRunId] = useState(null);
  const [stepIndexByRun, setStepIndexByRun] = useState({});
  const [playbackSpeed, setPlaybackSpeed] = useState("1000");
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [copyMessage, setCopyMessage] = useState("");
  const [currentStage, setCurrentStage] = useState(0);
  const [compareMode, setCompareMode] = useState(false);
  const [requestedRunKey, setRequestedRunKey] = useState("");

  const activeRun = runs.find((run) => run.solver_id === activeRunId) || null;
  const activeTrace = normaliseTrace(activeRun?.trace);
  const currentStepIndex = activeRunId ? stepIndexByRun[activeRunId] ?? 0 : 0;
  const currentEvent = activeTrace?.[currentStepIndex] ?? null;
  const previousEvent =
    activeRun && currentStepIndex > 0 ? activeTrace[currentStepIndex - 1] : null;
  const changedVariables = changedVariablesBetween(previousEvent, currentEvent);
  const visibleFormulaState =
    currentEvent?.formula_state ||
    (validationFormula ? buildPreviewFormulaState(validationFormula.clauses) : []);
  const assignmentRows = currentEvent?.assignment_sequence || [];
  const reasonRows = currentEvent?.reason_rows || assignmentRows.filter((row) => row?.reason_clause);
  const decisionLevelEntries = Object.entries(currentEvent?.decision_levels || {}).sort(
    ([left], [right]) => Number(left) - Number(right)
  );
  const currentAssignmentCount = Object.values(currentEvent?.assignment_table || {}).filter(
    (value) => value != null
  ).length;
  const activeSolverMeta = getSolverUiMeta(
    activeRun?.solver_id,
    activeRun?.solver_name || "Solver",
    activeRun?.summary?.description || ""
  );
  const activeRunName = getRunSolverName(activeRun);
  const currentRunKey =
    validationFormula && selectedSolverIds.length
      ? `${validationFormula.source_text}::${[...selectedSolverIds].sort().join(",")}`
      : "";

  useEffect(() => {
    async function boot() {
      await fetchSolvers();
    }

    boot();
  }, []);

  useEffect(() => {
    if (!copyMessage) {
      return undefined;
    }

    const timeoutId = window.setTimeout(() => {
      setCopyMessage("");
    }, 1800);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [copyMessage]);

  useEffect(() => {
    if (selectedSolverIds.length < 2 && compareMode) {
      setCompareMode(false);
    }
  }, [selectedSolverIds, compareMode]);

  useEffect(() => {
    if (!isPlaying || !activeRun || currentStage !== 3) {
      return undefined;
    }

    const intervalId = window.setInterval(() => {
      setStepIndexByRun((current) => {
        const currentIndex = current[activeRunId] ?? 0;
        if (currentIndex >= activeTrace.length - 1) {
          window.setTimeout(() => setIsPlaying(false), 0);
          return current;
        }

        return {
          ...current,
          [activeRunId]: currentIndex + 1,
        };
      });
    }, Number(playbackSpeed));

    return () => {
      window.clearInterval(intervalId);
    };
  }, [isPlaying, activeRun, activeRunId, activeTrace.length, playbackSpeed, currentStage]);

  useEffect(() => {
    if (
      currentStage !== 2 ||
      !currentRunKey ||
      isLoading ||
      requestedRunKey === currentRunKey
    ) {
      return;
    }

    runSelectedSolvers(currentRunKey);
  }, [currentStage, currentRunKey, isLoading, requestedRunKey]);

  async function apiRequest(url, payload = null) {
    const response = await fetch(url, {
      method: payload ? "POST" : "GET",
      headers: payload ? { "Content-Type": "application/json" } : undefined,
      body: payload ? JSON.stringify(payload) : undefined,
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = data.detail;
      const message = Array.isArray(detail)
        ? detail
            .map((entry) => {
              if (typeof entry === "string") {
                return entry;
              }

              if (entry && typeof entry === "object") {
                const location = Array.isArray(entry.loc)
                  ? entry.loc.filter((part) => part !== "body").join(".")
                  : "";
                const text = entry.msg || entry.message || "Invalid request.";
                return location ? `${location}: ${text}` : text;
              }

              return String(entry);
            })
            .join("; ")
        : typeof detail === "string"
        ? detail
        : detail && typeof detail === "object"
        ? detail.msg || detail.message || "The request failed."
        : "The request failed.";

      throw new Error(message);
    }

    return data;
  }

  function resetRunState() {
    setRuns([]);
    setActiveRunId(null);
    setStepIndexByRun({});
    setIsPlaying(false);
    setRequestedRunKey("");
  }

  async function fetchSolvers() {
    try {
      const data = await apiRequest("/api/solvers");
      setSolvers(data.solvers || []);
    } catch (error) {
      setValidationError(error.message);
    }
  }

  async function validateFormula({ quiet = false, text = formulaInput } = {}) {
    setValidationError("");
    try {
      const data = await apiRequest("/api/formulas/validate", {
        dimacs_text: text,
      });
      setValidationFormula(data.formula);
      setFormulaInput(data.formula.source_text);
      return data.formula;
    } catch (error) {
      setValidationFormula(null);
      resetRunState();
      if (!quiet) {
        setValidationError(error.message);
      }
      return null;
    }
  }

  async function generateFormula() {
    setIsLoading(true);
    setIsPlaying(false);
    setValidationError("");

    try {
      const data = await apiRequest("/api/formulas/generate", generator);
      setFormulaInput(data.formula.source_text);
      setValidationFormula(data.formula);
      setBooleanPreview(null);
      setGenerationInfo(data.generation);
      resetRunState();
    } catch (error) {
      setValidationError(error.message);
    } finally {
      setIsLoading(false);
    }
  }

  async function runSelectedSolvers(runKey = currentRunKey) {
    const parsedFormula = validationFormula || (await validateFormula());
    if (!parsedFormula) {
      return;
    }

    setIsLoading(true);
    setRequestedRunKey(runKey);
    setIsPlaying(false);
    setValidationError("");

    try {
      const data = await apiRequest("/api/solvers/run", {
        dimacs_text: parsedFormula.source_text,
        solver_ids: selectedSolverIds,
      });
      const solverRuns = data.runs || [];

      scheduleUpdate(() => {
        setValidationFormula(data.formula);
        setRuns(solverRuns);
        setActiveRunId(solverRuns[0]?.solver_id ?? null);
        setStepIndexByRun(Object.fromEntries(solverRuns.map((run) => [run.solver_id, 0])));
      });
    } catch (error) {
      setValidationError(error.message);
    } finally {
      setIsLoading(false);
    }
  }

  async function handleFileUpload(event) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }

    const text = await file.text();
    setFormulaInput(text);
    setBooleanPreview(null);
    setGenerationInfo(null);
    resetRunState();
    await validateFormula({ text });
    event.target.value = "";
  }

  async function parseBooleanEditor() {
    setIsLoading(true);
    setValidationError("");

    try {
      const data = await apiRequest("/api/formulas/from-boolean", {
        formula_text: booleanFormulaInput,
      });
      setBooleanPreview(data);
      setFormulaInput(data.formula.source_text);
      setValidationFormula(data.formula);
      setGenerationInfo(null);
      resetRunState();
      return true;
    } catch (error) {
      setValidationFormula(null);
      resetRunState();
      setValidationError(error.message);
      return false;
    } finally {
      setIsLoading(false);
    }
  }

  async function prepareFormulaForCurrentMode() {
    if (inputMode === "boolean") {
      return parseBooleanEditor();
    }
    if (inputMode === "dimacs") {
      return Boolean(await validateFormula());
    }
    if (!validationFormula) {
      setValidationError(
        inputMode === "upload"
          ? "Upload and validate a CNF file before continuing."
          : "Generate a formula before continuing."
      );
      return false;
    }
    return true;
  }

  async function copyNormalisedFormula() {
    if (!validationFormula?.source_text || !navigator.clipboard) {
      return;
    }
    await navigator.clipboard.writeText(validationFormula.source_text);
    setCopyMessage("Normalised DIMACS copied.");
  }

  function toggleSolverSelection(solverId) {
    setSelectedSolverIds((current) => {
      if (current.includes(solverId)) {
        return current.filter((entry) => entry !== solverId);
      }
      return [...current, solverId];
    });
    resetRunState();
  }

  function updateGeneratorField(field, rawValue, isCheckbox = false) {
    setGenerator((current) => {
      if (isCheckbox) {
        return {
          ...current,
          [field]: Boolean(rawValue),
        };
      }

      return {
        ...current,
        [field]: rawValue === "" ? null : Number(rawValue),
      };
    });
    resetRunState();
  }

  function setCurrentStep(index, solverId = activeRunId) {
    const targetRun = runs.find((run) => run.solver_id === solverId);
    if (!targetRun) {
      return;
    }

    const boundedIndex = Math.min(Math.max(index, 0), targetRun.trace.length - 1);
    setStepIndexByRun((current) => ({
      ...current,
      [solverId]: boundedIndex,
    }));
  }

  function nextStep() {
    if (activeRun && currentStepIndex < activeTrace.length - 1) {
      setCurrentStep(currentStepIndex + 1);
    }
  }

  function previousStep() {
    if (currentStepIndex > 0) {
      setCurrentStep(currentStepIndex - 1);
    }
  }

  function jumpToFirst() {
    setCurrentStep(0);
  }

  function jumpToLast() {
    if (activeRun) {
      setCurrentStep(activeTrace.length - 1);
    }
  }

  function togglePlayback() {
    if (!currentEvent) {
      return;
    }
    setIsPlaying((current) => !current);
  }

  function activateRun(runId) {
    setIsPlaying(false);
    setActiveRunId(runId);
  }

  function stageUnlocked(index) {
    return [
      true,
      Boolean(validationFormula),
      Boolean(validationFormula) && selectedSolverIds.length > 0,
      runs.length > 0,
    ][index] || false;
  }

  function goToStage(index) {
    if (stageUnlocked(index) || index <= currentStage) {
      setIsPlaying(false);
      setCurrentStage(index);
    }
  }

  async function continueFromFormula() {
    const isValid = await prepareFormulaForCurrentMode();
    if (isValid) {
      setCurrentStage(1);
    }
  }

  function continueFromSolvers() {
    if (!selectedSolverIds.length) {
      setValidationError("Select at least one solver before continuing.");
      return;
    }

    setCurrentStage(2);
  }

  function openTraceStage() {
    if (!runs.length) {
      return;
    }
    setCurrentStage(3);
  }

  function openSummaryStage() {
    setCurrentStage(2);
  }

  const canStepForward = Boolean(activeRun && currentStepIndex < activeTrace.length - 1);
  const canStepBackward = currentStepIndex > 0;
  const compareEligible = runs.length > 1;
  const comparisonMetrics = [
    { key: "runtime_ms", label: "Runtime", formatter: formatRuntime },
    { key: "steps", label: "Steps", formatter: (value) => `${metricValue(value)}` },
    { key: "decisions", label: "Decisions", formatter: (value) => `${metricValue(value)}` },
    { key: "conflicts", label: "Conflicts", formatter: (value) => `${metricValue(value)}` },
  ];

  let stageContent = null;

  if (currentStage === 0) {
    stageContent = html`
      <div className="stage-stack">
        <div className="stage-grid">
          <section className="panel stage-card">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">Step 1</p>
                <h2>Formula setup</h2>
              </div>
            </div>

            <div className="mode-switch segmented-switch" role="tablist" aria-label="Formula input mode">
              ${FORMULA_INPUT_MODES.map(
                (mode) => html`
                  <button
                    type="button"
                    key=${mode.id}
                    className=${`mode-switch-button ${inputMode === mode.id ? "active" : ""}`.trim()}
                    onClick=${() => setInputMode(mode.id)}
                  >
                    ${mode.label}
                  </button>
                `
              )}
            </div>

            ${inputMode === "generator"
              ? html`
                  <div className="generator-card">
                    <div className="panel-subhead">
                      <div>
                        <h3>Random Formula Generator</h3>
                        <p>Create a small, readable CNF instance for a guided classroom walkthrough.</p>
                      </div>
                    </div>
                    <div className="generator-grid">
                      <label>
                        Variables
                        <input
                          type="number"
                          min="1"
                          max="64"
                          value=${generator.lit_count ?? ""}
                          onChange=${(event) => updateGeneratorField("lit_count", event.target.value)}
                        />
                      </label>
                      <label>
                        Clauses
                        <input
                          type="number"
                          min="1"
                          max="256"
                          value=${generator.clause_count ?? ""}
                          onChange=${(event) => updateGeneratorField("clause_count", event.target.value)}
                        />
                      </label>
                      <label>
                        Minimum clause length
                        <input
                          type="number"
                          min="1"
                          max="64"
                          value=${generator.clause_length_min ?? ""}
                          onChange=${(event) => updateGeneratorField("clause_length_min", event.target.value)}
                        />
                      </label>
                      <label>
                        Maximum clause length
                        <input
                          type="number"
                          min="1"
                          max="64"
                          value=${generator.clause_length_max ?? ""}
                          onChange=${(event) => updateGeneratorField("clause_length_max", event.target.value)}
                        />
                      </label>
                      <label>
                        Random seed
                        <input
                          type="number"
                          placeholder="Optional"
                          value=${generator.random_seed ?? ""}
                          onChange=${(event) => updateGeneratorField("random_seed", event.target.value)}
                        />
                      </label>
                    </div>
                    <div className="generator-footer">
                      <label className="checkbox-field generator-toggle">
                        <input
                          type="checkbox"
                          checked=${generator.satisfiable_bias}
                          onChange=${(event) => updateGeneratorField("satisfiable_bias", event.target.checked, true)}
                        />
                        <span>Bias towards satisfiable examples</span>
                      </label>
                      <div className="button-row generator-actions">
                        <button className="accent-button" type="button" onClick=${generateFormula} disabled=${isLoading}>
                          Generate Formula
                        </button>
                      </div>
                    </div>
                    ${generationInfo
                      ? html`
                          <div className="detail-callout">
                            <strong>Latest generation</strong>
                            <span>seed=${generationInfo.random_seed ?? "random"} | bias=${generationInfo.satisfiable_bias ? "on" : "off"}</span>
                          </div>
                        `
                      : null}
                  </div>
                `
              : null}

            ${inputMode === "upload"
              ? html`
                  <div className="textarea-card">
                    <div className="panel-subhead">
                      <div>
                        <h3>Upload File</h3>
                        <p>Import a DIMACS .cnf file directly and keep the exact clause set for the walkthrough.</p>
                      </div>
                    </div>
                    <label className="upload-dropzone file-button">
                      <input type="file" accept=".cnf,.txt" onChange=${handleFileUpload} />
                      <strong>Choose a DIMACS CNF file</strong>
                      <span>Accepted formats: .cnf, .txt</span>
                    </label>
                    ${validationFormula
                      ? html`
                          <div className="detail-callout success">
                            <strong>Upload ready</strong>
                            <span>${validationFormula.clause_count} clauses validated and ready for solver study.</span>
                          </div>
                        `
                      : null}
                  </div>
                `
              : null}

            ${inputMode === "dimacs"
              ? html`
                  <div className="textarea-card">
                    <div className="panel-subhead">
                      <div>
                        <h3>DIMACS Editor</h3>
                        <p>Paste or edit the exact CNF instance you want the solvers to read.</p>
                      </div>
                    </div>
                    <textarea
                      value=${formulaInput}
                      spellCheck="false"
                      placeholder="p cnf 3 2&#10;1 -2 0&#10;2 3 0"
                      onChange=${(event) => {
                        setFormulaInput(event.target.value);
                        setBooleanPreview(null);
                        setValidationError("");
                        resetRunState();
                      }}
                    ></textarea>
                    <div className="button-row">
                      <button className="accent-button" type="button" onClick=${() => validateFormula()} disabled=${isLoading}>
                        Validate DIMACS
                      </button>
                      <button className="ghost-button" type="button" onClick=${copyNormalisedFormula} disabled=${!validationFormula}>
                        Copy Normalised
                      </button>
                    </div>
                    ${copyMessage ? html`<div className="detail-callout success">${copyMessage}</div>` : null}
                  </div>
                `
              : null}

            ${inputMode === "boolean"
              ? html`
                  <div className="textarea-card">
                    <div className="panel-subhead">
                      <div>
                        <h3>Boolean Formula Editor</h3>
                        <p>Type a regular Boolean formula and preview the CNF clause structure students will actually trace.</p>
                      </div>
                    </div>
                    <textarea
                      value=${booleanFormulaInput}
                      spellCheck="false"
                      placeholder=${BOOLEAN_FORMULA_EXAMPLE}
                      onChange=${(event) => {
                        setBooleanFormulaInput(event.target.value);
                        setBooleanPreview(null);
                        setValidationError("");
                        resetRunState();
                      }}
                    ></textarea>
                    <div className="button-row">
                      <button className="accent-button" type="button" onClick=${parseBooleanEditor} disabled=${isLoading}>
                        Preview CNF
                      </button>
                    </div>
                  </div>
                `
              : null}
          </section>

          <aside className="stage-side">
            <section className="panel stage-card">
              <div className="panel-subhead">
                <div>
                  <h3>Formula preview</h3>
                  <p>Keep the complete clause structure visible before moving into solver selection.</p>
                </div>
              </div>

              ${validationFormula
                ? html`
                    <div className="math-card">
                      <div className="math-expression formula-expression">
                        ${formatFormulaExpression(validationFormula.clauses)}
                      </div>
                    </div>
                    <div className="math-legend">Notation: ¬ means NOT, ∨ means OR, and ∧ means AND.</div>

                    ${booleanPreview && inputMode === "boolean"
                      ? html`
                          <${Disclosure} title="How the Boolean formula becomes CNF" defaultOpen=${true}>
                            <div className="detail-row">
                              <span>Source formula</span>
                              <strong>${booleanPreview.boolean_formula}</strong>
                            </div>
                            <div className="detail-row">
                              <span>CNF interpretation</span>
                              <strong>${booleanPreview.cnf_expression}</strong>
                            </div>
                            <div className="detail-row">
                              <span>Variable mapping</span>
                              <strong>${formatVariableMapping(booleanPreview.variable_map)}</strong>
                            </div>
                            <div className="clause-preview-list">
                              ${validationFormula.clauses.map(
                                (clause, index) => html`
                                  <div key=${`preview-clause-${index}`} className="preview-clause-card">
                                    <span>Clause ${toSubscript(index + 1)}</span>
                                    <strong>${formatClause(clause)}</strong>
                                  </div>
                                `
                              )}
                            </div>
                          </${Disclosure}>
                        `
                      : null}

                    ${validationFormula.warnings?.length
                      ? html`
                          <div className="detail-callout">
                            <strong>Validation notes</strong>
                            <span>${validationFormula.warnings.join(" | ")}</span>
                          </div>
                        `
                      : null}
                  `
                : html`
                    <${EmptyState}
                      title="No validated formula yet"
                      body="Generate, upload, paste, or convert a formula first. The complete CNF preview will appear here."
                    />
                  `}
            </section>
          </aside>
        </div>

        <div className="wizard-footer">
          <div className="wizard-note">
            <strong>Next:</strong> choose which DPLL or CDCL solver traces you want to study.
          </div>
          <div className="wizard-actions">
            <button className="accent-button" type="button" onClick=${continueFromFormula} disabled=${isLoading}>
              Continue to Solver Selection
            </button>
          </div>
        </div>
      </div>
    `;
  } else if (currentStage === 1) {
    stageContent = html`
      <div className="stage-stack">
        <section className="panel stage-card">
          <div className="panel-head">
            <div>
              <p className="panel-kicker">Step 2</p>
              <h2>Solver selection</h2>
            </div>
            <span className="selection-counter">${selectedSolverIds.length} selected</span>
          </div>

          <div className="solver-heading">
            <div>
              <h3>Available Solvers</h3>
              <p>Pick one solver for focused inspection, or several to compare their behaviour later.</p>
            </div>
          </div>

          <div className="solver-list">
            ${solvers.map((solver) => {
              const meta = getSolverUiMeta(solver.solver_id, solver.name, solver.description);
              const isSelected = selectedSolverIds.includes(solver.solver_id);

              return html`
                <div
                  key=${solver.solver_id}
                  className=${`solver-option ${isSelected ? "selected" : ""}`.trim()}
                >
                  <div className="solver-option-top">
                    <label className="solver-select-row">
                      <input
                        type="checkbox"
                        checked=${isSelected}
                        onChange=${() => toggleSolverSelection(solver.solver_id)}
                      />
                      <div className="solver-primary-copy">
                        <div className="solver-option-head">
                          <strong>${meta.name}</strong>
                        </div>
                        <p className="solver-historical-note">${meta.historical_note}</p>
                      </div>
                    </label>
                  </div>
                </div>
              `;
            })}
          </div>
        </section>

        <div className="wizard-footer">
          <div className="wizard-note">
            <strong>Next:</strong> open the run summary and let the selected solver set execute automatically.
          </div>
          <div className="wizard-actions">
            <button className="ghost-button" type="button" onClick=${() => goToStage(0)}>
              Back to Formula Setup
            </button>
            <button className="accent-button" type="button" onClick=${continueFromSolvers}>
              Continue to Run and Summary
            </button>
          </div>
        </div>
      </div>
    `;
  } else if (currentStage === 2) {
    stageContent = html`
      <div className="stage-stack">
        <section className="panel stage-card">
          <div className="panel-head">
            <div>
              <p className="panel-kicker">Step 3</p>
              <h2>Run and summary</h2>
            </div>
            ${activeRun ? html`<${ResultChip} result=${activeRun.result} />` : null}
          </div>

          <div className="summary-mode-row">
            ${compareEligible
              ? html`
                  <div className="summary-mode-toggle" role="tablist" aria-label="Summary mode">
                    <button
                      type="button"
                      className=${`mode-switch-button ${!compareMode ? "active" : ""}`.trim()}
                      onClick=${() => setCompareMode(false)}
                    >
                      Single View
                    </button>
                    <button
                      type="button"
                      className=${`mode-switch-button ${compareMode ? "active" : ""}`.trim()}
                      onClick=${() => setCompareMode(true)}
                    >
                      Compare Mode
                    </button>
                  </div>
                `
              : html`<span className="detail-note">Detailed view</span>`}
            <button className="accent-button compact-action" type="button" onClick=${openTraceStage} disabled=${!runs.length}>
              Explore Trace
            </button>
          </div>

          ${isLoading
            ? html`
                <div className="summary-loading">
                  <div className="spinner" aria-hidden="true"></div>
                  <div>
                    <strong>Running selected solvers</strong>
                    <p>The summary updates automatically as soon as the solver traces are ready.</p>
                  </div>
                </div>
              `
            : null}

          ${runs.length && !compareMode
            ? html`
                <${RunTabs}
                  runs=${runs}
                  activeRunId=${activeRunId}
                  onSelect=${activateRun}
                  prefix="summary"
                />

                <div className="summary-hero">
                  <div>
                    <p className="result-kicker">${activeRun?.family || "SAT solver"}</p>
                    <strong>${activeSolverMeta.name}</strong>
                    <p>
                      ${activeRun
                        ? `${formatRuntime(activeRun.runtime_ms)} across ${activeRun.summary.steps} recorded steps. The full trace is ready for detailed inspection.`
                        : "A completed run is ready for inspection."}
                    </p>
                  </div>
                  <${ResultChip} result=${activeRun?.result || "Pending"} />
                </div>

                <${SummaryMetricsTable} run=${activeRun} />

                <div className="detail-block">
                  <span className="detail-label">Final assignment</span>
                  <div className="math-card compact-math-card">
                    <div className="math-expression assignment-expression">
                      ${formatAssignmentExpression(activeRun?.summary?.final_assignment)}
                    </div>
                  </div>
                </div>

                <${Disclosure} title="Advanced run details">
                  <div className="detail-row">
                    <span>Pure literal steps</span>
                    <strong>${metricValue(activeRun?.summary?.metrics?.pure_literals)}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Conflict analyses</span>
                    <strong>${metricValue(activeRun?.summary?.metrics?.conflict_analyses)}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Restarts</span>
                    <strong>${metricValue(activeRun?.summary?.metrics?.restarts)}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Maximum decision level</span>
                    <strong>${metricValue(activeRun?.summary?.max_decision_level)}</strong>
                  </div>
                </${Disclosure}>
              `
            : null}

          ${runs.length && compareMode
            ? html`
                <div className="comparison-table-wrap">
                  <table className="comparison-table">
                    <thead>
                      <tr>
                        <th>Solver</th>
                        <th>Result</th>
                        <th>Runtime</th>
                        <th>Steps</th>
                        <th>Decisions</th>
                        <th>Propagations</th>
                        <th>Conflicts</th>
                        <th>Backtracks / jumps</th>
                        <th>Learned</th>
                        <th>Restarts</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${runs.map(
                        (run) => html`
                          <tr
                            key=${`compare-${run.solver_id}`}
                            className=${run.solver_id === activeRunId ? "active" : ""}
                            onClick=${() => activateRun(run.solver_id)}
                          >
                            <td>${getRunSolverName(run)}</td>
                            <td>${formatResultLabel(run.result)}</td>
                            <td>${formatRuntime(run.runtime_ms)}</td>
                            <td>${metricValue(run.summary?.steps)}</td>
                            <td>${metricValue(run.summary?.metrics?.decisions)}</td>
                            <td>${metricValue(run.summary?.metrics?.propagations)}</td>
                            <td>${metricValue(run.summary?.metrics?.conflicts)}</td>
                            <td>${metricValue(run.summary?.metrics?.backtracks)} / ${metricValue(run.summary?.metrics?.backjumps)}</td>
                            <td>${metricValue(run.summary?.metrics?.learned_clauses)}</td>
                            <td>${metricValue(run.summary?.metrics?.restarts)}</td>
                          </tr>
                        `
                      )}
                    </tbody>
                  </table>
                </div>

                <div className="comparison-chart-grid">
                  ${comparisonMetrics.map(
                    (metric) => html`
                      <${MetricBarChart}
                        key=${metric.key}
                        runs=${runs}
                        metricKey=${metric.key}
                        label=${metric.label}
                        formatter=${metric.formatter}
                      />
                    `
                  )}
                </div>
              `
            : null}
        </section>

        <div className="wizard-footer">
          <div className="wizard-note">
            <strong>Next:</strong> open the trace explorer to watch the selected run unfold step-by-step.
          </div>
          <div className="wizard-actions">
            <button className="ghost-button" type="button" onClick=${() => goToStage(1)}>
              Back to Solver Selection
            </button>
            <button className="accent-button" type="button" onClick=${openTraceStage} disabled=${!runs.length}>
              Continue to Trace Explorer
            </button>
          </div>
        </div>
      </div>
    `;
  } else {
    stageContent = html`
      <div className="stage-stack">
        <section className="panel stage-card trace-header-card">
          <div className="panel-head">
            <div>
              <p className="panel-kicker">Step 4</p>
              <h2>Trace explorer</h2>
            </div>
            <div className="workspace-status">
              ${activeRun ? html`<${ResultChip} result=${activeRun.result} />` : null}
              <span className="trace-step-count">
                ${currentEvent ? `Step ${currentEvent.step} of ${activeTrace.length}` : "No trace"}
              </span>
            </div>
          </div>

          ${runs.length
            ? html`
                <${RunTabs}
                  runs=${runs}
                  activeRunId=${activeRunId}
                  onSelect=${activateRun}
                  prefix="trace"
                />
              `
            : null}
        </section>

        <section className="panel playback-panel compact-playback">
          <div className="playback-toolbar">
            <label className="speed-select">
              <select value=${playbackSpeed} onChange=${(event) => setPlaybackSpeed(event.target.value)} aria-label="Playback speed">
                ${PLAYBACK_SPEEDS.map(
                  (option) => html`
                    <option key=${option.value} value=${option.value}>${option.label}</option>
                  `
                )}
              </select>
            </label>
          </div>

          <div className="media-controls">
            <button
              className="media-button subtle"
              type="button"
              onClick=${jumpToFirst}
              disabled=${!currentEvent}
              aria-label="Jump to first step"
              title="Jump to first step"
            >
              <${Icon} name="first" />
            </button>
            <button
              className="media-button"
              type="button"
              onClick=${previousStep}
              disabled=${!canStepBackward}
              aria-label="Previous step"
              title="Previous step"
            >
              <${Icon} name="previous" />
            </button>
            <button
              className="media-button play-button"
              type="button"
              onClick=${togglePlayback}
              disabled=${!currentEvent}
              aria-label=${isPlaying ? "Pause playback" : "Play trace"}
              title=${isPlaying ? "Pause playback" : "Play trace"}
            >
              <${Icon} name=${isPlaying ? "pause" : "play"} />
            </button>
            <button
              className="media-button"
              type="button"
              onClick=${nextStep}
              disabled=${!canStepForward}
              aria-label="Next step"
              title="Next step"
            >
              <${Icon} name="next" />
            </button>
            <button
              className="media-button subtle"
              type="button"
              onClick=${jumpToLast}
              disabled=${!currentEvent || !canStepForward}
              aria-label="Jump to last step"
              title="Jump to last step"
            >
              <${Icon} name="last" />
            </button>
          </div>

          ${activeRun
            ? html`
                <div className="slider-row">
                  <input
                    type="range"
                    min="0"
                    max=${Math.max(activeTrace.length - 1, 0)}
                    value=${currentStepIndex}
                    onChange=${(event) => setCurrentStep(Number(event.target.value))}
                  />
                </div>
              `
            : null}
        </section>

        <div className="trace-main-grid">
          <div className="trace-left-column">
            <section className="panel graph-panel main-graph-panel">
              <div className="panel-subhead">
                <div>
                  <h3>Implication graph</h3>
                  <p>Reason-clause edges show exactly which assigned literals forced the next implication.</p>
                </div>
              </div>
              <${ImplicationGraph} currentEvent=${currentEvent} />
              <div className="graph-card-footer">
                <div className="graph-footer-stat">
                  <span>Solver</span>
                  <strong>${activeRunName}</strong>
                </div>
                <div className="graph-footer-stat">
                  <span>Result</span>
                  <strong>${formatResultLabel(activeRun?.result)}</strong>
                </div>
                <div className="graph-footer-stat">
                  <span>Step</span>
                  <strong>${currentEvent ? `${currentEvent.step} / ${activeTrace.length}` : "--"}</strong>
                </div>
                <div className="graph-footer-stat">
                  <span>Assigned</span>
                  <strong>${currentAssignmentCount}</strong>
                </div>
              </div>
            </section>

            <section className="panel timeline-panel elevated-timeline-panel">
              <div className="panel-subhead">
                <div>
                  <h3>Trace timeline</h3>
                  <p>Jump to any recorded event, then use the playback controls for slower reading.</p>
                </div>
              </div>
              ${activeRun
                ? html`
                    <div className="timeline-list compact-timeline elevated-timeline-list">
                      ${activeTrace.map(
                        (event, index) => html`
                          <button
                            type="button"
                            key=${`timeline-${event.step}`}
                            className=${`timeline-item ${index === currentStepIndex ? "active" : ""}`.trim()}
                            onClick=${() => setCurrentStep(index)}
                          >
                            <span className="timeline-step">Step ${event.step}</span>
                            <strong>${prettifyStepType(event.type)}</strong>
                            <p>${event.message}</p>
                          </button>
                        `
                      )}
                    </div>
                  `
                : html`
                    <${EmptyState}
                      title="No timeline yet"
                      body="Run a solver first to populate the step-by-step event list."
                    />
                  `}
            </section>

            <section className="panel assignment-panel prominent-assignment-panel trace-tables-panel">
              <div className="panel-subhead">
                <div>
                  <h3>Trace tables</h3>
                  <p>Assignments, reason clauses, and decision levels stay grouped together for the current step.</p>
                </div>
              </div>
              <div className="trace-table-stack">
                <section className="trace-table-section">
                  <div className="trace-table-section-head">
                    <strong>Assignment table</strong>
                    <span>Current variable values and origins</span>
                  </div>
                  <${AssignmentTable} rows=${assignmentRows} changedVariables=${changedVariables} />
                </section>

                <section className="trace-table-section">
                  <div className="trace-table-section-head">
                    <strong>Reason table</strong>
                    <span>Which clauses forced each propagated literal</span>
                  </div>
                  <${ReasonTable} rows=${reasonRows} />
                </section>

                <section className="trace-table-section">
                  <div className="trace-table-section-head">
                    <strong>Decision level table</strong>
                    <span>Decision depth for each assigned variable</span>
                  </div>
                  <${DecisionLevelTable} entries=${decisionLevelEntries} />
                </section>
              </div>
            </section>
          </div>

          <div className="trace-side-grid">
            <section className="panel current-step-panel">
              <div className="panel-subhead">
                <div>
                  <h3>Partial assignment</h3>
                  <p>See the current formula state under the assignments made so far.</p>
                </div>
              </div>

              ${currentEvent
                ? html`
                    <pre className="paper-view-card compact-code">
${formatPartialAssignmentFormulaView(currentEvent)}
                    </pre>
                  `
                : html`
                    <${EmptyState}
                      title="No partial assignment yet"
                      body="Pick a completed run to populate the partial assignment view."
                    />
                  `}
            </section>

            <section className="panel clause-summary-panel">
              <div className="panel-subhead">
                <div>
                  <h3>Clause breakdown</h3>
                  <p>Every clause stays visible while literal truth values update one step at a time.</p>
                </div>
              </div>
              <${ClauseBreakdown} formulaState=${visibleFormulaState} currentEvent=${currentEvent} />
            </section>
          </div>
        </div>

        <div className="wizard-footer">
          <div className="wizard-note">
            <strong>Navigation:</strong> return to the summary whenever you want the final metrics or compare mode view.
          </div>
          <div className="wizard-actions">
            <button className="ghost-button" type="button" onClick=${openSummaryStage}>
              Back to Run and Summary
            </button>
          </div>
        </div>
      </div>
    `;
  }

  return html`
    <div className="app-shell guided-shell">
      <header className="panel learning-header">
        <div className="header-overview">
          <div className="header-copy">
            <h1>SAT Solver Visualizer</h1>
          </div>
        </div>
      </header>

      <section className="panel stepper-card">
        <div className="stepper">
          ${STAGES.map((stage, index) => {
            const unlocked = stageUnlocked(index);
            const stateClass =
              index === currentStage
                ? "current"
                : index < currentStage
                ? "complete"
                : unlocked
                ? "ready"
                : "locked";
            return html`
              <button
                type="button"
                key=${stage.id}
                className=${`step-node ${stateClass}`.trim()}
                onClick=${() => goToStage(index)}
                disabled=${!unlocked && index > currentStage}
              >
                <span className="step-index">${index + 1}</span>
                <span className="step-copy">
                  <strong>${stage.title}</strong>
                  <small>${stage.helper}</small>
                </span>
              </button>
            `;
          })}
        </div>
      </section>

      ${validationError
        ? html`
            <section className="panel alert-panel error-panel">
              <strong>Something needs attention</strong>
              <p>${validationError}</p>
            </section>
          `
        : null}

      <main className="guided-main">${stageContent}</main>
    </div>
  `;
}

try {
  const mountNode = document.getElementById("app");
  if (!mountNode) {
    throw new Error("Could not find #app mount node.");
  }

  if (typeof ReactDOM.createRoot === "function") {
    ReactDOM.createRoot(mountNode).render(html`<${App} />`);
  } else if (typeof ReactDOM.render === "function") {
    ReactDOM.render(html`<${App} />`, mountNode);
  } else {
    throw new Error("ReactDOM did not expose createRoot() or render().");
  }
} catch (error) {
  showBootError(error);
}
