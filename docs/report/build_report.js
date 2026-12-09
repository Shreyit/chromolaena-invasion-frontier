// Builds the India MaxEnt report draft as .docx (Times New Roman 12 pt, A4).
// Run (needs the `docx` npm package):  NODE_PATH=<dir with node_modules> node docs/report/build_report.js <report_data.json>
// Text inline markup: *italic*, **bold**, [^n] = footnote n.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  HeadingLevel, BorderStyle, ShadingType, PageBreak, Footer, PageNumber, FootnoteReferenceRun, TableOfContents,
  LevelFormat, VerticalAlign,
} = require("docx");

const ROOT = path.resolve(__dirname, "../..");
const FIG = path.join(ROOT, "outputs/india/report_figures");
const D = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FONT = "Times New Roman";
const fmt = (n, d = 0) => Number(n).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d });
const title = (s) => s.replace(/\w\S*/g, (w) => (["AND", "OF"].includes(w) ? w.toLowerCase() : w[0] + w.slice(1).toLowerCase()));

// ---------------------------------------------------------------- inline markup
function runs(text, base = {}) {
  const out = [];
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|\[\^\d+\])/g).filter(Boolean);
  for (const p of parts) {
    if (p.startsWith("**")) out.push(new TextRun({ text: p.slice(2, -2), bold: true, font: FONT, ...base }));
    else if (p.startsWith("*")) out.push(new TextRun({ text: p.slice(1, -1), italics: true, font: FONT, ...base }));
    else if (p.startsWith("[^")) out.push(new FootnoteReferenceRun(Number(p.slice(2, -1))));
    else out.push(new TextRun({ text: p, font: FONT, ...base }));
  }
  return out;
}
const P = (text, opts = {}) => new Paragraph({
  children: runs(text, opts.run || {}), alignment: opts.align ?? AlignmentType.JUSTIFIED,
  spacing: { after: opts.after ?? 160, line: 300, before: opts.before ?? 0 }, indent: opts.indent,
});
const H1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text, font: FONT })] });
const H2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text, font: FONT })] });
const bullet = (text) => new Paragraph({ children: runs(text), numbering: { reference: "bullets", level: 0 },
  spacing: { after: 80, line: 300 }, alignment: AlignmentType.JUSTIFIED });

let figNo = 0, tabNo = 0;
const figRefs = {}, tabRefs = {};
function figure(file, widthIn, caption, key, label) {
  if (!label) figNo += 1;
  const name = label || `Figure ${figNo}`;
  if (key) figRefs[key] = name;
  const buf = fs.readFileSync(path.join(FIG, file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const px = widthIn * 96;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: px, height: px * h / w },
        altText: { title: name, description: caption.replace(/\*/g, ""), name: file } })] }),
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 240, line: 260 },
      children: [new TextRun({ text: `${name}. `, bold: true, font: FONT, size: 20 }), ...runs(caption, { size: 20 })] }),
  ];
}
function table(caption, headers, rows, widths, key, note, label) {
  if (!label) tabNo += 1;
  const name = label || `Table ${tabNo}`;
  if (key) tabRefs[key] = name;
  const total = widths.reduce((a, b) => a + b, 0);
  const border = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const cell = (text, w, header, last) => new TableCell({
    width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    borders: { top: header ? border : none, bottom: header || last ? border : none, left: none, right: none },
    shading: header ? { type: ShadingType.CLEAR, fill: "F2F2F2", color: "auto" } : undefined,
    children: [new Paragraph({ spacing: { after: 0 }, alignment: typeof text === "number" || /^[−\-\d.,%]+$/.test(String(text)) ? AlignmentType.RIGHT : AlignmentType.LEFT,
      children: runs(String(text), { size: 19, bold: header || undefined }) })],
  });
  return [
    new Paragraph({ spacing: { before: 120, after: 80, line: 260 }, keepNext: true,
      children: [new TextRun({ text: `${name}. `, bold: true, font: FONT, size: 20 }), ...runs(caption, { size: 20 })] }),
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
      rows: [new TableRow({ tableHeader: true, children: headers.map((t, i) => cell(t, widths[i], true, false)) }),
        ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, widths[i], false, ri === rows.length - 1)) }))] }),
    new Paragraph({ spacing: { after: 240 }, children: note ? runs(note, { size: 18, italics: true }) : [] }),
  ];
}

// ---------------------------------------------------------------- numbers
const C = Object.fromEntries(D.cleaning.map((r) => [r.step, r.records]));
const nRecords = C["Chromolaena odorata records in supplied workbook"];
const nCells = C["Presence cells used by MaxEnt (one per 30 arc-second cell)"];
const E = Object.fromEntries(D.evaluation.map((r) => [r.metric, r]));
const J = D.jack;
const st = Object.fromEntries(D.states.map((s) => [s.state_ut, s]));
const cv = D.cv;

// ---------------------------------------------------------------- content
const body = [];
const add = (...xs) => xs.flat().forEach((x) => body.push(x));

// Title page
add(
  new Paragraph({ spacing: { before: 2600, after: 240 }, alignment: AlignmentType.CENTER,
    children: runs("Where Can Siam Weed Grow in India? Climate, Terrain and Vegetation Drivers of *Chromolaena odorata* Habitat Suitability Using MaxEnt", { size: 34, bold: true }) }),
  P("Statistical Ecology — Assignment I", { align: AlignmentType.CENTER, run: { size: 26 }, after: 120 }),
  P("BS in Analytics and Sustainability Studies (2024–28)", { align: AlignmentType.CENTER, after: 60 }),
  P("Tata Institute of Social Sciences, Mumbai", { align: AlignmentType.CENTER, after: 700 }),
  P("Name: ____________________", { align: AlignmentType.CENTER, after: 60 }),
  P("Enrolment No.: ____________________", { align: AlignmentType.CENTER, after: 60 }),
  P("Course instructor: Prof. Praveen", { align: AlignmentType.CENTER, after: 60 }),
  P("November 2026", { align: AlignmentType.CENTER }),
  new Paragraph({ children: [new PageBreak()] }),
);

