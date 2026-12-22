# ProFuseAMP
ProFuseAMP is a fusion model for antimicrobial peptide source prediction.
# Code map

Ninety scripts, numbered by the stage they belong to and not by importance. Each one is
standalone: it reads matrices from the repository root, prints progress, and writes a
`results_*.json`, an `.npy` or a figure. No pipeline script imports another, so any single
one can be run on its own once its inputs exist.

Two things are required before anything runs.

1. `setup_paths.py`, at the repository root, rewrites the absolute path that every script
   carries on its first lines (`B = r"..."` or `BASE = r"..."`) and mirrors `data/` and
   `results/` into the root, where the scripts look for their inputs.
2. The split is `StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)` grouped
   by `cluster_id`. Any script that reports a number the paper quotes uses this split.

Inline docstrings are a mix of English and Chinese, written as the experiments were run.
This file is the English index.

The Writes column names what a script produces, not where the shipped copy lives. Scripts write
into the repository root, the shipped copies are collected in `results/`, and `setup_paths.py`
mirrors `results/` back to the root so that both layouts resolve. A few outputs are diagnostics
that are regenerated rather than shipped, the probe, cost and metrics tables of Stage 12 in
particular.

## Stage 0 — setup, at the repository root

| Script | What it does |
|---|---|
| `setup_paths.py` | Rewrite the hard-coded working directory in every script, then expose `data/` and `results/` at the root. `--dry-run` previews, `--root` sets the target |

## Stage 1 — benchmark and descriptors

| Script | What it does | Writes |
|---|---|---|
| `01_build_dataset.py` | Parse the APD6 source files into the six-class table with a label priority (human > amphibian > insect > bacteria > plant > other animal), then assign redundancy clusters | `dataset_multi_class.csv`, `dataset_weak.csv` |
| `02_features.py` | The 532-D handcrafted block, amino-acid composition + dipeptide + peptide descriptors + physicochemical scalars | `features.npy`, `feature_names.json` |
| `70_build_subst.py` | BLOSUM62 and PAM250 substitution-spectrum descriptors | `feat_blosum*.npy`, `feat_pam*.npy` |
| `74_build_subst_all.py` | Six substitution matrices crossed with four segment counts | `feat_*_s*.npy` |
| `72_pssm_build.py` | A real PSSM, PSI-BLAST against Swiss-Prot over three iterations, reduced to 100 columns | `feat_pssm_*.npy` |
| `76_pssm_sweep.py` | The PSI-BLAST iteration x segment sweep behind the parameter table | `feat_pssm_*.npy` |
| `84_fill_pssm.py` | Fallback for short peptides PSI-BLAST cannot profile, filled with the BLOSUM62 descriptor at the same segment count | patched PSSM matrices |
| `50_esm_extract.py` | ESM-2 mean-pooled embeddings | `plm_esm2_*.npy` |
| `51_plm_extract.py` | Other protein language models, same pooling | `plm_*.npy` |
| `51b_esmc_extract.py` | ESM-C 300M, with a self-built mask | `plm_esmc_300m.npy` |

The PLM matrices and the raw PSSMs are not redistributed, see `data/README.md`.

## Stage 2 — representations under a fixed learner panel

| Script | What it does | Writes |
|---|---|---|
| `03_train_eval.py` | The baseline protocol, in-fold three-layer feature selection, ten-fold CV, single learners and soft voting, with the full metric set and the significance tests | `metrics_all.csv` |
| `52_repr_bench.py` | One representation scored by the identical four-learner panel on the identical folds | `results_plm_<tag>.json` |
| `52b_worker.py` | The single-configuration worker behind 52, parallel and resumable | `results_plm_<tag>.json` |
| `16_more_models.py` | Ten further learners (ExtraTrees, AdaBoost, GBM, HistGB, Bagging, Stacking, kNN, NB, LDA, QDA) under the same protocol | `results_more_models.json`, `more_models_comparison.csv` |
| `11_deep_features.py` | Five deep representations, autoencoder on k-mer counts, 1-D CNN, BiLSTM, transformer, hybrid | `feat_deep_*.npy`, `results_dl.json` |
| `53_deep_tabular.py` | The tabular architectures of 2021 onward, FT-Transformer and SAINT in PyTorch, plus TabPFN | `results_deep.json` |
| `17_plot_more_models.py` | Horizontal bar panel for the extended learner comparison | `figures/17_*` |

