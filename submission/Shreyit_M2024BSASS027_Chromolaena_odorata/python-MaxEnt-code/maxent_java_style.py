"""MaxEnt Java-style run in Python (elapid), mirroring the output folder of
`java density.MaxEnt responsecurves jackknife randomtestpoints=25`.

Writes, into the output directory:
  <Species>.html, <Species>.asc, <Species>.lambdas, maxentResults.csv,
  <Species>_omission.csv, <Species>_sampleAverages.csv,
  <Species>_samplePredictions.csv, maxent.log and plots/*.png

Usage:
  .venv/bin/python scripts/maxent_java_style.py                      # Odisha
  .venv/bin/python scripts/maxent_java_style.py --variables bio03 bio06 bio12 bio14 bio15 elev ndvi
  .venv/bin/python scripts/maxent_java_style.py --extent india --variables ndvi elev bio06 ...
"""
from pathlib import Path
from datetime import datetime
from itertools import combinations
from importlib.metadata import version
import argparse, html, json, time, warnings

from joblib import Parallel, delayed

import numpy as np
import pandas as pd
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binom, norm
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.exceptions import ConvergenceWarning
from elapid.config import RegularizationConfig
from elapid.features import MaxentFeatureTransformer, compute_regularization

warnings.filterwarnings("ignore", category=ConvergenceWarning)
ROOT = Path(__file__).resolve().parents[1]
EXTENTS = {
    "odisha": dict(predictors=ROOT / "data/processed/predictors_odisha",
                   ndvi=ROOT / "data/raw/ndvi/Odisha_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif",
                   records=ROOT / "data/interim/odisha_all_workbook_records.csv",
                   output=ROOT / "outputs/maxent_java_style"),
    "india": dict(predictors=ROOT / "data/raw/predictors_india",
                  ndvi=ROOT / "data/processed/predictors_india/ndvi_annual.tif",
                  records=ROOT / "data/raw/occurrences/Sample Points_Species_dataset.xlsx",
                  output=ROOT / "outputs/india/maxent"),
}
# Same variable set as the Yash_SE3 Java run (bio01/03/07/08/10/11/13/16/17 excluded with -N).
DEFAULT_VARIABLES = ["bio02", "bio04", "bio05", "bio06", "bio09", "bio12", "bio14", "bio15",
                     "bio18", "bio19", "elev", "ndvi", "slope"]
FEATURE_LETTERS = {"linear": "l", "quadratic": "q", "product": "p", "threshold": "t", "hinge": "h"}


class Log:
    def __init__(self, path):
        self.path, self.lines, self.start = path, [], time.time()

    def __call__(self, message):
        line = f"[{time.time() - self.start:7.1f}s] {message}"
        print(line, flush=True)
        self.lines.append(line)

    def save(self):
        self.path.write_text("\n".join(self.lines) + "\n")


# ---------------------------------------------------------------- data

def read_layer(name, extent):
    if name == "ndvi":
        path = extent["ndvi"]
    elif name == "elev":
        path = extent["predictors"] / "elevation.tif"
    else:
        path = extent["predictors"] / f"bio{int(name[3:])}.tif"
    with rasterio.open(path) as src:
        values = src.read(1, masked=True).astype("float32").filled(np.nan)
        return values, src.transform


def slope_degrees(elevation, transform):
    rows = np.arange(elevation.shape[0])
    latitude = transform.f + (rows + 0.5) * transform.e
    dy = abs(transform.e) * 111_320.0
    dx = transform.a * 111_320.0 * np.cos(np.radians(latitude))[:, None]
    dz_dy, dz_dx = np.gradient(elevation)
    return np.degrees(np.arctan(np.hypot(dz_dx / dx, dz_dy / dy)))


def load_stack(variables, extent):
    layers, transform = {}, None
    for name in variables:
        if name == "slope":
            elevation, transform = read_layer("elev", extent)
            layers[name] = slope_degrees(elevation, transform).astype("float32")
        else:
            layers[name], transform = read_layer(name, extent)
    stack = np.stack([layers[v] for v in variables], axis=-1)
    valid = np.isfinite(stack).all(axis=-1)
    return stack, valid, transform


def read_records(path, species):
    if path.suffix == ".xlsx":
        records = pd.read_excel(path, sheet_name="Sheet1", engine="openpyxl")
        records["longitude"] = pd.to_numeric(records.LON, errors="coerce")
        records["latitude"] = pd.to_numeric(records.LAT, errors="coerce")
    else:
        records = pd.read_csv(path)
    records = records.loc[records["Species Na"].astype("string").str.strip().eq(species)]
    return records.dropna(subset=["longitude", "latitude"])


def cell_of(transform, lon, lat):
    col = np.floor((lon - transform.c) / transform.a).astype(int)
    row = np.floor((lat - transform.f) / transform.e).astype(int)
    return row, col


# ---------------------------------------------------------------- model helpers

def auto_features(n_samples):
    # MaxEnt 3.4 "auto" feature rule (threshold features are off by default since 3.4.0).
    if n_samples >= 80:
        return ["linear", "quadratic", "product", "hinge"]
    if n_samples >= 15:
        return ["linear", "quadratic", "hinge"]
    if n_samples >= 10:
        return ["linear", "quadratic"]
    return ["linear"]