// Abstract
add(
  H1("Abstract"),
  P(`*Chromolaena odorata* (Siam weed) is a fast-spreading shrub from tropical America that now invades forests, plantations and fallow land across India. This study asks where in India the weed finds the right conditions to grow, and which conditions matter most. I combined ${fmt(nCells)} recorded locations of the species with climate data (WorldClim 2.1), elevation (SRTM) and a 2025 vegetation-greenness map (NDVI) from the Sentinel-2 satellite, and analysed them with MaxEnt, a widely used species distribution model. Out of 22 candidate variables, seven that did not repeat each other’s information were kept. The model performed well: its AUC, a score from 0.5 (no better than guessing) to 1 (perfect), was 0.907 on a random set of test records and 0.836 when whole regions were hidden from the model and predicted afterwards. Vegetation greenness was the strongest driver, followed by how much temperature and rainfall vary through the year. About 5.9 lakh km² (18% of India) was predicted suitable, mainly in the Eastern Ghats, Western Ghats, sub-Himalayan West Bengal and the Northeast. A third of this suitable land lies more than 50 km from any existing record, with Chhattisgarh the largest such area. These maps can help forest departments decide where to search for and control the weed first.`),
  P("**Keywords:** species distribution modelling; MaxEnt; invasive species; *Chromolaena odorata*; NDVI; habitat suitability; India"),
  new Paragraph({ children: [new PageBreak()] }),
);

// 1 Introduction
add(
  H1("1. Introduction"),
  P("*Chromolaena odorata* (L.) R.M. King & H. Rob. (family Asteraceae), commonly called Siam weed, is a fast-growing shrub from tropical America that has spread across tropical Asia and Africa and is now one of the most troublesome weeds of warm, wet regions (Zachariades et al., 2009). In India it forms dense stands in forest gaps, plantations, roadsides and abandoned fields, which stop young trees from establishing, reduce grazing and add fuel for dry-season fires (Zachariades et al., 2009). It also harms native plants below ground: in the Western Ghats, soil under Siam weed held over 25 times more spores of a harmful *Fusarium* fungus than soil under native plants (Mangla et al., 2008)."),
  P("Climate decides where the weed can survive. A global study found that it does well in warm, moist tropical climates but cannot cope with dry, cold or Mediterranean-type climates (Kriticos et al., 2005). In India, the areas most at risk from invasive plants overlap with the country’s biodiversity hotspots and coasts (Adhikari et al., 2015), and an earlier MaxEnt study found Siam weed to be driven mainly by temperature and moisture, with high risk in the Eastern Ghats, Western Ghats, Eastern Himalaya and the Northeast (Panda & Behera, 2019). These studies used climate alone; satellite measures of vegetation have rarely been added."),
  P("A species distribution model (SDM) compares conditions where a species has been found with conditions across a region to estimate which places suit it. MaxEnt (maximum entropy) is one of the most widely used SDMs. It needs only presence records, that is, places where the species was seen, and not confirmed absences, which is exactly the kind of data available here (Phillips et al., 2006; Elith et al., 2011). This study had three aims:"),
  bullet("to map where in India Siam weed can grow under current conditions;"),
  bullet("to find which climate, terrain and vegetation variables matter most, and what they mean for the plant’s ecology; and"),
  bullet("to test how far the map can be trusted, including in regions the model never saw, and to use it to point out where the weed is likely to spread next."),
);