## Stage 3 — decision structures

| Script | What it does | Writes |
|---|---|---|
| `35_multiclass_ens.py` | The six-way reference, 532-D with the four learners and soft voting on the same folds | `results_mc532.json` |
| `22_binary_decomp.py` | **the script behind `results_bin.json`**, six one-vs-rest units, the five-node hierarchy with node-scoped classifiers and hard routing, the confidence gate and its tau sweep | `results_bin.json` |
| `22_ovr_hier.py` | An earlier variant that multiplies globally trained node probabilities. Kept as a diagnostic, it does not reproduce `C_Hier` because its branch is inverted | `results_ovr_hier.json` |
| `23_clar_amp.py` | Sequence model, two-layer CNN + LSTM + attention with a residual path into the 532-D block, and the gated hierarchy sweep | `results_clar*.json` |
| `100_grid.py` | One cell of the 3 x N grid, three decision structures crossed with twelve learners | `results_grid_<scheme>.json` |
| `101_grid_summary.py` | Grid summary, paired tests, fold wins | `results_grid_summary.json` |
| `102_fig_grid.py` | Grid heatmap | `figures/` |
| `107_metrics.py` | Complete the metric family from stored out-of-fold predictions, without retraining | `metrics_all.csv` |

## Stage 4 — what happens inside a node

| Script | What it does | Writes |
|---|---|---|
| `32_node_stats.py` | Per-node sample counts, class balance and node accuracy, recovered from the final hierarchical prediction | `results_nodes.json` |
| `103_node_ens.py` | A fixed panel versus an ensemble placed at one node | `results_node_ens.json` |
| `104_node_ens2.py` | Per-node heterogeneous ensembles, members chosen by inner CV so the test fold never picks the model | `results_node_ens2.json` |
| `105_node_ens3.py` | Ten per-node assemblies, stacking, accuracy-ordered relay, prefix merge, pooling, member pool extended to six learners | `results_node_ens3.json` |
| `113_fig_ens.py` | Node-assembly figure (accuracy and G-mean) and the feature-block relay figure | `figures/` |

## Stage 5 — descriptor blocks, selection and relay

| Script | What it does | Writes |
|---|---|---|
| `13_feature_selection_ablation.py` | In-fold deep-feature cache plus twenty descriptor blocks alone and in combination, three feature sets crossed with four selection strategies | `results_fs.json` |
| `14_plot_fs.py` | Feature-selection ablation heatmap | `figures/18_fs_ablation.png` |
| `106_feat_rank.py` | Rank blocks, then columns, and score every prefix length, the relay that ends in the terminal subset | `results_feat_rank.json` |
| `109_feat_metrics.py` | Complete the metric family for the key feature sets and store their predictions for reuse | `results_feat_metrics.json` |
| `110_relay463.py` | Metric family for the 463-D relay terminal, merged with the 450-D and 532-D rows | `results_relay463.json` |
| `111_pairs.py` | The paired McNemar tests between assemblies and between descriptor prefixes, printed as a table | console |
| `112_export_csv.py` | Flatten both metric sets into one long table for the manuscript | `*_table.csv` |

## Stage 6 — further modalities and fusion

| Script | What it does | Writes |
|---|---|---|
| `19_multimodal_features.py` | Complementary blocks, TPC with in-fold PCA, gapped dipeptide, type-I pseudo amino acid, secondary-structure propensity, k-mer SVD, AAindex panel, evaluated under the same split | `feat_mm_*.npy`, `results_mm.json` |
| `20_graph_modal.py` | Terminal asymmetry and spectral energy blocks, a k-NN peptide graph with label spreading, a two-layer GCN | `results_graph.json` |
| `21_cross_model_assoc.py` | CCA between feature families, silhouette after PCA, error overlap between configurations, per-class error counts | `results_assoc.json` |
| `95_fusion_worker.py` | Early fusion, concatenation with per-modality standardisation, one combination per call | `results_plm_<tag>.json` |
| `96_gate_fusion.py` | Attention-gated fusion with sample-level modality weights | `results_plm_<tag>.json` |
| `97_late_fusion.py` | Posterior-level fusion on stored predictions, equal weights and the weighted sweep | `results_late_fusion.json` |
| `98_stats_fusion.py` | Paired tests between fusion variants and their best single component | `results_s1.json` |
| `99_fig_fusion.py` | Fusion comparison and the gated weights broken down by class | `figures/` |

