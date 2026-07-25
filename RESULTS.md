# Bounded aggregate result

## Question

Does camera-derived heart-rate error differ across aggregate skin-tone groups in the
evaluated cross-dataset setting?

## Protocol

- Source data and model weights were obtained separately under their own terms.
- Lighting and motion were held fixed for the reported comparison.
- The evaluated model was not trained on the target evaluation records.
- Mean error, median error, and waveform fidelity were considered together.
- Per-subject rows were retained locally and were not published.

## Result

The darker-skin aggregate performed worse across the reported error and signal-fidelity
checks. The direction was consistent across the evaluated source conditions.

## Limitations

- Absolute accuracy was weak in all evaluated groups.
- The darker-skin group was small.
- The result covers a stationary slice and does not establish motion robustness.
- Cross-dataset behavior can vary materially with model and preprocessing choices.
- The result is a fairness warning, not a stable population effect-size estimate.

## Interpretation

Systems using camera-derived physiological estimates should evaluate error by relevant
skin-tone groups and should abstain when evidence quality is inadequate. This result does
not select a production model, threshold, mitigation, or next experiment.

## Reproduction boundary

The public scorer can regenerate aggregate summaries for researchers who hold lawful
access to the required data and weights. Raw files, feature caches, weights, and
subject-linked outputs must remain outside commits and release archives.
