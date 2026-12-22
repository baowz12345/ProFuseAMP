# ProFuseAMP

Code, descriptors, stored out-of-fold predictions and manuscript sources for

> **ProFuseAMP, a fusion of profile and protein language model posteriors for antimicrobial
> peptide source prediction**

The task is six-way classification of antimicrobial peptides by the organism they come from,
plant, bacteria, human, amphibian, insect or other animal, on the APD6 release. The claim is
narrow and is worth stating exactly. On one fixed split and one fixed learner panel, a frozen
650M protein language model and a position-specific profile, fused at the posterior level with
equal weights, reach 0.8533 out-of-fold accuracy where the handcrafted 532-column descriptor
reaches 0.8131. Most of the gain is representation. The fusion adds 0.76 points on top of its
stronger single view and is the only configuration in the study that clears its own best
component on a paired test.

Every number in `results/` was written by a script in `code/`, from the matrices in `data/`,
and every row of the table below names the file it was read from. The compiled manuscript is
`manuscript/ProFuseAMP_manuscript_v19.pdf`, 77 pages, with the editable Word source beside it.

## 1. Headline numbers

Ten grouped folds, 3,259 sequences, identical splits everywhere, so any two rows can be
compared with a paired McNemar test on identical peptides. Accuracy, macro-F1 and F1 on the
human class are out-of-fold.

| Configuration | Acc. | mF1 | F1 (human) | Read from |
|---|---|---|---|---|
| **ProFuseAMP**, equal-weight posterior fusion of the profile and the 650M encoder | **0.8533** | **0.7823** | 0.4085 | `results/results_late_fusion.json` (`LATE_PE`) |
| ESM-2 650M alone, four-learner soft voting | 0.8457 | 0.7766 | **0.4303** | `results/results_plm_ESM2_650M.json` |
| PSSM profile, three iterations, four segments | 0.8217 | 0.7501 | 0.4083 | `results/results_plm_pssm_it3_s4.json` |
| Handcrafted 532-D block | 0.8131 | 0.7326 | 0.3426 | `results/results_plm_HAND532.json` |
| Six-way ensemble of the reference study, 532-D | 0.8134 | — | — | `results/results_bin.json` (`reference_multiclass`) |
| Six one-vs-rest units, same four learners | 0.8165 | 0.7352 | — | `results/results_bin.json` (`A_OvR`) |
| Five-node class hierarchy, hard routing | 0.7987 | 0.7149 | — | `results/results_bin.json` (`C_Hier`) |
| Same hierarchy behind a confidence gate, tau 0.65 | 0.8171 | 0.7377 | — | `results/results_bin.json` (`C+CGHR_tau0.65`) |
| Twelve-learner grid, best under one-vs-rest, XGBoost | 0.8220 | 0.7420 | 0.3767 | `results/results_grid_summary.json` |
| Late fusion of stored posteriors, weighted sweep | 0.8564 | — | — | `results/results_late_fusion.json` (`LATE_HPE_SWEEP`) |
| Structure-aware late fusion, 24-D geometric block | 0.8512 | — | — | `results/results_struct_late.json` |
| CNN + LSTM + attention + residual template | 0.7837 | — | — | `results/results_clar_reg.json` |

The released model is the row in bold. Its full metric set, all computed from the stored
out-of-fold predictions, is accuracy 0.8533, macro-F1 0.7823, balanced accuracy 0.7621,
Cohen's kappa 0.8058, MCC 0.8075, macro-AUC 0.9634, macro-PR-AUC 0.8486 and G-mean 0.7192.

Per-node behaviour of the hierarchy is in `results/results_nodes.json`. The root node, the one
that decides who leaves the tree, is the least accurate of the five at 0.8788 with a positive
recall of 0.7825, and the five nodes average 0.9338 while the assembled chain reaches 0.7987.

Three findings the code supports and the paper states plainly. Decomposition redistributes
error rather than removing it, which is why a gated hierarchy restores parity with the flat
soft-voting ensemble and never overtakes it. The human class is not learnable from these
descriptors, with 91 of 154 sequences pulled into other animal by the flat ensemble. And gains
from structure or from language models survive only at the posterior level, not when the
features are concatenated.

## 2. Repository layout

```
setup_paths.py     rewrite the absolute working directory baked into every script
README.md          this file
requirements.txt   the environment as it was actually run
CITATION.cff       metadata for a Zenodo archive
code/              90 scripts, numbered by stage, indexed in code/README.md
data/              benchmark table and stored feature matrices, described in data/README.md
results/           85 per-configuration JSON and CSV files, including per-sequence predictions
figures/           figure sources grouped by the panel they feed
manuscript/        manuscript text modules, build steps, figure sources, the compiled PDF
```

`code/README.md` maps every script to its purpose and to the files it writes. Inline
docstrings are a mix of English and Chinese, written as the experiments were run. The index in
`code/README.md` is the English authority on what each script does.

## 3. Quick start

```bash
git clone https://github.com/baowz12345/ProFuseAMP.git
cd ProFuseAMP
pip install -r requirements.txt
python setup_paths.py --root "$(pwd)"
```

On Windows the last line is `python setup_paths.py --root %cd%`. The helper rewrites the single
path assignment at the top of every script and mirrors `data/` and `results/` into the
repository root, which is where the scripts expect to find their inputs.

Three commands reproduce the core of the paper, minutes each on five threads.