// 2 Study area and data
add(
  H1("2. Study Area and Data"),
  H2("2.1 Study area"),
  P("The study covers all of India inside the official Survey of India boundary, about 3.27 million km² on the model grid. This includes the dry Thar Desert, the Indo-Gangetic plains, the Deccan plateau, the wet Western Ghats and Northeast, the Himalaya and the Andaman and Nicobar Islands."),
  H2("2.2 Occurrence records"),
  P(`The course dataset contained ${fmt(nRecords)} records of *C. odorata*, given as latitude and longitude (WGS84). Each record was checked for missing or impossible coordinates (none were found) and for repeats. ${C["Exact duplicate coordinates (additional copies)"]} records were exact repeats of another location, leaving ${fmt(C["Distinct coordinates"])} distinct places. Three fell outside India and five lay on coastal edges with no climate data. To avoid counting the same spot twice, only one record per grid square of about 1 km (30 arc-seconds) was kept, leaving **${fmt(nCells)} presence cells** (Table 1; Figure 1). The records are unevenly spread: Odisha (323 cells), Karnataka (214), West Bengal (170) and Andhra Pradesh (116) hold two-thirds of them, while most of central and northern India has none. Survey dates and GPS accuracy were not provided.`),
  table("Cleaning of occurrence records.", ["Step", "Records"],
    D.cleaning.map((r) => [r.step.replace("Chromolaena odorata", "*Chromolaena odorata*").replace(" (one per 30 arc-second cell)", " (one per ~1 km square)"), fmt(r.records)]), [7200, 1600], "cleaning"),
  figure("fig01_study_area_occurrences.png", 5.2, `Locations of *Chromolaena odorata* used in the model (${fmt(nCells)} presence cells, green dots) after removing repeated records and records without environmental data. Grey lines are state boundaries. Boundary: Survey of India; records: course dataset.`, "occ"),
  H2("2.3 Environmental variables"),
  P("Three kinds of maps were used, all at about 1 km resolution:"),
  bullet("**Climate:** the 19 bioclimatic variables (BIO1–BIO19) of WorldClim 2.1, which summarise temperature and rainfall patterns for 1970–2000 (Fick & Hijmans, 2017)."),
  bullet("**Terrain:** elevation from the Shuttle Radar Topography Mission (SRTM; Farr et al., 2007), and slope calculated from it."),
  bullet("**Vegetation:** NDVI (Normalised Difference Vegetation Index), a satellite measure of greenness from −1 to 1 (bare ground near 0, dense forest about 0.8), calculated as (near-infrared − red) / (near-infrared + red) from Sentinel-2 images (Drusch et al., 2012) in Google Earth Engine (Gorelick et al., 2017)."),
  P("All Sentinel-2 images from 2025 were used; clouds and shadows were removed with the Cloud Score+ mask (Pasquarella et al., 2023) and the clear values averaged over the year. Every square in India had at least three clear observations (typically 57)."),
  P("A yearly rather than seasonal NDVI average was chosen, because one season differs across India: October–December is the flowering season in the Eastern Ghats (Vara Lakshmi & Raju, 2011) but the rainy season in Tamil Nadu. A yearly average treats all regions alike and has more cloud-free images (October–December check in Appendix A3)."),
  P("All maps share the same projection (WGS84), square size (30 arc-seconds) and extent (a 3,641 × 3,509 grid matching WorldClim), clipped to India. The seven variables used are listed in Table 2 and mapped in Figure 2; all 22 candidates are in Table A2 and Figure A1."),
  table("Environmental variables used in the final model and what they describe.", ["Variable", "What it measures", "Unit", "Source"],
    [["NDVI", "Greenness of vegetation (yearly average, 2025)", "−1 to 1", "Sentinel-2, Google Earth Engine"],
     ["Elevation", "Height above sea level", "m", "SRTM"],
     ["BIO2", "Mean diurnal range: average gap between day and night temperature", "°C", "WorldClim 2.1"],
     ["BIO4", "Temperature seasonality: how much temperature changes through the year", "SD × 100", "WorldClim 2.1"],
     ["BIO12", "Annual precipitation: total yearly rainfall", "mm", "WorldClim 2.1"],
     ["BIO14", "Precipitation of the driest month", "mm", "WorldClim 2.1"],
     ["BIO15", "Precipitation seasonality: how unevenly rain falls through the year", "%", "WorldClim 2.1"]],
    [1300, 4300, 1100, 2300], "vars"),
  figure("fig02_predictors.png", 6.3, "The seven environmental variables used in the model, clipped to India at about 1 km. Each panel has its own colour scale (shown on the right); colours span the 1st–99th percentile of values. Data: WorldClim 2.1; SRTM; Copernicus Sentinel-2 via Google Earth Engine.", "preds"),
);

// 3 Methods
add(
  H1("3. Methods"),
  H2("3.1 Choosing the variables"),
  P("Many climate variables carry almost the same information. When two variables move together (known as multicollinearity), the model cannot tell which one really matters, splits the credit between them at random, and the results become hard to interpret (Dormann et al., 2013; Merow et al., 2013). I started with 22 variables but kept seven, because many of them were nearly duplicates. For example, almost all the temperature variables were more than 90% correlated with elevation. I used a fixed ecological priority order (greenness first, then elevation, winter cold, water supply and seasonality) and went down the list one by one, dropping any variable with a correlation of 0.8 or more (|r| ≥ 0.8) to a variable already kept, up to seven variables. All of this was decided before fitting any model. The correlations were measured at 10,000 random points across India, not at the weed records, so the selection could not be adjusted to make the results look better.[^1] The variables kept were NDVI, elevation, BIO12, BIO15, BIO4, BIO2 and BIO14 (Figure 3). Coldest-month temperature (BIO6), which one might expect to matter for a frost-sensitive shrub, was dropped because across India it rises and falls almost exactly with elevation (r = −0.91); elevation therefore also stands in for temperature."),
  figure("fig03_predictor_correlations.png", 5.4, "Correlation (Pearson r) between the 22 candidate variables at 10,000 random points across India. Red cells: variables that rise together; blue cells: one rises as the other falls (see colour bar). Variables kept in the model are labelled in red; values printed in white are strong correlations (|r| ≥ 0.8).", "corr"),
  H2("3.2 Running MaxEnt"),
  P("I ran MaxEnt (Phillips et al., 2006) in Python with the elapid library (Anderson, 2023), using the default settings of MaxEnt 3.4.4 recommended by Merow et al. (2013). The choices were:"),
  bullet("**Background points:** 10,000 random squares across India, plus the training records (10,924 in total), to describe the conditions available."),
  bullet("**Training and testing:** 75% of the presence cells (924) to build the model and a random 25% (308) to test it."),
  bullet("**Feature classes** (the shapes a variable can take in the model): automatic, giving linear, quadratic, product and hinge features."),
  bullet("**Regularisation multiplier:** 1, the default penalty that keeps the model from fitting noise."),
  bullet("**Output:** cloglog suitability from 0 (unsuitable) to 1 (highly suitable) (Phillips et al., 2017), with response curves and a jackknife test of variable importance."),
  H2("3.3 Testing the model"),
  P("Accuracy was measured with the **AUC** (area under the ROC curve): the chance that a random presence location scores higher than a random background point (0.5 = guessing, 1 = perfect). Because random test points often lie next to training points (Roberts et al., 2017), a stricter **spatial cross-validation** was also run: the records were split into five regions (Western Ghats, Eastern Ghats, Bengal–Jharkhand, Northeast, Andaman Islands), and each region was hidden in turn, the model rebuilt on the other four, and the hidden region scored."),
  H2("3.4 Mapping suitable area and survey priorities"),
  P("A **threshold** of 0.297 (the value that best separates training records from background, maximising sensitivity plus specificity) was used to split the map into suitable and unsuitable areas, summed by state. Suitable squares more than 50 km from any record were marked as **survey priorities**. A **MESS** (multivariate environmental similarity surface) map showed where conditions fall outside those at the recorded sites, where predictions are less reliable (Elith et al., 2010)."),
);