class JavaMaxent:
    """MaxEnt fitted on MaxEnt Java's own objective.

    elapid builds the features (scaled to 0-1 over the samples, as Java does) and
    the Java default regularization betas; the L1-penalised log loss
        logZ(lambda) - lambda . mean_presence(f) + sum_j beta_j |lambda_j|,
    with Z summed over the background, is then minimised by accelerated
    proximal gradient descent. Raw output sums to 1 over the background.
    """

    def __init__(self, features, beta_multiplier, n_hinges, n_thresholds, max_iter=3000, tol=1e-7):
        self.features, self.beta_multiplier = features, beta_multiplier
        self.n_hinges, self.n_thresholds = n_hinges, n_thresholds
        self.max_iter, self.tol = max_iter, tol

    def fit(self, x, y, labels):
        self.transformer = MaxentFeatureTransformer(feature_types=self.features, clamp=True,
                                                    n_hinge_features=self.n_hinges,
                                                    n_threshold_features=self.n_thresholds)
        f = self.transformer.fit_transform(x, labels=labels).astype("float64")
        self.betas_ = compute_regularization(y, f, feature_labels=self.transformer.feature_names_,
                                             beta_multiplier=self.beta_multiplier)
        f_bg, mu = f[y == 0], f[y == 1].mean(axis=0)

        def smooth(lam):
            eta = f_bg @ lam
            shift = eta.max()
            w = np.exp(eta - shift)
            log_z = np.log(w.sum()) + shift
            return log_z - lam @ mu, f_bg.T @ (w / w.sum()) - mu

        lam = np.zeros(f.shape[1])
        z, t, step = lam.copy(), 1.0, 1.0
        objective = smooth(lam)[0]
        for iteration in range(1, self.max_iter + 1):
            value, grad = smooth(z)
            while True:
                candidate = z - step * grad
                candidate = np.sign(candidate) * np.maximum(np.abs(candidate) - step * self.betas_, 0.0)
                diff = candidate - z
                candidate_value = smooth(candidate)[0]
                if candidate_value <= value + grad @ diff + (diff @ diff) / (2 * step) + 1e-12:
                    break
                step *= 0.5
            new_objective = candidate_value + self.betas_ @ np.abs(candidate)
            if new_objective > objective:  # restart momentum when the objective rises
                z, t = candidate.copy(), 1.0
            else:
                t_next = (1 + np.sqrt(1 + 4 * t * t)) / 2
                z = candidate + ((t - 1) / t_next) * (candidate - lam)
                t = t_next
            lam = candidate
            if abs(objective - new_objective) < self.tol:
                objective = new_objective
                break
            objective = new_objective
        self.beta_scores_, self.n_iter_ = lam, iteration
        eta = f_bg @ lam
        shift = eta.max()
        self.log_z_ = np.log(np.exp(eta - shift).sum()) + shift
        p = np.exp(eta - self.log_z_)
        self.entropy_ = float(-np.sum(p * np.log(p)))
        self.n_background_ = len(f_bg)
        self.loss_ = float(objective)
        self.reg_gain_ = float(np.log(len(f_bg)) - objective)
        return self

    def raw(self, x):
        return np.exp(self.transformer.transform(x) @ self.beta_scores_ - self.log_z_)

    def cloglog(self, x):
        return 1 - np.exp(-self.raw(x) * np.exp(self.entropy_))


def fit(x, y, labels, args, features):
    return JavaMaxent(features, args.beta, args.hinges, args.thresholds).fit(x, y, labels)


def raw(model, x):
    return model.raw(x)


def gain(raw_values, n_background):
    return float(np.mean(np.log(raw_values)) + np.log(n_background))


def cumulative_lookup(raw_background):
    order = np.sort(raw_background)
    cum = np.cumsum(order) / order.sum() * 100.0

    def to_cumulative(values):
        idx = np.searchsorted(order, values, side="right") - 1
        return np.where(idx < 0, 0.0, cum[np.clip(idx, 0, None)])

    def to_raw(cumulative):
        return np.interp(cumulative, cum, order)

    return to_cumulative, to_raw


def delong_sd(positives, negatives):
    negatives = np.sort(negatives)
    below = np.searchsorted(negatives, positives, side="left")
    ties = np.searchsorted(negatives, positives, side="right") - below
    v10 = (below + 0.5 * ties) / len(negatives)
    positives = np.sort(positives)
    above = len(positives) - np.searchsorted(positives, negatives, side="right")
    ties = np.searchsorted(positives, negatives, side="right") - np.searchsorted(positives, negatives, side="left")
    v01 = (above + 0.5 * ties) / len(positives)
    return float(np.sqrt(np.var(v10, ddof=1) / len(v10) + np.var(v01, ddof=1) / len(v01)))


def binomial_p(test_cum, threshold, area):
    n = len(test_cum)
    if n == 0:
        return np.nan
    k = int(np.sum(test_cum >= threshold))
    if n <= 25:
        return float(binom.sf(k - 1, n, area))
    z = (k - n * area) / np.sqrt(n * area * (1 - area)) if 0 < area < 1 else np.inf
    return float(norm.sf(z))


def feature_labels(model, variables):
    t = model.transformer
    names = []
    for kind in t.feature_types:
        est = t.estimators_[kind]
        if kind == "linear":
            names += [(v, lo, hi, {v}) for v, lo, hi in zip(variables, est.data_min_, est.data_max_)]
        elif kind == "quadratic":
            sc = est.estimator
            names += [(f"{v}^2", lo, hi, {v}) for v, lo, hi in zip(variables, sc.data_min_, sc.data_max_)]
        elif kind == "product":
            sc = est.estimator
            names += [(f"{a}*{b}", lo, hi, {a, b}) for (a, b), lo, hi in
                      zip(combinations(variables, 2), sc.data_min_, sc.data_max_)]
        elif kind == "threshold":
            for j, v in enumerate(variables):
                names += [(f"({k:.6g}<{v})", 0.0, 1.0, {v}) for k in est.threshold_indices_[:, j]]
        elif kind == "hinge":
            for j, v in enumerate(variables):
                knots = est.hinge_indices_[:, j]
                names += [(f"'{v}", k, est.maxs_[j], {v}) for k in knots[:-1]]
                names += [(f"`{v}", est.mins_[j], k, {v}) for k in knots[1:]]
    assert len(names) == len(model.beta_scores_), (len(names), len(model.beta_scores_))
    return names


# ---------------------------------------------------------------- thresholds

