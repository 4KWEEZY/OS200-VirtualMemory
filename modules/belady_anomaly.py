"""
Belady's Anomaly and Frame Analysis Module.

Analyses page faults across different frame counts
using the shared page replacement implementation.
"""


def validate_inputs(reference_string, frame_counts):
    """Validate the reference string and frame counts."""

    if not isinstance(reference_string, (list, tuple)):
        raise TypeError("Reference string must be a list or tuple.")

    if not isinstance(frame_counts, (list, tuple)):
        raise TypeError("Frame counts must be a list or tuple.")

    if any(not isinstance(frame, int) or isinstance(frame, bool) or frame <= 0
           for frame in frame_counts):
        raise ValueError("Frame counts must contain positive integers.")

    if not frame_counts:
        raise ValueError("At least one frame count is required.")

    if any(not isinstance(page, int) or isinstance(page, bool)
           for page in reference_string):
        raise ValueError("Page references must be integers.")


def analyze_frames(reference_string, frame_counts, algorithm, simulator):
    """
    Analyse page faults for different frame counts.

    simulator must be the shared page replacement function.
    """

    validate_inputs(reference_string, frame_counts)

    results = []

    for frame_count in sorted(set(frame_counts)):

        simulation = simulator(
            reference_string,
            frame_count,
            algorithm
        )

        faults = simulation["total_faults"]
        hits = len(reference_string) - faults

        results.append({
            "frames": frame_count,
            "faults": faults,
            "hits": hits,
            "fault_rate": (
                faults / len(reference_string) * 100
                if reference_string else 0
            )
        })

    # Detect Belady's Anomaly.
    anomaly_detected = any(
        results[i]["faults"] > results[i - 1]["faults"]
        for i in range(1, len(results))
    )

    return {
        "algorithm": algorithm,
        "results": results,
        "anomaly_detected": anomaly_detected
    }