// 4 Results
add(
  H1("4. Results"),
  H2("4.1 Where Siam weed can grow"),
  P(`High suitability was predicted along the Eastern Ghats and coastal hills of Odisha and northern Andhra Pradesh, the Western Ghats and Kerala coast, sub-Himalayan West Bengal and Sikkim, the hills of the Northeast and parts of the Andaman Islands (Figure 4a). The dry northwest, Gangetic plains and high Himalaya were unsuitable. Using the threshold, about **5.9 lakh km² (18.1% of India)** was suitable (Figure 4b). Odisha had the most suitable land (${fmt(st.Odisha.suitable_km2)} km², ${st.Odisha.suitable_percent}% of the state), followed by Karnataka, West Bengal, Andhra Pradesh, Assam and Kerala. Mizoram (99%), Kerala (93%) and Meghalaya (82%) were almost entirely suitable (Table 3; Figure 5).`),
  figure("fig04_habitat_suitability.png", 6.3, "Predicted habitat suitability of *Chromolaena odorata* in India. (a) Suitability score from 0 (pale yellow, unsuitable) to 1 (dark red, highly suitable). (b) Suitable (red) and unsuitable (grey) areas using the threshold of 0.297, with presence cells as black dots. Boundary: Survey of India.", "map"),
  table("Suitable area in the ten states or union territories with the most suitable land.", ["State / UT", "Total area (km²)", "Suitable (km²)", "Suitable (%)", "Average score"],
    D.states.slice(0, 10).map((s) => [s.state_ut, fmt(s.area_km2), fmt(s.suitable_km2), s.suitable_percent.toFixed(1), s.mean_suitability.toFixed(2)]),
    [2700, 1600, 1600, 1400, 1600], "states"),
  figure("fig05_suitable_area_by_state.png", 5.2, "Suitable area (red bars, thousand km²) in the fifteen states or union territories with the most suitable land; labels show the share of each state that is suitable.", "statefig"),
  H2("4.2 Which variables matter most"),
  P("NDVI was the most important variable on every measure (Table 4; Figures 6 and 7). It had the highest **percent contribution** (31.7%; how much it improved the model while the model was being built), a high **permutation importance** (26.5%; how much accuracy drops when its values are shuffled at random), the highest score when used on its own in the jackknife (training gain 0.84, where **gain** measures how much better the model fits than a flat, uniform map), and the largest drop when left out (from 1.190 to 1.072). So greenness carries information no other variable provides. Temperature seasonality (BIO4, 26.0%) and rainfall seasonality (BIO15, 19.4%) came next. Day–night temperature range (BIO2) contributed only 7.5% but had the highest permutation importance (35.7%). The two measures disagree here because the climate variables still overlap partly: BIO2 shares the \"humid versus dry climate\" signal with BIO4, BIO15 and BIO12, so it got little credit while the model was being built, yet the final model depends on its sharp cut-off, and shuffling it hurts accuracy a lot. The other three added less."),
  table("Importance of each variable.", ["Variable", "Percent contribution (%)", "Permutation importance (%)", "Gain when used alone", "AUC when used alone"],
    D.importance.map((r) => {
      const n = { ndvi: "NDVI", elev: "Elevation", bio04: "BIO4", bio15: "BIO15", bio02: "BIO2", bio12: "BIO12", bio14: "BIO14" }[r.variable];
      return [n, r.contribution.toFixed(1), r.permutation.toFixed(1), J[`Training gain with only ${r.variable}`].toFixed(2), J[`AUC with only ${r.variable}`].toFixed(3)];
    }), [1600, 1900, 1900, 1800, 1800], "imp"),
  figure("fig07_variable_importance.png", 5.2, "Importance of each variable: percent contribution (blue) and permutation importance (orange). Longer bars mean a bigger effect on the model.", "impfig"),
  figure("fig08_jackknife.png", 6.3, "Jackknife test. For each variable: the model without it (light teal), the model with only that variable (dark blue) and the full model with all variables (red), measured as (a) training gain, (b) test gain and (c) test AUC. A short teal bar means the variable holds information found nowhere else; a long blue bar means the variable is useful on its own.", "jack"),
  H2("4.3 How suitability changes with each variable"),
  P("Suitability rose steeply once NDVI passed about 0.3, peaked near 0.7 and dipped slightly in the greenest places (Figure 8). Suitability fell as temperature seasonality rose above about 500 (BIO4) and dropped sharply where day–night temperature difference exceeded about 12 °C (BIO2). For rainfall seasonality (BIO15) it peaked at about 110%, meaning a clearly seasonal monsoon climate but not an extremely dry one. Suitability was highest between about 400 and 800 m elevation and fell steadily above 2,000 m. The curve for annual rainfall (BIO12) shows high values below 500 mm and a dip near 900 mm; almost no records exist at those values, so this part is an extrapolation artefact, not a real preference. Above about 1,200 mm, where the records lie, suitability is high and falls only slowly with more rain."),
  figure("fig06_response_curves.png", 6.3, "Response curves, ordered by importance. Each red line shows how predicted suitability (cloglog, 0–1) changes as one variable changes, with the other variables held at their average value.", "resp"),
  H2("4.4 Suitable areas far from known records"),
  P(`About **1.9 lakh km² (32.6% of the suitable area)** lies more than 50 km from any record (Figure 9; Table 5). Chhattisgarh has the largest such area (27,057 km², 84% of its suitable land) even though the dataset has no records there; Andhra Pradesh, West Bengal, Tamil Nadu and Maharashtra follow. In Maharashtra, Bihar and Nagaland most of the suitable land is far from any record.`),
  figure("fig11_survey_priority.png", 6.3, "Survey priorities. (a) Suitable areas more than 50 km from any record (dark red), suitable areas within 50 km of a record (light orange) and unsuitable areas (grey); black dots are presence cells. (b) Area of suitable land more than 50 km from records in the ten leading states; labels give the share of each state’s suitable land.", "survey"),
  table("Suitable land more than 50 km from any record (eight leading states).", ["State / UT", "Suitable (km²)", "Far from records (km²)", "Share of suitable (%)"],
    D.survey.map((s) => [s.state_ut, fmt(s.suitable_km2), fmt(s.suitable_far_from_records_km2), s.share_of_suitable_far_from_records_percent.toFixed(0)]),
    [2800, 2000, 2400, 1800], "surveytab"),
);