```bash
python code/97_late_fusion.py     # posterior fusion on stored predictions -> results_late_fusion.json
python code/22_binary_decomp.py   # one-vs-rest, the hierarchy, the gate, the tau sweep -> results_bin.json
python code/34_stats.py           # McNemar and bootstrap statistics on those predictions
```

The longer runs, in the order they were executed.

```bash
python code/52b_worker.py ESM2_650M                            # needs the embeddings, see data/README.md
python code/76_pssm_sweep.py                                   # PSI-BLAST iterations x segments
python code/100_grid.py && python code/101_grid_summary.py      # twelve learners x three structures
python code/105_node_ens3.py                                   # ten per-node assemblies
python code/13_feature_selection_ablation.py                    # descriptor-block sweep
python code/120_supp_calib.py                                   # NLL, Brier, ECE, temperature
python code/121_supp_error_flow.py                              # where the human class goes
```

## 4. Protocol, in one paragraph

Ten-fold `StratifiedGroupKFold(shuffle=True, random_state=42)` grouped by `cluster_id`, so
near-duplicate peptides never straddle a train and test boundary. Standardisation is fitted on
the training fold only. Unless a script says otherwise the four base learners are random forest
(400 trees, `min_samples_leaf=2`, balanced), gradient boosting (400 rounds, depth 6, learning
rate 0.05), logistic regression (C = 1, balanced) and an RBF support vector machine (C = 10,
balanced, `probability=True`), combined by soft voting. Every configuration writes the
out-of-fold posterior of every sequence to disk, and that file is what makes the paired tests
possible. Late fusion reads those stored posteriors and trains nothing.

Two reproducibility details that cost time. The twelve-learner grid reproduces the published
hierarchy row only with five threads, ten threads change the tie-breaking and the accuracy. And
folding runs in bf16, because fp16 raises NaNs in this ESMFold build.

## 5. Environment

Python 3.10 or newer, developed on 3.13. Versions actually used are `numpy 2.5`, `scipy 1.18`,
`scikit-learn 1.9`, `xgboost 3.4`, `pandas 3.0`, `matplotlib 3.11`, `seaborn 0.13`,
`umap-learn 0.5`, `shap 0.52`, `biopython 1.88`, `torch 2.6` with CUDA 12.4,
`transformers 5.17`, `python-docx 1.2`, `python-pptx 1.0` and `pywin32`, which is needed only for
PDF export and slide rendering. The folding arm ran on a 6 GB RTX A2000, one sequence at a time.
Everything else runs on CPU.

## 6. Data

Sequences come from the APD6 release at <https://aps.unmc.edu/downloads>, filtered to six
source labels with a minimum length of five residues. Class counts are amphibian 1,109, other
animal 924, bacteria 408, insect 396, plant 268 and human 154, which is 3,259 rows in 3,089
redundancy clusters and a 7.2 to 1 imbalance between the largest and the smallest class.
`code/01_build_dataset.py` rebuilds the table from the raw FASTA files, which are not
redistributed here. Cite APD6 if you use the sequences. `data/README.md` lists every stored
matrix, its shape and its row-order contract.

## 7. Manuscript and figure sources

`manuscript/` holds the text of the paper as data rather than as a binary. `content_a.py`,
`content_b.py` and `content_c.py` are lists of `(kind, text)` tuples covering every section,
table caption and figure caption, and `build_v1.py` assembles them into a Word file on top of a
template that carries the styles, the tables and the equation images.

The build steps are incremental by design, `build_v1` to `build_v16`, and each one names the
version it reads and the version it writes. They are shipped because they are the exact
operations that produced the submitted file, and because a reviewer asking how a particular
number or sentence entered the manuscript can follow the chain. They are not a one-command
rebuild, the intermediate `.docx` files between v1 and v16 are not redistributed, so a fresh
clone reproduces the text but not the byte-identical document. Versions v17 to v19 are language
and structure revisions that leave every number unchanged, so the build chain still ends at v16
and `ProFuseAMP_manuscript_v19.docx` is the typeset of record.

`manuscript/figures/` holds the rendered panels under the numbering that preceded the v19
renumbering, so a file name and the figure number in the paper need not agree.
`manuscript/figures_src/` holds the drawing code for the model diagram, the graphic abstract,
the instrument map and the per-class heatmap. `manuscript/pptx/` holds the `python-pptx` toolkit
that rebuilds six of the figures as native, editable PowerPoint objects instead of bitmaps, and
the COM script that renders those slides back to PNG for proofing.

## 8. What is not here

Fine-tuned encoders, one-vs-one and error-correcting output codes, and a trained structural
branch are discussed as future work and were never fitted. Raw APD6 FASTA files, the protein
language model embeddings and the folded PDB files are not redistributed, for the reasons in
`data/README.md`. The 1,135-dimensional reference ensemble is a published value inherited from
the earlier study, it carries no stored per-sequence predictions here, which is why it anchors
the scale but never enters a paired test.

## 9. Citation

```bibtex
@article{profuseamp,
  title   = {ProFuseAMP, a Fusion of Profile and Protein Language Model Posteriors for
             Antimicrobial Peptide Source Prediction},
  author  = {[Author One] and [Author Two] and [Author Three]},
  journal = {[Journal]},
  year    = {2026},
  note    = {Manuscript under review}
}
```

The same metadata is in `CITATION.cff`, which Zenodo reads directly.

## License

MIT for the code. The sequence data keeps the terms of the APD6 distribution.
