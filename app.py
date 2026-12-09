"""Coursera Learner Career Insights: interactive explorer.

Run locally with:  streamlit run app.py
Data: customer_train.csv (19,158 learners, 14 columns) from the Kaggle dataset
"HR Analytics: Job Change of Data Scientists", the same file the notebook uses.

The app filters the learner survey and shows the job-change rate of the
selected learners against the overall rate of all learners (the baseline),
which is the comparison the analysis in HR_job_change_analysis.ipynb makes.
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_FILE = "customer_train.csv"

EXPERIENCE_ORDER = ["<1"] + [str(i) for i in range(1, 21)] + [">20"]
COMPANY_SIZE_ORDER = [
    "<10",
    "10-49",
    "50-99",
    "100-499",
    "500-999",
    "1000-4999",
    "5000-9999",
    "10000+",
]
ENROLL_ORDER = ["no_enrollment", "Part time course", "Full time course"]
CDI_BINS = [0.0, 0.6, 0.7, 0.8, 0.9, 1.0]
CDI_LABELS = ["<=0.60", "0.60-0.70", "0.70-0.80", "0.80-0.90", ">0.90"]

NOT_RECORDED = "Not recorded"
MIN_GROUP = 30  # groups smaller than this are hidden, as in the notebook
BAR_COLOR = "#4C78A8"
BASELINE_COLOR = "#C0392B"

st.set_page_config(
    page_title="Coursera Learner Career Insights",
    page_icon="🎓",
    layout="wide",
)


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading the learner survey...")
def load_data(source) -> pd.DataFrame:
    """Read the survey and add the labels the filters and charts use."""
    df = pd.read_csv(source)

    df["job_change"] = df["job_change"].astype(bool)
    df["experience"] = pd.Categorical(df["experience"], EXPERIENCE_ORDER, ordered=True)
    df["company_size"] = pd.Categorical(df["company_size"], COMPANY_SIZE_ORDER, ordered=True)
    df["enrolled_university"] = pd.Categorical(
        df["enrolled_university"], ENROLL_ORDER, ordered=True
    )

    # Missing categories get an explicit label so they can be filtered and read.
    df["experience_label"] = df["experience"].astype(object).fillna(NOT_RECORDED)
    df["company_size_label"] = df["company_size"].astype(object).fillna(NOT_RECORDED)
    df["enroll_label"] = df["enrolled_university"].astype(object).fillna(NOT_RECORDED)
    df["cdi_band"] = pd.cut(df["city_development_index"], CDI_BINS, labels=CDI_LABELS)
    return df


data_path = Path(__file__).parent / DATA_FILE
if data_path.exists():
    df = load_data(str(data_path))
else:
    st.title("Coursera Learner Career Insights")
    st.warning(
        f"`{DATA_FILE}` was not found next to `app.py`. Upload it to continue, "
        "or put the file in the same folder as the app."
    )
    uploaded = st.file_uploader("Upload customer_train.csv", type="csv")
    if uploaded is None:
        st.stop()
    df = load_data(uploaded)

TOTAL_LEARNERS = len(df)
BASELINE = df["job_change"].mean()
CDI_MIN = float(df["city_development_index"].min())
CDI_MAX = float(df["city_development_index"].max())

EXPERIENCE_OPTIONS = EXPERIENCE_ORDER + [NOT_RECORDED]
SIZE_OPTIONS = COMPANY_SIZE_ORDER + [NOT_RECORDED]
ENROLL_OPTIONS = ENROLL_ORDER + [NOT_RECORDED]

PRESETS = {
    "Everyone (the baseline)": {
        "experience": EXPERIENCE_OPTIONS,
        "company_size": SIZE_OPTIONS,
        "enrollment": ENROLL_OPTIONS,
        "cdi": (CDI_MIN, CDI_MAX),
    },
    "Junior learners (0-2 years)": {
        "experience": ["<1", "1", "2"],
        "company_size": SIZE_OPTIONS,
        "enrollment": ENROLL_OPTIONS,
        "cdi": (CDI_MIN, CDI_MAX),
    },
    "Senior at large companies (10+ years, 1,000+ employees)": {
        "experience": [str(i) for i in range(10, 21)] + [">20"],
        "company_size": ["1000-4999", "5000-9999", "10000+"],
        "enrollment": ENROLL_OPTIONS,
        "cdi": (CDI_MIN, CDI_MAX),
    },
    "Cities with development index below 0.70": {
        "experience": EXPERIENCE_OPTIONS,
        "company_size": SIZE_OPTIONS,
        "enrollment": ENROLL_OPTIONS,
        "cdi": (CDI_MIN, 0.70),
    },
    "No current company on record": {
        "experience": EXPERIENCE_OPTIONS,
        "company_size": [NOT_RECORDED],
        "enrollment": ENROLL_OPTIONS,
        "cdi": (CDI_MIN, CDI_MAX),
    },
}


# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------
st.title("Coursera Learner Career Insights")
st.markdown(
    f"Who is looking for a new job after data-science training? This page filters the "
    f"survey of **{TOTAL_LEARNERS:,} learners** and compares the job-change rate of any "
    f"group against **{BASELINE:.1%}**, the rate for all learners. That baseline is what "
    "the analysis in the project notebook compares every segment against."
)

# --------------------------------------------------------------------------
# Sidebar filters
# --------------------------------------------------------------------------
st.sidebar.header("Filters")

st.session_state.setdefault("experience_filter", EXPERIENCE_OPTIONS)
st.session_state.setdefault("size_filter", SIZE_OPTIONS)
st.session_state.setdefault("enroll_filter", ENROLL_OPTIONS)
st.session_state.setdefault("cdi_filter", (CDI_MIN, CDI_MAX))

preset = st.sidebar.selectbox("Quick view", list(PRESETS), key="preset")
if st.session_state.get("_applied_preset") != preset:
    st.session_state["_applied_preset"] = preset
    chosen = PRESETS[preset]
    st.session_state["experience_filter"] = chosen["experience"]
    st.session_state["size_filter"] = chosen["company_size"]
    st.session_state["enroll_filter"] = chosen["enrollment"]
    st.session_state["cdi_filter"] = chosen["cdi"]

experience_sel = st.sidebar.multiselect(
    "Years of experience",
    EXPERIENCE_OPTIONS,
    key="experience_filter",
    help="<1 means less than one year, >20 means more than twenty.",
)
size_sel = st.sidebar.multiselect(
    "Company size (employees)",
    SIZE_OPTIONS,
    key="size_filter",
    help="'Not recorded' means no company size on the survey for that learner.",
)
enroll_sel = st.sidebar.multiselect(
    "University enrollment",
    ENROLL_OPTIONS,
    key="enroll_filter",
)
cdi_sel = st.sidebar.slider(
    "City development index",
    min_value=CDI_MIN,
    max_value=CDI_MAX,
    step=0.001,
    format="%.3f",
    key="cdi_filter",
    help="Development index of the learner's city, 0 to 1. Higher is more developed.",
)
st.sidebar.caption(
    f"Baseline: {BASELINE:.1%} of all {TOTAL_LEARNERS:,} learners are looking for a new job. "
    "It stays fixed, so every selection is compared with the whole survey."
)

mask = (
    df["experience_label"].isin(experience_sel)
    & df["company_size_label"].isin(size_sel)
    & df["enroll_label"].isin(enroll_sel)
    & df["city_development_index"].between(cdi_sel[0], cdi_sel[1])
)
sel = df[mask]

if sel.empty:
    st.warning("No learners match these filters. Widen one of them in the sidebar.")
    st.stop()

# --------------------------------------------------------------------------
# Headline numbers
# --------------------------------------------------------------------------
rate = sel["job_change"].mean()
gap = (rate - BASELINE) * 100

c1, c2, c3, c4 = st.columns(4)
c1.metric("Learners in this selection", f"{len(sel):,}", f"{len(sel) / TOTAL_LEARNERS:.1%} of all learners")
c2.metric("Job-change rate", f"{rate:.1%}", f"{gap:+.1f} pp vs baseline", delta_color="off")
c3.metric("Baseline (all learners)", f"{BASELINE:.1%}")
c4.metric("Looking for a new job", f"{int(sel['job_change'].sum()):,} learners")

if len(sel) < MIN_GROUP:
    st.info(
        f"Only {len(sel)} learners match. A rate built on fewer than {MIN_GROUP} learners "
        "is too noisy to read, so the charts below stay empty."
    )

# --------------------------------------------------------------------------
# Charts
# --------------------------------------------------------------------------
def rate_table(frame: pd.DataFrame, column: str, order) -> pd.DataFrame:
    """Learners and job-change rate per group, in the given order."""
    table = (
        frame.groupby(column, observed=True)["job_change"]
        .agg(learners="size", job_change_rate="mean")
        .reset_index()
    )
    table[column] = table[column].astype(str)
    table = table[table["learners"] >= MIN_GROUP]
    table["_order"] = table[column].map({value: i for i, value in enumerate(order)})
    return table.sort_values("_order").drop(columns="_order")


def rate_chart(
    table: pd.DataFrame, column: str, order, title: str, mark: str = "bar"
) -> alt.LayerChart:
    """Rate for each group, with the baseline for all learners as a dashed line."""
    base = alt.Chart(table)
    encoding = dict(
        x=alt.X(f"{column}:N", sort=order, title=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y(
            "job_change_rate:Q",
            title="Looking for a new job",
            axis=alt.Axis(format="%"),
            scale=alt.Scale(domainMin=0),
        ),
        tooltip=[
            alt.Tooltip(f"{column}:N", title=column.replace("_label", "").replace("_", " ")),
            alt.Tooltip("learners:Q", title="Learners", format=","),
            alt.Tooltip("job_change_rate:Q", title="Rate", format=".1%"),
        ],
    )
    if mark == "line":
        # Experience is an ordered continuum, so a line reads better than 22 bars.
        layer = base.mark_line(
            color=BAR_COLOR, strokeWidth=2.5, point=alt.OverlayMarkDef(color=BAR_COLOR, size=45)
        ).encode(**encoding)
    else:
        layer = base.mark_bar(color=BAR_COLOR).encode(**encoding)
    rule = (
        alt.Chart(pd.DataFrame({"baseline": [BASELINE]}))
        .mark_rule(color=BASELINE_COLOR, strokeDash=[6, 4], size=1.5)
        .encode(y="baseline:Q")
    )
    return (layer + rule).properties(title=title, height=300)


st.subheader("Job-change rate by segment")
st.caption(
    f"Each bar is a group of the current selection. The dashed line is the "
    f"{BASELINE:.1%} baseline for all learners. Groups with fewer than {MIN_GROUP} "
    "learners are hidden, and the experience chart leaves out learners with no "
    "experience on record (65 of them), because they have no place on that scale."
)

left, right = st.columns(2)
with left:
    experience_table = rate_table(sel, "experience_label", EXPERIENCE_OPTIONS)
    st.altair_chart(
        rate_chart(
            experience_table[experience_table["experience_label"].isin(EXPERIENCE_ORDER)],
            "experience_label",
            EXPERIENCE_ORDER,
            "Years of experience",
            mark="line",
        ),
        width="stretch",
    )
with right:
    st.altair_chart(
        rate_chart(
            rate_table(sel, "company_size_label", SIZE_OPTIONS),
            "company_size_label",
            SIZE_OPTIONS,
            "Company size",
        ),
        width="stretch",
    )

left, right = st.columns(2)
with left:
    st.altair_chart(
        rate_chart(
            rate_table(sel, "enroll_label", ENROLL_OPTIONS),
            "enroll_label",
            ENROLL_OPTIONS,
            "University enrollment",
        ),
        width="stretch",
    )
with right:
    st.altair_chart(
        rate_chart(
            rate_table(sel, "cdi_band", CDI_LABELS),
            "cdi_band",
            CDI_LABELS,
            "City development index",
        ),
        width="stretch",
    )

# --------------------------------------------------------------------------
# The report's segments, applied to the current selection
# --------------------------------------------------------------------------
st.subheader("The segments from the report, in your selection")
st.caption(
    "The same comparisons the write-up makes, recalculated for the learners you filtered to."
)

cdi = sel["city_development_index"]
experience = sel["experience"]
segments = {
    "Junior (0-2 years of experience)": experience.isin(["<1", "1", "2"]),
    "Senior (10+ years of experience)": experience.isin(
        [str(i) for i in range(10, 21)] + [">20"]
    ),
    "City development index < 0.70": cdi < 0.70,
    "City development index >= 0.90": cdi >= 0.90,
    "Full-time course": sel["enroll_label"] == "Full time course",
    "No university enrollment": sel["enroll_label"] == "no_enrollment",
    "No current company on record": sel["company_size_label"] == NOT_RECORDED,
    "Has a current company": sel["company_size_label"] != NOT_RECORDED,
}

rows = []
for name, segment_mask in segments.items():
    learners = int(segment_mask.sum())
    if learners == 0:
        # a segment nobody in the selection belongs to has no rate to show
        continue
    segment_rate = sel.loc[segment_mask, "job_change"].mean()
    rows.append(
        {
            "Segment": name,
            "Learners": learners,
            "Job-change rate (%)": segment_rate * 100,
            "vs baseline (pp)": (segment_rate - BASELINE) * 100,
        }
    )

segment_table = pd.DataFrame(rows)
st.dataframe(
    segment_table,
    hide_index=True,
    width="stretch",
    column_config={
        "Learners": st.column_config.NumberColumn(format="localized"),
        "Job-change rate (%)": st.column_config.NumberColumn(format="%.1f"),
        "vs baseline (pp)": st.column_config.NumberColumn(format="%+.1f"),
    },
)
st.caption("Segments with no learners in your selection are left out.")

# --------------------------------------------------------------------------
# What the data cannot tell you
# --------------------------------------------------------------------------
st.subheader("What this data cannot tell you")
st.markdown(
    f"""
