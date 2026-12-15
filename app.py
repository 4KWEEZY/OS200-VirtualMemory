
import json
import streamlit as st
import pandas as pd

from modules.paging_tlb import translate_address
from modules.page_replacement import simulate_page_replacement
from modules.belady_anomaly import analyze_frames


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="OS Concept Simulator",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# SESSION STATE
# ==================================================

DEFAULTS = {
    "tlb": {},
    "history": [],
    "tlb_hits": 0,
    "tlb_misses": 0,
    "last_page_table": {0: 5, 1: 2, 2: 7},
    "last_result": None,
    "batch_results": [],
    "current_tlb_capacity": 4,
    "replacement_results": None,
    "belady_results": None
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# NAVIGATION CALLBACKS
# ==================================================

def open_paging_tlb():
    st.session_state.main_navigation = "Paging & TLB"


def open_memory_visualization():
    st.session_state.main_navigation = "Memory Visualization"


# ==================================================
# CUSTOM STYLING
# ==================================================

st.markdown("""
<style>
    .main-title {
        font-size: 32px;
        font-weight: 700;
    }

    div[data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        padding: 15px;
        border-radius: 10px;
    }

    section[data-testid="stSidebar"] {
        min-width: 250px;
    }

    .flow-arrow {
        text-align: center;
        font-size: 28px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)


# ==================================================
# PERFORMANCE FUNCTIONS
# ==================================================

def get_performance():

    hits = st.session_state.tlb_hits
    misses = st.session_state.tlb_misses

    total = hits + misses

    if total == 0:
        return 0, 0, 0

    hit_ratio = hits / total
    miss_ratio = misses / total

    return total, hit_ratio, miss_ratio


def show_performance_analysis(title="TLB Performance Analysis"):

    """Display TLB performance statistics and comparison chart."""

    total, hit_ratio, miss_ratio = get_performance()

    hits = st.session_state.tlb_hits
    misses = st.session_state.tlb_misses

    st.subheader(title)

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Translations", total)
    col2.metric("TLB Hits", hits)
    col3.metric("TLB Misses", misses)
    col4.metric("Hit Ratio", f"{hit_ratio * 100:.2f}%")
    col5.metric("Miss Ratio", f"{miss_ratio * 100:.2f}%")

    st.divider()

    st.markdown("#### TLB Hits vs TLB Misses")

    performance_data = pd.DataFrame(
        {
            "Number of Translations": [hits, misses]
        },
        index=["TLB Hits", "TLB Misses"]
    )

    st.bar_chart(
        performance_data,
        horizontal=True
    )

    st.markdown("#### TLB Hit Ratio")

    st.progress(hit_ratio)

    st.caption(
        f"{hit_ratio * 100:.2f}% of all recorded translations "
        "were completed using a TLB hit."
    )

    st.markdown("#### Performance Interpretation")

    if total == 0:

        st.info(
            "No address translations have been performed yet. "
            "Run some translations to generate performance statistics."
        )

    else:

        if hit_ratio >= 0.75:

            st.success(
                "Good TLB performance: most address translations "
                "were found directly in the TLB."
            )

        elif hit_ratio >= 0.40:

            st.info(
                "Moderate TLB performance: the TLB is handling "
                "some translations directly, but misses still occur."
            )

        else:

            st.warning(
                "Low TLB hit ratio: many translations are missing "
                "from the TLB. Consider examining the access pattern "
                "or increasing the TLB capacity."
            )

        st.write(f"- **Total translations:** {total}")
        st.write(f"- **Successful TLB lookups:** {hits}")
        st.write(f"- **TLB lookups that missed:** {misses}")

        st.write(
            f"- **Hit ratio formula:** ({hits} / {total}) × 100 "
            f"= {hit_ratio * 100:.2f}%"
        )

        st.write(
            f"- **Miss ratio formula:** ({misses} / {total}) × 100 "
            f"= {miss_ratio * 100:.2f}%"
        )


# ==================================================
# RESET SIMULATOR
# ==================================================

def reset_simulator():

    st.session_state.tlb = {}
    st.session_state.history = []
    st.session_state.tlb_hits = 0
    st.session_state.tlb_misses = 0
    st.session_state.last_result = None
    st.session_state.last_page_table = {0: 5, 1: 2, 2: 7}
    st.session_state.batch_results = []
    st.session_state.current_tlb_capacity = 4


# ==================================================
# PAGE TABLE VALIDATION
# ==================================================

def validate_page_table(raw_table):

    if not isinstance(raw_table, dict):
        raise ValueError("Page table must be a JSON object.")

    converted = {}

    for page, frame in raw_table.items():

        if not str(page).isdigit():
            raise ValueError(
                "Page numbers must be non-negative integers."
            )

        if isinstance(frame, bool) or not isinstance(frame, int):
            raise ValueError("Frame numbers must be integers.")

        if frame < 0:
            raise ValueError("Frame numbers cannot be negative.")

        converted[int(page)] = frame

    if len(converted) != len(raw_table):
        raise ValueError("Duplicate page numbers are not allowed.")

    if len(set(converted.values())) != len(converted):
        raise ValueError(
            "A physical frame cannot be assigned to multiple pages."
        )

    return converted


# ==================================================
# TLB PREPARATION
# ==================================================

def prepare_tlb(page_table, tlb_capacity):

    """Remove outdated mappings and enforce TLB capacity."""

    st.session_state.tlb = {
        page: frame
        for page, frame in st.session_state.tlb.items()
        if page in page_table and page_table[page] == frame
    }

    while len(st.session_state.tlb) > tlb_capacity:

        oldest_page = next(iter(st.session_state.tlb))

        del st.session_state.tlb[oldest_page]


# ==================================================
# PAGE TABLE DISPLAY
# ==================================================

def show_page_table(page_table):

    rows = []

    for page, frame in sorted(page_table.items()):

        rows.append({
            "Virtual Page": page,
            "Physical Frame": frame,
            "Status": "Mapped"
        })

    if rows:

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("There are no mapped pages.")


# ==================================================
# PHYSICAL MEMORY DISPLAY
# ==================================================

def show_physical_memory(page_table):

    st.subheader("Physical Memory Frames")

    frame_to_page = {
        frame: page
        for page, frame in page_table.items()
    }

    if not frame_to_page:

        st.info("No physical memory frames are currently mapped.")

        return

    max_frame = max(frame_to_page)

    if max_frame <= 31:

        frames = list(range(max_frame + 1))

    else:

        st.warning(
            "Large frame numbers detected. Showing mapped frames only."
        )

        frames = sorted(frame_to_page.keys())

    for start in range(0, len(frames), 4):

        group = frames[start:start + 4]

        columns = st.columns(4)

        for column, frame in zip(columns, group):

            with column:

                if frame in frame_to_page:

                    page = frame_to_page[frame]

                    st.success(
                        f"**FRAME {frame}**\n\n"
                        f"Occupied\n\n"
                        f"Virtual Page {page}"
                    )

                else:

                    st.info(
                        f"**FRAME {frame}**\n\n"
                        "Free"
                    )


# ==================================================
# VISUAL MEMORY TRANSLATION DIAGRAM
# ==================================================

def show_translation_diagram(result, logical_address, page_size):

    page = result["page_number"]
    offset = result["offset"]

    st.subheader("Memory Translation Flow")

    st.caption(
        "Follow how the CPU's logical address is translated "
        "into a physical memory address."
    )

    st.markdown("#### 1. CPU - Logical Address")

    col1, col2 = st.columns(2)

    col1.info(f"Page Number: {page}")
    col2.info(f"Offset: {offset}")

    st.markdown(
        "<div class='flow-arrow'>↓</div>",
        unsafe_allow_html=True
    )

    st.markdown("#### 2. Translation Lookaside Buffer")

    if result["tlb_status"] == "HIT":

        st.success(
            f"TLB HIT: Page {page} found. "
            "The physical frame was retrieved directly."
        )

        st.caption(
            "The page table lookup is bypassed because "
            "the required mapping is already in the TLB."
        )

    else:

        st.warning(
            f"TLB MISS: Page {page} not found in the TLB."
        )

        st.caption(
            "The simulator checks the page table for the "
            "physical frame mapping."
        )

    if result["status"] != "SUCCESS":

        st.markdown(
            "<div class='flow-arrow'>↓</div>",
            unsafe_allow_html=True
        )

        st.error(
            f"PAGE FAULT: Virtual page {page} "
            "has no valid mapping."
        )

        st.info(
            "The operating system must handle the page fault "
            "before the requested memory location can be accessed."
        )

        return

    frame = result["frame_number"]

    if result["tlb_status"] == "MISS":

        st.markdown(
            "<div class='flow-arrow'>↓</div>",
            unsafe_allow_html=True
        )

        st.markdown("#### 3. Page Table")

        st.success(
            f"Virtual Page {page} → Physical Frame {frame}"
        )

    st.markdown(
        "<div class='flow-arrow'>↓</div>",
        unsafe_allow_html=True
    )

    st.markdown("#### 4. Physical Memory")

    st.success(
        f"Physical Frame {frame} selected."
    )

    st.markdown(
        "<div class='flow-arrow'>↓</div>",
        unsafe_allow_html=True
    )

    st.markdown("#### 5. Final Physical Address")

    physical_address = result["physical_address"]

    st.metric(
        "Physical Address",
        physical_address
    )

    st.code(
        f"({frame} × {page_size}) + {offset} = "
        f"{physical_address}",
        language="text"
    )


# ==================================================
# STEP-BY-STEP ADDRESS TRANSLATION
# ==================================================

def show_address_breakdown(result, logical_address, page_size):

    st.subheader("Step-by-Step Visual Address Translation")

    show_translation_diagram(
        result,
        logical_address,
        page_size
    )

    st.divider()

    page_number = result["page_number"]
    offset = result["offset"]
    tlb_status = result["tlb_status"]

    st.markdown("### Step 1: Break down the logical address")

    col1, col2, col3 = st.columns(3)

    col1.metric("Logical Address", logical_address)
    col2.metric("Page Number", page_number)
    col3.metric("Offset", offset)

    st.info(
        f"Page Number = {logical_address} // {page_size} = {page_number}\n\n"
        f"Offset = {logical_address} % {page_size} = {offset}"
    )

    st.divider()

    st.markdown(
        "### Step 2: Search the Translation Lookaside Buffer"
    )

    if tlb_status == "HIT":

        st.success(
            f"TLB HIT: Virtual Page {page_number} "
            "was found in the TLB."
        )

        st.write(
            "The simulator retrieves the physical frame directly "
            "from the TLB. A page-table lookup is not required."
        )

    else:

        st.warning(
            f"TLB MISS: Virtual Page {page_number} "
            "was not found in the TLB."
        )

        st.write(
            "The simulator must now check the page table "
            "to find the physical frame."
        )

    st.divider()

    st.markdown("### Step 3: Locate the physical memory frame")

    if result["status"] != "SUCCESS":

        st.error(
            f"PAGE FAULT: Virtual Page {page_number} "
            "does not have a valid mapping in the page table."
        )

        st.info(
            "The operating system must handle the page fault "
            "before the requested memory location can be accessed."
        )

        st.warning(
            "Physical address calculation cannot continue."
        )

        return

    frame_number = result["frame_number"]
    physical_address = result["physical_address"]

    col1, col2 = st.columns(2)

    col1.metric("Virtual Page", page_number)
    col2.metric("Physical Frame", frame_number)

    st.success(
        f"Page {page_number} maps to Physical Frame {frame_number}."
    )

    st.divider()

    st.markdown("### Step 4: Calculate the physical address")

    st.code(
        "Physical Address = (Frame Number × Page Size) + Offset\n\n"
        f"= ({frame_number} × {page_size}) + {offset}\n\n"
        f"= {physical_address}",
        language="text"
    )

    st.success("Address translation completed successfully.")

    st.markdown("### Final Translation")

    col1, col2 = st.columns(2)

    col1.metric("Logical Address", logical_address)
    col2.metric("Physical Address", physical_address)

    st.caption(
        "The logical address has successfully been translated "
        "into its corresponding physical memory address."
    )


# ==================================================
# TLB DISPLAY AND MANAGEMENT
# ==================================================

def show_tlb(key_suffix="main"):

    st.subheader("Translation Lookaside Buffer (TLB)")

    capacity = st.session_state.current_tlb_capacity
    used = len(st.session_state.tlb)

    st.markdown("#### TLB Capacity")

    col1, col2, col3 = st.columns(3)

    col1.metric("Used Entries", used)
    col2.metric("Maximum Capacity", capacity)
    col3.metric(
        "Available Entries",
        max(0, capacity - used)
    )

    usage_ratio = min(used / capacity, 1.0) if capacity > 0 else 0.0

    st.progress(usage_ratio)

    st.caption(
        f"TLB usage: {used} out of {capacity} available entries."
    )

    st.divider()

    st.markdown("#### Current TLB Entries")

    if st.session_state.tlb:

        tlb_rows = [
            {
                "Virtual Page": page,
                "Physical Frame": frame,
                "Mapping": f"Page {page} → Frame {frame}"
            }
            for page, frame in st.session_state.tlb.items()
        ]

        st.dataframe(
            pd.DataFrame(tlb_rows),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "The TLB is currently empty. "
            "Run an address translation to add entries."
        )

    st.divider()

    st.markdown("#### TLB Management")

    if st.button(
        "🗑️ Clear TLB Entries",
        key=f"clear_tlb_{key_suffix}",
        disabled=(used == 0),
        use_container_width=True
    ):

        st.session_state.tlb = {}

        st.rerun()

    st.caption(
        "Clearing the TLB removes cached page mappings only. "
        "It does not delete your translation history or "
        "performance statistics."
    )


# ==================================================
# RECORD TRANSLATION
# ==================================================

def record_translation(address, result):

    """Record one translation in performance statistics and history."""

    if result["tlb_status"] == "HIT":

        st.session_state.tlb_hits += 1

    else:

        st.session_state.tlb_misses += 1

    row = {
        "Logical Address": address,
        "Page Number": result["page_number"],
        "Offset": result["offset"],
        "Frame Number": result["frame_number"],
        "Physical Address": result["physical_address"],
        "TLB Status": result["tlb_status"],
        "Result": result["status"]
    }

    st.session_state.history.append(row)

    return row


# ==================================================
# PAGE REPLACEMENT AND BELADY ANALYSIS
# ==================================================

def parse_number_list(raw_text, name, allow_zero=True):
    """Convert comma-separated numbers into a validated integer list."""
    if not raw_text.strip():
        raise ValueError(f"{name} cannot be empty.")

    try:
        numbers = [int(item.strip()) for item in raw_text.split(",")]
    except ValueError as exc:
        raise ValueError(f"{name} must contain comma-separated whole numbers.") from exc

    if allow_zero:
        if any(number < 0 for number in numbers):
            raise ValueError(f"{name} cannot contain negative numbers.")
    elif any(number <= 0 for number in numbers):
        raise ValueError(f"{name} must contain positive numbers.")

    return numbers


def display_replacement_trace(result, algorithm):
    """Display every page request and the resulting frame contents."""
    rows = []
    for step_number, step in enumerate(result["trace"], start=1):
        row = {
            "Step": step_number,
            "Requested Page": step["page"]
        }
        for frame_index, page in enumerate(step["frames"], start=1):
            row[f"Frame {frame_index}"] = "Empty" if page is None else page

        row["Status"] = step["status"]
        row["Replaced Page"] = (
            "-" if step["replaced_page"] is None else step["replaced_page"]
        )
        if algorithm == "CLOCK":
            row["Reference Bits"] = str(step.get("reference_bits", []))
            row["Clock Pointer"] = step.get("pointer", "-")
        rows.append(row)

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def show_page_replacement():
    st.title("Page Replacement Algorithms")
    st.write(
        "Compare FIFO, LRU, Optimal and Clock using the same page reference "
        "string and number of physical memory frames."
    )

    st.info("Enter page numbers separated by commas. Example: 1, 2, 3, 1, 2, 4")

    left, right = st.columns(2)
    with left:
        reference_input = st.text_input(
            "Page Reference String",
            value="1, 2, 3, 1, 2, 4, 1, 2, 3, 4",
            key="replacement_reference_input"
        )
        frame_count = st.number_input(
            "Number of Memory Frames",
            min_value=1,
            max_value=20,
            value=3,
            step=1,
            key="replacement_frame_count"
        )
    with right:
        selected_algorithm = st.selectbox(
            "Algorithm for Step-by-Step Trace",
            ["FIFO", "LRU", "OPTIMAL", "CLOCK"],
            key="replacement_algorithm"
        )
        st.caption(
            "The comparison runs all four algorithms. The selected algorithm "
            "controls which detailed frame-by-frame trace is displayed."
        )

    uploaded_file = st.file_uploader(
        "Or upload a CSV file with a 'page' column",
        type=["csv"],
        key="replacement_csv_upload"
    )

    if st.button("Run Simulation and Compare", type="primary", use_container_width=True):
        try:
            if uploaded_file is not None:
                input_df = pd.read_csv(uploaded_file)
                if "page" not in input_df.columns:
                    raise ValueError("The CSV file must contain a column named 'page'.")
                reference_string = [int(value) for value in input_df["page"].dropna().tolist()]
            else:
                reference_string = parse_number_list(reference_input, "Reference string")

            if not reference_string:
                raise ValueError("The page reference string must contain at least one page.")
            if any(page < 0 for page in reference_string):
                raise ValueError("Page numbers cannot be negative.")

            all_results = {}
            for algorithm_name in ["FIFO", "LRU", "OPTIMAL", "CLOCK"]:
                all_results[algorithm_name] = simulate_page_replacement(
                    reference_string, int(frame_count), algorithm_name
                )

            st.session_state.replacement_results = {
                "reference_string": reference_string,
                "frame_count": int(frame_count),
                "selected_algorithm": selected_algorithm,
                "results": all_results
            }
            st.success("All four algorithms completed successfully.")
        except (ValueError, TypeError, KeyError) as error:
            st.error(f"Input error: {error}")
        except Exception as error:
            st.error(f"Simulation error: {error}")

    saved = st.session_state.replacement_results
    if saved is not None:
        st.divider()
        st.subheader("Algorithm Performance Comparison")
        comparison_rows = []
        for algorithm_name, result in saved["results"].items():
            comparison_rows.append({
                "Algorithm": algorithm_name,
                "Page Hits": result["total_hits"],
                "Page Faults": result["total_faults"],
                "Fault Rate (%)": round(result["fault_rate"] * 100, 2)
            })

        comparison_df = pd.DataFrame(comparison_rows)
        st.dataframe(comparison_df, use_container_width=True, hide_index=True)
        st.subheader("Page Fault Comparison")
        st.bar_chart(comparison_df.set_index("Algorithm")[["Page Faults"]], horizontal=True)

        csv_data = comparison_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Comparison Results",
            data=csv_data,
            file_name="page_replacement_comparison.csv",
            mime="text/csv"
        )

        algorithm_name = saved["selected_algorithm"]
        result = saved["results"][algorithm_name]
        st.divider()
        st.subheader(f"{algorithm_name} Step-by-Step Simulation")
        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("Page References", len(saved["reference_string"]))
        metric2.metric("Page Hits", result["total_hits"])
        metric3.metric("Page Faults", result["total_faults"])
        st.metric("Page Fault Rate", f"{result['fault_rate'] * 100:.2f}%")
        display_replacement_trace(result, algorithm_name)


def show_belady_anomaly():
    st.title("Belady's Anomaly and Frame Analysis")
    st.write(
        "Compare page faults across different frame counts. Belady's Anomaly "
        "occurs when increasing the number of frames causes more page faults."
    )

    st.info(
        "The classic FIFO example below is a useful test: "
        "1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5."
    )

    reference_input = st.text_input(
        "Page Reference String",
        value="1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5",
        key="belady_reference_input"
    )
    uploaded_file = st.file_uploader(
        "Or upload a CSV file containing a 'page' column",
        type=["csv"],
        key="belady_csv_upload"
    )
    frame_input = st.text_input(
        "Frame Counts to Compare",
        value="3, 4",
        key="belady_frame_input"
    )
    algorithm = st.selectbox(
        "Replacement Algorithm",
        ["FIFO", "LRU", "OPTIMAL", "CLOCK"],
        key="belady_algorithm"
    )

    if st.button("Analyze Frame Counts", type="primary", use_container_width=True):
        try:
            if uploaded_file is not None:
                input_df = pd.read_csv(uploaded_file)
                if "page" not in input_df.columns:
                    raise ValueError("The CSV file must contain a column named 'page'.")
                if input_df["page"].isna().any():
                    raise ValueError("The page column cannot contain empty values.")
                if not pd.api.types.is_numeric_dtype(input_df["page"]):
                    raise ValueError("Values in the page column must be whole numbers.")
                if not (input_df["page"] % 1 == 0).all():
                    raise ValueError("Values in the page column must be whole numbers.")
                reference_string = input_df["page"].astype(int).tolist()
            else:
                reference_string = parse_number_list(reference_input, "Reference string")

            frame_counts = parse_number_list(
                frame_input, "Frame counts", allow_zero=False
            )
            if not reference_string:
                raise ValueError("The page reference string cannot be empty.")
            if len(set(frame_counts)) < 2:
                raise ValueError("Enter at least two different frame counts to compare.")
            if any(page < 0 for page in reference_string):
                raise ValueError("Page numbers cannot be negative.")

            result = analyze_frames(
                reference_string,
                frame_counts,
                algorithm,
                simulate_page_replacement
            )
            st.session_state.belady_results = result
            st.success("Frame analysis completed.")
        except (ValueError, TypeError, KeyError) as error:
            st.error(f"Input error: {error}")
        except Exception as error:
            st.error(f"Analysis error: {error}")

    result = st.session_state.belady_results
    if result is not None:
        st.divider()
        st.subheader("Frame Analysis Results")
        results_df = pd.DataFrame(result["results"]).rename(columns={
            "frames": "Memory Frames",
            "faults": "Page Faults",
            "hits": "Page Hits",
            "fault_rate": "Page Fault Rate (%)"
        })
        st.dataframe(results_df, use_container_width=True, hide_index=True)
        st.subheader("Page Faults vs Number of Frames")
        st.line_chart(results_df.set_index("Memory Frames")[["Page Faults"]])

        if result["anomaly_detected"]:
            st.error(
                "BELADY'S ANOMALY DETECTED: increasing the number of frames "
                "increased the number of page faults."
            )
        else:
            st.success(
                "No Belady's Anomaly was detected for the selected algorithm, "
                "reference string and frame counts."
            )
        st.caption(f"Algorithm analysed: {result['algorithm']}")


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("💻 OS Concept Simulator")

st.sidebar.caption("Virtual Memory Management")

st.sidebar.divider()

PAGES = [
    "Dashboard",
    "Paging & TLB",
    "Page Replacement",
    "Belady's Anomaly",
    "Memory Visualization",
    "Translation History",
    "About"
]

selected_page = st.sidebar.radio(
    "MAIN MENU",
    PAGES,
    key="main_navigation"
)

st.sidebar.divider()

if st.sidebar.button(
    "🔄 Reset Simulator",
    use_container_width=True
):

    reset_simulator()

    st.rerun()

st.sidebar.caption("OS200 Group Project")


# ==================================================
# DASHBOARD
# ==================================================

if selected_page == "Dashboard":

    st.title("Operating System Concept Simulator")

    st.write(
        "An interactive application demonstrating virtual memory "
        "management and paging address translation."
    )

    show_performance_analysis(
        "Overall TLB Performance"
    )

    st.divider()

    st.subheader("Project Modules")

    col1, col2 = st.columns(2)

    with col1:

        st.info(
            "**Paging Address Translation**\n\n"
            "Converts logical addresses into physical addresses "
            "using a page table."
        )

        st.info(
            "**Translation Lookaside Buffer (TLB)**\n\n"
            "Stores recent page mappings to make address translation faster."
        )

    with col2:

        st.info(
            "**Memory Visualization**\n\n"
            "Displays virtual pages and their corresponding "
            "physical memory frames."
        )

        st.info(
            "**Performance Analysis**\n\n"
            "Measures TLB hits, misses, and hit ratios using "
            "performance statistics and a comparison chart."
        )

    st.divider()

    st.subheader("Quick Navigation")

    col1, col2 = st.columns(2)

    with col1:

        st.button(
            "Open Paging & TLB",
            use_container_width=True,
            on_click=open_paging_tlb
        )

    with col2:

        st.button(
            "Open Memory Visualization",
            use_container_width=True,
            on_click=open_memory_visualization
        )


# ==================================================
# PAGING AND TLB
# ==================================================

elif selected_page == "Paging & TLB":

    st.title("Paging Address Translation")

    st.write(
        "Enter a logical address or upload a CSV file containing "
        "multiple addresses to simulate memory address translation."
    )

    col1, col2 = st.columns(2)

    with col1:

        logical_address = st.number_input(
            "Logical Address",
            min_value=0,
            value=245,
            step=1,
            key="manual_logical_address"
        )

        page_size = st.number_input(
            "Page Size",
            min_value=1,
            value=100,
            step=1,
            key="page_size"
        )

    with col2:

        tlb_capacity = st.number_input(
            "TLB Capacity",
            min_value=0,
            value=4,
            step=1,
            key="tlb_capacity"
        )

        st.session_state.current_tlb_capacity = int(tlb_capacity)

        page_table_text = st.text_area(
            "Page Table (JSON)",
            value='{"0": 5, "1": 2, "2": 7}',
            height=110,
            key="page_table_input"
        )

    st.caption(
        'Example: {"0": 5, "1": 2, "2": 7} '
        'means Page 0 → Frame 5, Page 1 → Frame 2, Page 2 → Frame 7.'
    )

    # MANUAL ADDRESS TRANSLATION

    if st.button(
        "Run Address Translation",
        type="primary"
    ):

        try:

            raw_table = json.loads(page_table_text)

            page_table = validate_page_table(raw_table)

            st.session_state.last_page_table = page_table

            prepare_tlb(
                page_table,
                int(tlb_capacity)
            )

            result = translate_address(
                logical_address=int(logical_address),
                page_size=int(page_size),
                page_table=page_table,
                tlb=st.session_state.tlb,
                tlb_capacity=int(tlb_capacity)
            )

            st.session_state.last_result = result

            record_translation(
                int(logical_address),
                result
            )

        except json.JSONDecodeError:

            st.error(
                "Invalid JSON. Please check the page table format."
            )

        except (ValueError, TypeError) as error:

            st.error(f"Input error: {error}")

        except Exception as error:

            st.error(f"Translation error: {error}")

    # MANUAL TRANSLATION RESULTS

    result = st.session_state.last_result

    if result is not None:

        st.divider()

        st.subheader("Translation Result")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Page Number",
            result["page_number"]
        )

        col2.metric(
            "Offset",
            result["offset"]
        )

        col3.metric(
            "TLB Status",
            result["tlb_status"]
        )

        if result["status"] == "SUCCESS":

            st.success("Address translation successful.")

            col1, col2 = st.columns(2)

            col1.metric(
                "Physical Frame",
                result["frame_number"]
            )

            col2.metric(
                "Physical Address",
                result["physical_address"]
            )

        else:

            st.error(
                "PAGE FAULT: The requested page is not available "
                "in the page table."
            )

        st.divider()

        show_address_breakdown(
            result,
            int(logical_address),
            int(page_size)
        )

        st.divider()

        st.subheader("Translation Trace")

        for step in result["trace"]:

            st.write(f"• {step}")

        st.divider()

        show_tlb("manual")

        st.divider()

        show_performance_analysis(
            "Performance Statistics"
        )

        st.button(
            "View Memory Visualization",
            on_click=open_memory_visualization
        )

    # ==================================================
    # CSV BATCH ADDRESS TRANSLATION
    # ==================================================

    st.divider()

    st.header("Batch Address Translation Using CSV")

    st.write(
        "Upload a CSV file containing multiple logical addresses. "
        "The simulator will translate every address automatically."
    )

    st.info(
        "Your CSV file must contain a column named "
        "'logical_address'."
    )

    sample_csv = pd.DataFrame({
        "logical_address": [245, 150, 399, 50, 999]
    })

    st.download_button(
        "Download Sample CSV",
        data=sample_csv.to_csv(index=False).encode("utf-8"),
        file_name="sample_addresses.csv",
        mime="text/csv"
    )

    uploaded_file = st.file_uploader(
        "Upload Logical Addresses CSV",
        type=["csv"],
        key="address_csv_upload"
    )

    if uploaded_file is not None:

        if st.button(
            "Translate CSV Addresses",
            type="primary",
            key="translate_csv_button"
        ):

            try:

                csv_df = pd.read_csv(uploaded_file)

                csv_df.columns = [
                    str(column).strip().lower()
                    for column in csv_df.columns
                ]

                if "logical_address" not in csv_df.columns:

                    raise ValueError(
                        "CSV must contain a 'logical_address' column."
                    )

                if csv_df.empty:

                    raise ValueError(
                        "The uploaded CSV file is empty."
                    )

                if len(csv_df) > 1000:

                    raise ValueError(
                        "Maximum upload limit is 1000 addresses."
                    )

                addresses = pd.to_numeric(
                    csv_df["logical_address"],
                    errors="coerce"
                )

                if addresses.isna().any():

                    raise ValueError(
                        "Some addresses are missing or contain "
                        "non-numeric values."
                    )

                if (addresses < 0).any():

                    raise ValueError(
                        "Logical addresses cannot be negative."
                    )

                if (addresses % 1 != 0).any():

                    raise ValueError(
                        "Logical addresses must be whole numbers."
                    )

                addresses = addresses.astype(int).tolist()

                raw_table = json.loads(page_table_text)

                page_table = validate_page_table(raw_table)

                temporary_tlb = dict(st.session_state.tlb)

                temporary_tlb = {
                    page: frame
                    for page, frame in temporary_tlb.items()
                    if page in page_table
                    and page_table[page] == frame
                }

                while len(temporary_tlb) > int(tlb_capacity):

                    oldest_page = next(iter(temporary_tlb))

                    del temporary_tlb[oldest_page]

                results = []

                batch_hits = 0
                batch_misses = 0

                for address in addresses:

                    result = translate_address(
                        logical_address=address,
                        page_size=int(page_size),
                        page_table=page_table,
                        tlb=temporary_tlb,
                        tlb_capacity=int(tlb_capacity)
                    )

                    if result["tlb_status"] == "HIT":

                        batch_hits += 1

                    else:

                        batch_misses += 1

                    row = {
                        "Logical Address": address,
                        "Page Number": result["page_number"],
                        "Offset": result["offset"],
                        "Frame Number": result["frame_number"],
                        "Physical Address": result["physical_address"],
                        "TLB Status": result["tlb_status"],
                        "Result": result["status"]
                    }

                    results.append(row)

                # UPDATE THE SIMULATOR ONLY AFTER SUCCESSFUL PROCESSING

                st.session_state.tlb = temporary_tlb

                st.session_state.last_page_table = page_table

                st.session_state.tlb_hits += batch_hits

                st.session_state.tlb_misses += batch_misses

                st.session_state.history.extend(
                    [row.copy() for row in results]
                )

                st.session_state.batch_results = results

                st.success(
                    f"Successfully processed {len(results)} addresses."
                )

            except pd.errors.EmptyDataError:

                st.error(
                    "The uploaded CSV file contains no data."
                )

            except pd.errors.ParserError:

                st.error(
                    "Unable to read the CSV file. "
                    "Please check its formatting."
                )

            except json.JSONDecodeError:

                st.error(
                    "Invalid page table JSON. "
                    "Please check your page table."
                )

            except (ValueError, TypeError) as error:

                st.error(f"CSV input error: {error}")

            except Exception as error:

                st.error(
                    f"An unexpected error occurred: {error}"
                )

    # ==================================================
    # CSV TRANSLATION RESULTS
    # ==================================================

    if st.session_state.batch_results:

        st.divider()

        st.subheader("CSV Translation Results")

        batch_df = pd.DataFrame(
            st.session_state.batch_results
        )

        st.dataframe(
            batch_df,
            use_container_width=True,
            hide_index=True
        )

        successful = int(
            (batch_df["Result"] == "SUCCESS").sum()
        )

        page_faults = int(
            (batch_df["Result"] != "SUCCESS").sum()
        )

        hits = int(
            (batch_df["TLB Status"] == "HIT").sum()
        )

        misses = int(
            (batch_df["TLB Status"] == "MISS").sum()
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Addresses Processed", len(batch_df))
        col2.metric("Successful Translations", successful)
        col3.metric("Page Faults", page_faults)
        col4.metric("TLB Hits", hits)

        st.write(f"TLB Misses: **{misses}**")

        output_csv = batch_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download CSV Translation Results",
            data=output_csv,
            file_name="paging_translation_results.csv",
            mime="text/csv",
            key="download_batch_results"
        )

        st.subheader("Updated TLB Contents")

        show_tlb("batch")

        st.divider()

        show_performance_analysis(
            "Overall TLB Performance After CSV Processing"
        )


# ==================================================
# PAGE REPLACEMENT
# ==================================================

elif selected_page == "Page Replacement":

    show_page_replacement()


# ==================================================
# BELADY'S ANOMALY
# ==================================================

elif selected_page == "Belady's Anomaly":

    show_belady_anomaly()


# ==================================================
# MEMORY VISUALIZATION
# ==================================================

elif selected_page == "Memory Visualization":

    st.title("Virtual Memory Visualization")

    st.write(
        "This section shows how virtual pages are mapped "
        "to physical memory frames."
    )

    page_table = st.session_state.last_page_table

    st.subheader("Current Page Table")

    show_page_table(page_table)

    st.divider()

    show_physical_memory(page_table)

    st.divider()

    st.subheader("How Memory Mapping Works")

    st.write(
        """
        1. A virtual page represents a section of a process's logical memory.
        2. The page table stores the physical frame assigned to each page.
        3. Physical frames represent locations in main memory (RAM).
        4. The operating system uses the page table to locate data in RAM.
        """
    )

    st.success(
        "Occupied frames are assigned to virtual pages."
    )

    st.info(
        "Free frames are not assigned to any page in the current page table."
    )


# ==================================================
# TRANSLATION HISTORY
# ==================================================

elif selected_page == "Translation History":

    st.title("Translation History")

    st.write(
        "A record of all address translations performed "
        "during the current simulator session."
    )

    if st.session_state.history:

        history_df = pd.DataFrame(
            st.session_state.history
        )

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

        csv_data = history_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download History as CSV",
            data=csv_data,
            file_name="translation_history.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No translations have been performed yet."
        )


# ==================================================
# ABOUT
# ==================================================

elif selected_page == "About":

    st.title("About the Project")

    st.write(
        """
        The OS Concept Simulator is a group project developed
        for the OS200 Operating Systems course.

        The application demonstrates important concepts
        in operating system memory management.
        """
    )

    st.subheader("Project Members")

    st.write(
        "1. Collins – Paging Address Translation with TLB"
    )

    st.write(
        "2. Kwabena – Page Replacement Algorithms"
    )

    st.write(
        "3. Jay – Belady's Anomaly and Frame Analysis"
    )

    st.divider()

    st.subheader("Technologies Used")

    st.write("- Python")
    st.write("- Streamlit")
    st.write("- Pandas")
    st.write("- Matplotlib")
    st.write("- Pytest")
    st.write("- Git and GitHub")

    st.divider()

    st.caption(
        "OS200 Group Project | Virtual Memory Simulator"
    )