def threshold_table(to_cum, to_raw, cloglog_of_raw, cum_bg, cum_train, cum_test, entropy, n_bg):
    def summary(label, c):
        area = float(np.mean(cum_bg >= c))
        return {"Description": label, "cumulative": c, "cloglog": float(cloglog_of_raw(to_raw(c))),
                "area": area, "train_om": float(np.mean(cum_train < c)),
                "test_om": float(np.mean(cum_test < c)) if len(cum_test) else np.nan,
                "p": binomial_p(cum_test, c, area)}

    def om(sample, c):
        return np.mean(sample < c)

    def area(c):
        return np.mean(cum_bg >= c)

    train_sorted = np.sort(cum_train)
    candidates_train = np.unique(cum_train)
    candidates_test = np.unique(cum_test) if len(cum_test) else candidates_train
    rows = [summary(f"Fixed cumulative value {v}", float(v)) for v in (1, 5, 10)]
    rows.append(summary("Minimum training presence", float(train_sorted[0])))
    rows.append(summary("10 percentile training presence", float(train_sorted[int(0.1 * len(train_sorted))])))
    pick = lambda cands, f: float(cands[np.argmin([f(c) for c in cands])])
    rows.append(summary("Equal training sensitivity and specificity",
                        pick(candidates_train, lambda c: abs(om(cum_train, c) - area(c)))))
    rows.append(summary("Maximum training sensitivity plus specificity",
                        pick(candidates_train, lambda c: om(cum_train, c) + area(c))))
    if len(cum_test):
        rows.append(summary("Equal test sensitivity and specificity",
                            pick(candidates_test, lambda c: abs(om(cum_test, c) - area(c)))))
        rows.append(summary("Maximum test sensitivity plus specificity",
                            pick(candidates_test, lambda c: om(cum_test, c) + area(c))))
    rows.append(summary("Balance training omission, predicted area and threshold value",
                        pick(candidates_train, lambda c: 6 * om(cum_train, c) + 0.04 * c + 1.6 * area(c))))
    target = np.exp(entropy) / n_bg
    descending = np.sort(cum_bg)[::-1]
    rows.append(summary("Equate entropy of thresholded and original distributions",
                        float(descending[min(int(round(target * n_bg)), n_bg - 1)])))
    return rows


# ---------------------------------------------------------------- plots

def save_fig(fig, path, thumb=False):
    fig.savefig(path, dpi=100)
    if thumb:
        fig.set_size_inches(3.2, 2.4)
        fig.savefig(str(path).replace(".png", "_thumb.png"), dpi=60)
    plt.close(fig)


def plot_omission(path, species, thresholds, area, train_om, test_om):
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    ax.plot(thresholds, area, color="#1f3cff", label="Fraction of background predicted")
    ax.plot(thresholds, train_om, color="#00c8c8", label="Omission on training samples")
    if test_om is not None:
        ax.plot(thresholds, test_om, color="#c832c8", label="Omission on test samples")
    ax.plot([0, 100], [0, 1], color="black", lw=1, label="Predicted omission")
    ax.set(xlim=(0, 100), ylim=(0, 1), xlabel="Cumulative threshold", ylabel="Fractional value",
           title=f"Omission and Predicted Area for {species}")
    ax.legend(fontsize=8, loc="center right")
    fig.tight_layout()
    save_fig(fig, path)


def plot_roc(path, species, bg, train, test, auc_train, auc_test):
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    labels = np.r_[np.ones(len(train)), np.zeros(len(bg))]
    fpr, tpr, _ = roc_curve(labels, np.r_[train, bg])
    ax.plot(fpr, tpr, color="#e02020", label=f"Training data (AUC = {auc_train:.3f})")
    if test is not None:
        fpr, tpr, _ = roc_curve(np.r_[np.ones(len(test)), np.zeros(len(bg))], np.r_[test, bg])
        ax.plot(fpr, tpr, color="#2040e0", label=f"Test data (AUC = {auc_test:.3f})")
    ax.plot([0, 1], [0, 1], color="black", lw=1, label="Random Prediction (AUC = 0.5)")
    ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="1 - Specificity (Fractional Predicted Area)",
           ylabel="Sensitivity (1 - Omission Rate)",
           title=f"Sensitivity vs. 1 - Specificity for {species}")
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    save_fig(fig, path)


def plot_map(path, species, grid, transform, train_xy, test_xy):
    extent = (transform.c, transform.c + transform.a * grid.shape[1],
              transform.f + transform.e * grid.shape[0], transform.f)
    fig, ax = plt.subplots(figsize=(8, 6.4))
    ax.set_facecolor("#c0c0c0")
    image = ax.imshow(np.ma.masked_invalid(grid), extent=extent, cmap="jet", vmin=0, vmax=1)
    ax.scatter(*train_xy.T, s=7, c="white", edgecolors="black", linewidths=0.3, label="Training")
    if len(test_xy):
        ax.scatter(*test_xy.T, s=7, c="#a020f0", edgecolors="black", linewidths=0.3, label="Test")
    fig.colorbar(image, ax=ax, fraction=0.035, label="Cloglog output")
    ax.set(xlabel="Longitude", ylabel="Latitude", title=species)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    save_fig(fig, path)


def plot_response(path, species, variable, xs, ys, only=False):
    # Full-size plot, 600 x 400 like MaxEnt Java.
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(xs, ys, color="#ff0000", lw=1.2)
    ax.set_ylim(0, 1.0 if ys.max() > 0.95 else None)
    ax.set_xlabel(variable, fontsize=8)
    ax.set_ylabel("cloglog output", fontsize=8)
    ax.set_title(f"Response of {species} to {variable}", fontsize=9, fontweight="bold")
    ax.tick_params(labelsize=7)
    ax.grid(color="#c8c8c8", lw=0.6)
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)

    # Thumbnail, 210 x 140 like MaxEnt Java: variable name only, y at 0/0.5/1, x at min and max.
    fig, ax = plt.subplots(figsize=(2.1, 1.4))
    ax.plot(xs, ys, color="#ff0000", lw=2, alpha=0.75, solid_capstyle="round")
    ax.set_title(variable, fontsize=11, fontweight="bold", pad=3)
    ax.set_ylim(-0.04, 1.04)
    ax.set_yticks([0, 0.5, 1.0], ["0.0", "0.5", "1.0"])
    ax.set_xticks([xs[0], xs[-1]], [f"{xs[0]:.3f}", f"{xs[-1]:.3f}"])
    ax.tick_params(labelsize=7, length=0, pad=2)
    ax.grid(color="#bbbbbb", lw=0.8)
    for spine in ax.spines.values():
        spine.set_linewidth(1.2)
    margin = 0.14 * (xs[-1] - xs[0])
    ax.set_xlim(xs[0] - margin, xs[-1] + margin)
    fig.subplots_adjust(left=0.16, right=0.94, top=0.80, bottom=0.17)
    fig.savefig(str(path).replace(".png", "_thumb.png"), dpi=100)
    plt.close(fig)