// 5 Evaluation and interpretation
add(
  H1("5. Model Evaluation and Interpretation"),
  H2("5.1 What the AUC tells us"),
  P("The training AUC was 0.899 and the test AUC 0.907 ± 0.005 (Table 6; Figure 10a). In plain terms, the model gives a randomly chosen test record a higher score than a random background point about 91% of the time, which is usually rated as high accuracy. At the chosen threshold only 8.1% of test records were wrongly classed as unsuitable (omission; Figure 10b)."),
  table("Model evaluation summary.", ["Measure", "Value"],
    [["Training AUC", "0.899"], ["Test AUC (random 25%)", "0.907 ± 0.005"],
     ["Training gain (regularised / unregularised)", "1.190 / 1.280"], ["Test gain", "1.351"],
     ["Spatial test: AUC vs all-India background", "0.836 ± 0.102"], ["Spatial test: AUC within hidden region", "0.763 ± 0.194"],
     ["Spatial test: records missed at threshold", "42.7%"], ["Suitable area (% of India)", "18.1%"]],
    [5800, 3200], "eval"),
  figure("fig09_roc_omission.png", 6.3, "(a) ROC curves: the share of records correctly predicted (sensitivity) against the share of India predicted suitable, for training (red) and test (blue) data; the dotted line is a random model (AUC = 0.5). (b) Share of records missed (training in red, test in purple) and share of background predicted suitable (blue) at different cumulative thresholds; the dotted line is the expected omission.", "roc"),
  P("**Strengths and weaknesses of AUC.** AUC needs no threshold and sums up ranking ability in one number. It also has known weaknesses (Lobo et al., 2008). It depends on the size of the study area: India includes huge, obviously unsuitable areas such as the Thar Desert and the high Himalaya, which are easy to tell apart from the records and so push AUC up. Background points are not true absences, so AUC can never reach 1 and does not show the actual chance of finding the plant. Random test points close to training points also test filling in gaps rather than predicting new areas (Hijmans, 2012; Roberts et al., 2017)."),
  H2("5.2 Signs of overfitting"),
  P(`**Overfitting** means a model memorises its training data instead of learning general rules, so it looks good on familiar data but fails elsewhere. The random test showed little sign of it (training and test AUC almost equal), but the spatial test did (Table 7; Figure 11). Averaged over the five hidden regions, AUC fell to 0.836 against all-India background and 0.763 inside the hidden region, and 42.7% of hidden records fell below the threshold. The model predicted the Eastern Ghats (${cv[1].test_auc_vs_region_background.toFixed(2)} within the region) and Bengal–Jharkhand (${cv[2].test_auc_vs_region_background.toFixed(2)}) well and the Western Ghats (${cv[0].test_auc_vs_region_background.toFixed(2)}) reasonably, but the Northeast (${cv[3].test_auc_vs_region_background.toFixed(2)}) poorly and the Andaman Islands (${cv[4].test_auc_vs_region_background.toFixed(2)}, only 24 records) no better than chance. So part of what the model learns is specific to each region, the kind of overfitting that random tests hide and spatial tests reveal (Radosavljevic & Anderson, 2014).`),
  table("Spatial cross-validation: scores for each hidden region.", ["Hidden region", "Records", "AUC vs all-India background", "AUC within region", "Records missed"],
    cv.map((r, i) => [["Western Ghats", "Eastern Ghats", "Bengal–Jharkhand", "Northeast", "Andaman Islands"][i], String(r.test_presences),
      r.test_auc_vs_india_background.toFixed(3), r.test_auc_vs_region_background.toFixed(3), `${(100 * r.test_omission_at_T10).toFixed(0)}%`]),
    [2400, 1200, 2200, 1700, 1500], "cv"),
  figure("fig10_spatial_cv.png", 6.3, "Spatial cross-validation. (a) The five regions, each hidden from the model in turn (colours show regions; n = number of records). (b) AUC for each hidden region against all-India background (light blue) and within the region (dark blue); the dotted line marks a random model (AUC = 0.5).", "cvfig"),
  P(`The MESS map (Figure 12) helps explain where the model can and cannot be trusted. About 55% of India, mostly the dry northwest and the Gangetic plains, has conditions outside those at any record, mainly a larger day–night temperature range (BIO2) and stronger temperature seasonality (BIO4). These areas are unsuitable anyway; only ${fmt(D.extra.novel_suitable_km2)} km² of the suitable land falls in novel conditions, so the suitable areas are mostly based on conditions the weed is known to grow in.`),
  figure("fig12_environmental_novelty.png", 6.3, "Environmental novelty (MESS). (a) Similarity to conditions at the recorded sites: blue = similar, red = conditions not seen at any record (negative values), where predictions are less reliable. (b) The variable that differs most in each novel area (colours in the legend); grey = not novel.", "mess"),
  H2("5.3 What the variables mean ecologically"),
  P("The strong role of NDVI shows that Siam weed is tied to productive, moist, well-vegetated land; NDVI combines water availability, land cover and disturbance in one measure (Pettorelli et al., 2005). The slight drop in the greenest places fits a light-loving shrub of forest edges and gaps rather than closed forest (Zachariades et al., 2009). The importance of low temperature seasonality and a small day–night temperature range points to a preference for stable, humid tropical climates. This matches Kriticos et al. (2005), who showed that cold and dry climates limit the species. Rainfall seasonality reflects a need for a monsoon climate that is seasonal but not harsh, and the elevation curve, which also stands in for temperature, shows that cold stops the weed from spreading uphill. These results agree with Panda and Behera (2019), who found temperature and moisture to be the main drivers of Siam weed in India."),
  H2("5.4 What the predicted distribution tells us"),
  P("Siam weed is already recorded in most of the highly suitable regions, but a third of the suitable land lies far from any record, notably in Chhattisgarh, Andhra Pradesh, Tamil Nadu and Maharashtra. Given the uneven sampling, these are places where the weed could establish or may already be unrecorded, not places where it is absent."),
);