## Stage 7 — predicted structure as a descriptor source

| Script | What it does | Writes |
|---|---|---|
| `82_fold_struct.py` | ESMFold in bf16, one sequence at a time, resumable | `fold_pdb/` |
| `82b_fold_batch.py` | Batched by length bucket, five to eight times faster | `fold_pdb/` |
| `84_struct_npy.py` | Reduce folded coordinates to the 24 geometric descriptors, aligned to the dataset row order | `feat_struc_af.npy`, `struct_meta.json` |
| `85_struct_worker.py` | The structure descriptor under the fixed learner panel | `results_plm_<tag>.json` |
| `86_struct_late.py` | Posterior fusion of structure with the handcrafted and PLM posteriors, from stored predictions | `results_struct_late.json` |
| `87_dimred_struct.py` | Adds the structural descriptor to the projection audit, same protocol as 60, and merges the result into the stored statistics | `dimred_v2_stats.json` |
| `88_struct_figs.py` | One refolded peptide per class with the C-alpha trace coloured by pLDDT, and the UMAP map of the structural descriptors | `figures_struct/st01_structs.png` |

## Stage 8 — projections

| Script | What it does | Writes |
|---|---|---|
| `54_dimred.py` | Projection and its quantitative audit | `dimred_stats.json` |
| `60_dimred_v2.py` | Five projections x five representations, with silhouette, 10-NN accuracy, trustworthiness and local purity | `dimred_v2_stats.json` |
| `60b_dr_figs.py` | Projection panels, metric panel, per-class purity, the human-class zoom | `figures_dr/` |
| `60c_dr_figs_clear.py` | The same panels in a separation-friendly palette | `figures_dr/` |

## Stage 9 — interpretability

| Script | What it does | Writes |
|---|---|---|
| `05_interpret.py` | Random forest and XGBoost refit on the terminal subset, SHAP beeswarm and bar, importance comparison | `shap_top_features.json`, figures |
| `27_attn_dump.py` | Train regularised fold 1 and export per-sample attention weights | `attn_*.npz` |
| `30_fig_attn.py` | Class-mean attention profile and the position heatmap for amphibian and human | `figures_bin/` |
| `31_attr_dump.py` | Input x gradient attribution on the descriptor branch of the same fold | `attr_*.npz` |

## Stage 10 — statistics

| Script | What it does | Writes |
|---|---|---|
| `34_stats.py` | Every statistic the paper quotes, from the stored predictions | `paper_stats.json` |
| `34_stats2.py` | Sample-level alignment across the two studies and the McNemar tests between them | `paper_stats2.json` |

## Stage 11 — cross-modal association

| Script | What it does | Writes |
|---|---|---|
| `xmod_rep.py` | Agreement between representations, CKA, RV coefficient, CCA, neighbourhood consistency, per-class alignment | `crossmodal_rep.json` |
| `xmod_model.py` | Agreement between fitted models, prediction agreement, error overlap, class geometry | `crossmodal_model.json` |
| `xmod_task.py` | Task alignment per modality, block-kernel CKA against the label kernel, kernel 1-NN leave-one-out accuracy, within-class against between-class similarity | console |
| `xmod_mantel_cluster.py` | Mantel test on cluster-resampled distance matrices, which avoids the pseudo-replication of a sample-level permutation | `crossmodal_mantel_cluster.json` |

## Stage 12 — supplementary experiments

