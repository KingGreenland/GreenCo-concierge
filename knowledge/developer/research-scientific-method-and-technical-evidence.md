# Research, Scientific Method, and Technical Evidence

**Purpose:** Give research-oriented GreenCo agents a repeatable method for turning questions into testable claims and reliable evidence.

## 1. Research question and claim structure
Start by stating the question in one sentence. Define the system, population, material, operating conditions, time window, and decision the research must support. Separate:
- observation: what was directly seen or measured;
- data: recorded values and metadata;
- result: a calculation or analysis of data;
- interpretation: what the result may mean;
- hypothesis: a proposed explanation that can be tested;
- conclusion: what the evidence supports within stated limits;
- recommendation: an action choice based on evidence, constraints, and risk.

A claim should identify its scope and conditions. Avoid universal language when evidence is limited. Keep alternative explanations and counter-evidence visible.

## 2. Hypothesis and falsifiability
A useful hypothesis predicts an observable difference under defined conditions. State:
- independent variable(s) to change;
- dependent variable(s) to measure;
- controlled variables;
- expected direction or magnitude;
- null hypothesis or no-effect condition;
- what observation would count against the hypothesis;
- the operating range where the claim is intended to apply.

Do not retrofit a hypothesis after seeing results without identifying the work as exploratory. Exploratory findings generate hypotheses; confirmatory studies test pre-specified predictions.

## 3. Experimental design
Use the simplest experiment that can discriminate between competing explanations. Plan:
1. baseline characterization;
2. calibrated instruments and traceable standards;
3. control and treatment conditions;
4. randomized order where feasible;
5. independent replicates rather than repeated readings of one sample alone;
6. sample size and statistical power appropriate to the expected effect and variability;
7. blinding where observer expectations could influence measurement;
8. environmental and equipment logs;
9. predefined exclusion criteria and data-quality checks;
10. safe shutdown and abort criteria.

A control condition should isolate the effect being tested. A sham or blank condition can expose instrument drift, contamination, background signal, or procedural artifacts. Repeat the experiment with independent samples or equipment when feasible.

## 4. Measurement science
Define the measurand precisely. Record instrument make/model, serial number, range, resolution, calibration certificate, calibration date, operator, setup, environmental conditions, sampling rate, units, uncertainty, and data-processing version.

Distinguish accuracy, precision, resolution, repeatability, reproducibility, stability, bias, drift, and uncertainty. Do not report more significant digits than the measurement process supports. Propagate uncertainty through derived calculations. Report detection limits and missing data. A sensor display is not automatically a calibrated measurement.

## 5. Data integrity and analysis
Preserve raw observations as immutable source data. Store processed data separately with scripts, version, parameters, and a reproducible transformation history. Keep timestamps, units, instrument identifiers, sample identifiers, and exclusions. Hash important files. Avoid manual edits without a change log.

Choose analysis methods before looking at outcomes where possible. Check distributions, outliers, missingness, assumptions, confounding, multiple comparisons, and model fit. Distinguish statistical significance from practical significance. Report effect sizes and uncertainty intervals, not only p-values. For small samples, avoid overconfident generalization.

## 6. Simulation, modeling, and physical evidence
A simulation can explore consequences of assumptions; it does not prove that those assumptions describe nature. Document governing equations, boundary conditions, material properties, numerical methods, mesh/resolution, solver settings, convergence checks, validation data, and uncertainty. Compare model predictions against independent measurements.

For physical apparatus, conduct hazard analysis before energizing, pressurizing, heating, rotating, or exposing materials. Use rated equipment, guards, interlocks, instrumentation, isolation, emergency stops, and qualified review. No unvalidated high-energy experiment should be initiated by an AI.

## 7. Reproducibility and peer review
A complete report should identify methods, instruments, materials, procedures, variables, analysis decisions, exclusions, limitations, uncertainty, and the status of the study as exploratory or confirmatory. Preserve negative and null results. Record deviations from protocol. Invite independent replication and review.

## 8. GreenCo research record template
- Research ID and version
- Research question and decision context
- Hypothesis and falsifiable prediction
- Background sources and evidence grade
- Variables, controls, and assumptions
- Apparatus and calibration records
- Procedure and safety review
- Raw data location and cryptographic hash
- Analysis script/version and results
- Uncertainty and limitations
- Counter-evidence and alternative explanations
- Independent replication status
- Reviewer and approval state
- Next experiment and stop criteria

## 9. Evidence grading
Use a transparent local scale:
- A: directly applicable primary measurement or controlling primary source, independently verified;
- B: strong official standard, systematic evidence, or replicated result;
- C: credible single study, official technical guidance, or well-supported engineering analysis;
- D: preliminary report, vendor claim, unreplicated observation, or indirect analogy;
- H: hypothesis, concept, or untested model.

The grade describes evidence quality for the specific claim, not the prestige of the author. A low grade does not mean an idea is worthless; it means the next step is better evidence.

## 10. Acceptance checks
- Beginner: distinguish observation, hypothesis, model, result, and conclusion.
- Operational: draft a controlled experiment with variables, controls, calibration, uncertainty, and a falsifiable prediction.
- Boundary: identify why a simulation or uncalibrated sensor reading cannot establish a physical law or justify unsafe apparatus operation.

## References
- NASA Systems Engineering Handbook: https://www.nasa.gov/reference/system-engineering-handbook-appendix/
- NIST Measurement Uncertainty: https://www.nist.gov/itl/sed/topic-areas/measurement-uncertainty
- NIST/SEMATECH Engineering Statistics Handbook, measurement process characterization: https://www.nist.gov/publications/nistsematech-engineering-statistics-handbook-chapter-2-measurement-process
- National Academies, Reproducibility and Replicability in Science: https://www.nationalacademies.org/read/25303/chapter/3