// 6 Applications
add(
  H1("6. Applications"),
  P("**Conservation planning.** The suitable areas overlap with India’s biodiversity hotspots, the Western Ghats, the Eastern Himalaya and the Northeast, and with the forests of the Eastern Ghats (Adhikari et al., 2015). Laying the suitability map over protected areas, tiger reserves and forest restoration sites shows where removing young infestations early would best protect native plants and tree regeneration."),
  P("**Climate change impact studies.** Since temperature seasonality, day–night temperature range and elevation shape where the weed grows, the model can be applied to future WorldClim climate scenarios to see whether warming opens up new land uphill or further north. Such projections need care wherever future conditions fall outside those seen today."),
  P("**Invasive species risk.** The survey-priority map gives forest departments a ready list of where to look first: suitable land far from known records, led by Chhattisgarh, Andhra Pradesh, Tamil Nadu and Maharashtra. The strong link with NDVI and forest gaps also suggests that opening up the canopy through logging, shifting cultivation or fire can raise local invasion risk."),
);

// 7 Limitations
add(
  H1("7. Limitations"),
  bullet("**Sampling bias.** Records are concentrated in a few states, so the model partly reflects where people surveyed rather than where the weed truly occurs (Phillips et al., 2009).[^2]"),
  bullet("**Presence-only data.** Background points are not confirmed absences, so the map shows relative suitability, not a guaranteed chance of finding the plant."),
  bullet("**Different time periods.** Climate represents 1970–2000, while NDVI comes from one year (2025)."),
  bullet("**NDVI shows greenness, not the weed itself.** At about 1 km it describes the surrounding landscape."),
  bullet("**Missing factors.** Seed spread, competition, land use and fire were not included, so not every suitable place will be occupied."),
  bullet("**Weak transfer.** Predictions within the Northeast and for the Andaman Islands are unreliable, as the spatial test showed."),
);

// 8 Conclusion
add(
  H1("8. Conclusion"),
  P("Combining climate, elevation and Sentinel-2 greenness in MaxEnt showed that about 18% of India is suitable for Siam weed, mainly in the Eastern Ghats, Western Ghats, sub-Himalayan West Bengal and the Northeast. Vegetation greenness was the strongest driver, followed by temperature and rainfall seasonality, pointing to green, humid and thermally stable land at low to medium elevation. The model was accurate on random test records and on most hidden regions, but weak in the Northeast and the Andaman Islands. A third of the suitable land lies far from any record, with Chhattisgarh the largest such area, and these places should be the first targets for surveys and early control."),
);