| Script | What it does | Writes |
|---|---|---|
| `120_supp_calib.py` | Probability calibration for the six-way ensemble and the one-vs-rest committee, NLL, Brier, ECE, cross-fitted temperature | `supp_calib.json`, `supp_calib.npz` |
| `125_supp_calib_hierfix.py` | Repairs the leaf mapping in the hierarchical arm of 120, whose two branches were swapped, and reruns only that arm | patched `supp_calib.*` |
| `126_hier_mapping_probe.py` | Rebuilds both candidate mappings from hand-computed node probabilities and reports which one reproduces 0.7987 | `hier_probe.json` |
| `127_supp_hier_scope.py` | Rebuilds the hierarchical posterior with node-scoped classifiers, adds its calibration and imbalance columns, confirms the hard-route accuracy | patched `supp_calib.*`, `supp_imbalance.json` |
| `121_supp_error_flow.py` | Where the human class goes, confusion flow plus physicochemical profile with Mann-Whitney tests, no training | `supp_error_flow.json` |
| `122_supp_learning_curve.py` | Learning curves at fifteen, thirty-five, sixty and one hundred percent of training clusters, sampled by cluster | `supp_learning_curve.json` |
| `133_supp_lc_hier.py` | Adds the hierarchical arm to the learning curve with the identical subsampling sequence | `supp_learning_curve.json` |
| `123_supp_imbalance.py` | Threshold moving by coordinate ascent with cross-fitting, prior correction, cluster-level random over-sampling | `supp_imbalance.json` |
| `128_supp_cost.py` | Fit and predict time and model size per fold for the three structures, after a warm-up run | `supp_cost.json` |
| `129_supp_metrics3.py` | Threshold-free metric family for the three structures plus the normalised confusion panel | `supp_metrics3.json in the working directory`, `figures_cmp/supp_confusion3.png` |
| `131_supp_seedstab.py` | Fold-seed stability, the same three structures with the fold seed set to 7 and 2026 | `supp_seedstab.json` |
| `134_seedstab_summary.py` | Post-processes the seed milestones, direction of change, range, and backfills the supplementary table | patched `results_supp_table3.csv` |
| `132_build_supp_table.py` | Collates the three-structure supplementary table | `results_supp_table3.csv` |
| `124_queue_runner.py` | Runs the supplementary jobs in sequence so two heavy experiments never compete for CPU | `supp_runner.log` |

## Stage 13 — figure scripts

| Script | Panel |
|---|---|
| `04_plots.py` | Class and length distributions, composition heatmap, correlation heatmap, projections, confusion, ROC and PR, learner comparison |
| `29_figs_res.py` | Result panels in English |
| `39_figs_res.py` | Nine-configuration bars and the tau sweep under the regularised configuration |
| `26_figs_bin.py` | Structural panels for the decomposition part |
| `36_figs_design.py` | Research design, the cascade and the human-class flow |
| `12_plot_dl.py` | Deep-feature comparison |

## Stage 14 — utilities behind quoted numbers

| Script | What it does |
|---|---|
| `pull_perclass.py` | The nine-configuration x six-class F1 matrix from stored predictions |
| `pull_human.py` | Overall accuracy against human-class F1 across nine configurations |
| `measure11.py` | Recomputes the eleven values quoted in Section 3 |
| `flatten_hier_cal.py` | Flattens the nested hierarchical block of `supp_calib.json` to the key layout the other two structures use |

## Conventions

- Seeds are fixed at 42 wherever a learner is stochastic.
- The four base learners are identical across the three decision structures, which is what
  makes the comparison a comparison of label geometry. Random forest 400 trees with
  `min_samples_leaf=2` and balanced weights, XGBoost 400 rounds at depth 6 and learning rate
  0.05 with subsample and column sample 0.8, logistic regression at C = 1 with balanced
  weights, RBF support vector machine at C = 10 with Platt scaling. Anything that breaks
  this rule is a bug, and two that did are documented in the paper, the leaf mapping in the
  hierarchy and the thread count in the appendix.
- Long runs print elapsed seconds and are safe to background. The JSON on disk is the
  authoritative result, not the console.
- The released model is `LATE_PE` in `results/results_late_fusion.json`, the posterior of the
  650M encoder committee averaged with the posterior of the profile committee at equal
  weight, with no fitting on the stored predictions.