def plot_jackknife(path, species, variables, without, only, full, xlabel, title):
    fig, ax = plt.subplots(figsize=(7, 0.42 * len(variables) + 1.6))
    pos = np.arange(len(variables))[::-1] + 1
    ax.barh(pos + 0.18, without, height=0.36, color="#40e0d0", label="Without variable")
    ax.barh(pos - 0.18, only, height=0.36, color="#2040e0", label="With only variable")
    ax.barh([0], [full], height=0.5, color="#e02020", label="With all variables")
    ax.set_yticks([*pos, 0], [*variables, "All"])
    ax.set(xlabel=xlabel, title=f"{title} for {species}")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False)
    fig.tight_layout()
    save_fig(fig, path)


# ---------------------------------------------------------------- html

def html_report(path, species, r, rows, contrib, variables, info):
    """Java MaxEnt 3.4.4 results page, reproduced section by section."""
    f = lambda v, d=3: "NaN" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{d}f}"
    p = lambda v: "NaN" if np.isnan(v) else (f"{v:.3E}".replace("E-0", "E-").replace("E+00", "E0") if v > 0 else "0E0")
    g = lambda v: f"{v:.1f}".rstrip("0").rstrip(".") if v < 100 else f"{v:.0f}"
    sp = species
    out = [f"<title>Maxent model for {sp}</title>",
           f"<CENTER><H1>Maxent model for {sp}</H1></CENTER>",
           f"<br> This page contains some analysis of the Maxent model for {sp}, created {info['created']} "
           f"using Maxent (Python implementation, elapid {info['elapid']}).  If you would like to do further "
           "analyses, the raw data used here is linked to at the end of this page.<br>",
           "<br><HR><H2>Analysis of omission/commission</H2>",
           "The following picture shows the omission rate and predicted area as a function of the cumulative "
           "threshold.  The omission rate is is calculated both on the training presence records, and (if test "
           "data are used) on the test records.  The omission rate should be close to the predicted omission, "
           "because of the definition of the cumulative threshold.",
           f'<br><img src="plots/{sp}_omission.png"><br>',
           "<br> The next picture is the receiver operating characteristic (ROC) curve for the same data.  Note "
           "that the specificity is defined using predicted area, rather than true commission (see the paper by "
           "Phillips, Anderson and Schapire cited on the help page for discussion of what this means).  This "
           "implies that the maximum achievable AUC is less than 1.  If test data is drawn from the Maxent "
           f"distribution itself, then the maximum possible test AUC would be {f(r['max_auc'])} rather than 1; "
           "in practice the test AUC may exceed this bound.",
           f'<br><img src="plots/{sp}_roc.png"><br>', "<br>", "<br>",
           "Some common thresholds and corresponding omission rates are as follows.  If test data are available, "
           "binomial probabilities are calculated exactly if the number of test samples is at most 25, otherwise "
           "using a normal approximation to the binomial.  These are 1-sided p-values for the null hypothesis "
           "that test points are predicted no better than by a random prediction with the same fractional "
           "predicted area.  The \"Balance\" threshold minimizes 6 * training omission rate + .04 * cumulative "
           "threshold + 1.6 * fractional predicted area.<br>"]
    table = ("<br><table border cols=6 cellpadding=3><tr><th>Cumulative threshold</th><th>Cloglog threshold</th>"
             "<th>Description</th><th>Fractional predicted area</th><th>Training omission rate</th>"
             "<th>Test omission rate</th><th>P-value</th>")
    for row in rows:
        table += (f"<tr align=center><td>{f(row['cumulative'])}</td><td>{f(row['cloglog'])}</td>"
                  f"<td>{row['Description']}</td><td>{f(row['area'])}</td><td>{f(row['train_om'])}</td>"
                  f"<td>{f(row['test_om'])}</td><td>{p(row['p'])}</td>")
    out += [table + "</table><br>",
            "<br><HR><H2>Pictures of the model</H2>",
            f"This is a representation of the Maxent model for {sp}.  Warmer colors show areas with better "
            "predicted conditions.  White dots show the presence locations used for training, while violet dots "
            "show test locations.  Click on the image for a full-size version.<br>",
            f'<br><a href = "plots/{sp}.png"> <img src="plots/{sp}.png" width=600></a><br>']
    if info["product"]:
        out.append("<br>(A link to the Explain tool was not made for this model.  The model uses product "
                   "features, while the Explain tool can only be used for additive models.)<br><br>")
    out += ["<br><HR><H2>Response curves</H2>",
            "<br>These curves show how each environmental variable affects the Maxent prediction.\nThe \n"
            "curves show how the predicted probability of presence changes as each environmental variable is "
            "varied, keeping all other environmental variables at their average sample value. Click on a response "
            "curve to see a larger version.  Note that the curves can be hard to interpret if you have strongly "
            "correlated variables, as the model may depend on the correlations in ways that are not evident in "
            "the curves.  In other words, the curves show the marginal effect of changing exactly one variable, "
            "whereas the model may take advantage of sets of variables changing together.<br><br>"]
    out += [f'<a href = "plots/{sp}_{v}.png"> <img src="plots/{sp}_{v}_thumb.png"></a>' for v in variables]
    out += ["<br>", "<br>In contrast to the above marginal response curves, each of the following curves "
            "represents a different model, namely, a Maxent model created using only the corresponding variable.  "
            "These plots reflect the dependence of predicted suitability both on the selected variable and on "
            "dependencies induced by correlations between the selected variable and other variables.  They may be "
            "easier to interpret if there are strong correlations between variables.<br><br>"]
    out += [f'<a href = "plots/{sp}_{v}_only.png"> <img src="plots/{sp}_{v}_only_thumb.png"></a>' for v in variables]
    out += ["<br>", "<br><HR><H2>Analysis of variable contributions</H2><br>",
            # The first-estimate sentence differs from Java: there is no sequential training path to sum over.
            "The following table gives estimates of relative contributions of the environmental variables to the "
            "Maxent model.  To determine the first estimate, the drop in training gain when the features of the "
            "corresponding variable are removed from the final model is calculated, and normalized to percentages.  "
            "For the second estimate, for each environmental variable in turn, the values of that variable on "
            "training presence and background data are randomly permuted.  The model is reevaluated on the "
            "permuted data, and the resulting drop in training AUC is shown in the table, normalized to "
            "percentages.  As with the variable jackknife, variable contributions should be interpreted with "
            "caution when the predictor variables are correlated.<br>"]
    table = "<br><table border cols=3><tr><th>Variable</th><th>Percent contribution</th><th>Permutation importance</th>"
    for v, c, pi in contrib:
        table += f"<tr align=right><td>{v}</td><td>{g(c)}</td><td>{g(pi)}</td></tr>"
    out.append(table + "</table><br><br>")
    if info["jackknife"]:
        out += ["The following picture shows the results of the jackknife test of variable importance.  The "
                f"environmental variable with highest gain when used in isolation is {info['best_only']}, which "
                "therefore appears to have the most useful information by itself.  The environmental variable that "
                f"decreases the gain the most when it is omitted is {info['worst_without']}, which therefore appears "
                "to have the most information that isn't present in the other variables.<br>",
                f'<br><img src="plots/{sp}_jacknife.png"><br>',
                "<br>The next picture shows the same jackknife test, using test gain instead of training gain.  Note "
                "that conclusions about which variables are most important can change, now that we're looking at "
                "test data.",
                f'<br><img src="plots/{sp}_jacknife_test.png"><br>',
                "<br>Lastly, we have the same jackknife test, using AUC on test data.",
                f'<br><img src="plots/{sp}_jacknife_auc.png"><br>']
    out += ["<br><HR><H2>Raw data outputs and control parameters</H2><br>",
            "The data used in the above analysis is contained in the next links.  Please see the Help button for "
            "more information on these.<br>",
            f'<a href = "{sp}.asc">The model applied to the training environmental layers</a><br>',
            f'<a href = "{sp}.lambdas">The coefficients of the model</a><br>',
            f'<a href = "{sp}_omission.csv">The omission and predicted area for varying cumulative and raw '
            "thresholds</a><br>",
            f'<a href = "{sp}_samplePredictions.csv">The prediction strength at the training and (optionally) test '
            "presence sites</a><br>",
            '<a href = "maxentResults.csv">Results for all species modeled in the same Maxent run, with summary '
            "statistics and (optionally) jackknife results</a><br>",
            "<br><br>",
            f"Regularized training gain is {f(r['Regularized training gain'])}, training AUC is "
            f"{f(r['Training AUC'])}, unregularized training gain is {f(r['Unregularized training gain'])}.<br>"]
    if r["#Test samples"]:
        out += [f"Unregularized test gain is {f(r['Test gain'])}.<br>",
                f"Test AUC is {f(r['Test AUC'])}, standard deviation is {f(r['AUC Standard Deviation'])} "
                "(calculated as in DeLong, DeLong & Clarke-Pearson 1988, equation 2).<br>"]
    out += [f"Algorithm terminated after {r['Iterations']} iterations ({info['seconds']:.0f} seconds).<br>",
            "<br>", "The follow settings were used during the run:<br>",
            f"{r['#Training samples']} presence records used for training, {r['#Test samples']} for testing.<br>",
            f"{r['#Background points']} points used to determine the Maxent distribution (background points and "
            "presence points).<br>",
            f"Environmental layers used (all continuous): {' '.join(variables)}<br>",
            f"Regularization values: {info['regularization']}<br>",
            f"Feature types used: {info['features']}<br>"]
    out += [f"{k}: {v}<br>" for k, v in info["settings"]]
    out += ["Command line used: <br>", "<br>",
            f"Command line to repeat this species model: {html.escape(info['command'])}<br>"]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--species", default="Chromolaena odorata")
    ap.add_argument("--variables", nargs="+", default=DEFAULT_VARIABLES)
    ap.add_argument("--randomtestpoints", type=float, default=25, help="percent of presences held for testing")
    ap.add_argument("--background", type=int, default=10_000)
    ap.add_argument("--beta", type=float, default=1.0, help="regularization multiplier")
    ap.add_argument("--features", nargs="+", default=["auto"], help="auto or any of linear quadratic product threshold hinge")
    ap.add_argument("--hinges", type=int, default=20)
    ap.add_argument("--thresholds", type=int, default=20)
    ap.add_argument("--permutations", type=int, default=1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--extent", choices=sorted(EXTENTS), default="odisha")
    ap.add_argument("--ndvi", type=Path, help="override the extent's NDVI raster (band 1 is used)")
    ap.add_argument("--outputdirectory", type=Path, help="default: the extent's output folder")
    ap.add_argument("--no-jackknife", action="store_true")
    ap.add_argument("--curves-csv", type=Path, help="also save response-curve values here (for report figures)")
    args = ap.parse_args()
    extent = dict(EXTENTS[args.extent])
    if args.ndvi:
        extent["ndvi"] = args.ndvi.resolve()
    args.outputdirectory = (args.outputdirectory or extent["output"]).resolve()

    species = args.species.replace(" ", "_")
    out = args.outputdirectory
    (out / "plots").mkdir(parents=True, exist_ok=True)
    log = Log(out / "maxent.log")
    rng = np.random.default_rng(args.seed)
    variables = list(args.variables)
    log(f"Python MaxEnt (Java objective, elapid {version('elapid')} features), Java-style run for {species}")
    log(f"Variables: {' '.join(variables)}")

    # environmental layers
    stack, valid, transform = load_stack(variables, extent)
    log(f"Grid {stack.shape[0]} x {stack.shape[1]} cells, {int(valid.sum())} valid cells in study area")

    # samples: one presence per grid cell (removeduplicates=true), drop NoData cells
    records = read_records(extent["records"], args.species)
    row, col = cell_of(transform, records.longitude.to_numpy(), records.latitude.to_numpy())
    inside = (row >= 0) & (row < stack.shape[0]) & (col >= 0) & (col < stack.shape[1])
    samples = pd.DataFrame({"X": records.longitude.to_numpy(), "Y": records.latitude.to_numpy(),
                            "row": row, "col": col})[inside]
    samples = samples.loc[valid[samples.row, samples.col]]
    n_read = len(samples)
    samples = samples.drop_duplicates(["row", "col"]).reset_index(drop=True)
    log(f"Read {len(records)} records; {n_read} with data; {len(samples)} after removing duplicates per cell")

    # random test split (randomtestpoints)
    n_test = int(round(len(samples) * args.randomtestpoints / 100))
    test_index = rng.choice(len(samples), n_test, replace=False)
    samples["Test or train"] = "train"
    samples.loc[test_index, "Test or train"] = "test"
    train = samples.loc[samples["Test or train"].eq("train")]
    test = samples.loc[samples["Test or train"].eq("test")]
    log(f"{len(train)} training samples, {len(test)} test samples (randomtestpoints={args.randomtestpoints:g})")

    # background: random cells + training presences not already sampled (addsamplestobackground)
    valid_cells = np.flatnonzero(valid.ravel())
    background = rng.choice(valid_cells, min(args.background, len(valid_cells)), replace=False)
    train_cells = np.ravel_multi_index((train.row, train.col), valid.shape)
    background = np.r_[background, np.setdiff1d(train_cells, background)]
    flat = stack.reshape(-1, len(variables))
    x_bg = flat[background]
    x_train = stack[train.row, train.col]
    x_test = stack[test.row, test.col]
    n_bg = len(x_bg)
    log(f"{n_bg} points used to determine the Maxent distribution (background points and presence points)")

    features = auto_features(len(train)) if args.features == ["auto"] else args.features
    feature_code = "".join(FEATURE_LETTERS[k] for k in features)
    log(f"Feature types: {', '.join(features)} ({feature_code}); beta multiplier {args.beta}")

    x_fit = np.r_[x_train, x_bg]
    y_fit = np.r_[np.ones(len(x_train)), np.zeros(n_bg)].astype(int)

    def evaluate(cols):
        m = fit(x_fit[:, cols], y_fit, [variables[c] for c in cols], args, features)
        r_bg, r_tr = raw(m, x_bg[:, cols]), raw(m, x_train[:, cols])
        r_te = raw(m, x_test[:, cols]) if len(x_test) else np.array([])
        auc = roc_auc_score(np.r_[np.ones(len(r_te)), np.zeros(n_bg)], np.r_[r_te, r_bg]) if len(r_te) else np.nan
        return m, {"train_gain": m.reg_gain_,
                   "test_gain": gain(r_te, n_bg) if len(r_te) else np.nan, "auc": auc}

    # full model
    log("Fitting full model")
    all_cols = list(range(len(variables)))
    fit_start = time.time()
    model, _ = evaluate(all_cols)
    fit_seconds = time.time() - fit_start
    raw_bg, raw_train = raw(model, x_bg), raw(model, x_train)
    raw_test = raw(model, x_test) if len(x_test) else np.array([])
    entropy = float(model.entropy_)
    cloglog_of_raw = lambda r: 1 - np.exp(-np.asarray(r) * np.exp(entropy))
    to_cum, to_raw = cumulative_lookup(raw_bg)
    cum_bg, cum_train, cum_test = to_cum(raw_bg), to_cum(raw_train), to_cum(raw_test)

    auc_train = roc_auc_score(np.r_[np.ones(len(raw_train)), np.zeros(n_bg)], np.r_[raw_train, raw_bg])
    auc_test = (roc_auc_score(np.r_[np.ones(len(raw_test)), np.zeros(n_bg)], np.r_[raw_test, raw_bg])
                if len(raw_test) else np.nan)
    # maximum AUC achievable when test points are drawn from the Maxent distribution itself
    p_sorted = np.sort(raw_bg)
    max_auc = float(np.sum(p_sorted / p_sorted.sum() * (np.arange(n_bg) + 0.5) / n_bg))
    results = {
        "Species": species, "#Training samples": len(train),
        "Regularized training gain": model.reg_gain_,
        "Unregularized training gain": gain(raw_train, n_bg),
        "Iterations": model.n_iter_,
        "Training AUC": auc_train, "#Test samples": len(test),
        "Test gain": gain(raw_test, n_bg) if len(raw_test) else np.nan, "Test AUC": auc_test,
        "AUC Standard Deviation": delong_sd(raw_test, raw_bg) if len(raw_test) > 1 else np.nan,
        "#Background points": n_bg,
    }
    log(f"Regularized training gain is {results['Regularized training gain']:.3f}, training AUC is "
        f"{auc_train:.3f}, unregularized training gain is {results['Unregularized training gain']:.3f}")
    log(f"Test gain {results['Test gain']:.3f}, test AUC {auc_test:.3f}")

    # percent contribution (coefficient knockout) and permutation importance
    labels = feature_labels(model, variables)
    owners = [o for _, _, _, o in labels]
    feats_bg = model.transformer.transform(x_bg)
    feats_tr = model.transformer.transform(x_train)
    full_gain = results["Unregularized training gain"]
    knockout = []
    for v in variables:
        coefs = model.beta_scores_.copy()
        coefs[[v in o for o in owners]] = 0.0
        eta_bg, eta_tr = feats_bg @ coefs, feats_tr @ coefs
        shift = eta_bg.max()
        log_norm = np.log(np.exp(eta_bg - shift).sum()) + shift
        knockout.append(max(full_gain - float(np.mean(eta_tr - log_norm) + np.log(n_bg)), 0.0))
    knockout = np.array(knockout)
    contribution = 100 * knockout / knockout.sum() if knockout.sum() > 0 else knockout

    perm_drop = []
    x_perm_base = np.r_[x_train, x_bg]
    for j, v in enumerate(variables):
        drops = []
        for _ in range(args.permutations):
            x_perm = x_perm_base.copy()
            x_perm[:, j] = rng.permutation(x_perm[:, j])
            r = raw(model, x_perm)
            drops.append(auc_train - roc_auc_score(np.r_[np.ones(len(x_train)), np.zeros(n_bg)], r))
        perm_drop.append(max(float(np.mean(drops)), 0.0))
    perm_drop = np.array(perm_drop)
    permutation = 100 * perm_drop / perm_drop.sum() if perm_drop.sum() > 0 else perm_drop
    for v, c, pi in zip(variables, contribution, permutation):
        results[f"{v} contribution"] = c
    for v, pi in zip(variables, permutation):
        results[f"{v} permutation importance"] = pi

    # jackknife
    only_models = {}
    if not args.no_jackknife:
        log(f"Jackknife: {2 * len(variables)} refits (leave each variable out, then each variable alone)")
        tasks = [("without", v, [c for c in all_cols if c != j]) for j, v in enumerate(variables)]
        tasks += [("only", v, [j]) for j, v in enumerate(variables)]
        fitted = Parallel(n_jobs=-1)(delayed(evaluate)(cols) for _, _, cols in tasks)
        jack = {(kind, v): metrics for (kind, v, _), (_, metrics) in zip(tasks, fitted)}
        only_models = {v: m for (kind, v, _), (m, _) in zip(tasks, fitted) if kind == "only"}
        for metric, label in [("train_gain", "Training gain"), ("test_gain", "Test gain"), ("auc", "AUC")]:
            for v in variables:
                results[f"{label} without {v}"] = jack[("without", v)][metric]
            for v in variables:
                results[f"{label} with only {v}"] = jack[("only", v)][metric]
    else:
        for j, v in enumerate(variables):
            only_models[v], _ = evaluate([j])

    results["Entropy"] = entropy
    results["Prevalence (average probability of presence over background sites)"] = float(np.mean(cloglog_of_raw(raw_bg)))

    rows = threshold_table(to_cum, to_raw, cloglog_of_raw, cum_bg, cum_train, cum_test, entropy, n_bg)
    for row in rows:
        d = row["Description"]
        results[f"{d} cumulative threshold"] = row["cumulative"]
        results[f"{d} Cloglog threshold"] = row["cloglog"]
        results[f"{d} area"] = row["area"]
        results[f"{d} training omission"] = row["train_om"]
        results[f"{d} test omission"] = row["test_om"]
        results[f"{d} binomial probability"] = row["p"]
    formatted = {k: (f"{v:.3E}" if k.endswith("binomial probability") and v > 0 else
                     "0E0" if k.endswith("binomial probability") else
                     f"{v:.4f}" if isinstance(v, float) else v) for k, v in results.items()}
    pd.DataFrame([formatted]).to_csv(out / "maxentResults.csv", index=False)

    # omission csv
    grid_raw = np.unique(np.r_[raw_train, raw_test, np.quantile(raw_bg, np.linspace(0, 1, 301))])
    grid_cum = to_cum(grid_raw)
    omission = pd.DataFrame({
        "Raw value": grid_raw, "Corresponding cumulative value": grid_cum,
        "Corresponding Cloglog value": cloglog_of_raw(grid_raw),
        "Fractional area": [np.mean(raw_bg >= t) for t in grid_raw],
        "Training omission": [np.mean(raw_train < t) for t in grid_raw],
        "Test omission": [np.mean(raw_test < t) if len(raw_test) else np.nan for t in grid_raw]})
    omission.to_csv(out / f"{species}_omission.csv", index=False)

    # sample averages and predictions
    averages = x_train.mean(axis=0)
    pd.DataFrame({"Predictor variable": variables, "Categorical": "false", "Sample average": averages}) \
        .to_csv(out / f"{species}_sampleAverages.csv", index=False)
    x_samples = stack[samples.row, samples.col]
    r_samples = raw(model, x_samples)
    pd.DataFrame({"X": samples.X, "Y": samples.Y, "Test or train": samples["Test or train"],
                  "Raw prediction": r_samples, "Cumulative prediction": to_cum(r_samples),
                  "Cloglog prediction": cloglog_of_raw(r_samples)}) \
        .to_csv(out / f"{species}_samplePredictions.csv", index=False)

    # lambdas
    lp_bg = feats_bg @ model.beta_scores_
    lp_normalizer = float(lp_bg.max())
    lines = [f"{name}, {float(coef)!r}, {float(lo)!r}, {float(hi)!r}" for (name, lo, hi, _), coef in zip(labels, model.beta_scores_)
             if coef != 0 or "*" not in name and not name.startswith(("(", "'", "`"))]
    lines += [f"linearPredictorNormalizer, {lp_normalizer!r}",
              f"densityNormalizer, {float(np.exp(lp_bg - lp_normalizer).sum())!r}",
              f"numBackgroundPoints, {n_bg}", f"entropy, {entropy!r}"]
    (out / f"{species}.lambdas").write_text("\n".join(lines) + "\n")

    # prediction grid (.asc, cloglog)
    log(f"Writing file {out / (species + '.asc')}")
    prediction = np.full(valid.size, np.nan)
    cells = np.flatnonzero(valid.ravel())
    for chunk in np.array_split(cells, max(1, len(cells) // 20_000)):
        prediction[chunk] = model.cloglog(flat[chunk])
    prediction = prediction.reshape(valid.shape)
    header = (f"ncols         {valid.shape[1]}\nnrows         {valid.shape[0]}\n"
              f"xllcorner     {transform.c!r}\nyllcorner     {transform.f + transform.e * valid.shape[0]!r}\n"
              f"cellsize      {transform.a!r}\nNODATA_value  -9999\n")
    with open(out / f"{species}.asc", "w") as handle:
        handle.write(header)
        np.savetxt(handle, np.where(np.isnan(prediction), -9999, prediction), fmt="%.6g")

    # plots
    log("Writing plots")
    plots = out / "plots"
    pct = np.linspace(0, 100, 201)
    plot_omission(plots / f"{species}_omission.png", species, pct,
                  [np.mean(cum_bg >= c) for c in pct], [np.mean(cum_train < c) for c in pct],
                  [np.mean(cum_test < c) for c in pct] if len(cum_test) else None)
    plot_roc(plots / f"{species}_roc.png", species, raw_bg, raw_train,
             raw_test if len(raw_test) else None, auc_train, auc_test)
    plot_map(plots / f"{species}.png", species, prediction, transform,
             train[["X", "Y"]].to_numpy(), test[["X", "Y"]].to_numpy())
    lows, highs = np.nanmin(x_fit, axis=0), np.nanmax(x_fit, axis=0)
    curves = []
    for j, v in enumerate(variables):
        xs = np.linspace(lows[j], highs[j], 200)
        grid = np.tile(averages, (len(xs), 1))
        grid[:, j] = xs
        marginal, single = model.cloglog(grid), only_models[v].cloglog(xs[:, None])
        plot_response(plots / f"{species}_{v}.png", species, v, xs, marginal)
        plot_response(plots / f"{species}_{v}_only.png", species, v, xs, single, only=True)
        curves.append(pd.DataFrame({"variable": v, "value": xs, "marginal": marginal, "only": single}))
    if args.curves_csv:
        args.curves_csv.parent.mkdir(parents=True, exist_ok=True)
        pd.concat(curves).to_csv(args.curves_csv, index=False)
    if not args.no_jackknife:
        for metric, file_tag, xlabel, title, full in [
                ("Training gain", "jacknife", "regularized training gain", "Jackknife of regularized training gain",
                 results["Regularized training gain"]),
                ("Test gain", "jacknife_test", "test gain", "Jackknife of test gain", results["Test gain"]),
                ("AUC", "jacknife_auc", "AUC", "Jackknife of AUC", results["Test AUC"])]:
            plot_jackknife(plots / f"{species}_{file_tag}.png", species, variables,
                           [results[f"{metric} without {v}"] for v in variables],
                           [results[f"{metric} with only {v}"] for v in variables], full, xlabel, title)
        best_only = max(variables, key=lambda v: results[f"Training gain with only {v}"])
        worst_without = min(variables, key=lambda v: results[f"Training gain without {v}"])
    else:
        best_only = worst_without = "(jackknife not run)"

    shown_out = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
    command = "python scripts/maxent_java_style.py " + " ".join(
        [f"--extent {args.extent}", f"--species \"{args.species}\""]
        + ([f"--ndvi {extent['ndvi'].relative_to(ROOT)}"] if args.ndvi else [])
        + [f"--variables {' '.join(variables)}",
         f"--randomtestpoints {args.randomtestpoints:g}", f"--background {args.background}",
         f"--beta {args.beta:g}", f"--features {' '.join(args.features)}", f"--seed {args.seed}",
         f"--outputdirectory {shown_out}"] + (["--no-jackknife"] if args.no_jackknife else []))
    contrib = sorted(zip(variables, contribution, permutation), key=lambda t: -t[1])
    n_train = len(train)
    table_value = lambda table: float(np.interp(n_train, *table))
    lqp = RegularizationConfig.product if "product" in features else (
        RegularizationConfig.quadratic if "quadratic" in features else RegularizationConfig.linear)
    regularization = (f"linear/quadratic/product: {table_value(lqp):.3f}, "
                      f"categorical: {table_value(RegularizationConfig.categorical):.3f}, "
                      f"threshold: {table_value(RegularizationConfig.threshold):.3f}, "
                      f"hinge: {table_value(RegularizationConfig.hinge):.3f}")
    java_order = ["threshold", "hinge", "product", "linear", "quadratic"]
    settings = [("responsecurves", "true"), ("jackknife", str(not args.no_jackknife).lower()),
                ("outputdirectory", shown_out), ("samplesfile", extent["records"].relative_to(ROOT)),
                ("environmentallayers", f"{extent['predictors'].relative_to(ROOT)} + {extent['ndvi'].relative_to(ROOT)}"),
                ("randomseed", "false"), ("seed", args.seed),
                ("randomtestpoints", f"{args.randomtestpoints:g}")]
    if args.beta != 1:
        settings.append(("betamultiplier", f"{args.beta:g}"))
    if args.background != 10_000:
        settings.append(("maximumbackground", args.background))
    html_report(out / f"{species}.html", species, {**results, "max_auc": max_auc}, rows, contrib, variables,
                {"created": datetime.now().astimezone().strftime("%a %b %d %H:%M:%S %Z %Y"),
                 "elapid": version("elapid"), "best_only": best_only, "worst_without": worst_without,
                 "jackknife": not args.no_jackknife, "product": "product" in features,
                 "features": " ".join(k for k in java_order if k in features),
                 "regularization": regularization, "seconds": fit_seconds,
                 "command": command, "settings": settings})
    log("Ending")
    log.save()


if __name__ == "__main__":
    main()