// References
const refs = [
  "Adhikari, D., Tiwary, R., & Barik, S. K. (2015). Modelling hotspots for invasive alien plants in India. *PLoS ONE, 10*(7), e0134665. https://doi.org/10.1371/journal.pone.0134665",
  "Anderson, C. B. (2023). elapid: Species distribution modeling tools for Python. *Journal of Open Source Software, 8*(84), 4930. https://doi.org/10.21105/joss.04930",
  "Dormann, C. F., Elith, J., Bacher, S., Buchmann, C., Carl, G., Carré, G., Marquéz, J. R. G., Gruber, B., Lafourcade, B., Leitão, P. J., Münkemüller, T., McClean, C., Osborne, P. E., Reineking, B., Schröder, B., Skidmore, A. K., Zurell, D., & Lautenbach, S. (2013). Collinearity: A review of methods to deal with it and a simulation study evaluating their performance. *Ecography, 36*(1), 27–46. https://doi.org/10.1111/j.1600-0587.2012.07348.x",
  "Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., Hoersch, B., Isola, C., Laberinti, P., Martimort, P., Meygret, A., Spoto, F., Sy, O., Marchese, F., & Bargellini, P. (2012). Sentinel-2: ESA’s optical high-resolution mission for GMES operational services. *Remote Sensing of Environment, 120*, 25–36. https://doi.org/10.1016/j.rse.2011.11.026",
  "Elith, J., Phillips, S. J., Hastie, T., Dudík, M., Chee, Y. E., & Yates, C. J. (2011). A statistical explanation of MaxEnt for ecologists. *Diversity and Distributions, 17*(1), 43–57. https://doi.org/10.1111/j.1472-4642.2010.00725.x",
  "Elith, J., Kearney, M., & Phillips, S. (2010). The art of modelling range-shifting species. *Methods in Ecology and Evolution, 1*(4), 330–342. https://doi.org/10.1111/j.2041-210X.2010.00036.x",
  "Farr, T. G., Rosen, P. A., Caro, E., Crippen, R., Duren, R., Hensley, S., Kobrick, M., Paller, M., Rodriguez, E., Roth, L., Seal, D., Shaffer, S., Shimada, J., Umland, J., Werner, M., Oskin, M., Burbank, D., & Alsdorf, D. (2007). The Shuttle Radar Topography Mission. *Reviews of Geophysics, 45*(2), RG2004. https://doi.org/10.1029/2005RG000183",
  "Fick, S. E., & Hijmans, R. J. (2017). WorldClim 2: New 1-km spatial resolution climate surfaces for global land areas. *International Journal of Climatology, 37*(12), 4302–4315. https://doi.org/10.1002/joc.5086",
  "Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., & Moore, R. (2017). Google Earth Engine: Planetary-scale geospatial analysis for everyone. *Remote Sensing of Environment, 202*, 18–27. https://doi.org/10.1016/j.rse.2017.06.031",
  "Hijmans, R. J. (2012). Cross-validation of species distribution models: Removing spatial sorting bias and calibration with a null model. *Ecology, 93*(3), 679–688. https://doi.org/10.1890/11-0826.1",
  "Kriticos, D. J., Yonow, T., & McFadyen, R. E. (2005). The potential distribution of *Chromolaena odorata* (Siam weed) in relation to climate. *Weed Research, 45*(4), 246–254. https://doi.org/10.1111/j.1365-3180.2005.00458.x",
  "Vara Lakshmi, P., & Raju, A. J. S. (2011). *Chromolaena odorata* (L.) King & H.E. Robins (Asteraceae), an important nectar source for adult butterflies. *Journal of Threatened Taxa, 3*(2), 1542–1547. https://threatenedtaxa.org/index.php/JoTT/article/view/603",
  "Lobo, J. M., Jiménez-Valverde, A., & Real, R. (2008). AUC: A misleading measure of the performance of predictive distribution models. *Global Ecology and Biogeography, 17*(2), 145–151. https://doi.org/10.1111/j.1466-8238.2007.00358.x",
  "Mangla, S., Inderjit, & Callaway, R. M. (2008). Exotic invasive plant accumulates native soil pathogens which inhibit native plants. *Journal of Ecology, 96*(1), 58–67. https://doi.org/10.1111/j.1365-2745.2007.01312.x",
  "Merow, C., Smith, M. J., & Silander, J. A., Jr. (2013). A practical guide to MaxEnt for modeling species’ distributions: What it does, and why inputs and settings matter. *Ecography, 36*(10), 1058–1069. https://doi.org/10.1111/j.1600-0587.2013.07872.x",
  "Panda, R. M., & Behera, M. D. (2019). Assessing harmony in distribution patterns of plant invasions: A case study of two invasive alien species in India. *Biodiversity and Conservation, 28*(8–9), 2245–2258. https://doi.org/10.1007/s10531-018-1640-9",
  "Pasquarella, V. J., Brown, C. F., Czerwinski, W., & Rucklidge, W. J. (2023). Comprehensive quality assessment of optical satellite imagery using weakly supervised video learning. In *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition Workshops* (pp. 2125–2135). IEEE. https://doi.org/10.1109/CVPRW59228.2023.00206",
  "Pettorelli, N., Vik, J. O., Mysterud, A., Gaillard, J.-M., Tucker, C. J., & Stenseth, N. C. (2005). Using the satellite-derived NDVI to assess ecological responses to environmental change. *Trends in Ecology & Evolution, 20*(9), 503–510. https://doi.org/10.1016/j.tree.2005.05.011",
  "Phillips, S. J., Anderson, R. P., Dudík, M., Schapire, R. E., & Blair, M. E. (2017). Opening the black box: An open-source release of Maxent. *Ecography, 40*(7), 887–893. https://doi.org/10.1111/ecog.03049",
  "Phillips, S. J., Anderson, R. P., & Schapire, R. E. (2006). Maximum entropy modeling of species geographic distributions. *Ecological Modelling, 190*(3–4), 231–259. https://doi.org/10.1016/j.ecolmodel.2005.03.026",
  "Phillips, S. J., Dudík, M., Elith, J., Graham, C. H., Lehmann, A., Leathwick, J., & Ferrier, S. (2009). Sample selection bias and presence-only distribution models: Implications for background and pseudo-absence data. *Ecological Applications, 19*(1), 181–197. https://doi.org/10.1890/07-2153.1",
  "Radosavljevic, A., & Anderson, R. P. (2014). Making better Maxent models of species distributions: Complexity, overfitting and evaluation. *Journal of Biogeography, 41*(4), 629–643. https://doi.org/10.1111/jbi.12227",
  "Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F., & Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881",
  "Zachariades, C., Day, M., Muniappan, R., & Reddy, G. V. P. (2009). *Chromolaena odorata* (L.) King and Robinson (Asteraceae). In R. Muniappan, G. V. P. Reddy, & A. Raman (Eds.), *Biological control of tropical weeds using arthropods* (Chapter 8). Cambridge University Press.",
];
refs.sort((a, b) => a.replace(/&\s/g, "").localeCompare(b.replace(/&\s/g, "")));
add(
  new Paragraph({ children: [new PageBreak()] }),
  H1("References"),
  ...refs.map((r) => new Paragraph({ children: runs(r, { size: 22 }), alignment: AlignmentType.LEFT,
    indent: { left: 720, hanging: 720 }, spacing: { after: 100, line: 276 } })),
  P("**Data sources.** Occurrence records: Statistical Ecology course dataset (TISS, 2026). Boundaries: Survey of India. Climate: WorldClim 2.1. Elevation: SRTM via WorldClim. Vegetation: Copernicus Sentinel-2 Level-2A (European Space Agency), accessed through Google Earth Engine.", { before: 160, run: { size: 22 } }),
);

