# OS200 Virtual Memory Simulator

## 1. Project Information

- **Course:** Operating Systems (OS200)
- **Institution:** Valley View University
- **Semester:** Fall 2026
- **Project:** Virtual Memory Simulator
- **Selected Option:** Option 3

## 2. Group Members and Module Ownership

| Member | Module |
|---|---|
| Collins | Paging Address Translation with TLB |
| Kwabena | Page Replacement Algorithms |
| Jay | Belady's Anomaly and Faults vs Frames |

## 3. Project Description

The OS200 Virtual Memory Simulator is a Python-based application designed to demonstrate how virtual memory management works in an operating system.

The simulator covers logical-to-physical address translation, Translation Lookaside Buffer (TLB), page replacement algorithms, page faults, and Belady's Anomaly.

It provides step-by-step results and visual representations to help users understand virtual memory concepts.

## 4. Technologies Used

- Python
- Streamlit
- Pandas
- Matplotlib
- Pytest
- Git and GitHub

## 5. Installation and Setup

1. Install Python on your computer.
2. Clone or download the project repository.
3. Open the project folder in Visual Studio Code.
4. Create a virtual environment:

```powershell
python -m venv .venv
```

5. Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

6. Install the required dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 6. Running the Simulator

Run the following command from the project directory:

```powershell
python -m streamlit run app.py
```

The application will open in your web browser.

## 7. Running Tests

To run the project's unit tests, use:

```powershell
python -m pytest -v
```

## 8. Input Files

The `data` folder contains sample CSV input files for testing:

- `test_normal.csv` – Normal address translation test.
- `test_tlb_hits.csv` – Repeated addresses for testing TLB hits.
- `test_edge_case.csv` – Boundary addresses and page fault testing.

## 9. Module Descriptions

### Module 1: Paging Address Translation with TLB

**Developer: Collins**

This module translates logical addresses into physical addresses using a page table and Translation Lookaside Buffer (TLB).

It demonstrates:
- Page number calculation.
- Offset calculation.
- TLB hits and misses.
- Page faults.
- Physical address generation.
- TLB replacement when its capacity is reached.

### Module 2: Page Replacement Algorithms

**Developer: Kwabena**

This module is assigned to implement and demonstrate:

- First-In, First-Out (FIFO).
- Least Recently Used (LRU).
- Optimal Page Replacement.
- Clock Page Replacement.

### Module 3: Belady's Anomaly and Frame Analysis

**Developer: Jay**

This module is assigned to demonstrate:

- Page faults.
- The relationship between page faults and frame allocation.
- Belady's Anomaly.
- Comparison of page faults under different frame sizes.

## 10. AI Use Disclosure

AI tools were used to support learning, code explanations, debugging assistance, and documentation preparation. All group members are responsible for understanding, testing, and presenting their respective contributions.