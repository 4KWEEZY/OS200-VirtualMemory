
import pytest

from modules.belady_anomaly import analyze_frames
from modules.page_replacement import simulate_page_replacement


def test_fifo_beladys_anomaly_detected():
    references = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]

    result = analyze_frames(
        references,
        [3, 4],
        "FIFO",
        simulate_page_replacement
    )

    assert result["anomaly_detected"] is True
    assert result["results"][0]["faults"] == 9
    assert result["results"][1]["faults"] == 10


def test_results_include_hits_and_faults():
    references = [1, 2, 3, 1, 2, 4]

    result = analyze_frames(
        references,
        [2, 3],
        "LRU",
        simulate_page_replacement
    )

    for item in result["results"]:
        assert "frames" in item
        assert "faults" in item
        assert "hits" in item
        assert "fault_rate" in item


def test_invalid_frame_count():
    with pytest.raises(ValueError):
        analyze_frames(
            [1, 2, 3
            ],
            [0],
            "FIFO",
            simulate_page_replacement
        )