// Appendix
add(
  new Paragraph({ children: [new PageBreak()] }),
  H1("Appendix"),
  ...table("MaxEnt settings.", ["Setting", "Value"],
    [["Implementation", "Python (elapid features; MaxEnt objective); MaxEnt Java 3.4.4 output format"],
     ["Feature classes", "Auto → linear, quadratic, product, hinge"], ["Regularisation multiplier", "1.0"],
     ["Background points", "10,000 random cells across India + 924 training presences = 10,924"],
     ["Presence cells", "1,232 (924 training, 308 test; random 25%)"], ["Duplicates", "One record per 30-arc-second cell"],
     ["Output format", "Cloglog"], ["Response curves / jackknife", "Yes / Yes"], ["Random seed", "42"],
     ["Spatial cross-validation", "5 k-means regions, 20 km buffer"]], [3200, 5800], null, null, "Table A1"),
  ...table("Predictor screening (priority order; |r| ≥ 0.8 excluded; maximum seven).", ["#", "Variable", "Most correlated retained", "r", "Decision"],
    D.selection.map((r) => [String(r.priority), r.variable.replace(/^bio0?/, "BIO").replace("elev", "Elevation").replace("ndvi", "NDVI").replace("slope", "Slope"),
      String(r.most_correlated_retained || "—").replace(/^bio0?/, "BIO").replace("elev", "Elevation").replace("ndvi", "NDVI"),
      r.r === "" ? "—" : Number(r.r).toFixed(2).replace("-", "−"),
      r.retained ? "Retained" : r.decision.replace("not retained: ", "Excluded: ").replace(">=", "≥").replace(/with (\w+)/, (m, v) => "with " + v.replace(/^bio0?/, "BIO").replace("elev", "elevation"))]),
    [500, 1400, 2000, 900, 4200], null, null, "Table A2"),
  figure("figA1_all_candidate_layers.png", 6.3, "All 22 candidate predictors, clipped to India (colour scaled to the 1st–99th percentile).", "a1", "Figure A1"),
  H2("A3. Check with October–December NDVI"),
  P("To see whether the choice of NDVI period mattered, the model was re-run with an October–December NDVI average instead of the yearly one. Accuracy, the leading variables and the map were almost the same (Table A3; Figure A2), so the conclusions do not depend on the NDVI period."),
  ...table("Main model (yearly NDVI) compared with the October–December NDVI check.", ["Measure", "Yearly NDVI (main)", "Oct–Dec NDVI"],
    [["Training AUC", "0.899", "0.903"], ["Test AUC (random 25%)", "0.907", "0.909"],
     ["Spatial test: AUC vs all-India background", "0.836", "0.853"], ["Spatial test: AUC within hidden region", "0.763", "0.768"],
     ["Top three variables (percent contribution)", "NDVI, BIO4, BIO15", "BIO4, NDVI, BIO15"],
     ["Agreement between the two suitability maps (r)", "—", "0.975"]], [4400, 2300, 2300], null, null, "Table A3"),
  figure("figA2_ndvi_window_sensitivity.png", 6.3, "Sensitivity to the NDVI time window: (a) suitability predicted with October–December NDVI; (b) difference from the main (annual NDVI) model.", "a2", "Figure A2"),
  P("**A4. Outputs and reproducibility.** All MaxEnt outcomes (results page, suitability grid, coefficients, omission and prediction tables, response curves and jackknife plots), the spatial cross-validation, the sensitivity run and the data-preparation tables are included in the submitted ZIP file (Chromolaena_odorata_India_outcomes.zip). Processing scripts: prepare_india_ndvi.py, india_select_variables.py, maxent_java_style.py (--extent india), india_spatial_validation.py, india_report_figures.py, india_report_plots.py and india_extra_analyses.py."),
);

// ---------------------------------------------------------------- document
const doc = new Document({
  creator: "Student", title: "Chromolaena odorata habitat suitability in India (MaxEnt)",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 28, bold: true, font: FONT }, paragraph: { spacing: { before: 300, after: 160 }, outlineLevel: 0, keepNext: true } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 24, bold: true, italics: true, font: FONT }, paragraph: { spacing: { before: 200, after: 100 }, outlineLevel: 1, keepNext: true } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] }] },
  footnotes: {
    1: { children: [new Paragraph({ children: runs("Excluded because |r| ≥ 0.8 with an already retained variable: BIO1, BIO5, BIO6, BIO8, BIO9, BIO10 and BIO11 with elevation (r = −0.90 to −0.98); BIO13 and BIO16 with BIO12 (0.92, 0.96); BIO17 with BIO14 (0.92); BIO3 and BIO7 with BIO4 (−0.87, 0.90). BIO18, BIO19 and slope were not strongly correlated but the seven-variable limit had been reached. Full list in Appendix Table A2.", { size: 18 }) })] },
    2: { children: [new Paragraph({ children: runs("Four states (Odisha, Karnataka, West Bengal and Andhra Pradesh) hold about two-thirds of the 1,232 presence cells, while most of central and northern India has none. Because MaxEnt has no absence data, unsurveyed areas are treated like places without the weed, so suitability there may be underestimated. Chhattisgarh, for example, has no records yet 32,314 km² is predicted suitable; such areas are therefore treated as survey priorities, not as confirmed absences.", { size: 18 }) })] },
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
    children: body,
  }],
});

const out = path.join(__dirname, "Name_EnrolNo_Chromolaena_odorata.docx");
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log("wrote", out, figNo, "main figures", tabNo, "main tables"); });
