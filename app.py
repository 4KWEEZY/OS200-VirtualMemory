
import json
import streamlit as st
import pandas as pd

from modules.paging_tlb import translate_address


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
    "batch_results": []
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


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
</style>
""", unsafe_allow_html=True)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def get_performance():
    hits = st.session_state.tlb_hits
    misses = st.session_state.tlb_misses

    total = hits + misses

    if total == 0:
        return 0, 0, 0

    return total, hits / total, misses / total


def reset_simulator():
    st.session_state.tlb = {}
    st.session_state.history = []
    st.session_state.tlb_hits = 0
    st.session_state.tlb_misses = 0
    st.session_state.last_result = None
    st.session_state.last_page_table = {0: 5, 1: 2, 2: 7}
    st.session_state.batch_results = []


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


def show_address_breakdown(result, logical_address, page_size):
    st.subheader("Visual Address Translation")

    page_number = result["page_number"]
    offset = result["offset"]

    st.markdown("**Step 1: Break down the logical address**")

    col1, col2, col3 = st.columns(3)

    col1.metric("Logical Address", logical_address)
    col2.metric("Page Number", page_number)
    col3.metric("Offset", offset)

    st.code(
        f"Page Number = {logical_address} // {page_size} = {page_number}\n"
        f"Offset = {logical_address} % {page_size} = {offset}",
        language="text"
    )

    st.markdown("**Step 2: Look up the page in the TLB and page table**")

    if result["tlb_status"] == "HIT":

        st.success(
            f"TLB HIT: Page {page_number} was found in the TLB."
        )

    else:

        st.warning(
            f"TLB MISS: Page {page_number} was not found in the TLB."
        )

        st.write(
            "The simulator checks the page table for the frame mapping."
        )

    if result["status"] != "SUCCESS":

        st.error(
            "Page fault: The requested virtual page has no valid "
            "mapping in the page table."
        )

        return

    frame_number = result["frame_number"]
    physical_address = result["physical_address"]

    st.markdown("**Step 3: Identify the physical frame**")

    st.metric("Physical Frame Number", frame_number)

    st.markdown("**Step 4: Calculate the physical address**")

    st.code(
        "Physical Address = (Frame Number × Page Size) + Offset\n"
        f"= ({frame_number} × {page_size}) + {offset}\n"
        f"= {physical_address}",
        language="text"
    )

    st.success(
        f"Final Physical Address: {physical_address}"
    )


def show_tlb():
    st.subheader("Current TLB Contents")

    if st.session_state.tlb:

        tlb_rows = [
            {
                "Page Number": page,
                "Frame Number": frame
            }
            for page, frame in st.session_state.tlb.items()
        ]

        st.dataframe(
            pd.DataFrame(tlb_rows),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("The TLB is currently empty.")


def record_translation(address, result):
    """Record one translation in the performance statistics and history."""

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
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("💻 OS Concept Simulator")
st.sidebar.caption("Virtual Memory Management")
st.sidebar.divider()

PAGES = [
    "Dashboard",
    "Paging & TLB",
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

    total, hit_ratio, miss_ratio = get_performance()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Translations", total)
    col2.metric("TLB Hits", st.session_state.tlb_hits)
    col3.metric("TLB Misses", st.session_state.tlb_misses)
    col4.metric("TLB Hit Ratio", f"{hit_ratio * 100:.1f}%")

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
            "Measures TLB hits, misses, and hit ratios."
        )

    st.divider()

    st.subheader("Performance Overview")

    st.write(f"Total translations: **{total}**")
    st.write(f"Hit ratio: **{hit_ratio * 100:.2f}%**")
    st.write(f"Miss ratio: **{miss_ratio * 100:.2f}%**")

    st.progress(hit_ratio)

    st.divider()

    st.subheader("Quick Navigation")

    col1, col2 = st.columns(2)

    with col1:

        if st.button("Open Paging & TLB", use_container_width=True):

            st.session_state.main_navigation = "Paging & TLB"
            st.rerun()

    with col2:

        if st.button(
            "Open Memory Visualization",
            use_container_width=True
        ):

            st.session_state.main_navigation = "Memory Visualization"
            st.rerun()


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

    # --------------------------------------------------
    # MANUAL ADDRESS TRANSLATION
    # --------------------------------------------------

    if st.button("Run Address Translation", type="primary"):

        try:

            raw_table = json.loads(page_table_text)
            page_table = validate_page_table(raw_table)

            st.session_state.last_page_table = page_table

            prepare_tlb(page_table, int(tlb_capacity))

            result = translate_address(
                logical_address=int(logical_address),
                page_size=int(page_size),
                page_table=page_table,
                tlb=st.session_state.tlb,
                tlb_capacity=int(tlb_capacity)
            )

            st.session_state.last_result = result

            record_translation(int(logical_address), result)

        except json.JSONDecodeError:

            st.error(
                "Invalid JSON. Please check the page table format."
            )

        except (ValueError, TypeError) as error:

            st.error(f"Input error: {error}")

        except Exception as error:

            st.error(f"Translation error: {error}")

    # --------------------------------------------------
    # MANUAL TRANSLATION RESULTS
    # --------------------------------------------------

    result = st.session_state.last_result

    if result is not None:

        st.divider()
        st.subheader("Translation Result")

        col1, col2, col3 = st.columns(3)

        col1.metric("Page Number", result["page_number"])
        col2.metric("Offset", result["offset"])
        col3.metric("TLB Status", result["tlb_status"])

        if result["status"] == "SUCCESS":

            st.success("Address translation successful.")

            col1, col2 = st.columns(2)

            col1.metric("Physical Frame", result["frame_number"])
            col2.metric("Physical Address", result["physical_address"])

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

        show_tlb()

        total, hit_ratio, miss_ratio = get_performance()

        st.subheader("Performance Statistics")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total", total)
        col2.metric("Hit Ratio", f"{hit_ratio * 100:.2f}%")
        col3.metric("Miss Ratio", f"{miss_ratio * 100:.2f}%")

        st.progress(hit_ratio)

        if st.button("View Memory Visualization"):

            st.session_state.main_navigation = "Memory Visualization"
            st.rerun()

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

    # Sample CSV download.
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

                # Read CSV file.
                csv_df = pd.read_csv(uploaded_file)

                # Normalize column names.
                csv_df.columns = [
                    str(column).strip().lower()
                    for column in csv_df.columns
                ]

                # Validate required column.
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

                # Validate addresses.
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

                # Validate current page table.
                raw_table = json.loads(page_table_text)
                page_table = validate_page_table(raw_table)

                # Prepare a temporary TLB so failed processing
                # does not partially update the active simulator.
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

                # Process all addresses.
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

                # Save changes only after successful processing.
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

                st.error("The uploaded CSV file contains no data.")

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

    # --------------------------------------------------
    # CSV TRANSLATION RESULTS
    # --------------------------------------------------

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

        col1.metric(
            "Addresses Processed",
            len(batch_df)
        )

        col2.metric(
            "Successful Translations",
            successful
        )

        col3.metric(
            "Page Faults",
            page_faults
        )

        col4.metric(
            "TLB Hits",
            hits
        )

        st.write(f"TLB Misses: **{misses}**")

        # Download translated results.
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

        show_tlb()

        total, hit_ratio, miss_ratio = get_performance()

        st.subheader("Overall TLB Performance")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Translations", total)
        col2.metric("Hit Ratio", f"{hit_ratio * 100:.2f}%")
        col3.metric("Miss Ratio", f"{miss_ratio * 100:.2f}%")

        st.progress(hit_ratio)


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

    st.success("Occupied frames are assigned to virtual pages.")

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

        st.info("No translations have been performed yet.")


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

    st.write("1. Collins – Paging Address Translation with TLB")
    st.write("2. Kwabena – Page Replacement Algorithms")
    st.write("3. Jay – Belady's Anomaly and Frame Analysis")

    st.divider()

    st.subheader("Technologies Used")

    st.write("- Python")
    st.write("- Streamlit")
    st.write("- Pandas")
    st.write("- Matplotlib")
    st.write("- Pytest")
    st.write("- Git and GitHub")

    st.divider()

    st.caption("OS200 Group Project | Virtual Memory Simulator")