- **These are comparisons, not causes.** A higher job-change rate in a group says who is
  looking for a new job, not why. Nothing here shows that experience, city or company
  makes anyone change jobs.
- **It is one snapshot.** The survey is a single public dataset collected at one point in
  time, so the rates describe those {TOTAL_LEARNERS:,} learners and should not be read as
  a statement about all data-science learners, or about how things look today.
- **Company information is patchy.** About 31% of learners have no company size and 32% no
  company type, so any comparison by company leaves part of the data out or groups it as
  "Not recorded". "No company on record" is not proof that a learner is unemployed.
- **The baseline is the whole survey, not your selection.** The dashed line stays at
  {BASELINE:.1%} on purpose, so a filtered group is always read against all learners.
- **Small groups are hidden.** A rate from fewer than {MIN_GROUP} learners moves too much
  to be meaningful.
"""
)

with st.expander("About the data"):
    st.markdown(
        f"""
The file is `customer_train.csv`: {TOTAL_LEARNERS:,} learners of a data-science training
program, 14 columns, from the public Kaggle dataset "HR Analytics: Job Change of Data
Scientists" (check its license on the dataset page before republishing the data).

| Column | Meaning |
|---|---|
| `student_id` | Unique learner ID |
| `city` | City code |
| `city_development_index` | Development index of the learner's city, 0 to 1 |
| `gender` | Male / Female / Other |
| `relevant_experience` | Whether the learner has relevant experience |
| `enrolled_university` | University enrollment type |
| `education_level` | Highest education level |
| `major_discipline` | Education major |
| `experience` | Total years of experience |
| `company_size` | Number of employees at the current employer |
| `company_type` | Type of the current employer |
| `last_new_job` | Years between the previous job and the current one |
| `training_hours` | Hours of training completed |
| `job_change` | 1 = looking for a new job, 0 = not |

The cleaning and the full analysis are in `HR_job_change_analysis.ipynb`; the write-up is
`Coursera_Learner_Career_Insights_Report.pdf`.
"""
    )
